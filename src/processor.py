import math
import os
import subprocess as sp
import sys
import tempfile
from pathlib import Path

from language import UserError
from language import t as msg
from model_manager import CACHE, ensure

os.environ["UNIFACE_CACHE_DIR"] = str(CACHE)
from functools import lru_cache

import cv2
import numpy as np
import onnxruntime as ort
from uniface.detection import RetinaFace
from uniface.recognition import MobileFace


@lru_cache(maxsize=1)
def models():
    ensure("retinaface_mnet_v2.onnx")
    ensure("mobilenetv2.onnx")
    gpu = "CUDAExecutionProvider"
    cpu = "CPUExecutionProvider"
    if gpu in ort.get_available_providers():
        try:
            d = RetinaFace(providers=[gpu, cpu])
            r = MobileFace(providers=[gpu, cpu])
            if all(model.session.get_providers()[0] == gpu for model in (d, r)):
                return d, r, "GPU · CUDA"
        except RuntimeError:
            pass
    return RetinaFace(providers=[cpu]), MobileFace(providers=[cpu]), "CPU"


def encoder(w, h, flags):
    nv = ["-c:v", "h264_nvenc", "-preset", "p4", "-rc", "vbr", "-cq", "18", "-b:v", "0"]
    if 144 <= w <= 4096 and 144 <= h <= 4096:
        probe = [
            os.environ.get("FACEPRIVACY_FFMPEG", "ffmpeg"),
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"color=s={w + (w % 2)}x{h + (h % 2)}",
            "-frames:v",
            "1",
            *nv,
            "-f",
            "null",
            "-",
        ]
        if sp.run(probe, creationflags=flags, stderr=sp.DEVNULL).returncode == 0:
            return nv, "NVENC"
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18"], "x264"


@lru_cache(maxsize=1)
def neutral_signature():
    _, recognizer, _ = models()
    return recognizer.get_normalized_embedding(
        np.full((112, 112, 3), 128, np.uint8), None
    ).flatten()


def validate_reference(vec, label):
    if not np.isfinite(vec).all() or float(vec @ neutral_signature()) >= 0.55:
        raise UserError(
            "{} 的人脸特征不够清晰，容易误放行其他人，请换一张角度较小的照片", label
        )


class VideoFace:
    def __init__(self, frame, x, y):
        detector, recognizer, _ = models()
        hits = [
            f
            for f in detector.detect(frame)
            if f.bbox[0] <= x < f.bbox[2] and f.bbox[1] <= y < f.bbox[3]
        ]
        if len(hits) != 1:
            raise UserError("请点在清晰的人脸中央，或换一帧再试")
        face = hits[0]
        self.vec = recognizer.get_normalized_embedding(frame, face.landmarks).flatten()
        validate_reference(self.vec, msg("该画面"))
        l, t, a, b = map(int, face.bbox[:4])
        self.preview = frame[max(0, t - 5) : b + 5, max(0, l - 5) : a + 5].copy()


def pick(prompt):
    return Path(input(prompt).strip().strip('"'))


def process(
    photo,
    video,
    stop=lambda: False,
    progress=lambda *args: None,
    device=print,
    threshold=0.60,
    tracking=True,
    body=True,
    regions=(),
    *,
    destination=None,
):
    import time

    if not 0.40 <= threshold <= 0.85:
        raise UserError("识别阈值应在 0.40 到 0.85 之间")
    groups = photo if isinstance(photo, (list, tuple)) else [photo]
    groups = [list(g) if isinstance(g, (list, tuple)) else [g] for g in groups if g]
    photos = [path for group in groups for path in group]
    starts = np.cumsum([0] + [len(g) for g in groups[:-1]])
    if (
        not photos
        or not all(isinstance(p, VideoFace) or p.is_file() for p in photos)
        or not video.is_file()
    ):
        raise UserError("文件路径无效")
    output = destination or video.with_name(video.stem + "_打码.mp4")
    if output.exists():
        raise UserError("输出文件已存在，请先重命名 {}", output)
    d, recognizer, backend = models()
    device(backend)

    def emb(im, f):
        return recognizer.get_normalized_embedding(im, f.landmarks).flatten()

    refs = []
    for path in photos:
        if stop():
            raise UserError("已停止，尚未处理视频帧")
        if isinstance(path, VideoFace):
            refs.append(path.vec)
            continue
        data = np.fromfile(path, np.uint8)
        im = cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None
        if im is None:
            raise UserError("{} 无法读取", path.name)
        faces = d.detect(im)
        if len(faces) != 1:
            raise UserError(
                "{} 检测到 {} 张脸，请换用只含一张脸的照片", path.name, len(faces)
            )
        vec = emb(im, faces[0])
        validate_reference(vec, path.name)
        refs.append(vec)
    refs = np.stack(refs)
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    ok, frame = cap.read()
    if not ok or not math.isfinite(fps) or fps <= 0:
        raise UserError("无法读取视频或帧率")
    h, w = frame.shape[:2]
    zones = []
    for l, t, r, b in regions:
        if not (0 <= l < r <= 1 and 0 <= t < b <= 1):
            raise UserError("保护区超出视频范围")
        zones.append((int(l * w), int(t * h), math.ceil(r * w), math.ceil(b * h)))
    if tracking:
        if body:
            from body_tracks import BodyTracks

            bodies = BodyTracks(fps, threshold)
        from identity_tracks import IdentityTracks

        tracker = IdentityTracks(fps, threshold)
    count = masked = kept = 0
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        tmp = Path(temp) / "result.mp4"
        flags = getattr(sp, "CREATE_NO_WINDOW", 0)
        codec, label = encoder(w, h, flags)
        device(f"{backend}  +  {label}")
        cmd = [
            os.environ.get("FACEPRIVACY_FFMPEG", "ffmpeg"),
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            f"{w}x{h}",
            "-r",
            str(fps),
            "-i",
            "pipe:0",
            *codec,
            "-vf",
            "pad=ceil(iw/2)*2:ceil(ih/2)*2",
            "-pix_fmt",
            "yuv420p",
            str(tmp),
        ]
        start = time.monotonic()
        with sp.Popen(cmd, stdin=sp.PIPE, creationflags=flags) as p:
            while ok:
                faces = list(d.detect(frame))
                features = [emb(frame, f) for f in faces]
                scores = [np.maximum.reduceat(refs @ vec, starts) for vec in features]
                if tracking:
                    detections = [[*f.bbox[:4], f.confidence] for f in faces]
                    clear = tracker.update(frame, detections, scores, features)
                    if body:
                        bodies.update(frame, detections, scores, features, clear)
                else:
                    clear = [max(row) >= threshold for row in scores]
                for i, f in enumerate(faces):
                    x, y, a, b = f.bbox[:4]
                    if any(
                        l <= (x + a) / 2 < r and t <= (y + b) / 2 < u
                        for l, t, r, u in zones
                    ):
                        clear[i] = False
                kept += int(sum(clear))
                boxes = [
                    f.bbox[:4] for f, keep in zip(faces, clear, strict=True) if not keep
                ]
                for box in boxes:
                    x, y, a, b = map(int, box)
                    m = max(4, int(max(a - x, b - y) * 0.18))
                    roi = frame[
                        max(0, y - m) : min(h, b + m), max(0, x - m) : min(w, a + m)
                    ]
                    if roi.size:
                        small = cv2.resize(roi, (6, 6), interpolation=cv2.INTER_AREA)
                        roi[:] = cv2.resize(
                            small, roi.shape[1::-1], interpolation=cv2.INTER_NEAREST
                        )
                        masked += 1
                # Fixed zones are always applied last, including when no face is detected.
                for l, t, r, u in zones:
                    roi = frame[t:u, l:r]
                    grid = (max(1, (r - l) // 24), max(1, (u - t) // 24))
                    small = cv2.resize(roi, grid, interpolation=cv2.INTER_AREA)
                    roi[:] = cv2.resize(
                        small, (r - l, u - t), interpolation=cv2.INTER_NEAREST
                    )
                p.stdin.write(frame.tobytes())
                count += 1
                progress(count, total, count / (time.monotonic() - start), masked, kept)
                if stop():
                    break
                ok, frame = cap.read()
            p.stdin.close()
            if p.wait():
                raise UserError("视频编码失败")
        cap.release()
        partial = stop() and (not total or count < total)
        if partial and destination is None:
            output = video.with_name(video.stem + "_打码_部分.mp4")
            number = 1
            while output.exists():
                number += 1
                output = video.with_name(f"{video.stem}_打码_部分_{number}.mp4")
        elif not partial and total > 0 and count < total - 1:
            raise UserError("视频提前中断，请检查源文件")
        if not masked and not kept and not zones:
            raise UserError("没有检测到任何人脸，未导出，请检查视频")
        final = Path(temp) / "final.mp4"
        sp.run(
            [
                os.environ.get("FACEPRIVACY_FFMPEG", "ffmpeg"),
                "-loglevel",
                "error",
                "-i",
                str(tmp),
                "-i",
                str(video),
                "-map",
                "0:v",
                "-map",
                "1:a:0?",
                "-map_metadata",
                "-1",
                "-map_chapters",
                "-1",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-t",
                str(count / fps),
                str(final),
            ],
            check=True,
            creationflags=flags,
        )
        if output.exists():
            raise FileExistsError(output)
        final.rename(output)
    return output, partial, masked


if __name__ == "__main__":
    if len(sys.argv) >= 3:
        *photo, video = map(Path, sys.argv[1:])
    else:
        photo = pick(msg("请拖入要保留清晰的单人参考照，按回车："))
        video = pick(msg("请拖入待处理视频，按回车："))
    try:
        path, _, masked = process(
            photo,
            video,
            progress=lambda n, *_: (
                print(msg("已处理 {} 帧", n)) if n % 50 == 0 else None
            ),
        )
        print(msg("已保存"), path)
        if not masked:
            print(msg("本次未添加马赛克。"))
    except ValueError as exc:
        sys.exit(str(exc))
