#!/usr/bin/env python3
"""v4: VO 1.25x, insert 40s of 'act 5 02' after ev66 (film 3:18), shift Act 5 text + end card +40s."""
import json, re, subprocess, sys, os

S = "/tmp/claude-0/s/898192279485/scratchpad"
V3 = "/home/user/edit/v3"
SRC = "/home/user/edit/dl/act5/act 5 02.mp4"
INS_LEN, INS_AT = 40.0, 198.0      # film timeline (rough_v2 192.0)
FPS = 30

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(f"FAILED: {' '.join(cmd)[:300]}\n{r.stderr[-1500:]}")
    return r.stdout + r.stderr

# ---- 1. VO at 1.25x (same cut points as v3) ----
REPO = "/home/user/editttcvideo"
EL = [f for f in os.listdir(REPO) if f.startswith("ElevenLabs")][0]
CUTS = {4: (0, 6.41), 5: (8.18, 15.74), 6: (18.21, 23.45), 7: (24.90, 37.68), 8: (39.74, 46.31),
        9: (47.85, 54.76), 10: (56.04, 62.98), 11: (64.50, 71.36), 12: (72.40, 82.44)}
for n, (a, b) in CUTS.items():
    run(["ffmpeg", "-v", "error", "-y", "-i", f"{REPO}/{EL}", "-af",
         f"atrim={a}:{b},asetpts=PTS-STARTPTS,aresample=48000,atempo=1.25,afade=t=in:d=0.02", "-ac", "1", f"{V3}/vo_v3/vo_{n}.wav"])
for n in (1, 2, 3):
    run(["ffmpeg", "-v", "error", "-y", "-i", f"{REPO}/vo_{n}.mp3", "-af", "aresample=48000,atempo=1.25", "-ac", "1", f"{V3}/vo_v3/vo_{n}.wav"])

# ---- 2. pick the steadiest/sharpest 40s of act 5 02 ----
dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", SRC]))
out = run(["ffmpeg", "-v", "error", "-i", SRC, "-vf", "fps=2,scale=424:-2,blurdetect,metadata=print:file=-", "-an", "-f", "null", "-"])
blur = [float(x) for x in re.findall(r"lavfi\.blur=([\d.]+)", out)]
out = run(["ffmpeg", "-v", "error", "-i", SRC, "-vf", "fps=2,scale=424:-2,format=gray,tblend=all_mode=difference,signalstats,metadata=print:file=-", "-an", "-f", "null", "-"])
motion = [float(x) for x in re.findall(r"lavfi\.signalstats\.YAVG=([\d.]+)", out)]
n = min(len(blur), len(motion))
score = [blur[i] / (max(blur) or 1) + motion[i] / (max(motion) or 1) for i in range(n)]
win = int(INS_LEN * 2)
best = min(range(0, max(1, n - win)), key=lambda i: sum(score[i:i + win]))
sin = round(best / 2, 1)
sin = min(sin, dur - INS_LEN)
print(f"act 5 02: {dur:.1f}s, using {sin:.1f}-{sin + INS_LEN:.1f}s")

# ---- 3. graded insert segment (same per-clip match + look as step 2) ----
TGT_Y, TGT_U, TGT_V = 112.0, 125.0, 133.0
cover = "scale=1920:1080:force_original_aspect_ratio=increase:flags=lanczos,crop=1920:1080,setsar=1"
m = run(["ffmpeg", "-v", "error", "-ss", str(sin), "-t", str(INS_LEN), "-i", SRC, "-vf",
         f"{cover},scale=320:-2,fps=2,signalstats,metadata=print:file=-", "-an", "-f", "null", "-"])
avg = {k: sum(map(float, v)) / len(v) for k in ("YAVG", "UAVG", "VAVG")
       for v in [re.findall(rf"lavfi\.signalstats\.{k}=([\d.]+)", m)]}
cl = lambda x, a: max(-a, min(a, x))
corr = (f"eq=brightness={cl((TGT_Y - avg['YAVG']) / 255 * 0.55, 0.07):.4f},"
        f"colorbalance=rm={cl(-(avg['VAVG'] - TGT_V) / 128 * 0.5, 0.10):.4f}:bm={cl(-(avg['UAVG'] - TGT_U) / 128 * 0.5, 0.10):.4f}")
LOOK = ("colorbalance=rs=0.015:bs=-0.025:rm=0.03:gm=0.008:bm=-0.03:rh=0.015:gh=0.008:bh=-0.02,"
        "eq=contrast=1.04:saturation=0.87,curves=master='0/0.03 0.25/0.235 0.5/0.5 0.75/0.765 1/0.97',format=yuv420p")
seg = f"{S}/grade/seg/ins_act5_02.mp4"
run(["ffmpeg", "-y", "-v", "error", "-ss", str(sin), "-t", str(INS_LEN), "-i", SRC, "-filter_complex",
     f"[0:v]{cover},{corr},fps={FPS},setpts=PTS-STARTPTS,{LOOK}[v];[0:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,apad,atrim=duration={INS_LEN}[a]",
     "-map", "[v]", "-map", "[a]", "-frames:v", str(int(INS_LEN * FPS)), "-c:v", "libx264", "-preset", "medium", "-crf", "16",
     "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2", "-t", str(INS_LEN), seg])
segs = [f"{S}/grade/seg/{i:03d}.mp4" for i in range(1, 61)] + [seg] + [f"{S}/grade/seg/{i:03d}.mp4" for i in range(61, 65)]
with open(f"{S}/list_v2.txt", "w") as f:
    for p in segs: f.write(f"file '{p}'\n")
run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", f"{S}/list_v2.txt",
     "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", f"{V3}/graded_v2.mp4"])
gd = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"{V3}/graded_v2.mp4"]))
print(f"graded_v2 {gd:.2f}s")
json.dump({"src_in": sin, "len": INS_LEN, "film_at": INS_AT}, open(f"{V3}/insert_act5_02.json", "w"))
