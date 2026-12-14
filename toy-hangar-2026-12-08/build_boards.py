"""Rebuild the static studio boards from the shared collection lineup."""

import argparse
import json
import math
from html import escape
from pathlib import Path

from catalog import boards, slug
from f16_studies import STUDIES

PROJECT = Path(__file__).resolve().with_name("project")
NAV_TITLES = ["F-16", "F-15", "Fast movers", "Research", "Icons", "Private"]


def study_card(study):
    key,name = slug(study.name),escape(study.name)
    figures = []
    for label,suffix in (("Three-quarter",""),("Side profile","-side")):
        image = f"thunderbirds/{key}{suffix}.webp"
        figures.append(f'''        <figure class="card">
          <a href="{image}" aria-label="View {name}: {label} full size">
            <img src="{image}" width="960" height="720" loading="lazy" decoding="async"
                 alt="{name} Thunderbirds F-16 toy, {label.lower()}">
          </a>
          <figcaption>{label}</figcaption>
        </figure>''')
    return f'''    <section aria-labelledby="study-{key}">
      <h2 id="study-{key}">{name}</h2>
      <p class="subtitle">{escape(study.description)}</p>
      <div class="study-views">
{chr(10).join(figures)}
      </div>
    </section>'''


def markup(file, title, description, items, *, height, image_dir="renders", studies=()):
    cards = []
    for i, item in enumerate(items):
        name = escape(item[0])
        image = f"{image_dir}/{slug(item[0])}.webp"
        loading = "eager" if i < 3 else "lazy"
        cards.append(f'''    <figure class="card">
      <a href="{image}" aria-label="View {name} full size">
        <img src="{image}" width="960" height="720" loading="{loading}" decoding="async"
             alt="{name} collectible aircraft toy in a three-quarter studio view">
      </a>
      <figcaption>{name}</figcaption>
    </figure>''')
    cards_class, count, unit = "cards", len(items), "studio renders"
    if studies:
        cards_class, count, unit = "studies", len(studies), "body styles"
        cards = [study_card(study) for study in studies]
    nav = []
    for label, (key, *_) in zip(NAV_TITLES, boards):
        current = ' aria-current="page"' if key == file else ""
        nav.append(f'      <a href="{key}.dc.html"{current}>{label}</a>')
    if file in {"Main", "Racer", "Thunderbirds"}:
        current = ' aria-current="page"' if file == "Racer" else ""
        nav.append(f'      <a href="Racer.dc.html"{current}>F-16 Pocket Racer</a>')
        current = ' aria-current="page"' if file == "Thunderbirds" else ""
        nav.append(f'      <a href="Thunderbirds.dc.html"{current}>F-16 Thunderbirds</a>')
    nav.append('      <a href="prototype.html">Prototype</a>')
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} · Toy Hangar</title>
  <link rel="stylesheet" href="studio.css">
</head>
<body>
<x-dc>
<main class="board">
  <header class="masthead">
    <p class="eyebrow">Toy Hangar · {count} {unit}</p>
    <h1>{escape(title)}</h1>
    <p class="subtitle">{escape(description)}</p>
    <nav class="board-nav" aria-label="Collection boards">
{chr(10).join(nav)}
    </nav>
  </header>
  <div class="{cards_class}">
{chr(10).join(cards)}
  </div>
  <footer class="board-footer">3D product concepts, not photographs of manufactured toys.</footer>
</main>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1280,"height":{height}}}}}'>
class Component extends DCLogic {{ renderVals() {{ return {{}}; }} }}
</script>
</body>
</html>
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if generated files differ")
    args = parser.parse_args()
    canvas = {"v":3,"createdOnFiles":{"v":1,"at":"2026-12-08T12:00:00Z"},
              "title":"Toy Hangar Collection","launch":{"view":"canvas"},
              "pages":[],"boards":{},"order":[],"notes":{},"designSystems":[]}
    out = {}
    for i,(name,title,description,_,items) in enumerate(boards):
        h = 305 + math.ceil(len(items)/3)*353
        path = f"{name}.dc.html"
        out[path] = markup(name,title,description,items,height=h)
        canvas["boards"][path] = {
            "x":i%3*1360, "y":i//3*1800, "w":1280, "h":h, "title":title, "expand":"fill",
        }
        canvas["order"].append(path)
    racer_title = "F-16 Pocket Racer"
    racer_height = canvas["boards"]["Main.dc.html"]["h"]
    out["Racer.dc.html"] = markup(
        "Racer",racer_title,"A shorter F-16 with an oversized bubble canopy, rounded wings, and a wide wheel stance.",
        boards[0][4],height=racer_height,image_dir="racer-renders",
    )
    canvas["boards"]["Racer.dc.html"] = {
        "x":4080,"y":0,"w":1280,"h":racer_height,"title":racer_title,"expand":"fill",
    }
    canvas["order"].append("Racer.dc.html")
    study_title, study_height = "F-16 Thunderbirds", 3300
    out["Thunderbirds.dc.html"] = markup(
        "Thunderbirds",study_title,"Five toy body shapes in the same Thunderbirds flight-demo livery.",
        (),height=study_height,studies=STUDIES,
    )
    canvas["boards"]["Thunderbirds.dc.html"] = {
        "x":4080,"y":1800,"w":1280,"h":study_height,"title":study_title,"expand":"fill",
    }
    canvas["order"].append("Thunderbirds.dc.html")
    out["canvas.json"] = json.dumps(canvas,indent=2) + "\n"
    for path, content in out.items():
        file = PROJECT/path
        if args.check:
            if not file.is_file() or file.read_text(encoding="utf-8") != content:
                parser.exit(1,f"{file.name} differs; run build_boards.py\n")
        else:
            file.write_text(content,encoding="utf-8")


if __name__ == "__main__":
    main()
