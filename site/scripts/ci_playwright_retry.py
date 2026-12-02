"""One automatic retry for Playwright suites in CI only (gates and selftest are never retried)."""

import os
import sys


def run_with_retry(main):
    for attempt in (1, 2):
        rc = main()
        if rc == 0:
            return 0
        if not os.environ.get("CI") or attempt >= 2:
            return rc
        print("RETRY: Playwright suite failed on attempt %d; retrying once" % attempt, file=sys.stderr)
    return 1


if __name__ == "__main__":
    print("ci_playwright_retry: import and call run_with_retry", file=sys.stderr)
    sys.exit(1)