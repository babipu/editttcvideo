#!/usr/bin/env python3
"""BƯỚC 3 (ghép overlay) + BƯỚC 4 (âm thanh) + BƯỚC 5 (final_v1 25fps, SRT)."""
import json, re, subprocess, sys

V3 = "/home/user/edit/v3"
REPO = "/home/user/editttcvideo"
TOTAL, OFF, FPS = 256, 6, 25

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.exit(f"FAILED: {' '.join(cmd)[:300]}\n{r.stderr[-2000:]}")
    return r.stderr

# ---------- 3: motion_v1 = graded (shifted +6s, padded) + Remotion overlay ----------
motion = f"{V3}/motion_v2.mp4"
import os
if not os.path.exists(motion): run(["ffmpeg", "-y", "-v", "error", "-i", f"{V3}/graded_v2.mp4", "-t", "198", "-i", f"{V3}/overlay.mov", "-ss", "198", "-itsoffset", "238", "-i", f"{V3}/overlay.mov", "-filter_complex",
     f"[0:v]fps={FPS},tpad=start_duration={OFF}:start_mode=clone:stop_duration=8:stop_mode=clone,format=yuv444p[b];"
     f"[b][1:v]overlay=format=yuv444:eof_action=pass[b1];[b1][2:v]overlay=format=yuv444:eof_action=pass,format=yuv420p,trim=duration={TOTAL}[v];"
     f"[0:a]adelay={OFF*1000}:all=1,apad,atrim=duration={TOTAL}[a]",
     "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
     "-r", str(FPS), "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-t", str(TOTAL), "-movflags", "+faststart", motion])

# ---------- VO table ----------
rows = []
for ln in open(f"{REPO}/VO_TIMING.md", encoding="utf-8"):
    if not ln.startswith("| vo_"): continue
    c = [x.strip() for x in re.split(r"(?<!\\)\|", ln)[1:-1]]
    m, s = c[1].split(":")
    n = int(c[0].split("_")[1])
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                f"/home/user/edit/v3/vo_v3/vo_{n}.wav"], capture_output=True, text=True).stdout)
    rows.append(dict(n=n, start=int(m) * 60 + int(s), dur=dur, text=c[4].replace("\\|", "|")))
assert len(rows) == 12

def ramp_expr(iv, r):
    # 1 inside [a,b], linear ramps of r seconds outside
    return "max(" * (len(iv) - 1) + ",".join(
        [f"clip(min((t-{a - r:.3f})/{r},({b + r:.3f}-t)/{r}),0,1)" + (")" if i else "") for i, (a, b) in enumerate(iv)])
VO_IV = [(r["start"] - 0.25, r["start"] + r["dur"] + 0.25) for r in rows]
R3_IV = [(103, 107), (113, 118), (137, 141)]       # Act 3 real-sound clips (film timeline)
vo = ramp_expr(VO_IV, 0.35)
r3 = ramp_expr(R3_IV, 0.4)

ORIG_DB = f"(-6+5*{r3}-10*{vo})"
MUTE = ramp_expr([(28.5, 31.5)], 0.08)   # user: mute original sound 0:28.5–0:31.5
MUSIC_DB = f"(-8-12*{vo}-7*{r3})"
SAD = f"{REPO}/Sad Emotional Piano by Cold Cinema [No Copyright Music] _ Hopeful - Cold Cinema _ No Copyright Music.mp3"
UP = f"{REPO}/Uplifting Orchestra  Inspirational Background Music for Video by ProLuxeStudio - ProLuxeStudio.mp3"
inputs = ["-i", motion, "-i", SAD, "-i", UP]
fc = [f"[0:a]volume='pow(10,{ORIG_DB}/20)*(1-{MUTE})':eval=frame[orig]",
      "[1:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-16:TP=-2,aresample=48000,atrim=0:143,afade=t=in:d=3,afade=t=out:st=139.5:d=3[sad]",
      "[2:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-16:TP=-2,aresample=48000,atrim=0:117,afade=t=in:d=3,afade=t=out:st=109.5:d=7,adelay=139500:all=1[up]",
      f"[sad][up]amix=inputs=2:normalize=0,apad,atrim=0:{TOTAL},volume='pow(10,{MUSIC_DB}/20)':eval=frame[mus]"]
vl = []
for i, r in enumerate(rows):
    inputs += ["-i", f"/home/user/edit/v3/vo_v3/vo_{r['n']}.wav"]
    fc.append(f"[{3 + i}:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-16:TP=-2:LRA=7,aresample=48000,"
              f"adelay={int(r['start'] * 1000)}:all=1[vo{i}]")
    vl.append(f"[vo{i}]")
fc.append("".join(vl) + f"amix=inputs={len(vl)}:normalize=0,apad,atrim=0:{TOTAL}[vos]")
fc.append(f"[orig][mus][vos]amix=inputs=3:normalize=0,atrim=0:{TOTAL}[mix]")
graph = ";".join(fc)

# two-pass loudnorm to -16 LUFS
st = run(["ffmpeg", "-v", "info", *inputs, "-filter_complex", graph + ";[mix]loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json[o]",
          "-map", "[o]", "-f", "null", "-"])
meas = json.loads(st[st.rindex("{"): st.rindex("}") + 1])
ln2 = (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={meas['input_i']}:measured_TP={meas['input_tp']}:"
       f"measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}:offset={meas['target_offset']}:linear=true")
final = f"{V3}/final_v4.mp4"
run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", graph + f";[mix]{ln2},aresample=48000[o]",
     "-map", "0:v", "-map", "[o]", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
     "-t", str(TOTAL), "-movflags", "+faststart", final])

# check result
st = run(["ffmpeg", "-v", "info", "-i", final, "-af", "ebur128=peak=true", "-f", "null", "-"])
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", st)[-1]
TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", st)[-1]
pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", final],
                               capture_output=True, text=True).stdout)
v = next(s for s in pr["streams"] if s["codec_type"] == "video"); a = next(s for s in pr["streams"] if s["codec_type"] == "audio")
print(f"final {v['width']}x{v['height']} {v['r_frame_rate']} {v['codec_name']} | {a['codec_name']} {int(a.get('bit_rate', 0))//1000}k "
      f"| {float(pr['format']['duration']):.2f}s | {I} LUFS, TP {TP} dBFS")

# ---------- 5: subtitles_en.srt (VO lines) ----------
def ts(x):
    ms = int(round(x * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
srt = []
for i, r in enumerate(rows, 1):
    srt.append(f"{i}\n{ts(r['start'])} --> {ts(r['start'] + r['dur'])}\n{r['text']}\n")
open(f"{V3}/subtitles_en.srt", "w", encoding="utf-8").write("\n".join(srt))
print("srt", len(rows), "cues")
