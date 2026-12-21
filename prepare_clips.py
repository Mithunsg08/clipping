"""Read sources.txt, download each source video, pick the loudest moments,
cut them into vertical clips, and put them (with title/description) in queue/."""
import json, os, re, shutil, subprocess, time, urllib.request

import numpy as np

from cut_clips import cut

SR = 8000
LENGTH = int(os.environ.get("CLIP_SECONDS", "30"))      # clip length
SPACING = int(os.environ.get("MIN_GAP_SECONDS", "60"))  # min gap between clips


def next_line():
    if not os.path.exists("sources.txt"):
        return None, []
    with open("sources.txt", encoding="utf-8") as f:
        lines = f.read().splitlines()
    for i, l in enumerate(lines):
        if l.strip() and not l.strip().startswith("#"):
            return i, lines
    return None, lines


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f, 1024 * 1024)


def loudness(path):
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
        check=True, capture_output=True).stdout
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
    n = len(a) // SR
    if n < LENGTH:
        raise ValueError("Video is too short or has no audio")
    rms = np.sqrt((a[: n * SR].reshape(n, SR) ** 2).mean(axis=1))
    return np.convolve(rms, np.ones(5) / 5, mode="same"), n


def pick(smooth, total, count):
    peaks = []
    for s in np.argsort(smooth)[::-1]:
        s = int(s)
        if all(abs(s - p) >= SPACING for p in peaks):
            peaks.append(s)
        if len(peaks) == count:
            break
    wins = []
    for p in peaks:                       # loudest moment sits ~60% into the clip
        end = min(total, max(LENGTH, p - int(LENGTH * 0.6)) + LENGTH)
        wins.append((end - LENGTH, end))
    return wins


def process(line):
    parts = [p.strip() for p in line.split("|")]
    url = parts[0]
    title = parts[1] if len(parts) > 1 and parts[1] else "Clip"
    desc = parts[2] if len(parts) > 2 else ""
    tags = [t.strip() for t in parts[3].split(",")] if len(parts) > 3 and parts[3] else []
    count = int(parts[4]) if len(parts) > 4 and parts[4] else 8

    os.makedirs("work", exist_ok=True)
    src = "work/source.mp4"
    download(url, src)
    smooth, total = loudness(src)
    stamp = time.strftime("%Y%m%d%H%M%S")
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:30] or "clip"
    for n, (s, e) in enumerate(pick(smooth, total, count), 1):
        name = f"{stamp}_{slug}_{n:02d}"
        cut(src, str(s), str(e), name, "", "blur", "queue")
        meta = {"title": f"{title} (Part {n})"[:100], "description": desc, "tags": tags}
        with open(f"queue/{name}.json", "w", encoding="utf-8") as f:
            json.dump(meta, f)
    os.remove(src)


def main():
    while True:
        i, lines = next_line()
        if i is None:
            print("No pending sources.")
            return
        line, ok = lines[i], True
        try:
            process(line)
        except Exception as e:
            ok = False
            print("FAILED:", line, e)
        with open("done.txt" if ok else "failed.txt", "a", encoding="utf-8") as f:
            f.write(line + "\n")
        del lines[i]
        with open("sources.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
