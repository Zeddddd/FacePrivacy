"""YOLOX-Tiny person detection with independent ByteTrack torso tracks."""

from functools import lru_cache

import cv2
import numpy as np
import onnxruntime as ort
from identity_tracks import overlap
from model_manager import ensure
from uniface.tracking import BYTETracker


@lru_cache(maxsize=1)
def detector():
    providers = [
        p
        for p in ("CUDAExecutionProvider", "CPUExecutionProvider")
        if p in ort.get_available_providers()
    ]
    session = ort.InferenceSession(str(ensure("yolox_tiny.onnx")), providers=providers)
    name = session.get_inputs()[0].name
    side = session.get_inputs()[0].shape[-1]
    grids = []
    for stride in (8, 16, 32):
        size = side // stride
        grid = np.indices((size, size))[::-1].reshape(2, -1).T
        grids.append(np.column_stack((grid, np.full(len(grid), stride))))
    grid = np.concatenate(grids).astype(np.float32)
    return session, name, side, grid


def people(frame):
    session, name, side, grid = detector()
    h, w = frame.shape[:2]
    scale = side / max(h, w)
    img = np.full((side, side, 3), 114, np.uint8)
    dst = cv2.resize(frame, (int(w * scale), int(h * scale)))
    img[: dst.shape[0], : dst.shape[1]] = dst
    raw = session.run(
        None,
        {name: np.ascontiguousarray(img.transpose(2, 0, 1)[None], dtype=np.float32)},
    )[0][0]
    score = raw[:, 4] * raw[:, 5]
    sel = score > 0.24
    pred = raw[sel]
    grid = grid[sel]
    scores = score[sel]
    centers = (pred[:, :2] + grid[:, :2]) * grid[:, 2:] / scale
    size = np.exp(pred[:, 2:4]) * grid[:, 2:] / scale
    boxes = np.hstack((centers - size / 2, size))
    ids = np.asarray(
        cv2.dnn.NMSBoxes(boxes.tolist(), scores.tolist(), 0.24, 0.48), dtype=int
    ).reshape(-1)
    boxes[:, 2:] += boxes[:, :2]
    return np.column_stack((boxes[ids], scores[ids]))


def torso(frame, face):
    x, y, a, b = face[:4]
    mid = (x + a) / 2
    height = b - y
    w = max(a - x, 0.8 * height)
    patch = frame[
        max(0, int(b + 0.28 * height)) : int(b + 1.4 * height),
        max(0, int(mid - 0.83 * w)) : int(mid + 0.83 * w),
    ]
    if min(patch.shape[:2]) < 14:
        return None
    return cv2.resize(patch, (12, 10), interpolation=cv2.INTER_AREA)


class BodyTracks:
    def __init__(self, fps, threshold):
        self.tracker = BYTETracker(track_thresh=0.32, track_buffer=3)
        self.known = {}
        self.threshold = threshold
        self.limit = round(4 * fps)
        self.gap = max(1, round(0.3 * fps))
        self.scene = None

    def update(self, frame, faces, scores, features, clear):
        scene = cv2.resize(frame, (48, 27), interpolation=cv2.INTER_AREA)
        if self.scene is not None and cv2.absdiff(scene, self.scene).mean() > 30:
            self.known.clear()
            self.tracker.reset()
        self.scene = scene
        bodies = self.tracker.update(people(frame))
        prev, self.known = self.known, {}
        if not len(bodies):
            return
        boxes = np.asarray(faces).reshape(-1, 5)
        proximity = overlap(boxes, boxes)
        np.fill_diagonal(proximity, 0)
        x, y, a, b, _ = bodies.T
        candidates = [[] for body in bodies]
        for i, (l, t, r, u, _) in enumerate(boxes):
            cx, cy = (l + r) / 2, (t + u) / 2
            ids = np.flatnonzero(
                (x < cx)
                & (cx < a)
                & (y - 0.05 * (b - y) < cy)
                & (cy < y + 0.39 * (b - y))
                & ((b - y) > 1.65 * (u - t))
            )
            for k in ids:
                candidates[k].append((i, len(ids)))
        for body, group in zip(bodies, candidates):
            key = int(body[4])
            old = prev.get(key)
            if not group:
                if old and old[2] < self.limit and old[3] < self.gap:
                    self.known[key] = (old[0], old[1], old[2] + 1, old[3] + 1, *old[4:])
                continue
            if len(group) != 1 or group[0][1] != 1:
                continue
            i = group[0][0]
            if proximity[i].max() > 0.06:
                continue
            patch = torso(frame, boxes[i])
            if patch is None:
                continue
            who = int(np.argmax(scores[i]))
            score = scores[i][who]
            vec = features[i]
            if score >= self.threshold:
                hits = 2 if old and old[0] == who and vec @ old[5] > 0.36 else 1
                self.known[key] = (who, hits, 0, 0, patch, vec, boxes[i], patch)
            elif old:
                person, hits, age, gap, last, feat, box, anchor = old
                if hits < 2 or age >= self.limit:
                    continue
                if score - scores[i][person] > 0.10:
                    continue
                if overlap(box[None], boxes[i : i + 1])[0, 0] < 0.35:
                    continue
                if (
                    cv2.absdiff(patch, last).mean() > 32
                    or cv2.absdiff(patch, anchor).mean() > 48
                ):
                    continue
                if vec @ feat < 0.29 or (gap and scores[i][person] < 0.28):
                    continue
                clear[i] = True
                self.known[key] = (person, 2, age + 1, 0, patch, vec, boxes[i], anchor)
