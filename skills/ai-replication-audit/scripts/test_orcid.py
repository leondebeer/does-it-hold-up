"""Check author links and the toolkit link without making network requests."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from card_data import MATERIALS_PREFIX, TOOL_LABEL, TOOL_URL, checked, orcid_url
from paper_pages import header, scorecard
from render_card import WIDTH, _width, footer_lines, render


class AuthorLinks(unittest.TestCase):
    def setUp(self):
        fixture = Path(__file__).resolve().parents[1] / "assets" / "example_card.json"
        self.card = json.loads(fixture.read_text(encoding="utf-8"))

    def test_omit_materials_unless_the_author_supplies_a_link(self):
        for card in [self.card, dict(self.card, author="Amina Rahman", materials_name="A. Rahman")]:
            html = scorecard(card, checked(card), [])
            _, alt = render(card)
            self.assertEqual(len(footer_lines(card, False)), 1)
            for text in (html, alt):
                self.assertNotIn(MATERIALS_PREFIX, text)
                self.assertNotIn("Evidence, errata", text)
                self.assertNotIn("Open a title", text)
                self.assertIn(TOOL_LABEL, text)
                self.assertIn(TOOL_URL, text)

    def test_author_website_and_zip(self):
        for author, short, url in [
            ("Amina Rahman", "A. Rahman", "https://example.edu/rahman/replications/"),
            ("María de la Cruz", "M. de la Cruz", "https://example.org/my-audit.zip"),
            ("Lee & Kim", None, "https://example.org/" + "papers/" * 18 + "index.html"),
        ]:
            card = dict(self.card, author=author, materials_url=url)
            if short:
                card["materials_name"] = short
            rows = checked(card)
            self.assertEqual(rows, checked(self.card))
            html = scorecard(card, rows, [])
            name = short or author
            self.assertIn(f'<strong>{name.replace("&", "&amp;")}</strong>:</span>', html)
            self.assertIn(f'href="{url}"', html)
            for roomy in (False, True):
                lines = footer_lines(card, roomy)
                self.assertEqual([s for label, _ in lines for s, style in label if style == "bold"], [name])
                self.assertEqual("".join(address for _, address in lines[:-1]), url[8:])
                for label, address in lines:
                    if not label:
                        self.assertLessEqual(_width(address, 16), WIDTH - 2*(58 if roomy else 40) - 295)
                _, alt = render(card, roomy=roomy)
                self.assertIn(f"{MATERIALS_PREFIX}{name}: {url}", alt)

    def test_reject_unattributed_or_unsafe_materials_links(self):
        with self.assertRaisesRegex(ValueError, "author"):
            checked(dict(self.card, materials_url="https://example.org/"))
        for url in (None, 2, "file:///tmp/report", "javascript:alert(1)", "https://localhost/a",
                    "https://user:password@example.org/a", 'https://example.org/" onclick="bad',
                    "https://example.org/\nother", "https://example.org\\folder"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                checked(dict(self.card, author="Example", materials_url=url))

    def test_public_links_round_trip_without_a_lookup(self):
        with patch("socket.getaddrinfo", side_effect=AssertionError("No DNS lookups")):
            for url in ("https://doi.org/10.12345/ABC.123(2026)",
                        "https://research.example.edu/~lee/My%20Audit%20(2026).zip",
                        "https://example.org/O%27Neil/asia-research/2026-key-results.zip",
                        "https://example.org/Replication/100%25.zip",
                        "https://example.edu:443/archivos/Mar%C3%ADa-v2.pdf"):
                with self.subTest(url=url):
                    card = dict(self.card, author="Amina Rahman", materials_url=url)
                    html = scorecard(card, checked(card), [])
                    self.assertIn(f'href="{url}"', html)
                    _, alt = render(card)
                    self.assertIn(f"{MATERIALS_PREFIX}Amina Rahman: {url}", alt)

    def test_private_materials_never_reach_an_export_or_error_message(self):
        rows = checked(self.card)
        urls = [
            "https://user:hidden-value@example.org/report",
            "https://example.org:hidden-value/report",
            "https://[hidden-value]/", "https://[::1]/", "https://[fc00::1]/",
            "https://127.0.0.1/", "https://127.1/", "https://0x7f000001/",
            "https://192.168.1.2/", "https://10.0.0.1/", "https://169.254.169.254/",
            "https://private.localhost/", "https://files.LOCAL/", "https://dept.internal/",
            "https://server.home.arpa/", "https://127.0.0.1.nip.io/", "https://%31%32%37.0.0.1/",
        ]
        urls.extend("https://example.edu/" + suffix for suffix in (
            "a?", "a#", "audit.zip?download=1", "a#hidden-value", "a?X-Amz-Signature=hidden-value",
            "a%3fkey%3Dhidden-value", "a%2523hidden-value", "a;jsessionid=hidden-value",
            "access_token/hidden-value", "api-key:hidden-value", "%74oken%2Fhidden-value",
            "%2573ignature%252Fhidden-value", "x-amz-credential/hidden-value", "a%3Dhidden-value",
            "ghp_hidden-value", "eyJabc.hidden-value.signature", "a/%0dhidden-value",
            "user%3Ahidden-value%40example.edu", "sk_live_hidden-value", "key/hidden-value",
            "a%zz", "%FF", "a%252525253Fhidden-value",
        ))
        for i, url in enumerate(urls):
            card = dict(self.card, author="Amina Rahman", materials_url=url)
            for action in (checked, lambda data: scorecard(data, rows, []), render):
                with self.subTest(case=i, action=action.__name__):
                    with self.assertRaisesRegex(ValueError, "public HTTPS") as caught:
                        action(card)
                    self.assertNotIn("hidden-value", str(caught.exception))
                    self.assertIsNone(caught.exception.__context__)

    def test_private_credentials_in_labels_are_blocked_before_rendering(self):
        for field, value in (("author", "ghp_hidden-value"), ("scope", "access_token=hidden-value"),
                             ("materials_name", "Bearer hidden-value-123456")):
            for action in (checked, render):
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, "credentials") as caught:
                    action(dict(self.card, **{field: value}))
                self.assertNotIn("hidden-value", str(caught.exception))

    def test_optional_and_escaped(self):
        self.assertIsNone(orcid_url(self.card))
        html = header(self.card)
        self.assertIn(f'class="toolHome" href="{TOOL_URL}"', html)
        self.assertIn('<strong><img src="data:image/png;base64,', html)
        self.assertIn("Does It Hold Up?</strong></a>", html)
        self.assertNotIn("↗", html)
        self.assertNotIn("authorLink", html)
        self.card["author"] = "A & B"
        self.assertIn("<b>A &amp; B</b>", header(self.card))
        self.assertNotIn("authorLink", header(self.card))

    def test_normalized_author_link(self):
        baseline = checked(self.card)
        for identifier in ("0000-0000-0001-2344", "0000-0000-0001-231X"):
            url = "https://orcid.org/" + identifier
            for value in (identifier, url):
                with self.subTest(value=value):
                    card = dict(self.card, author="A & B", orcid=value)
                    self.assertEqual(checked(card), baseline)
                    self.assertEqual(orcid_url(card), url)
                    html = header(card)
                    self.assertIn(f'class="authorLink" href="{url}"', html)
                    self.assertIn("<b>A &amp; B</b></a>", html)
                    self.assertNotIn("↗", html)

    def test_reject_invalid_or_unattributed_identifiers(self):
        identifier = "0000-0000-0001-2344"
        with self.assertRaisesRegex(ValueError, "author"):
            checked(dict(self.card, orcid=identifier))
        for value in (None, 44, "", identifier[:-1] + "5", identifier.replace("-", ""),
                      "http://orcid.org/" + identifier, "https://orcid.org.evil/" + identifier,
                      "https://orcid.org/" + identifier + "?x", identifier + "\n",
                      identifier + '" onclick="alert(1)', identifier.replace("0", "０")):
            with self.subTest(value=value):
                card = dict(self.card, author="Example", orcid=value)
                for action in (checked, header):
                    with self.assertRaisesRegex(ValueError, "ORCID"):
                        action(card)


if __name__ == "__main__":
    unittest.main()
