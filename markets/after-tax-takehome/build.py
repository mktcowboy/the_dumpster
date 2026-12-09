"""Build index.html by inlining the calculation engine and embedded data extracted from the canvas source.

The canvas source (after-tax-takehome.canvas.tsx) holds the state tax data, the calculation
engine and the map geometry. This script pulls that block out, transpiles it with esbuild
(npx esbuild, no install step needed) into a browser global `Core`, and injects it into
template.html at the /*CORE*/ marker.

Usage:  python3 build.py
"""
import os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda *a: os.path.join(HERE, *a)

def main():
    src = open(P("after-tax-takehome.canvas.tsx"), encoding="utf-8").read()
    start = src.index("const S = (...a: number[])")
    end = src.index("type Metric = ")
    core = src[start:end] + "\nexport {D, NOTE, FED, calc, calcAll, PATHS, CENT, SMALL, usd, kusd, pct};\n"
    tmp = P(".core.ts")
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(core)
    try:
        js = subprocess.check_output(["npx", "--yes", "esbuild", tmp, "--loader:.ts=ts", "--format=iife", "--global-name=Core"], cwd=HERE).decode()
    finally:
        os.remove(tmp)
    tpl = open(P("template.html"), encoding="utf-8").read()
    assert "/*CORE*/" in tpl, "template.html is missing the /*CORE*/ marker"
    with open(P("index.html"), "w", encoding="utf-8") as fh:
        fh.write(tpl.replace("/*CORE*/", js))
    print("built index.html")

if __name__ == "__main__":
    main()
