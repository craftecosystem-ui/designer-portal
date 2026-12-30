import json
import resource
import sys
import time
import wave
from array import array
from importlib.metadata import version
from pathlib import Path

import sherpa_onnx

model, clips = Path(sys.argv[1]), Path(sys.argv[2])
begun = time.perf_counter()
recognizer = sherpa_onnx.OfflineRecognizer.from_omnilingual_asr_ctc(
    model=str(model / "model.int8.onnx"), tokens=str(model / "tokens.txt"), num_threads=2
)
print(
    json.dumps(
        {
            "run": "present-engine-2cores",
            "version": version("sherpa-onnx"),
            "loadSeconds": round(time.perf_counter() - begun, 2),
        }
    )
)
for number in (1, 2, 3):
    path = clips / f"hi_in-{number}.wav"
    with wave.open(str(path)) as clip:
        pcm = array("h", clip.readframes(clip.getnframes()))
    audio = len(pcm) / 16000
    begun = time.perf_counter()
    stream = recognizer.create_stream()
    stream.accept_waveform(16000, [sample / 32768 for sample in pcm])
    recognizer.decode_stream(stream)
    wall = time.perf_counter() - begun
    print(
        json.dumps(
            {
                "run": "present-engine-2cores",
                "clip": path.name,
                "audio": round(audio, 2),
                "wall": round(wall, 2),
                "wallPerAudio": round(wall / audio, 3),
                "peakKiB": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                "text": stream.result.text,
            },
            ensure_ascii=False,
        )
    )
