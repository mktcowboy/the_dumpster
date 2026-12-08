# Toy Hangar Collection

63 toy aircraft concepts on 6 boards, drawn as flat SVG side views. Style reference: the chunky collectible toy cars at https://playforever.us/pages/shop-the-full-collection, reworked as airplanes with new names and drawings.

## Contents

| File | Count | Subject |
| --- | --- | --- |
| `project/Main.dc.html` | 12 | F-16 liveries |
| `project/F15.dc.html` | 12 | F-15 liveries |
| `project/Fighters.dc.html` | 12 | F-14, F-117, B-2, SR-71 |
| `project/Research.dc.html` | 9 | NASA-inspired research fleet |
| `project/Icons.dc.html` | 9 | Concorde, P-51, 747 |
| `project/Private.dc.html` | 9 | Business jets and high-wing prop planes |
| `project/canvas.json` | | Board layout for the design canvas |
| `gen-2026-12-08.py` | | Generator for all of the above |

## Rebuild

From this folder: `python3 gen-2026-12-08.py` (standard library only; overwrites `project/`).

## Status and limits

- The drawings have not been visually checked; some shapes may need correction.
- The boards were built for a design canvas. Its `support.js` runtime is not included, and opening the files directly in a browser is untested.
- No NASA logo or military insignia are drawn.

## Open item: ultra-realistic version

- Requested after the flat version. Not built.
- Proposed route: 3D studio renders (for example Blender), starting with one F-16 as a proof before redoing all 63.
- Work stopped during the initial tool setup; no renders exist.

## Variables for calibration

- Realism target: photoreal toy (product photo) or photoreal full-size aircraft.
- Use: wall art, gift or product line. Selling would call for a trademark and licensing review of aircraft names and schemes.
- Which models and liveries to prioritize.
