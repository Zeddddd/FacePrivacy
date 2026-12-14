"""Download verified model files to a local, untracked directory."""

import hashlib
import os
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path(os.environ.get("FACEPRIVACY_MODELS", ROOT / "models")).resolve()
UNIFACE = "https://github.com/yakhyo/uniface/releases/download/weights/"
FILES = {
    "retinaface_mnet_v2.onnx": (
        UNIFACE + "retinaface_mv2.onnx",
        "3ca44c045651cabeed1193a1fae8946ad1f3a55da8fa74b341feab5a8319f757",
    ),
    "mobilenetv2.onnx": (
        UNIFACE + "mobilenetv2.onnx",
        "38b148284dd48cc898d5d4453104252fbdcbacc105fe3f0b80e78954d9d20d89",
    ),
    "yolox_tiny.onnx": (
        "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_tiny.onnx",
        "427cc366d34e27ff7a03e2899b5e3671425c262ea2291f88bb942bc1cc70b0f7",
    ),
}


def valid(path, digest):
    if not path.is_file():
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == digest


def ensure(name):
    return download(name, *FILES[name])


def download(name, url, digest):
    target = CACHE / name
    if valid(target, digest):
        return target
    CACHE.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            part = Path(tmp) / name
            try:
                with (
                    urllib.request.urlopen(url, timeout=60) as src,
                    part.open("wb") as out,
                ):
                    while block := src.read(256 * 1024):
                        out.write(block)
                        if out.tell() > 32 * 1024 * 1024:
                            raise ValueError("Model exceeds size limit")
                if not valid(part, digest):
                    raise ValueError("SHA-256 mismatch: " + name)
                part.replace(target)
                return target
            except (ValueError, OSError):
                if attempt == 2:
                    raise
                time.sleep(2**attempt)


if __name__ == "__main__":
    for name in FILES:
        print("Verifying", name, flush=True)
        ensure(name)
