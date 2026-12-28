"""Encode complete, browser-friendly proxies from archived media."""

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tools.media_fetch import FILES, RECORDS, inventory

WEB = Path("docs/media")
kinds = {
    d["canonical"]: d["kind"] for d in json.loads(RECORDS.read_bytes()) if d["primary"]
}


def kind(uid, ext):
    return kinds.get(uid, "Video" if ext == ".mp4" else "Audio")


def preview(job):
    uid, _, ext, _, sha = job
    media = kind(uid, ext)
    target = WEB / (uid + {"Video": ".mp4", "Image": ".jpg", "Audio": ".m4a"}[media])
    receipt = FILES / (uid + ext)
    from bluerose.release import digest

    if digest(receipt) != sha:
        raise ValueError(uid)
    if target.exists() and target.stat().st_mtime >= receipt.stat().st_mtime:
        return
    tmp = target.with_suffix(".tmp" + target.suffix)
    options = [
        "-c:a",
        "aac",
        "-ac",
        "1",
        "-ar",
        "24000",
        "-b:a",
        "40k",
        "-movflags",
        "+faststart",
    ]
    if media == "Image":
        options = ["-frames:v", "1", "-vf", "scale='min(1600,iw)':-2", "-q:v", "3"]
    elif media == "Audio":
        options += ["-vn"]
    else:
        options += [
            "-vf",
            "fps=12,scale=480:360:force_original_aspect_ratio=decrease:force_divisible_by=2",
            "-pix_fmt",
            "yuv420p",
            "-c:v",
            "libx264",
            "-crf",
            "29",
            "-preset",
            "veryfast",
            "-maxrate",
            "220k",
            "-bufsize",
            "440k",
        ]
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-y",
            "-v",
            "error",
            "-threads",
            "2",
            "-i",
            str(FILES / (uid + ext)),
            *options,
            "-threads",
            "2",
            str(tmp),
        ],
        check=True,
    )
    tmp.replace(target)
    print(target, target.stat().st_size, flush=True)


if __name__ == "__main__":
    WEB.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(preview, inventory()))
