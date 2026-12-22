"""Convenience wrapper: store this run's edition, then rebuild the cumulative HTML.
  build.py OUT.html             -> edition.py (writes/replaces data/editions/<END>.json) + render.py OUT.html
  build.py OUT.html --partial   -> edition.py --partial (run/preview-edition.json) + render.py OUT.html --extra ...
                                   (preview only; stored editions are untouched)"""
import os, sys, subprocess
H = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable
out = sys.argv[1]; partial = '--partial' in sys.argv
subprocess.run([PY, f'{H}/edition.py'] + (['--partial'] if partial else []), check=True)
subprocess.run([PY, f'{H}/render.py', out] + (['--extra', f'{H}/../run/preview-edition.json'] if partial else []), check=True)
