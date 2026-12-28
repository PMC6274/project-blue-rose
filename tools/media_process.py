"""Build timestamped English transcripts for verified downloads."""

import json
import subprocess
from concurrent.futures import ProcessPoolExecutor

from bluerose.release import digest
from tools.media_fetch import FILES, ROOT, inventory

CACHE = ROOT / "transcripts"
model = None
# Noisy NASA radio channels can be rejected entirely by the speech gate.
RADIO = {
    "DVIDS-" + str(i)
    for i in [1007872, 1007878, 1007879, 1007874, 1007876, 1007877, 1006119]
}


def probe(path):
    result = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type:format=duration",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    return float(result["format"]["duration"]), any(
        s["codec_type"] == "audio" for s in result["streams"]
    )


def process(job):
    global model
    uid, _, ext, _, sha = job
    if ext.lower() in (".jpg", ".jpeg", ".png"):
        return
    out = CACHE / (uid + ".json")
    if out.exists():
        old = json.loads(out.read_bytes())
        if old["sha256"] == sha and old.get("radio", False) == (uid in RADIO):
            return
    path = FILES / (uid + ext)
    if digest(path) != sha:
        raise ValueError(uid)
    duration, audio = probe(path)
    segments = []
    if audio:
        from faster_whisper import WhisperModel

        if model is None:
            model = WhisperModel(
                str(ROOT / "model")
                if (ROOT / "model/model.bin").exists()
                else "base.en",
                device="cpu",
                compute_type="int8",
                cpu_threads=2,
            )
        import numpy as np

        samples = np.frombuffer(
            subprocess.check_output(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-i",
                    str(path),
                    "-vn",
                    "-ac",
                    "1",
                    "-ar",
                    "16000",
                    "-f",
                    "f32le",
                    "-",
                ]
            ),
            dtype=np.float32,
        )
        from faster_whisper import BatchedInferencePipeline

        engine = BatchedInferencePipeline(model=model) if duration > 2100 else model
        stream, _ = engine.transcribe(
            samples,
            language="en",
            beam_size=1,
            vad_filter=uid not in RADIO,
            condition_on_previous_text=False,
        )
        segments = [
            [round(s.start, 2), round(s.end, 2), s.text.strip()]
            for s in stream
            if s.text.strip()
        ]
    status = (
        "Machine transcript"
        if segments
        else "No speech detected"
        if audio
        else "No audio track"
    )
    print(uid, duration, status, len(segments), flush=True)
    out.write_text(
        json.dumps(
            {
                "radio": uid in RADIO,
                "sha256": sha,
                "duration": duration,
                "status": status,
                "segments": segments,
            }
        )
    )


if __name__ == "__main__":
    CACHE.mkdir(exist_ok=True, parents=True)
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(process, reversed(list(inventory()))))
