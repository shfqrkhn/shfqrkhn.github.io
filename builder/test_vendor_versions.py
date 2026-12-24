"""Every place that names the DOMPurify version names the one that is vendored, and it is a patched one."""
import pathlib, re, unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class DomPurify(unittest.TestCase):
    def test_vendored_version_is_patched(self):
        src = (ROOT / "sources/vendor/purify.min.js").read_text(encoding="utf-8")
        version = re.match(r"/\*! @license DOMPurify (\d+)\.(\d+)\.(\d+)", src).groups()
        self.assertGreaterEqual(tuple(map(int, version)), (3, 5, 1))

    def test_pages_state_the_vendored_version(self):
        vendored = re.search(r"@license DOMPurify ([\d.]+)", (ROOT / "sources/vendor/purify.min.js").read_text(encoding="utf-8")).group(1)
        stale = []
        files = [p for d in ("sources/apps", "sources/castcrumbs") for p in (ROOT / d).rglob("*") if p.suffix in (".html", ".js", ".md", ".json")]
        for p in files:
            for found in re.findall(r"DOMPurify(?:</strong>)?(?:,? version)? (\d+\.\d+\.\d+)", p.read_text(encoding="utf-8", errors="replace")):
                if found != vendored:
                    stale.append("%s says %s" % (p.name, found))
        self.assertEqual(stale, [])


if __name__ == "__main__":
    unittest.main()
