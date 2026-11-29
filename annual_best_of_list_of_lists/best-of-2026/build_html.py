"""Rebuild the combined annual_best_of_list_of_lists/index.html."""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parents[1] / 'build_combined.py'), run_name='__main__')
