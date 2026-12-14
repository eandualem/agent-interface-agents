"""python3 render_edl.py EDL.json — one aligned constant-frame-rate A/V source."""
import hashlib, json, math, subprocess, sys
from fractions import Fraction
from pathlib import Path


def fresh(*paths):
    for p in paths:
        if p.exists() or p.is_symlink():
            raise SystemExit(f"refusing to replace {p}")


def probe(src):
    data = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,avg_frame_rate,r_frame_rate,start_time,sample_rate:format=duration",
        "-of", "json", src]))
    streams = {}
    for stream in data["streams"]:
        streams.setdefault(stream["codec_type"], stream)
    try:
        video, audio = streams["video"], streams["audio"]
        fps = Fraction(video["avg_frame_rate"])
        nominal = Fraction(video["r_frame_rate"])
        starts = [float(s["start_time"]) for s in (video, audio)]
        sr = int(audio["sample_rate"])
        duration = float(data["format"]["duration"])
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        raise ValueError("cannot verify source timing with ffprobe") from exc
    if fps <= 0 or nominal <= 0 or sr <= 0 or not math.isfinite(duration) or duration <= 0:
        raise ValueError("invalid source timing")
    if fps != nominal or any(t != 0 for t in starts):
        raise ValueError("unsupported timing: prepare a constant-frame-rate copy with both streams starting at zero")
    return fps, sr, duration


def time_map(edl, fps, duration):
    spans = [(True, k) for k in edl["keeps"]] + [(False, c) for c in edl["cuts"]]
    rows, end, cursor = [], 0, 0
    for keep, span in sorted(spans, key=lambda pair: pair[1]["source_start"]):
        a, b = span["source_start"], span["source_end"]
        if not (0 <= a < b and math.isfinite(b) and abs(a - end) <= .001):
            raise ValueError(f"invalid range, gap or overlap at {a}")
        end = b
        if not keep:
            if span.get("reason") not in ("filler", "false_start", "repeat", "unfinished", "tangent", "silence"):
                raise ValueError(f"missing or invalid cut reason at {a}")
            continue
        i, j = round(a * fps), round(b * fps)
        if j <= i or (rows and i < rows[-1]["frame_end"]):
            raise ValueError(f"empty or overlapping snapped keep at {a}")
        rows.append(dict(frame_start=i, frame_end=j, source_start=float(i / fps),
                         source_end=float(j / fps), output_start=float(cursor / fps),
                         output_end=float((cursor + j - i) / fps)))
        cursor += j - i
    if not rows or abs(end - duration) > .05:
        raise ValueError("need a keep and decisions covering the source")
    return rows


def captions(words, rows):
    cues, previous_end = [], 0
    for w in words:
        a, b, text = w["start"], w["end"], w["text"].strip()
        if not (0 <= a < b and math.isfinite(b) and text):
            raise ValueError(f"invalid word at {a}")
        if a < previous_end:
            raise ValueError(f"correct overlapping word {text!r}: starts at {a}s before previous end {previous_end}s")
        previous_end = b
        for r in rows:
            lo, hi = r["source_start"], r["source_end"]
            if b <= lo or a >= hi:
                continue
            if a < lo - 1e-9 or b > hi + 1e-9:
                raise ValueError(f"review word crossing snapped keep edge at {a}: {text}")
            start = r["output_start"] + (max(a, lo) - lo)
            end = r["output_start"] + (min(b, hi) - lo)
            c = cues[-1] if cues else None
            if (c and len(c["text"]) + 1 + len(text) <= 42 and end - c["start"] <= 3
                    and not c["text"].endswith((".", "?", "!"))):
                c["text"] += " " + text
                c["end"] = end
            else:
                cues.append(dict(start=start, end=end, text=text))
            break
    return cues


def edit_map(edl, fps, duration):
    rows = time_map(edl, fps, duration)
    decisions = json.dumps(edl, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return dict(source=edl["source"], output=str(Path(edl["output"])),
                edl_sha256=hashlib.sha256(decisions).hexdigest(),
                expected_duration=rows[-1]["output_end"], time_map=rows,
                captions=captions(edl["words"], rows))


def stamp(ms):
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


def srt(cues, duration):
    if not cues:
        raise ValueError("no caption cues")
    blocks, prev = [], 0
    for i, c in enumerate(cues, 1):
        a, b = round(1000 * c["start"]), round(1000 * c["end"])
        text = c["text"]
        if not (prev <= a < b <= round(1000 * duration) and text.strip()
                and "\n" not in text and "\r" not in text and len(text) <= 42 and b - a <= 3000):
            raise ValueError(f"invalid caption {i}")
        blocks.append(f"{i}\n{stamp(a)} --> {stamp(b)}\n{text}")
        prev = b
    return "\n\n".join(blocks) + "\n"


def main():
    edl = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    src, out = edl["source"]["path"], Path(edl["output"])
    if out.suffix.lower() != ".mp4":
        raise ValueError("expected an MP4 output")
    sub, mapping = out.with_suffix(".srt"), out.with_suffix(".map.json")
    fresh(out, sub, mapping)
    fps, sr, duration = probe(src)
    plan = edit_map(edl, fps, duration)
    rows, total, cues = plan["time_map"], plan["expected_duration"], plan["captions"]
    subtitle = srt(cues, total)

    n = len(rows)
    filters = [f"[0:v:0]split={n}" + "".join(f"[vs{i}]" for i in range(n)),
               f"[0:a:0]asplit={n}" + "".join(f"[as{i}]" for i in range(n))]
    for i, r in enumerate(rows):
        a, b = round(r["source_start"] * sr), round(r["source_end"] * sr)
        d = r["output_end"] - r["output_start"]
        filters.append(f"[vs{i}]trim=start_frame={r['frame_start']}:end_frame={r['frame_end']},"
                       f"setpts=PTS-STARTPTS[v{i}]")
        filters.append(f"[as{i}]atrim=start_sample={a}:end_sample={b},asetpts=PTS-STARTPTS,"
                       f"afade=t=in:d=0.004,afade=t=out:st={d-.004:.6f}:d=0.004[a{i}]")
    filters.append("".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]")
    cmd = ["ffmpeg", "-v", "error", "-n", "-i", src, "-filter_complex", ";".join(filters),
           "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(out)]
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(cmd, check=True)
    with sub.open("x", encoding="utf-8") as f:
        f.write(subtitle)
    with mapping.open("x", encoding="utf-8") as f:
        json.dump(dict(plan, render_command=cmd), f, indent=2)
    print(f"{out}  {total:.3f}s  {n} keeps  {len(cues)} cues")


if __name__ == "__main__":
    main()
