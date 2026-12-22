"""Build a new UTF-8 SRT from frame-accurate captions. Never overwrite an existing file."""
import argparse
import json
from pathlib import Path
import sys
from check_export import inspect_captions, check

def timecode(n):
    total = (n * 1000 + 15) // 30
    minutes, rem = divmod(total, 60000)
    h, m = divmod(minutes, 60)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def make(cues, out, frames):
    rows = json.loads(cues.read_text(encoding="utf-8-sig"))
    check(isinstance(rows, list) and rows, "Expected non-empty JSON array")
    previous = 0
    blocks = []
    for i, row in enumerate(rows, 1):
        check(isinstance(row, list) and len(row) == 3, f"Malformed cue {i}")
        a,b,text = row
        check(type(a) is int and type(b) is int and previous <= a < b <= frames,
              f"Bad range or overlap at cue {i}")
        check(isinstance(text, str) and "\r" not in text and "\ufffd" not in text and "\x00" not in text
              and text.count("\n") <= 1 and all(t.strip() == t and t for t in text.split("\n"))
              and text.replace("?", "").strip(), f"Fix text at cue {i}")
        blocks.append(f"{i}\n{timecode(a)} --> {timecode(b)}\n{text}\n")
        previous = b
    check(out.suffix.lower() == ".srt", "Use an .srt filename")
    with out.open("x", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(blocks))
    return inspect_captions(out, frames, cues)

if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("cues", type=Path, help="JSON rows [first frame, first hidden frame, text], at 30 fps")
    args.add_argument("out", type=Path)
    args.add_argument("--frames", required=True, type=int, help="Total picture frame count")
    opt = args.parse_args()
    try:
        print(f"{make(opt.cues, opt.out, opt.frames)} cues written and checked.")
    except (ValueError, TypeError, OSError) as e:
        sys.exit(f"SRT creation failed: {e}")
