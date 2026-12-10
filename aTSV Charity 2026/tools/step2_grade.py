#!/usr/bin/env python3
"""BƯỚC 2: graded_v1.mp4 từ file gốc (cùng dựng như rough_v2) + per-clip match + look ấm earthy."""
import csv, glob, json, os, re, subprocess, sys
from PIL import Image, ImageOps

ROOT = "/home/user/aTSV Charity 2026"
EDIT = "/home/user/edit"
OUT = "/home/user/edit/v3"
SCR = "/tmp/claude-0/s/898192279485/scratchpad/grade"
W, H, FPS = 1920, 1080, 30
for d in (OUT, f"{SCR}/stills", f"{SCR}/seg"): os.makedirs(d, exist_ok=True)
log = open(f"{SCR}/grade.log", "w")
def say(*a): print(*a, file=log, flush=True)

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(f"FAILED: {' '.join(cmd)[:400]}\n{r.stderr[-1500:]}")
    return r.stdout + r.stderr

def probe(path):
    j = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path]))
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    w, h = int(v["width"]), int(v["height"]); rot = 0
    for sd in v.get("side_data_list", []):
        if "rotation" in sd: rot = int(sd["rotation"])
    if abs(rot) % 180 == 90: w, h = h, w
    return w, h, any(s["codec_type"] == "audio" for s in j["streams"]), float(j["format"].get("duration", 0) or 0)

def resolve(src):
    p = os.path.join(ROOT, src)
    if os.path.exists(p): return p
    hits = glob.glob(f"{ROOT}/**/{glob.escape(src)}", recursive=True)
    assert len(hits) == 1, src
    return hits[0]

def still_master(path):
    out = f"{SCR}/stills/{abs(hash(path))}.png"
    if not os.path.exists(out):
        if path.lower().endswith(".heic"):
            import pillow_heif; pillow_heif.register_heif_opener()
        ImageOps.exif_transpose(Image.open(path)).convert("RGB").save(out, compress_level=1)
    return out

def cover(w, h):
    return f"scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h},setsar=1"

edl = {int(r["event"]): r for r in csv.DictReader(open(f"{EDIT}/edl.csv", encoding="utf-8-sig")) if r["type"] != "card"}
ORDER = [[1], [2, 11], [3], [4], [5], [6], [7], [8], [9], [10], [12], [13], [14],
         [15, 16, 17], [18, 19, 20]] + [[e] for e in range(21, 27)] + [[27, 28]] + [[e] for e in range(29, 71)]
items = {}
for e, r in edl.items():
    src = resolve(r["source"])
    f = still_master(src) if r["type"] == "still" else src
    w, h, a, sd = probe(f)
    items[e] = dict(ev=e, type=r["type"], file=f, sin=float(r["src_in"]), dur=float(r["dur"]), w=w, h=h, audio=a, sdur=sd, note=r["note"])

# ---------- per-clip measurement (YUV means of the used, cropped picture) ----------
TGT_Y, TGT_U, TGT_V = 112.0, 125.0, 133.0   # slightly warm neutral target
def measure(it, pw):
    if it["type"] == "still":
        inp = ["-loop", "1", "-t", "1", "-i", it["file"]]
    else:
        inp = ["-ss", str(it["sin"]), "-t", str(it["dur"]), "-i", it["file"]]
    out = run(["ffmpeg", "-v", "error", *inp, "-vf",
               f"{cover(pw, H)},scale=320:-2,fps=2,signalstats,metadata=print:file=-", "-an", "-f", "null", "-"])
    vals = {k: [] for k in ("YAVG", "UAVG", "VAVG")}
    for k, v in re.findall(r"lavfi\.signalstats\.(YAVG|UAVG|VAVG)=([\d.]+)", out):
        vals[k].append(float(v))
    return [sum(v) / len(v) for v in vals.values()]

def clamp(x, a): return max(-a, min(a, x))
def correction(it, pw):
    y, u, v = measure(it, pw)
    b = clamp((TGT_Y - y) / 255 * 0.55, 0.07)
    rm = clamp(-(v - TGT_V) / 128 * 0.5, 0.10)
    bm = clamp(-(u - TGT_U) / 128 * 0.5, 0.10)
    say(f"ev{it['ev']:>3} Y{y:6.1f} U{u:6.1f} V{v:6.1f} -> bright {b:+.3f} rm {rm:+.3f} bm {bm:+.3f}")
    return f"eq=brightness={b:.4f},colorbalance=rm={rm:.4f}:bm={bm:.4f}"

LOOK = ("colorbalance=rs=0.015:bs=-0.025:rm=0.03:gm=0.008:bm=-0.03:rh=0.015:gh=0.008:bh=-0.02,"
        "eq=contrast=1.04:saturation=0.87,"
        "curves=master='0/0.03 0.25/0.235 0.5/0.5 0.75/0.765 1/0.97',format=yuv420p")
ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2"]

segfiles = []
for idx, grp in enumerate(ORDER, 1):
    s = [items[e] for e in grp]; n = len(s)
    allstill = all(t["type"] == "still" for t in s)
    out = f"{SCR}/seg/{idx:03d}.mp4"
    if os.path.exists(out):
        segfiles.append(out); continue
    D = sum(t["dur"] for t in s); nf = round(D * FPS)
    pw = W if n == 1 else W // n
    pws = [pw] * n
    if n > 1: pws[-1] = W - pw * (n - 1)
    inputs, fc, al = [], [], []
    for k, t in enumerate(s):
        corr = correction(t, pws[k])
        if t["type"] == "still":
            inputs += ["-i", t["file"]]
            fc.append(f"[{k}:v]{cover(pws[k], H)},{corr}" + ("" if allstill else f",loop=loop={nf - 1}:size=1:start=0,setpts=N/{FPS}/TB") + f"[v{k}]")
        else:
            avail = max(0.0, t["sdur"] - t["sin"])
            inputs += ["-ss", f"{t['sin']}", "-t", f"{min(D, avail)}", "-i", t["file"]]
            fc.append(f"[{k}:v]{cover(pws[k], H)},{corr},fps={FPS},setpts=PTS-STARTPTS,"
                      f"tpad=stop_mode=clone:stop_duration={D},trim=duration={D}[v{k}]")
            if t["audio"]:
                fc.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,apad,atrim=duration={D}[a{k}]")
                al.append(f"[a{k}]")
    fc.append(("[v0]null" if n == 1 else "".join(f"[v{k}]" for k in range(n)) + f"hstack=inputs={n}") + f",{LOOK}"
              + (f",loop=loop={nf - 1}:size=1:start=0,setpts=N/{FPS}/TB" if allstill else "") + "[vo]")
    if not al: fc.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={D}[ao]")
    elif len(al) == 1: fc.append(f"{al[0]}anull[ao]")
    else: fc.append("".join(al) + f"amix=inputs={len(al)}:normalize=0,atrim=duration={D}[ao]")
    out = f"{SCR}/seg/{idx:03d}.mp4"
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[vo]", "-map", "[ao]",
         "-frames:v", str(nf), *ENC, "-t", f"{D}", out])
    segfiles.append(out)

with open(f"{SCR}/list.txt", "w") as f:
    for p in segfiles: f.write(f"file '{p}'\n")
graded = f"{OUT}/graded_v1.mp4"
run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", f"{SCR}/list.txt",
     "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", graded])

# ---------- before/after stills (left = rough_v2, right = graded) at 3 acts ----------
for i, (t, lab) in enumerate([(17.5, "act1"), (109.0, "act3"), (149.0, "act4")], 1):
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(t), "-i", f"{EDIT}/rough_v2.mp4", "-ss", str(t), "-i", graded,
         "-filter_complex", "[0:v]scale=960:540,setsar=1[a];[1:v]scale=960:540,setsar=1[b];[a][b]hstack",
         "-frames:v", "1", "-q:v", "2", f"{OUT}/compare_{i}.jpg"])
w, h, _, d = probe(graded)
say(f"GRADED {w}x{h} {d:.2f}s")
print(open(f"{SCR}/grade.log").read()[-600:])
