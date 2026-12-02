"""Deprecated entry path for converge/sourcesifter_refresh.py (one release)."""
from sourcesifter_refresh import *  # noqa: F401,F403


if __name__ == "__main__":
    from sourcesifter_refresh import main
    import sys

    sys.exit(main())