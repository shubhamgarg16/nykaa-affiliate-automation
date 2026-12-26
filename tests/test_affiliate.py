import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "skills" / "yt-affiliate"))
import describe
import link_age
import products

LINK = "https://nykaa.onelink.me/Ab1c/xyz123"
OLD = "My favourite lip combo.\nEverything is linked.\n\nProducts:\nMaybelline Vinyl Ink - Peachy\n\nFollow me for more\n#lipstick"
SHOP = [{"name": "Maybelline Vinyl Ink - Peachy", "url": LINK, "status": "in-stock"}]


class Audit(unittest.TestCase):
    def test_actions(self):
        v = lambda title, d: products.audit({"title": title, "description": d})["action"]
        self.assertEqual(v("Lip combo", OLD), "add-links")
        self.assertEqual(v("Lip combo", f"Products:\nMaybelline Vinyl Ink {LINK}"), "ok")
        self.assertEqual(v("Lipstick swatches", "Hello everyone"), "name-products")
        self.assertEqual(v("Three days in Goa", "Beaches"), "skip")


class Describe(unittest.TestCase):
    def test_replaces_product_lines_and_keeps_the_rest(self):
        new, removed = describe.build(OLD, SHOP, describe.DEFAULT, replace_old=True)
        self.assertEqual(new.count("Maybelline"), 1)
        self.assertIn(LINK, new)
        self.assertIn("Follow me for more\n#lipstick", new)
        self.assertEqual(describe.check_untouched(OLD, new, removed), [])
        self.assertIn(describe.DEFAULT["disclosure"], new)

    def test_detects_a_lost_line(self):
        self.assertEqual(describe.check_untouched("a\nb", "a", []), ["b"])


class LinkAge(unittest.TestCase):
    def test_creation_date_and_pattern(self):
        self.assertEqual(str(link_age.created("https://x.test/?adId=65920080aaaaaaaaaaaaaaaa")), "2024-01-01")
        self.assertIsNone(link_age.created("https://x.test/"))
        self.assertEqual(link_age.LINK_RE.findall("buy " + LINK), [LINK])


if __name__ == "__main__":
    unittest.main()
