import hashlib
import json
import struct
import subprocess
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

from airframes import HULLS, WINGS
from catalog import boards, slug, variants
from f16_studies import STUDIES

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT / "project"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.images = []
        self.links = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == "img":
            self.images.append(attr)
        if tag in {"a", "link"}:
            self.links.append(attr["href"])


def webp_dimensions(data):
    assert data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    assert struct.unpack_from("<I", data, 4)[0] + 8 == len(data)
    if data[12:16] == b"VP8 ":
        assert data[23:26] == b"\x9d\x01\x2a"
        w, h = struct.unpack_from("<HH", data, 26)
        return w & 0x3fff, h & 0x3fff
    if data[12:16] == b"VP8X":
        return tuple(1 + int.from_bytes(data[i:i+3], "little") for i in (24,27))
    if data[12:16] == b"VP8L":
        assert data[20] == 0x2f
        packed = struct.unpack_from("<I",data,21)[0]
        return 1+(packed & 0x3fff),1+((packed>>14) & 0x3fff)
    raise ValueError("Invalid WebP header")


class CollectionTest(unittest.TestCase):
    def test_lineup_and_geometry(self):
        lineup = list(variants())
        self.assertEqual(len(lineup), 63)
        self.assertEqual(len({slug(v[0]) for v in lineup}), 63)
        keys = {v[-1] for v in lineup}
        self.assertEqual(len(keys), 16)
        self.assertEqual(keys, set(HULLS))
        self.assertEqual(keys, set(WINGS))
        for key, stations in HULLS.items():
            with self.subTest(key=key):
                self.assertEqual([x for x,*_ in stations], sorted({x for x,*_ in stations}))
                self.assertTrue(all(w>0 and hi>lo for _,w,lo,hi in stations))

    def test_generated_boards_and_canvas(self):
        subprocess.run([sys.executable,str(ROOT/"build_boards.py"),"--check"],check=True)
        for key, _, _, _, items in boards:
            with self.subTest(board=key):
                page = Page(PROJECT/f"{key}.dc.html")
                self.assertEqual([a["src"] for a in page.images],
                                 [f"renders/{slug(it[0])}.webp" for it in items])
                self.check_page(page)
        data=json.loads((PROJECT/"canvas.json").read_text(encoding="utf-8"))
        self.assertEqual(data["order"],[f"{b[0]}.dc.html" for b in boards]+["Racer.dc.html","Thunderbirds.dc.html"])
        self.assertEqual(data["order"],list(data["boards"]))

    def test_render_set(self):
        names = {slug(v[0]) for v in variants()} | {"hangar-grey-side","hangar-grey-rear"}
        renders = PROJECT/"renders"
        self.assertEqual({p.stem for p in renders.glob("*.webp")},names)
        hashes = set()
        for name in sorted(names):
            with self.subTest(render=name):
                data=(renders/f"{name}.webp").read_bytes()
                self.assertEqual(webp_dimensions(data),(960,720))
                hashes.add(hashlib.sha256(data).digest())
        self.assertEqual(len(hashes),len(names))

    def test_racer_alternate(self):
        names = [slug(v[0]) for v in variants("Main")]
        self.assertEqual(len(names),12)
        racer = Page(PROJECT/"Racer.dc.html")
        self.assertEqual([a["src"] for a in racer.images],
                         [f"racer-renders/{name}.webp" for name in names])
        self.check_page(racer)
        self.assertIn("Main.dc.html",racer.links)
        self.assertIn("Racer.dc.html",Page(PROJECT/"Main.dc.html").links)
        renders = PROJECT/"racer-renders"
        self.assertEqual({p.stem for p in renders.glob("*.webp")},set(names))
        hashes = set()
        for name in names:
            with self.subTest(render=name):
                data = (renders/f"{name}.webp").read_bytes()
                self.assertEqual(webp_dimensions(data),(960,720))
                self.assertNotEqual(data,(PROJECT/"renders"/f"{name}.webp").read_bytes())
                hashes.add(hashlib.sha256(data).digest())
        self.assertEqual(len(hashes),len(names))

    def test_prototype_handoff(self):
        page = Page(PROJECT/"prototype.html")
        self.assertEqual(len(page.images),3)
        self.assertIn("renders/pocket-viper-studio.blend",page.links)
        self.assertIn("renders/pocket-viper-appearance-150mm.stl",page.links)
        self.check_page(page)

    def test_thunderbirds_shape_studies(self):
        names=[slug(s.name) for s in STUDIES]
        self.assertEqual(len(set(names)),5)
        aspect_ratios={(s.hull[-1][0]-s.hull[0][0]) /
                       (max(p[1] for p in s.wing) if s.faceted else s.wing[-1][0])
                       for s in STUDIES}
        self.assertEqual(len(aspect_ratios),5)
        expected=[f"thunderbirds/{key}{suffix}.webp" for key in names for suffix in ("","-side")]
        board=Page(PROJECT/"Thunderbirds.dc.html")
        self.assertEqual([a["src"] for a in board.images],expected)
        self.check_page(board)
        self.assertIn("Thunderbirds.dc.html",Page(PROJECT/"Main.dc.html").links)
        actual=list((PROJECT/"thunderbirds").glob("*.webp"))
        self.assertEqual({p.relative_to(PROJECT).as_posix() for p in actual},set(expected))
        hashes=set()
        for path in actual:
            data=path.read_bytes()
            self.assertEqual(webp_dimensions(data),(960,720),path)
            hashes.add(hashlib.sha256(data).digest())
        self.assertEqual(len(hashes),10)

    def test_appearance_buck_dimensions(self):
        data = (PROJECT/"renders/pocket-viper-appearance-150mm.stl").read_bytes()
        triangles = struct.unpack_from("<I",data,80)[0]
        self.assertGreater(triangles,1000)
        self.assertEqual(len(data),84+triangles*50)
        bounds = [[float("inf"),float("-inf")] for _ in range(3)]
        for offset in range(84,len(data),50):
            points = struct.unpack_from("<9f",data,offset+12)
            for i,axis in enumerate(bounds):
                samples = points[i::3]
                axis[0] = min(axis[0],*samples)
                axis[1] = max(axis[1],*samples)
        for (lo,hi),expected in zip(bounds,(150,105,70)):
            self.assertAlmostEqual(hi-lo,expected,delta=1)
        self.assertAlmostEqual(bounds[2][0],0,places=3)

    def check_page(self,page):
        for image in page.images:
            self.assertTrue(image["alt"])
            self.assertIn(image["src"],page.links)
            self.assertEqual((image["width"],image["height"]),("960","720"))
        for href in page.links:
            self.assertTrue((PROJECT/href).is_file(),href)


if __name__ == "__main__":
    unittest.main()
