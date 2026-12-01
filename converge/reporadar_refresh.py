"""Deprecated alias for converge/sourcesifter_refresh.py (one release)."""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
runpy.run_path(str(Path(__file__).resolve().parent / "sourcesifter_refresh.py"), run_name="__main__")