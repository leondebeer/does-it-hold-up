"""Offline integration checks with fictional answers and temporary directories."""
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

from review_server import MAX_BYTES, ReviewServer, encode, main, session_url


SPEC = {"version": "draft", "papers": {"Ex": {"version": "a", "items": ["one", "two"]}}}


def answers(revision=0, response="Agree"):
    def item(choice):
        return {"issue": choice, "vote": "", "minor": False,
                "issueNote": "A larger sample?" if choice == "Suggest" else "",
                "note": "", "alternative": ""}
    state = {"version": "a", "last": "one", "dim": 0, "subject": "", "group": "subject",
             "answers": {"one": item(response), "two": item("")}, "notes": {}}
    book = {"version": "draft", "paper": "Ex", "papers": {"Ex": state}}
    return {"revision": revision, "book": book}


class ImpactViewTests(unittest.TestCase):
    def test_review_position_compatible_with_saved_v4_records(self):
        from review_server import validate
        spec = dict(SPEC, version="audit-review-v4-example")
        obj = answers()
        obj["book"]["version"] = spec["version"]
        paper = obj["book"]["papers"]["Ex"]
        validate(obj, spec)
        for value in ("", "substantial", "none", "label", "holds"):
            paper.update(group="impact", impact=value)
            validate(obj, spec)
        for invalid in (dict(impact="unresolved"), dict(impact=None), dict(group="other"), dict(extra=True)):
            obj["book"]["papers"]["Ex"] = dict(paper, **invalid)
            with self.assertRaises(ValueError):
                validate(obj, spec)


def request(server, data=None, route=None, **headers):
    client = HTTPConnection(server.host, timeout=5)
    try:
        if data is not None:
            headers.setdefault("Origin", "http://" + server.host)
            headers.setdefault("Content-Type", "application/json")
            if not isinstance(data, bytes):
                data = encode(data)
        client.request("GET" if data is None else "POST", route or server.route + "answers",
                       body=data, headers=headers)
        response = client.getresponse()
        body = response.read()
        if response.getheader("Content-Type", "").startswith("application/json"):
            body = json.loads(body)
        return response.status, body
    finally:
        client.close()


class ReviewTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.page = self.folder / "index.html"
        self.page.write_bytes(b'<script id="contract" type="application/json">' + encode(SPEC) + b'</script>')
        self.server = self.start()
        self.saved = self.folder / "responses.json"
        self.previous = self.folder / "responses.previous.json"

    def start(self, session=None):
        server = ReviewServer(self.page, stable_session=session)
        if server.reused:
            self.addCleanup(server.server_close)
            return server
        thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(thread.join, 5)
        self.addCleanup(server.shutdown)
        return server

    def test_private_bookmark_restarts_with_last_item_and_answers(self):
        session = self.folder / "private.txt"
        first = self.start(session)
        self.assertFalse(first.reused)
        self.assertEqual(session.read_text().strip(), first.url)
        state = answers(0, "Suggest")
        state["book"]["papers"]["Ex"]["last"] = "two"
        self.assertEqual(request(first, state), (200, {"revision": 1}))
        first.shutdown()
        first.server_close()
        second = self.start(session)
        self.assertFalse(second.reused)
        self.assertEqual(second.url, first.url)
        state["revision"] = 1
        self.assertEqual(request(second), (200, state))
        self.assertEqual(request(second, answers())[0], 409)
        self.assertEqual(request(second, answers(1, "Disagree"))[0], 200)
        self.assertEqual(json.loads(self.previous.read_bytes()), state)
        second.shutdown()
        second.server_close()
        self.page.write_bytes(self.page.read_bytes() + b"New version")
        with self.assertRaises(ValueError):
            ReviewServer(self.page, stable_session=session)
        self.assertEqual(session.read_text().strip(), first.url)

    def test_simultaneous_starts_reuse_one_private_listener(self):
        session = self.folder / "private.txt"
        barrier = threading.Barrier(2)
        def launch():
            barrier.wait(5)
            return self.start(session)
        with ThreadPoolExecutor(max_workers=2) as pool:
            a, b = [f.result() for f in [pool.submit(launch) for _ in range(2)]]
        self.assertEqual(a.url, b.url)
        self.assertNotEqual(a.reused, b.reused)
        first, duplicate = (a, b) if not a.reused else (b, a)
        self.assertEqual(first.server_address[0], "127.0.0.1")
        self.assertEqual(duplicate.socket.fileno(), -1)
        self.assertEqual(request(first, answers())[0], 200)
        self.assertEqual(request(duplicate)[1], answers(1))
        client = HTTPConnection(first.host, timeout=3)
        try:
            client.request("HEAD", "/", headers={"X-Review-Challenge": "1"*32, "Origin": "null"})
            result = client.getresponse()
            self.assertEqual(result.status, 403)
            self.assertIsNone(result.getheader("X-Review-Proof"))
        finally:
            client.close()

    def test_occupied_port_does_not_receive_bookmark(self):
        session = self.folder / "private.txt"
        seen = []
        class Unrelated(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass
            def do_HEAD(self):
                seen.append((self.path, str(self.headers)))
                self.send_response(204)
                self.send_header("X-Review-Proof", "not the review")
                self.end_headers()
        other = HTTPServer(("127.0.0.1", 0), Unrelated)
        thread = threading.Thread(target=other.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        self.addCleanup(other.server_close)
        self.addCleanup(thread.join, 5)
        self.addCleanup(other.shutdown)
        original = f"http://127.0.0.1:{other.server_port}" + self.server.route
        session.write_text(original, encoding="ascii")
        session.with_suffix(".txt.id").write_text(self.server.signature, encoding="ascii")
        started = self.start(session)
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0][0], "/")
        self.assertNotIn(self.server.route.strip("/"), str(seen))
        self.assertNotIn(self.server.signature, str(seen))
        self.assertNotEqual(started.server_port, other.server_port)
        self.assertNotEqual(started.route, self.server.route)
        self.assertEqual(started.url, session.read_text().strip())
        self.assertEqual(request(started)[0], 200)

    def test_default_ephemeral_link_and_opt_in_unlimited_idle(self):
        session = self.folder / "private.txt"
        cli = ["review_server.py", str(self.page), "--session-file", str(session)]
        with patch("sys.argv", cli), patch.object(ReviewServer, "run") as run, patch("builtins.print"):
            main()
            run.assert_called_once_with(480)
        self.assertFalse(session.exists())
        cli += ["--stable-url", "--idle-minutes", "0"]
        with patch.object(ReviewServer, "run") as run, patch("builtins.print"), patch.object(sys, "argv", cli):
            main()
            run.assert_called_once_with(0)
        self.assertTrue(session.exists())
        self.assertTrue(session.with_suffix(".txt.id").exists())
        self.server.active -= 5 * 24 * 60 * 60
        with patch.object(self.server, "handle_request", side_effect=KeyboardInterrupt) as receive:
            self.server.run(480)
            receive.assert_not_called()
            with self.assertRaises(KeyboardInterrupt):
                self.server.run(0)
            receive.assert_called_once()

    def test_session_reuse_only_for_same_review(self):
        session = self.folder / "address.txt"
        self.assertEqual(session_url(self.server, session), self.server.url)
        with ReviewServer(self.page) as second:
            self.assertEqual(session_url(second, session), self.server.url)
        self.page.write_bytes(self.page.read_bytes() + b"Changed")
        with ReviewServer(self.page) as other, self.assertRaises(ValueError):
            session_url(other, session)
        self.assertEqual(session.read_text().strip(), self.server.url)
        session.write_text("Unrelated material", encoding="ascii")
        with self.assertRaises(ValueError):
            session_url(self.server, session)
        self.assertEqual(session.read_text(), "Unrelated material")

    def test_only_expected_local_endpoints(self):
        server = self.server
        self.assertEqual(server.server_address[0], "127.0.0.1")
        self.assertGreater(len(server.route), 40)
        self.assertEqual(request(server, route=server.route), (200, self.page.read_bytes()))
        for route in ("/", "/answers", server.route + "../index.html", server.route + "responses.json"):
            self.assertEqual(request(server, route=route)[0], 404)
        self.assertEqual(request(server, answers(), route=server.route)[0], 404)
        for headers in ({"Host": "elsewhere.invalid"}, {"Origin": "null"},
                        {"Origin": "http://127.0.0.1:1"}, {"Sec-Fetch-Site": "cross-site"}):
            self.assertEqual(request(server, **headers)[0], 403)
            self.assertEqual(request(server, answers(), **headers)[0], 403)
        headers = {"Content-Type": "application/json"}
        client = HTTPConnection(server.host, timeout=3)
        try:
            client.request("POST", server.route + "answers", encode(answers()), headers)
            self.assertEqual(client.getresponse().status, 403)
        finally:
            client.close()
        self.assertFalse(self.saved.exists())

    def test_atomic_backup_and_stale_tab(self):
        self.assertEqual(request(self.server), (200, {"revision": 0, "book": None}))
        self.assertEqual(request(self.server, answers()), (200, {"revision": 1}))
        self.assertEqual(request(self.server, answers(0, "Disagree"))[0], 409)
        self.assertFalse(self.previous.exists())
        changed = answers(1, "Suggest")
        changed["book"]["papers"]["Ex"]["answers"]["one"]["issueNote"] = "Partly. Δ < 5%."
        self.assertEqual(request(self.server, changed), (200, {"revision": 2}))
        changed["revision"] = 2
        self.assertEqual(json.loads(self.previous.read_bytes()), answers(1))
        self.assertEqual(json.loads(self.saved.read_bytes()), changed)
        self.assertEqual(request(self.start()), (200, changed))
        self.assertEqual(request(self.server, answers(2, "Disagree")), (200, {"revision": 3}))
        self.assertEqual(json.loads(self.previous.read_bytes()), changed)
        self.assertEqual(list(self.folder.glob(".answers-*")), [])

    def test_navigation_only_saves_still_reject_a_stale_tab(self):
        from review_server import decision_digest, decision_revision
        self.assertEqual(request(self.server, answers()), (200, {"revision": 1}))
        changed = answers(1)
        changed["book"]["papers"]["Ex"].update(last="two", dim=3, group="primary", notes={"C1": ""})
        self.assertEqual(request(self.server, changed), (200, {"revision": 2}))
        saved = request(self.server)[1]
        self.assertEqual((saved["revision"], decision_revision(saved)), (2, 1))
        self.assertEqual(decision_digest(saved), decision_digest(answers(1)))
        self.assertEqual(request(self.server, answers(1, "Disagree"))[0], 409)
        saved["book"]["papers"]["Ex"]["notes"]["C1"] = "Discuss this concern."
        self.assertEqual(request(self.server, saved), (200, {"revision": 3}))
        self.assertEqual(decision_revision(request(self.start())[1]), 3)
        self.assertNotEqual(decision_digest(saved), decision_digest(answers(1)))

    def test_reject_malformed_decision_revision(self):
        for invalid in (-1, True, 1, None):
            payload = dict(answers(0), decision_revision=invalid)
            self.assertEqual(request(self.server, payload)[0], 400)

    def test_optional_flags_are_versioned_and_saved_verbatim(self):
        old = answers()
        text = "A possible issue. Δ < 5%."
        old["book"]["papers"]["Ex"]["answers"]["two"]["flag"] = text
        self.assertEqual(request(self.server, old)[0], 400)
        spec = dict(SPEC, version="audit-review-v4-example")
        self.page.write_bytes(b'<script id="contract" type="application/json">' + encode(spec) + b'</script>')
        server = self.start()
        payload = answers()
        payload["book"]["version"] = spec["version"]
        self.assertEqual(request(server, payload), (200, {"revision": 1}))
        payload["revision"] = 1
        held = payload["book"]["papers"]["Ex"]["answers"]["two"]
        for bad in (False, 1, None, ["text"], {}):
            held["flag"] = bad
            self.assertEqual(request(server, payload)[0], 400)
        held["flag"] = text
        self.assertEqual(request(server, payload), (200, {"revision": 2}))
        payload["revision"] = 2
        self.assertEqual(request(self.start()), (200, payload))
        del held["flag"]
        self.assertEqual(request(server, payload), (200, {"revision": 3}))
        self.assertEqual(json.loads(self.previous.read_bytes())["book"]["papers"]["Ex"]["answers"]["two"]["flag"], text)

    def test_two_servers_cannot_replace_a_newer_save(self):
        second = self.start()
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(request, self.server, answers()),
                       pool.submit(request, second, answers(0, "Disagree"))]
            self.assertEqual(sorted(f.result()[0] for f in futures), [200, 409])
        self.assertEqual(request(self.server), request(second))
        self.assertEqual(request(self.server)[1]["revision"], 1)

    def test_reject_partial_mismatched_and_invalid_answers(self):
        for key, value in (("version", "other"), ("last", "no"), ("dim", True),
                           ("group", "other"), ("notes", {"key": False}), ("answers", {})):
            payload = answers()
            payload["book"]["papers"]["Ex"][key] = value
            self.assertEqual(request(self.server, payload)[0], 400)
        for key, value in (("issue", "Approve"), ("vote", None), ("minor", 1), ("note", 1)):
            payload = answers()
            payload["book"]["papers"]["Ex"]["answers"]["one"][key] = value
            self.assertEqual(request(self.server, payload)[0], 400)
        for payload in (answers(True), b"bad json", b'{"book":1,"book":2}', {"revision": 0},
                        {"revision": 0, "book": None}, dict(answers(), extra="unwanted")):
            self.assertEqual(request(self.server, payload)[0], 400)
        self.assertEqual(request(self.server, answers(), **{"Content-Type": "text/plain"})[0], 415)
        self.assertEqual(request(self.server, b"", **{"Content-Length": str(MAX_BYTES + 1)})[0], 413)
        self.assertFalse(self.saved.exists())

    def test_protect_corrupt_and_mismatched_state(self):
        wrong = answers(1)
        wrong["book"]["version"] = "other"
        for broken in (b"{", encode(wrong)):
            self.saved.write_bytes(broken)
            with self.assertRaises(ValueError):
                ReviewServer(self.page)
            self.assertEqual(request(self.server)[0], 500)
            self.assertEqual(request(self.server, answers(1))[0], 500)
            self.assertEqual(self.saved.read_bytes(), broken)
        self.saved.write_bytes(encode(answers(1)))
        self.previous.write_bytes(b"unrelated")
        self.assertEqual(request(self.server, answers(1))[0], 500)
        self.assertEqual(self.previous.read_bytes(), b"unrelated")
        self.assertEqual(self.saved.read_bytes(), encode(answers(1)))


if __name__ == "__main__":
    unittest.main()
