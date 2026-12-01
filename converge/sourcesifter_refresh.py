"""SourceSifter refresh (formerly RepoRadar). See converge/radar_refresh.py for the legacy import path."""
from pathlib import Path
import runpy

_HERE = Path(__file__).resolve().parent
runpy.run_path(str(_HERE / "radar_refresh.py"), run_name="__main__")