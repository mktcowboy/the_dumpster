# Toy Hangar Collection

63 collectible toy aircraft concepts on six boards, rendered in a consistent studio setup, plus 12 colorways of an [alternate F-16 Pocket Racer](project/Racer.dc.html). [Open the collection](project/Main.dc.html) or [review the original Pocket Viper prototype](project/prototype.html).

![Hangar Grey Pocket Viper collectible aircraft prototype, front three-quarter studio render](project/renders/hangar-grey.webp)

The [Playforever collection](https://playforever.us/pages/shop-the-full-collection), especially the [Zemonsta Egon studio photo](https://playforever.us/cdn/shop/files/PlayforeverZemonstaEgonGreyBackground2048x1820_3.jpg?v=1757986654&width=720), informed the compact stance, generous edge radii, glossy skins, restrained graphics, and deep-set wheels. This line applies those cues to toy aircraft; it does not reproduce an existing Playforever aircraft or use their visual assets in the renders.

## Contents

| File | Count | Subject |
| --- | --- | --- |
| `project/Main.dc.html` | 12 | F-16 liveries |
| `project/Racer.dc.html` | 12 | Same F-16 colors on a shorter, rounder body with a wider wheel stance |
| `project/F15.dc.html` | 12 | F-15 liveries |
| `project/Fighters.dc.html` | 12 | F-14, F-117, B-2, SR-71 |
| `project/Research.dc.html` | 9 | NASA-inspired research fleet |
| `project/Icons.dc.html` | 9 | Concorde, P-51, 747 |
| `project/Private.dc.html` | 9 | Business jets and high-wing prop planes |
| `project/prototype.html` | 3 views | Hangar Grey prototype with front, side, and rear study views |
| `project/renders/pocket-viper-studio.blend` | 1 | Editable Hangar Grey appearance model and studio |
| `project/renders/pocket-viper-appearance-150mm.stl` | 1 | Watertight appearance print with fixed wheels, in millimeters |
| `catalog.py` / `airframes.py` | | Paint schemes and 16 reusable toy airframes |
| `render_studio.py` / `build_boards.py` / `export_buck.py` | | Regenerate artwork, the boards and `canvas.json`, and the appearance STL |

## Rebuild

From this directory, using Blender 4.5 LTS and Python 3:

```sh
blender -b --python-exit-code 1 --python render_studio.py -- --prototype
blender -b --python-exit-code 1 --python render_studio.py -- --racer
blender -b project/renders/pocket-viper-studio.blend --python-exit-code 1 --python export_buck.py
python3 build_boards.py
python3 -m unittest test_collection
```

The original renders and prototype scene are in `project/renders/`; `--racer` writes the alternate 960 × 720 renders separately to `project/racer-renders/`. The STL is for the original Pocket Viper. For a smaller render job, use `--only hangar-grey` (one variant) or `--only f16` (the airframe), with `--out` for a separate output directory. `--skip-existing` resumes a batch whose outputs are already complete for some variants. The boards work without the original design-canvas runtime. To regenerate the original flat concept SVGs in a separate folder, run `python3 gen-2026-12-08.py /tmp/toy-illustrations`.

## From render to first sample

Start with Pocket Viper in Hangar Grey. Use the supplied 150 mm STL for an appearance print. It is about 105 mm wide and 70 mm high, including the wheels. The checked mesh is one watertight piece with fixed wheels, intended to answer whether the size feels right in hand and whether the wheel stance, wing thickness, and canopy silhouette hold up away from the render camera. It has not been physically printed. Import in millimeters and check slicer supports for the body, wings and tail.

Once that looks right, have the approved outer surfaces rebuilt in engineering CAD. Use a painted upper shell, lower pan, separate canopy, two main wheels on a retained axle, and a captured center roller as the initial part breakdown. Shortlist a glossy painted ABS shell, smoked plastic canopy, and soft overmolded or separate TPE tires. Compare a painted sample against the render under the same light; judge paint hue, gloss, and how the wheel and body materials contrast. The Blender file has separate visual meshes but does not define clearances, joints, wall thicknesses, draft, or axle retention. Decide those details and validate them in a rolling sample before tooling.

The renders are product concepts, not evidence of a manufactured or tested toy. The boards retain the original descriptive aircraft and livery names; review sales names and any graphics before commercialization. No NASA or military insignia are used.
