"""python3 verify_render.py EDL.json — keep beside render_edl.py. Requires NumPy."""
import json, math, re, subprocess, sys
from pathlib import Path
import numpy as np
from render_edl import edit_map, fresh, probe, srt


def run(*args):
    return subprocess.run(args, capture_output=True, text=True)


def durations(out, expected):
    p = run("ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration",
            "-of", "json", out)
    try:
        streams = json.loads(p.stdout)["streams"]
        d = {s["codec_type"]: float(s["duration"]) for s in streams
             if s["codec_type"] in ("video", "audio")}
        if not all(math.isfinite(v) and v > 0 for v in d.values()):
            raise ValueError("invalid stream duration")
        ok = p.returncode == 0 and all(abs(d[k] - expected) <= .05 for k in ("video", "audio"))
        return {"pass": ok, "expected": expected, "streams": d, "errors": p.stderr.strip()}
    except (ValueError, KeyError, TypeError) as e:
        return {"pass": False, "errors": p.stderr.strip() or str(e)}


def edges(src, rows):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", src, "-map", "0:a:0",
                                   "-ac", "1", "-ar", "16000", "-f", "s16le", "-"])
    audio = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768
    if not len(audio):
        raise ValueError("no decoded source audio")

    def db(samples):
        if not len(samples):
            raise ValueError("empty source audio window")
        return float(20 * np.log10(np.sqrt(np.mean(samples ** 2)) + 1e-9))

    speech = float(np.percentile([db(audio[i:i+320]) for i in range(0, len(audio), 320)], 90))
    result = []
    for index, row in enumerate(rows):
        start = round(row["source_start"] * 16000)
        end = round(row["source_end"] * 16000)
        if start >= len(audio):
            raise ValueError("keep starts beyond decoded source audio")
        # Allow at most the 50 ms duration tolerance at the final end only.
        if end > len(audio):
            if index != len(rows) - 1 or end - len(audio) > 800:
                raise ValueError("missing source audio at keep end")
            end = len(audio)
        for side, i in (("start", start), ("end", end)):
            t = row["source_" + side]
            level = db(audio[start:min(start+320, end)] if side == "start" else audio[max(start, end-320):end])
            result.append(dict(edge=side, source_time=round(t, 3), measured_time=i / 16000,
                               clamped=i != round(t * 16000), level_db=round(level, 1),
                               below_speech_db=round(speech - level, 1), quiet=speech - level >= 30))
    return dict(speech_level_db=round(speech, 1), edges=result,
                review_required=any(e["clamped"] or not e["quiet"] for e in result))


def grabs(out, folder, rows):
    folder.mkdir()
    failures = []
    for i, r in enumerate(rows[1:], 1):
        t = r["output_start"]
        frame = (r["output_end"] - t) / (r["frame_end"] - r["frame_start"])
        for tag, when in (("before", t - frame), ("after", t)):
            dest = folder / f"join{i}_{tag}.png"
            p = run("ffmpeg", "-v", "error", "-n", "-ss", f"{max(0, when-.001):.6f}",
                    "-i", out, "-frames:v", "1", dest)
            if p.returncode or p.stderr.strip() or not dest.is_file() or not dest.stat().st_size:
                failures.append(f"{dest.name}: {p.stderr.strip() or 'frame extraction failed'}")
    return {"pass": not failures, "dir": str(folder), "joins": len(rows)-1, "errors": failures}


def main():
    edl = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out = Path(edl["output"])
    report, folder = out.with_suffix(".verify.json"), out.with_suffix(".frames")
    fresh(report, folder)
    saved = json.loads(out.with_suffix(".map.json").read_text(encoding="utf-8"))
    fps, _, duration = probe(edl["source"]["path"])
    m = edit_map(edl, fps, duration)
    for key, value in m.items():
        if saved.get(key) != value:
            raise ValueError(f"stale or mismatched map ({key}): render the current EDL to a fresh output")
    rows, exp = m["time_map"], m["expected_duration"]
    p = run("ffmpeg", "-v", "error", "-xerror", "-i", out, "-f", "null", "-")
    checks = {"full_decode": {"pass": not p.returncode and not p.stderr.strip(), "errors": p.stderr.strip()},
              "durations": durations(out, exp)}
    try:
        actual = out.with_suffix(".srt").read_text(encoding="utf-8")
        if actual != srt(m["captions"], exp):
            raise ValueError("SRT differs from mapped cues")
        checks["captions"] = {"pass": True, "cues": len(m["captions"])}
    except (OSError, ValueError, KeyError, TypeError) as e:
        checks["captions"] = {"pass": False, "errors": str(e)}

    try:
        checks["edge_levels"] = edges(edl["source"]["path"], rows)
    except (subprocess.CalledProcessError, ValueError, IndexError) as e:
        checks["edge_levels"] = {"pass": False, "errors": str(e), "edges": []}
    p = run("ffmpeg", "-hide_banner", "-nostats", "-i", out, "-af", "ebur128", "-f", "null", "-")
    matches = re.findall(r"I:\s+(-?\d+(?:\.\d+)?) LUFS", p.stderr)
    lufs = float(matches[-1]) if not p.returncode and matches else None
    checks["loudness"] = {"integrated_lufs": lufs, "available": lufs is not None}
    checks["cut_frames"] = grabs(out, folder, rows)
    pending = ["inspect join images", "listen to joins", "check speech activity and silent control",
               "re-transcribe and compare with intended words"]
    with report.open("x", encoding="utf-8") as f:
        json.dump(dict(output=str(out), checks=checks, not_verified=pending), f, indent=2)
    print(report, "LUFS", lufs if lufs is not None else "unavailable")
    for e in checks["edge_levels"]["edges"]:
        if e["clamped"]:
            print("Review final edge", e["source_time"], "s measured at audio end", e["measured_time"], "s")
        if not e["quiet"]:
            print("Review loud edge", e["edge"], e["source_time"], "s")
    failed = [k for k, v in checks.items() if v.get("pass") is False]
    if failed:
        raise SystemExit("failed: " + ", ".join(failed))


if __name__ == "__main__":
    main()
