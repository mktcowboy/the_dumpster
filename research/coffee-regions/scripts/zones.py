"""Growing-zone outlines: clip an administrative outline to the region's altitude band using Mapterhorn elevation tiles.

The admin units in coffee_data.py are much larger than the land where coffee actually grows. Coffee is strongly
tied to altitude, so the land inside the unit that lies within the region's stated altitude range is a far closer
picture of the growing area. This is a derived shape (unit outline x elevation band), not a surveyed farm map.

Elevation: Mapterhorn terrarium tiles (512 px, Copernicus GLO-30 and other open DEMs), cached in data/dem/.
"""
import math, re, io, os, json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import urllib.request
import numpy as np
from PIL import Image
from shapely.geometry import shape, Polygon, MultiPolygon, box
from shapely.ops import unary_union, transform
from shapely import make_valid
from rasterio import features
from rasterio.transform import Affine
from skimage import morphology

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / 'data' / 'dem'
URL = 'https://tiles.mapterhorn.com/{z}/{x}/{y}.webp'
TS = 512

def parse_band(s):
    """'1,200–1,800 m' -> (1200, 1800); 'up to about 600 m' -> (0, 600); 'above 700 m' -> (700, None). None if unparseable."""
    if not s: return None
    t = s.replace(',', '').replace(' ', '')
    nums = [int(x) for x in re.findall(r'\d+', t)]
    if not nums: return None
    if re.search(r'\d+\s*[–-]\s*\d+', t):
        m = re.search(r'(\d+)\s*[–-]\s*(\d+)', t); return int(m.group(1)), int(m.group(2))
    if 'up to' in t or 'below' in t: return 0, nums[0]
    if 'above' in t: return min(nums), None
    return None

def _tile(z, x, y):
    p = CACHE / str(z) / str(x) / f'{y}.webp'
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(URL.format(z=z, x=x, y=y), headers={'User-Agent': 'coffee-atlas-build/1.0'})
        try:
            b = urllib.request.urlopen(req, timeout=60).read()
        except Exception:
            b = b''                                   # missing tile (ocean) -> treated as sea level
        p.write_bytes(b)
    b = p.read_bytes()
    if not b: return np.zeros((TS, TS), dtype=np.float32)
    a = np.asarray(Image.open(io.BytesIO(b)).convert('RGB'), dtype=np.float32)
    return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768

def lon2x(lon, z): return (lon + 180) / 360 * 2 ** z
def lat2y(lat, z):
    lat = max(min(lat, 85.0), -85.0); r = math.radians(lat)
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 2 ** z

def pick_zoom(b):
    ext = max(b[2] - b[0], b[3] - b[1], 0.05)
    return max(7, min(10, int(math.log2(360 / ext)) + 2))

def dem(b, z):
    """Mosaic of elevation covering bounds b=(minx,miny,maxx,maxy) at zoom z; returns (array, tx0, ty0)."""
    x0, x1 = int(lon2x(b[0], z)), int(lon2x(b[2], z))
    y0, y1 = int(lat2y(b[3], z)), int(lat2y(b[1], z))
    jobs = [(z, x, y) for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)]
    with ThreadPoolExecutor(8) as ex: tiles = list(ex.map(lambda j: _tile(*j), jobs))
    w, h = x1 - x0 + 1, y1 - y0 + 1
    out = np.zeros((h * TS, w * TS), dtype=np.float32)
    for (zz, x, y), t in zip(jobs, tiles): out[(y - y0) * TS:(y - y0 + 1) * TS, (x - x0) * TS:(x - x0 + 1) * TS] = t
    return out, x0, y0

def km2(g):
    """Approximate area in km2 of a lon/lat geometry."""
    if g.is_empty: return 0.0
    lat = g.centroid.y
    return g.area * 111.32 ** 2 * math.cos(math.radians(lat))

def clip(admin, band, sp):
    """Return (zone geometry or None, stats dict). admin: shapely geometry in lon/lat; band: (lo, hi|None)."""
    b = admin.bounds; z = pick_zoom(b)
    arr, tx0, ty0 = dem(b, z)
    lo, hi = band
    mask = (arr >= lo) & ((arr <= hi) if hi else True)
    px_m = 40075016 * math.cos(math.radians((b[1] + b[3]) / 2)) / (2 ** z * TS)
    r = max(1, int(round(250 / px_m)))                 # ~250 m structuring element: removes speckle, joins ridges
    se = morphology.disk(r)
    mask = morphology.binary_closing(mask, se)
    mask = morphology.binary_opening(mask, se)
    mask = morphology.remove_small_objects(mask, max(4, int((1.5e6) / (px_m ** 2))))   # drop patches under ~1.5 km2
    mask = morphology.remove_small_holes(mask, max(4, int((1.5e6) / (px_m ** 2))))
    n = 2 ** z * TS
    def px2ll(x, y, zz=None):
        lon = (tx0 * TS + np.asarray(x)) / n * 360 - 180
        lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * (ty0 * TS + np.asarray(y)) / n))))
        return lon, lat
    polys = [shape(g) for g, v in features.shapes(mask.astype(np.uint8), mask=mask, transform=Affine.identity()) if v == 1]
    if not polys: return None, {'z': z, 'km2_admin': round(km2(admin)), 'km2_zone': 0}
    zone = unary_union([transform(px2ll, p) for p in polys])
    zone = zone.buffer(0)
    zone = zone.intersection(admin)
    if not zone.is_valid: zone = make_valid(zone)
    zone = unary_union([p for p in getattr(zone, 'geoms', [zone]) if p.geom_type in ('Polygon', 'MultiPolygon') and km2(p) >= 1.5])
    st = {'z': z, 'km2_admin': round(km2(admin)), 'km2_zone': round(km2(zone)) if not zone.is_empty else 0}
    return (None if zone.is_empty else zone), st
