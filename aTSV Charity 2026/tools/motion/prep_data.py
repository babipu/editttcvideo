#!/usr/bin/env python3
"""Precompute map SVG paths (Mercator) + font metrics for composed Vietnamese marks."""
import json, math, os, shutil
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen

GEO = "/tmp/claude-0/s/898192279485/scratchpad/geo"
REPO = "/home/user/editttcvideo"
PUB = "/home/user/motion/public"
os.makedirs(PUB, exist_ok=True)

def merc(lon, lat):
    x = lon
    y = math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))
    return x * 100, -y * 100   # SVG units, y down

def polys(g):
    return g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]

def path_of(geom):
    out = []
    for poly in polys(geom):
        for ring in poly:
            pts = [merc(x, y) for x, y in ring]
            out.append("M" + "L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + "Z")
    return "".join(out)

def bbox(geom):
    pts = [merc(x, y) for poly in polys(geom) for ring in poly for x, y in ring]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return [min(xs), min(ys), max(xs), max(ys)]

adm1 = json.load(open(f"{GEO}/adm1.geojson"))
adm2 = json.load(open(f"{GEO}/adm2.geojson"))
provinces, qn, islands = [], None, {"hoangsa": [], "truongsa": []}
for f in adm1["features"]:
    name = f["properties"]["shapeName"]
    provinces.append(path_of(f["geometry"]))
    if name == "Quảng Ngãi":
        qn = dict(path=path_of(f["geometry"]), bbox=bbox(f["geometry"]))
    for poly in polys(f["geometry"]):
        lon = sum(x for x, _ in poly[0]) / len(poly[0]); lat = sum(y for _, y in poly[0]) / len(poly[0])
        if lon > 110.5:
            islands["hoangsa" if lat > 14 else "truongsa"].append(merc(lon, lat))
tb_f = next(f for f in adm2["features"] if f["properties"]["shapeName"] == "Tra Bong")
# area-weighted centroid of Trà Bồng district polygon (lon/lat)
A = cx = cy = 0.0
for poly in polys(tb_f["geometry"]):
    r = poly[0]
    for (x0, y0), (x1, y1) in zip(r, r[1:]):
        c = x0 * y1 - x1 * y0; A += c; cx += (x0 + x1) * c; cy += (y0 + y1) * c
lon_c, lat_c = cx / (3 * A), cy / (3 * A)
# whole country bbox incl. islands
allb = [bbox(f["geometry"]) for f in adm1["features"]]
vn = [min(b[0] for b in allb), min(b[1] for b in allb), max(b[2] for b in allb), max(b[3] for b in allb)]
data = dict(provinces=provinces, qn=qn, tb=dict(path=path_of(tb_f["geometry"]), bbox=bbox(tb_f["geometry"])),
            pin=merc(lon_c, lat_c), pin_lonlat=[lon_c, lat_c], islands=islands, vn=vn,
            source="geoBoundaries gbOpen VNM ADM1/ADM2 (wmgeolab/geoBoundaries)")
json.dump(data, open(f"{PUB}/map.json", "w"))
print("Trà Bồng centroid lon/lat", round(lon_c, 4), round(lat_c, 4), "islands", {k: len(v) for k, v in islands.items()})

# ---------- fonts ----------
FONTS = {"light": "adidasFG-Bold.otf", "regular": "adidasFG-Bold.otf", "bold": "adidasFG-CompressedBold.otf"}
metrics = {}
for key, fn in FONTS.items():
    shutil.copy(f"{REPO}/{fn}", f"{PUB}/{fn}")
    f = TTFont(f"{REPO}/{fn}")
    upm = f["head"].unitsPerEm; os2 = f["OS/2"]; hh = f["hhea"]
    use_typo = bool(os2.fsSelection & (1 << 7))
    asc, desc = (os2.sTypoAscender, -os2.sTypoDescender) if use_typo else (hh.ascent, -hh.descent)
    gs = f.getGlyphSet(); cmap = f.getBestCmap()
    def gm(ch):
        g = cmap[ord(ch)]; bp = BoundsPen(gs); gs[g].draw(bp)
        b = bp.bounds or (0, 0, 0, 0)
        k = 1000 / upm
        return dict(adv=f["hmtx"][g][0] * k, xMin=b[0] * k, yMin=b[1] * k, xMax=b[2] * k, yMax=b[3] * k)
    metrics[key] = dict(file=fn, asc=asc * 1000 / upm, desc=desc * 1000 / upm,
                        cap=os2.sCapHeight * 1000 / upm, xh=os2.sxHeight * 1000 / upm,
                        glyphs={c: gm(c) for c in "AOUÔouÀà"})
json.dump(metrics, open(f"{PUB}/fontmetrics.json", "w"), ensure_ascii=False)
print({k: (v["file"], round(v["cap"]), round(v["xh"])) for k, v in metrics.items()})
