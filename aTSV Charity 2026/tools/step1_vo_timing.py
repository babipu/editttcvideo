#!/usr/bin/env python3
"""BƯỚC 1: VO_TIMING.md (timeline mới = map 6s + rough_v2 + end card 8s)."""
import csv, json, math, re, subprocess, sys

REPO = "/home/user/editttcvideo"
EDIT = "/home/user/edit"
OFF = 6.0  # map
brief = open(f"{REPO}/BRIEF.md", encoding="utf-8").read()

# ---------- Phụ lục A / B (verbatim) ----------
appA = brief.split("## PHỤ LỤC A")[1].split("## PHỤ LỤC B")[0]
def act_text(head):
    m = re.search(r"\*\*" + re.escape(head) + r"\*\*\n(.+?)\n", appA)
    return m.group(1).strip()
VO = {
    "A1": act_text("Act 1 – The Journey"),
    "A2": act_text("Act 2 – The Little Lives"),
    "A3b": act_text("Act 3b – Tặng quà"),
    "A4": act_text("Act 4 – Togetherness"),
    "A5": act_text("Act 5 – The Next Chapter"),
}
appB = brief.split("## PHỤ LỤC B")[1]
B = {}
for ln in appB.splitlines():
    m = re.match(r"- (.+?): (.+)$", ln)
    if m: B[m.group(1)] = m.group(2)
def q(s):  # first quoted string
    return re.search(r"\"(.+?)\"", s).group(1)

def sentences(t):
    return re.split(r"(?<=[.!?])\s+", t)
def nwords(t):
    return len([w for w in t.split() if re.search(r"\w", w)])

# ---------- rough_v2 segment order (from v2 build: ev11 paired with ev2) ----------
edl = [r for r in csv.DictReader(open(f"{EDIT}/edl.csv", encoding="utf-8-sig")) if r["type"] != "card"]
byev = {int(r["event"]): r for r in edl}
order = [[1], [2, 11], [3], [4], [5], [6], [7], [8], [9], [10], [12], [13], [14],
         [15, 16, 17], [18, 19, 20]] + [[e] for e in range(21, 27)] + [[27, 28]] + [[e] for e in range(29, 71)]
assert sorted(sum(order, [])) == sorted(byev), "segment order mismatch"
segs, t = [], OFF
for grp in order:
    d = sum(float(byev[e]["dur"]) for e in grp)
    segs.append(dict(evs=grp, s=t, e=t + d,
                     note=" | ".join(byev[e]["note"] for e in grp),
                     src=[byev[e]["source"] for e in grp],
                     sin=[float(byev[e]["src_in"]) for e in grp],
                     type=[byev[e]["type"] for e in grp]))
    t += d
END_V2 = t
assert abs(END_V2 - (OFF + 202)) < 1e-6, END_V2
# v4: 40s of "act 5 02" inserted after ev66 (film 3:18)
k = next(i for i, sg in enumerate(segs) if 66 in sg["evs"]) + 1
at = segs[k]["s"]
for sg in segs[k:]: sg["s"] += 40; sg["e"] += 40
segs.insert(k, dict(evs=[], s=at, e=at + 40, note="act 5 02 (thêm 40s)", src=[], sin=[], type=["video"]))
END_V2 += 40

ACTS = {"A1": (6, 41), "A2": (41, 81), "A3a": (81, 92.5), "A3b": (92.5, 141), "A4": (141, 181), "A5": (181, 248)}
for k, (a, b) in ACTS.items():  # act cuts must land on segment boundaries
    assert any(abs(s["s"] - a) < 1e-6 for s in segs), k

# ---------- blocked intervals ----------
blocked = [(0, 6, "bản đồ"), (*ACTS["A3a"], "Act 3a: không VO")]
# real speech from Whisper (drop known hallucinations / high no-speech prob)
HALL = re.compile(r"subscribe|đăng ký kênh|Hẹn gặp lại|video hấp dẫn|Cảm ơn mọi người", re.I)
tr = json.load(open(f"{EDIT}/transcripts_vi.json", encoding="utf-8"))
for sg in segs:
    if len(sg["evs"]) != 1 or sg["type"][0] != "video": continue
    for x in tr.get(sg["src"][0], []):
        if x["ns"] >= 0.6 or HALL.search(x["t"]): continue
        a = sg["s"] + max(0, x["s"] - sg["sin"][0]); b = sg["s"] + min(sg["e"] - sg["s"], x["e"] - sg["sin"][0])
        if b > a: blocked.append((a, b, f"tiếng nói thật: {sg['note']}"))
# Act 3b real-sound jacket moments + old child-reaction slot: keep clear
for e in (37, 40, 47):
    sg = next(s for s in segs if e in s["evs"])
    blocked.append((sg["s"], sg["e"], f"tiếng thật Act 3: {sg['note']}"))

# ---------- on-screen text (Phụ lục B) ----------
TEXT = [
    (6, 10, "A LITTLE WARMTH. A BIGGER HOPE.", "Mở đầu"),
    (11, 16, q(B["Act 1"]), "Act 1"),
    (42, 47, q(B["Act 2"]), "Act 2"),
    (108, 112, q(B["Act 3b (Tặng quà)"]), "Act 3b (Tặng quà)"),
    (142, 146, q(B["Act 4"]), "Act 4"),
    (242, 248, q(B["Act 5 (cuối Act 5, sau khi VO đọc xong)"]), "Act 5"),
]
endcard = re.findall(r"\"(.+?)\"|`(.+?)`", B["Khung kết"])
endcard = [a or b for a, b in endcard]  # LET'S..., Be part..., [QR CODE], SCAN TO GIVE
TEXT.append((248, 256, "(ảnh khung kết gây quỹ bạn gửi: JOIN OUR CHARITY FUNDRAISING + QR)", "Khung kết (thay bằng ảnh)"))
blocked_text = [(a, b, "chữ") for a, b, *_ in TEXT if b <= 248]

# ---------- free windows ----------
def free_windows():
    cuts = sorted(blocked + blocked_text)
    wins = []
    for act, (a, b) in ACTS.items():
        cur = a
        for x, y, _ in cuts:
            if y <= cur or x >= b: continue
            if x > cur: wins.append((cur, x, act))
            cur = max(cur, y)
        if cur < b: wins.append((cur, b, act))
    return wins
WIN = free_windows()

# ---------- VO plan: (act, sentence indexes, start second) ----------
PLAN = {
    "A1": [([0], 17), ([1], 32)],
    "A2": [([0, 1, 2], 49), ([3], 57), ([4], 66)],
    "A3b": [([0], 94), ([1], 119)],
    "A4": [([0], 148), ([1], 156), ([2], 165)],
    "A5": [([0, 1], 182), ([2], 190)],
}
def mss(x, up=False):
    x = math.ceil(x - 1e-9) if up else round(x)
    return f"{int(x // 60)}:{int(x % 60):02d}"
def scenes(a, b):
    return " → ".join(s["note"] for s in segs if s["e"] > a + 1e-6 and s["s"] < b - 1e-6)

rows, n, problems = [], 0, []
for act, items in PLAN.items():
    sents = sentences(VO[act])
    used = []
    for idx, start in items:
        txt = " ".join(sents[i] for i in idx); used += idx
        w = nwords(txt); dur = w / 2.5
        real = float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f"/home/user/edit/v3/vo_v3/vo_{n+1}.wav"],capture_output=True,text=True).stdout)
        end = start + max(dur, real)
        win = next((x for x in WIN if x[0] <= start < x[1]), None)
        if not win or start - win[0] < 0.5 - 1e-9 or win[1] - end < 0.5 - 1e-9:
            problems.append(f"{act} '{txt[:30]}' {start}-{end:.1f} win={win}")
        n += 1
        rows.append([f"vo_{n:02d}", mss(start), mss(end, up=True),
                     f"{win[1]-win[0]:.1f} ({mss(win[0])}–{mss(win[1])})" if win else "?",
                     txt, w, f"{dur:.1f}", f"{real:.1f}", scenes(start, end)])
    assert used == list(range(len(sents))), f"{act}: sentences not all used once"
    assert " ".join(sents[i] for i in used) == VO[act]
if problems: sys.exit("VO không vừa khung:\n" + "\n".join(problems))

def cell(s): return str(s).replace("|", "\\|")
out = ["# VO TIMING – A LITTLE WARMTH. A BIGGER HOPE.", "",
       "Timeline mới: bản đồ 0:00–0:06 → rough_v2 + 40s 'act 5 02' chèn sau 3:18 (0:06–4:08) → khung kết (ảnh) 4:08–4:16.",
       "Thời gian đọc = số từ ÷ 2.5; \"Kết thúc\" tính theo thời lượng thật của file vo_N.mp3 (bản v3: vo_04–vo_12 cắt từ file ElevenLabs, vo_01–vo_03 từ file cũ; tất cả tăng tốc 1.25x). \"Khung trống\" = đoạn không có tiếng nói thật, tiếng thật trao áo, chữ trên màn hình hay Act 3a; mỗi VO chừa ≥0.5s đệm ở hai đầu.", "",
       "Act (timeline mới): Act 1 0:06–0:41 · Act 2 0:41–1:21 · Act 3a 1:21–1:32 (không VO) · Act 3b 1:32–2:21 · Act 4 2:21–3:01 · Act 5 3:01–4:08 · Khung kết 4:08–4:16", "",
       "## Voice-over", "",
       "| Tên file VO | Bắt đầu | Kết thúc | Khung trống (giây) | Lời VO (nguyên văn) | Số từ | Đọc ước tính (giây) | Thời lượng file thật (giây) | Cảnh đang chiếu |",
       "|---|---|---|---|---|---|---|---|---|"]
out += ["| " + " | ".join(cell(c) for c in r) + " |" for r in rows]
out += ["", "## Chữ trên màn hình", "",
        "| Bắt đầu | Kết thúc | Chữ | Lấy nguyên văn từ PHỤ LỤC B |", "|---|---|---|---|"]
out += [f"| {mss(a)} | {mss(b)} | {cell(t)} | {cell(src)} |" for a, b, t, src in TEXT]
out += ["", "## Ghi chú", "",
        "- Đoạn không đặt VO vì có tiếng thật: " + "; ".join(
            f"{mss(a)}–{mss(b, up=True)} {why}" for a, b, why in sorted(blocked) if a >= 6 and not why.startswith("Act 3a")) + ".",
        "- rough_v2 không có đoạn phỏng vấn các em có lời rõ (Whisper không tìm thấy), nên chưa có chỗ cho phụ đề phỏng vấn.", ""]
open(f"{REPO}/VO_TIMING.md", "w", encoding="utf-8").write("\n".join(out))
print("OK", len(rows), "VO rows,", len(TEXT), "text rows; total VO",
      round(sum(float(r[6]) for r in rows), 1), "s")
print("blocked:", [(mss(a), mss(b, True), w) for a, b, w in sorted(blocked)])
