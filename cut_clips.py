#!/usr/bin/env python3
"""Cut vertical (9:16) clips for Shorts/TikTok/Reels with ffmpeg.

Use only footage the campaign allows. Needs ffmpeg installed.

One clip:
  python cut_clips.py video.mp4 --start 1:05 --end 1:40 --name funny1 --caption "He did NOT do that"

Many clips from a CSV (columns: file,start,end,name,caption):
  python cut_clips.py --csv clips.csv

Options:
  --mode blur   keep the full frame on a blurred background (default)
  --mode crop   fill the screen by cropping the sides
"""
import argparse, csv, os, subprocess, sys


def secs(t):
    parts = [float(p) for p in str(t).strip().split(":")]
    n = 0.0
    for p in parts:
        n = n * 60 + p
    return n


def esc(text):
    return (text.replace("\\", "\\\\").replace("'", "\u2019")
                .replace(":", "\\:").replace("%", "\\%"))


def cut(src, start, end, name, caption="", mode="blur", outdir="clips"):
    a, b = secs(start), secs(end)
    if b <= a:
        sys.exit(f"{name}: end must be after start")
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, f"{name}.mp4")

    if mode == "crop":
        base = "[0:v]crop=ih*9/16:ih,scale=1080:1920[v0]"
    else:
        base = ("[0:v]split=2[bg][fg];"
                "[bg]scale=1080:1920:force_original_aspect_ratio=increase,"
                "crop=1080:1920,boxblur=25:5[b];"
                "[fg]scale=1080:-2[f];[b][f]overlay=(W-w)/2:(H-h)/2[v0]")

    if caption:
        txt = esc(caption)
        fc = (f"{base};[v0]drawtext=text='{txt}':fontcolor=white:fontsize=60:"
              "x=(w-text_w)/2:y=h*0.78:box=1:boxcolor=black@0.55:boxborderw=22[v]")
    else:
        fc = base.replace("[v0]", "[v]")

    cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(a), "-to", str(b), "-i", src,
           "-filter_complex", fc, "-map", "[v]", "-map", "0:a?",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print("Saved", out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file", nargs="?")
    p.add_argument("--start")
    p.add_argument("--end")
    p.add_argument("--name", default="clip")
    p.add_argument("--caption", default="")
    p.add_argument("--mode", choices=["blur", "crop"], default="blur")
    p.add_argument("--csv")
    a = p.parse_args()

    if a.csv:
        with open(a.csv, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                cut(r["file"], r["start"], r["end"], r["name"],
                    r.get("caption", ""), a.mode)
    elif a.file and a.start and a.end:
        cut(a.file, a.start, a.end, a.name, a.caption, a.mode)
    else:
        p.print_help()


if __name__ == "__main__":
    main()
