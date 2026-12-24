"""Serve one private review on loopback and save answers alongside it."""
import argparse
from contextlib import contextmanager
import errno
from hashlib import sha256
import hmac
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
import threading
import time
import webbrowser


MAX_BYTES = 4 * 1024 * 1024
CHOICES = ("", "Agree", "Disagree", "Suggest")
WRITER = threading.Lock()


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def decode(raw):
    def unique(keys):
        obj = dict(keys)
        if len(keys) != len(obj):
            raise ValueError("Duplicate field")
        return obj
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def need(condition):
    if not condition:
        raise ValueError("Invalid or mismatched review")


def session_proof(route, signature, nonce):
    """Verify a running copy without sending a private URL to a reused port."""
    return hmac.new(route.encode("ascii"), (signature + nonce).encode("ascii"), sha256).hexdigest()


def running_copy(port, route, signature):
    client = HTTPConnection("127.0.0.1", port, timeout=3)
    nonce = secrets.token_hex(16)
    try:
        client.request("HEAD", "/", headers={"X-Review-Challenge": nonce})
        reply = client.getresponse()
        proof = reply.getheader("X-Review-Proof", "")
        return (reply.status == 204 and proof.isascii() and
                hmac.compare_digest(proof, session_proof(route, signature, nonce)))
    finally:
        client.close()


def saved_url(path):
    need(not path.is_symlink() and path.stat().st_size < 128)
    url = path.read_text("ascii").strip()
    parts = re.fullmatch(r"http://127\.0\.0\.1:([1-9][0-9]{0,4})(/[\w-]{43}/)", url)
    need(parts and int(parts[1]) <= 65535)
    return url, int(parts[1]), parts[2]


def fields(value, names):
    need(isinstance(value, dict) and set(value) == set(names))


def read_contract(html):
    match = re.search(rb'<script id="contract" type="application/json">([^<]*)</script>', html)
    if not match:
        raise ValueError("This file is missing the author review contract")
    spec = decode(match[1])
    fields(spec, ("version", "papers"))
    need(isinstance(spec["version"], str) and spec["version"])
    need(isinstance(spec["papers"], dict) and spec["papers"])
    for p in spec["papers"].values():
        fields(p, ("version", "items"))
        need(isinstance(p["version"], str) and p["version"])
        items = p["items"]
        need(isinstance(items, list) and items and all(isinstance(i, str) and i for i in items))
        need(len(items) == len(set(items)))
    return spec


def review_material(html, spec):
    """An in-place edit to evidence or wording must invalidate earlier approvals."""
    def block(name):
        match = re.search(rb'<script id="' + name + rb'" type="application/json">([^<]*)</script>', html)
        need(match)
        return decode(match[1])
    papers = block(b"data")
    images = block(b"images") if b'<script id="images"' in html else {}
    if spec["version"].startswith("audit-review-v4-"):
        from author_review import contract_for
        if contract_for(papers, images) != spec:
            raise ValueError("Review content changed. Build a new round and reopen the changed questions")
    return papers, images


def decision_revision(doc):
    """Use the saved revision for existing reviews and the last substantive save thereafter."""
    return doc.get("decision_revision", doc["revision"])


def decision_digest(doc):
    """Fingerprint answers, flags, notes and question identities independently of navigation."""
    book = doc["book"]
    papers = {}
    for key, paper in book["papers"].items():
        # The browser initializes missing notes to empty strings on restore.
        notes = {k: v for k, v in paper["notes"].items() if v}
        papers[key] = dict(version=paper["version"], answers=paper["answers"], notes=notes)
    content = json.dumps([book["version"], papers], ensure_ascii=False, allow_nan=False,
                         sort_keys=True, separators=(",", ":"))
    return sha256(content.encode("utf-8")).hexdigest()


def validate(doc, spec):
    """Check identity, completeness and types. Never interpret an author's choices."""
    fields(doc, ("revision", "book", "decision_revision") if isinstance(doc, dict) and
           "decision_revision" in doc else ("revision", "book"))
    need(type(doc["revision"]) is int and 0 <= doc["revision"] < 2**53 - 1)
    need(type(decision_revision(doc)) is int and 0 <= decision_revision(doc) <= doc["revision"])
    book = doc["book"]
    fields(book, ("version", "paper", "papers"))
    need(book["version"] == spec["version"])
    fields(book["papers"], spec["papers"])
    need(isinstance(book["paper"], str) and book["paper"] in spec["papers"])
    allow_flags = spec["version"].startswith("audit-review-v4-")
    answer_keys = ("issue", "vote", "issueNote", "alternative", "note", "minor")
    for key, expected in spec["papers"].items():
        p = book["papers"][key]
        base = ("version", "last", "dim", "subject", "group", "answers", "notes")
        if allow_flags and isinstance(p, dict) and "impact" in p:
            fields(p, (*base, "impact"))
            need(p["impact"] in ("", "substantial", "none", "label", "holds"))
        else:
            fields(p, base)
        need(p["version"] == expected["version"] and p["last"] in expected["items"])
        need(type(p["dim"]) is int and p["dim"] in range(4))
        groups = ("subject", "primary", "impact") if allow_flags else ("subject", "primary")
        need(isinstance(p["subject"], str) and p["group"] in groups)
        need(isinstance(p["notes"], dict) and all(isinstance(n, str) for n in p["notes"].values()))
        fields(p["answers"], expected["items"])
        for answer in p["answers"].values():
            if allow_flags and isinstance(answer, dict) and "flag" in answer:
                fields(answer, (*answer_keys, "flag"))
                need(isinstance(answer["flag"], str))
            else:
                fields(answer, answer_keys)
            need(answer["issue"] in CHOICES and answer["vote"] in CHOICES)
            need(type(answer["minor"]) is bool)
            need(all(isinstance(answer[k], str) for k in ("issueNote", "alternative", "note")))


def atomic_write(path, raw):
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=".answers-")
    try:
        with os.fdopen(handle, "wb") as f:
            f.write(raw)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


@contextmanager
def locked(folder):
    # A separate inode survives atomic replacements. The OS releases locks on exit.
    with WRITER, (folder / ".responses.lock").open("a+b") as f:
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        yield


def load_file(path, spec):
    need(not path.is_symlink() and path.stat().st_size <= MAX_BYTES)
    saved = decode(path.read_bytes())
    validate(saved, spec)
    need(len(encode(saved)) <= MAX_BYTES)
    return saved


class Conflict(Exception):
    pass


class Store:
    def __init__(self, folder, spec):
        self.folder, self.spec = folder, spec
        self.path = folder / "responses.json"
        self.previous = folder / "responses.previous.json"

    def _read(self):
        if self.path.exists():
            return load_file(self.path, self.spec)
        need(not self.path.is_symlink() and not self.previous.exists())
        return {"revision": 0, "book": None}

    def read(self):
        with locked(self.folder):
            return self._read()

    def save(self, doc):
        with locked(self.folder):
            current = self._read()
            if doc["revision"] != current["revision"]:
                raise Conflict()
            # The server owns both revisions. Every write advances the stale-tab guard.
            updated = {"book": doc["book"], "revision": doc["revision"] + 1}
            if current["book"] is not None and decision_digest(current) == decision_digest(updated):
                updated["decision_revision"] = decision_revision(current)
            raw = encode(updated)
            need(len(raw) <= MAX_BYTES)
            if current["book"] is not None:
                if self.previous.exists():
                    backup = load_file(self.previous, self.spec)
                    need(backup["revision"] <= current["revision"])
                # Moving around the questionnaire must not replace the last actual vote.
                if "decision_revision" not in updated:
                    atomic_write(self.previous, encode(current))
            atomic_write(self.path, raw)
            return {"revision": updated["revision"]}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # Request paths contain the secret.

    def reply(self, status, data):
        html = isinstance(data, bytes)
        raw = data if html else encode(data)
        self.send_response(status)
        self.send_header("Content-Type", ("text/html" if html else "application/json") + "; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        if status == 200:
            self.send_header("X-Review-Id", self.server.signature)
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Content-Security-Policy", "default-src 'none'; connect-src 'self'; "
                         "img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(raw)
        if status == 200:
            self.server.active = time.monotonic()

    def allowed(self):
        headers, server = self.headers, self.server
        if headers.get_all("Host") != [server.host]:
            return False
        origins = headers.get_all("Origin")
        if self.command == "POST" or origins is not None:
            if origins != ["http://" + server.host]:
                return False
        return headers.get("Sec-Fetch-Site", "none") in ("same-origin", "none")

    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {"error": "local_only"})
        if self.path == self.server.route:
            return self.reply(200, self.server.html)
        if self.path != self.server.route + "answers":
            return self.reply(404, {"error": "unknown_route"})
        try:
            saved = self.server.store.read()
        except (ValueError, RecursionError, OSError):
            return self.reply(500, {"error": "check_saved_answers"})
        self.reply(200, saved)

    def do_HEAD(self):
        nonce = self.headers.get("X-Review-Challenge", "")
        if self.path != "/" or not re.fullmatch("[0-9a-f]{32}", nonce):
            return self.do_GET()
        if not self.allowed():
            return self.reply(403, {"error": "local_only"})
        self.send_response(204)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Review-Proof", session_proof(self.server.route, self.server.signature, nonce))
        self.end_headers()

    def do_POST(self):
        if not self.allowed():
            return self.reply(403, {"error": "local_only"})
        if self.path != self.server.route + "answers":
            return self.reply(404, {"error": "unknown_route"})
        if self.headers.get_content_type() != "application/json" or "Transfer-Encoding" in self.headers:
            return self.reply(415, {"error": "expected_json"})
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or not re.fullmatch("[0-9]{1,12}", lengths[0]):
            return self.reply(400, {"error": "invalid_length"})
        length = int(lengths[0])
        if length > MAX_BYTES:
            return self.reply(413, {"error": "too_large"})
        try:
            raw = self.rfile.read(length)
            need(len(raw) == length)
            doc = decode(raw)
            validate(doc, self.server.store.spec)
            need(doc["revision"] + 1 < 2**53 - 1)
            need(len(encode(doc)) + 1 <= MAX_BYTES)
        except (ValueError, RecursionError, OSError):
            return self.reply(400, {"error": "invalid_answers"})
        try:
            result = self.server.store.save(doc)
        except Conflict:
            return self.reply(409, {"error": "stale_revision"})
        except (ValueError, RecursionError, OSError):
            return self.reply(500, {"error": "check_saved_answers"})
        self.reply(200, result)


class ReviewServer(ThreadingHTTPServer):
    allow_reuse_address = False
    allow_reuse_port = False

    def __init__(self, path, *, stable_session=None):
        self.html = path.read_bytes()
        identity = sha256(os.fsencode(os.path.normcase(path)))
        identity.update(self.html)
        self.signature = identity.hexdigest()
        self.store = Store(path.parent, read_contract(self.html))
        if b'<script id="data"' in self.html:
            from author_review import auto_log
            papers, _ = review_material(self.html, self.store.spec)
            for paper in papers.values():
                for card in paper["cards"].values():
                    auto_log(card)
        self.store.read()
        self.reused = False
        if stable_session is None:
            self._bind()
        else:
            with locked(self.store.folder):
                self._resume(stable_session)

    def _bind(self, port=0, route=None):
        super().__init__(("127.0.0.1", port), Handler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.route = route or "/" + secrets.token_urlsafe(32) + "/"
        self.url = "http://" + self.host + self.route
        self.active = time.monotonic()

    def _resume(self, path):
        """Pin this private bookmark to an unchanged document and its location."""
        marker = path.with_name(path.name + ".id")
        need(not path.is_symlink() and not marker.is_symlink())
        if marker.exists():
            need(marker.stat().st_size < 128 and marker.read_text("ascii").strip() == self.signature)
        # POSIX can reclaim a closed listener while old sockets finish closing.
        # On Windows SO_REUSEADDR could share an active listener.
        self.allow_reuse_address = os.name != "nt"
        if path.exists():
            need(marker.exists())
            url, port, route = saved_url(path)
            try:
                self._bind(port, route)
                return
            except OSError as exc:
                if (exc.errno not in (errno.EADDRINUSE, errno.EACCES) and
                        getattr(exc, "winerror", 0) not in (10013, 10048)):
                    raise
            try:
                if running_copy(port, route, self.signature):
                    self.reused = True
                    self.host, self.route, self.url = f"127.0.0.1:{port}", route, url
                    return
            except (OSError, HTTPException):
                pass
            # An unrelated or inaccessible port must never receive the secret.
            # Replace both port and route, preserving the same saved answers.
        self._bind()
        try:
            if not marker.exists():
                atomic_write(marker, (self.signature + "\n").encode("ascii"))
            atomic_write(path, (self.url + "\n").encode("ascii"))
        except BaseException:
            self.server_close()
            raise

    def get_request(self):
        sock, address = super().get_request()
        sock.settimeout(10)
        return sock, address

    def handle_error(self, request, address):
        # A browser can disconnect while receiving an embedded page.
        pass

    def run(self, minutes):
        if self.reused:
            return
        self.timeout = 1
        while not minutes or time.monotonic() - self.active < minutes * 60:
            self.handle_request()


def session_url(server, path):
    """Optionally reuse a local session for exactly this file and content."""
    with locked(server.store.folder):
        if path.exists():
            url, port, route = saved_url(path)
            if port == server.server_port:
                # The operating system reassigned an old, now unused port.
                atomic_write(path, (server.url + "\n").encode("ascii"))
                return server.url
            try:
                need(running_copy(port, route, server.signature))
                return url
            except ConnectionRefusedError:
                atomic_write(path, (server.url + "\n").encode("ascii"))
        else:
            with open(path, "x", encoding="ascii", opener=lambda name, flags: os.open(name, flags, 0o600)) as f:
                f.write(server.url + "\n")
    return server.url


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("--open", action="store_true", help="Open the review in the default browser")
    parser.add_argument("--session-file", type=Path, help="Write or reuse the private URL in a local file")
    parser.add_argument("--stable-url", action="store_true",
                        help="Keep a private bookmark across restarts using --session-file and its .id companion")
    parser.add_argument("--idle-minutes", type=int, default=480, help="Stop after inactivity, 0 disables")
    args = parser.parse_args()
    if args.idle_minutes < 0:
        parser.error("--idle-minutes must be nonnegative")
    session = args.session_file
    if args.stable_url and not session:
        parser.error("--stable-url requires --session-file")
    try:
        with ReviewServer(args.html.resolve(strict=True), stable_session=session if args.stable_url else None) as server:
            ephemeral = session and not args.stable_url
            url = session_url(server, session) if ephemeral else server.url
            try:
                print(url, flush=True)
                if args.open:
                    webbrowser.open(url)
                if url == server.url:
                    server.run(args.idle_minutes)
            finally:
                if ephemeral and session.exists() and session.read_text("ascii").strip() == server.url:
                    session.unlink()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, RecursionError, HTTPException) as exc:
        parser.exit(1, f"Could not serve this review. Check the HTML, session file and existing answers. {exc}\n")


if __name__ == "__main__":
    main()
