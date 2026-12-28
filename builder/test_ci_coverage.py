"""Every builder test file is run by the pull request checks.

The self-test's browser block is skipped in CI (--no-playwright), so a test listed only
there is never run by GitHub. Each file must be named in the workflow, in build.py, or in the
part of selftest.py that runs without a browser.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Coverage(unittest.TestCase):
    def test_every_builder_test_file_runs_in_ci(self):
        run_by = "".join(
            (ROOT / p).read_text(encoding="utf-8")
            for p in (".github/workflows/deploy.yml", "builder/build.py")
        )
        selftest = (ROOT / "builder" / "selftest.py").read_text(encoding="utf-8")
        head, block = selftest.split("if not _args.no_playwright:", 1)
        run_by += head + block.split('print("SKIP playwright block', 1)[1]
        names = sorted(p.stem for p in (ROOT / "builder").glob("test_*.py"))
        missing = [n for n in names if not re.search(r"\b%s\b" % n, run_by)]
        self.assertEqual(missing, [])

    def test_converge_tests_in_the_selftest_run_in_ci(self):
        """The same skipped block also names tests under converge/; the workflow must run them."""
        selftest = (ROOT / "builder" / "selftest.py").read_text(encoding="utf-8")
        workflow = (ROOT / ".github" / "workflows" / "deploy.yml").read_text(encoding="utf-8")
        listed = re.findall(r'"converge", "tests", "([\w-]+)", "(\w+\.py)"', selftest)
        self.assertTrue(listed)
        missing = ["%s/%s" % t for t in listed if "converge/tests/%s/%s" % t not in workflow]
        self.assertEqual(missing, [])

    def test_radar_report_path_is_one_the_script_accepts(self):
        """radar_refresh.py refuses a report path outside the repository, such as $RUNNER_TEMP."""
        outs = [o for p in sorted((ROOT / ".github" / "workflows").glob("*.yml"))
                for o in re.findall(r'radar_refresh\.py --out "?([^"\s]+)', p.read_text(encoding="utf-8"))]
        self.assertTrue(outs)
        self.assertEqual([o for o in outs if not o.startswith("converge/receipts/")], [])

    def test_nightly_selftest_has_the_pull_request_limits(self):
        """The same shards run nightly; tighter limits there fail a run pull requests pass."""
        def limits(name):
            text = (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
            job = re.search(r"(?ms)^  selftest:\n(.*?)(?=^  \w[\w-]*:\n)", text).group(1)
            return (re.search(r"(?m)^    timeout-minutes: (\d+)", job).group(1),
                    re.findall(r'- shard: (\d+)\s+max_sec: "(\d+)"\s+step_timeout_min: (\d+)', job))

        self.assertEqual(len(limits("deploy.yml")[1]), 4)
        self.assertEqual(limits("nightly-full.yml"), limits("deploy.yml"))

    def test_page_waits_are_functions(self):
        """A bare expression is re-evaluated as a string while waiting, which a page's CSP
        refuses; it only passes when the first look already succeeds."""
        bare = re.compile(r'wait_for_function\(\s*"(?!(?:\([\w, ]*\)|\w+)\s*=>)')
        found = ["%s:%d" % (p.name, n) for p in sorted((ROOT / "builder").glob("test_*.py"))
                 for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1)
                 if bare.search(line)]
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
