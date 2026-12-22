"""Read-only MP4 and SRT preflight. Python 3.10+, FFmpeg with showinfo and ebur128."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
from fractions import Fraction

def check(condition, message):
    if not condition:
        raise ValueError(message)

def faststart(path):
    size = path.stat().st_size
    with path.open("rb") as f:
        while f.tell() + 8 <= size:
            start = f.tell()
            n, tag = struct.unpack(">I4s", f.read(8))
            if n == 1:
                n, = struct.unpack(">Q", f.read(8))
            if n == 0:
                n = size - start
            check(f.tell() <= start + n <= size, "Invalid top-level MP4 box")
            if tag in (b"moov", b"mdat"):
                return tag == b"moov"
            f.seek(start + n)
    return False

def inspect_video(path, ff):
    check(faststart(path), "Missing fast-start moov before mdat")
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            digest.update(block)
    run = subprocess.run([ff, "-hide_banner", "-nostdin", "-nostats", "-xerror",
        "-i", str(path.resolve()), "-map", "0:v:0", "-map", "0:a:0",
        "-vf", "showinfo=checksum=0", "-af", "ebur128=peak=true",
        "-f", "null", "-"], stderr=subprocess.PIPE, encoding="utf8", errors="replace")
    log = run.stderr
    check(run.returncode == 0, "Decode or filter failed\n" + log[-800:])
    header = log.partition("Stream mapping:")[0].splitlines()
    video = next((s for s in header if "Video: " in s), "")
    audio = next((s for s in header if "Audio: " in s), "")
    check(all(s in video for s in ("h264", "1080x1920", "yuv420p", "bt709", "30 fps")),
          "Check expected HD video profile: " + video)
    check(all(s in audio for s in ("aac", "48000 Hz", "stereo")), "Check AAC delivery: " + audio)
    check(not any("displaymatrix:" in s and "rotation of 0.00" not in s for s in header),
          "Check rotation metadata")
    base = re.search(r"config in time_base:\s*(\d+/\d+)", log)
    check(base is not None, "Missing frame timebase")
    frame_ticks = 1 / (30 * Fraction(base[1]))
    frames = 0
    for m in re.finditer(r"n:\s*(\d+)\s+pts:\s*(-?\d+)\s+pts_time:[^\n]+", log):
        check(int(m[1]) == frames and abs(int(m[2]) - round(frames * frame_ticks)) <= 1,
              f"Timestamp discontinuity or start offset at frame {frames}")
        check(all(x in m[0] for x in ("s:1080x1920", "fmt:yuv420p ", "sar:1/1", "i:P")),
              f"Unexpected geometry, scan or pixel format at frame {frames}")
        frames += 1
    check(frames > 0, "Frame timestamps unavailable")
    summary = log.rsplit("Summary:", 1)[-1]
    level = re.search(r"\bI:\s*([-\d.]+) LUFS", summary)
    peak = re.search(r"\bPeak:\s*([-\d.]+) dBFS", summary)
    check(level and peak, "Loudness or true peak unavailable")
    return dict(sha256=digest.hexdigest(), frames=frames, seconds=round(frames/30, 4),
                LUFS=float(level[1]), dBTP=float(peak[1]), faststart=True,
                video=video.strip(), audio=audio.strip())

def milliseconds(text):
    h, m, s, ms = map(int, re.split("[:,]", text))
    check(m < 60 and s < 60, "Invalid SRT time " + text)
    return ((h*60+m)*60+s)*1000+ms

def inspect_captions(path, frames, cues):
    content = path.read_text(encoding="utf-8-sig").strip()
    check(content and "\ufffd" not in content and "\x00" not in content, "Empty or broken UTF-8 SRT")
    expected = json.loads(cues.read_text(encoding="utf-8-sig")) if cues else None
    entries = re.split(r"\n[ \t]*\n+", content)
    if cues:
        check(isinstance(expected, list) and len(expected) == len(entries), "Cue count differs")
    previous = 0
    for i, entry in enumerate(entries, 1):
        lines = entry.splitlines()
        check(3 <= len(lines) <= 4 and lines[0].strip() == str(i), f"Invalid SRT block {i} or over two lines")
        text = "\n".join(lines[2:])
        check(text.strip() and not re.fullmatch(r"[\s?]+", text), f"Empty or corrupt text at cue {i}")
        stamp = r"(\d{2}:\d{2}:\d{2},\d{3})"
        match = re.fullmatch(stamp + r"\s+-->\s+" + stamp, lines[1].strip())
        check(match, f"Bad timecode at cue {i}")
        start, end = map(milliseconds, match.groups())
        check(previous <= start < end and end <= round(frames*1000/30), f"Overlap or duration error at cue {i}")
        if expected is not None:
            a, b, line = expected[i-1]
            check(type(a) is int and type(b) is int and 0 <= a < b <= frames and
                  abs(a*1000-start*30) <= 15 and abs(b*1000-end*30) <= 15 and line == text,
                  f"Cue {i} text or timing differs from source frame list")
        previous = end
    return len(entries)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path)
    parser.add_argument("srt", type=Path)
    parser.add_argument("--cues", type=Path, help="UTF-8 JSON list of [first_frame, first_hidden_frame, text]")
    parser.add_argument("--ffmpeg", default=os.getenv("FFMPEG", "ffmpeg"))
    parser.add_argument("--range", nargs=2, type=float, default=[60,90], metavar=("MIN_SEC","MAX_SEC"))
    args = parser.parse_args()
    info = inspect_video(args.movie, args.ffmpeg)
    info["captions"] = inspect_captions(args.srt, info["frames"], args.cues)
    info["cue_list_compared"] = args.cues is not None
    info["review"] = "Independent playback, contact, speech, story, cover and rights checks still required."
    notes = []
    if not args.range[0] <= info["seconds"] <= args.range[1]:
        notes.append("Duration outside brief")
    if not -16 <= info["LUFS"] <= -14:
        notes.append("Review loudness against mix target")
    if info["dBTP"] > -1:
        notes.append("Reduce true peaks")
    if not args.cues:
        notes.append("Source caption timing unverified")
    info["flags"] = notes
    print(json.dumps(info, indent=2))
    return 2 if notes else 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, struct.error, TypeError) as err:
        print(f"Technical check failed: {err}", file=sys.stderr)
        sys.exit(1)
