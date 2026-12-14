"""Use only uninterrupted, unambiguous face tracks to bridge brief weak matches."""

import cv2
import numpy as np
from uniface.tracking import BYTETracker


def overlap(a, b):
    a, b = a[:, None, :4], b[None, :, :4]
    shared = np.maximum(
        0, np.minimum(a[..., 2:], b[..., 2:]) - np.maximum(a[..., :2], b[..., :2])
    ).prod(-1)
    return shared / np.maximum(
        1,
        (a[..., 2:] - a[..., :2]).prod(-1)
        + (b[..., 2:] - b[..., :2]).prod(-1)
        - shared,
    )


def face_patch(frame, box):
    h, w = frame.shape[:2]
    x, y, a, b = np.rint(box[:4]).astype(int)
    roi = frame[max(0, y) : min(h, b), max(0, x) : min(w, a)]
    if min(roi.shape[:2]) < 20:
        return None
    return cv2.cvtColor(cv2.resize(roi, (96, 96)), cv2.COLOR_BGR2GRAY)


def continuous_motion(before, after):
    """Require distributed, reversible feature matches inside the face."""
    if before is None or after is None:
        return False
    points = cv2.goodFeaturesToTrack(before[10:86, 10:86], 48, 0.015, 6)
    if points is None or len(points) < 10:
        return False
    points += 10
    options = dict(winSize=(15, 15), maxLevel=2)
    nxt, ok, error = cv2.calcOpticalFlowPyrLK(before, after, points, None, **options)
    back, valid, _ = cv2.calcOpticalFlowPyrLK(after, before, nxt, None, **options)
    good = (ok[:, 0] > 0) & (valid[:, 0] > 0) & (error[:, 0] < 16)
    good &= np.linalg.norm((points - back)[:, 0], axis=1) < 1.5
    good &= ((nxt[:, 0] > 4) & (nxt[:, 0] < 92)).all(axis=1)
    if good.sum() < max(9, len(points) * 0.45):
        return False
    locations = points[good, 0]
    delta = nxt[good, 0] - locations
    median = np.median(delta, axis=0)
    return (
        np.all(np.ptp(locations, axis=0) > 24)
        and np.linalg.norm(median) < 22
        and np.median(np.linalg.norm(delta - median, axis=1)) < 6
    )


class IdentityTracks:
    def __init__(self, fps, threshold):
        self.tracker = BYTETracker(track_buffer=2)
        self.previous = None
        self.history = {}
        self.limit = int(fps * 0.8)
        self.motion_limit = int(fps * 2.0)
        self.threshold = threshold

    def update(self, frame, detections, scores, features):
        thumb = cv2.resize(frame, (48, 27), interpolation=cv2.INTER_AREA)
        if self.previous is not None and cv2.absdiff(thumb, self.previous).mean() > 38:
            self.history.clear()
            self.tracker.reset()
        self.previous = thumb
        det = np.asarray(detections, dtype=np.float32).reshape(-1, 5)
        tracks = self.tracker.update(det)
        match = overlap(det, tracks)
        near = overlap(det, det)
        np.fill_diagonal(near, 0)
        old, self.history = self.history, {}
        result = []
        for i, row in enumerate(scores):
            who = int(np.argmax(row))
            score = row[who]
            strong = bool(score >= self.threshold)
            result.append(strong)
            if not len(tracks) or near[i].max() > 0.08:
                continue
            k = match[i].argmax()
            if (
                match[i, k] < 0.5
                or (match[i] > 0.25).sum() != 1
                or (match[:, k] > 0.25).sum() != 1
            ):
                continue
            key = int(tracks[k, 4])
            prior = old.get(key)
            feature = features[i]
            if strong:
                hits = 1
                if prior and prior[0] == who and float(feature @ prior[3]) > 0.42:
                    hits = min(2, prior[1] + 1)
                self.history[key] = (
                    who,
                    hits,
                    0,
                    feature,
                    det[i],
                    face_patch(frame, det[i]),
                )
            elif prior:
                person, hits, age, last, box, previous_patch = prior
                if hits < 2 or age >= self.motion_limit:
                    continue
                similarity = float(feature @ last)
                iou = overlap(box[None], det[i : i + 1])[0, 0]
                if iou < 0.42 or similarity < 0.32:
                    continue
                patch = face_patch(frame, det[i])
                regular = (
                    age < self.limit
                    and person == who
                    and iou >= 0.45
                    and score >= max(0.34, self.threshold - 0.25)
                    and similarity >= 0.52
                )
                # A weak match alone cannot extend an exemption. Require optical
                # continuity and either a matching reference or a stable embedding.
                linked = (
                    row[person] >= max(0.16, self.threshold - 0.44)
                    and score - row[person] < 0.08
                    and (
                        similarity >= 0.56
                        or row[person] >= max(0.32, self.threshold - 0.28)
                    )
                    and continuous_motion(previous_patch, patch)
                )
                if regular or linked:
                    self.history[key] = (person, hits, age + 1, feature, det[i], patch)
                    result[-1] = True
        return result
