from language import t as msg

"""Draw fixed privacy rectangles in the source video's coordinate system."""

import cv2
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)


class Canvas(QWidget):
    def __init__(self, regions):
        super().__init__()
        self.regions = list(regions)
        self.anchor = self.cursor_pos = None
        self.setCursor(Qt.CrossCursor)
        self.setMouseTracking(True)

    def set_frame(self, frame):
        h, w = frame.shape[:2]
        view = QApplication.primaryScreen().availableGeometry()
        ratio = min(960 / w, view.width() * 0.84 / w, view.height() * 0.62 / h)
        self.setFixedSize(round(w * ratio), round(h * ratio))
        image = QImage(frame.data, w, h, frame.strides[0], QImage.Format_BGR888)
        self.pic = QPixmap.fromImage(image).scaled(
            self.size(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation
        )
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.drawPixmap(0, 0, self.pic)
        p.setPen(QPen(QColor("#ffb040"), 2))
        p.setBrush(QColor(237, 118, 15, 82))
        for x, y, a, b in self.regions:
            p.drawRect(
                QRectF(
                    x * self.width(),
                    y * self.height(),
                    (a - x) * self.width(),
                    (b - y) * self.height(),
                )
            )
        if self.anchor is not None:
            p.drawRect(QRectF(self.anchor, self.cursor_pos).normalized())
        p.end()

    def mousePressEvent(self, e):
        if e.button() != Qt.LeftButton:
            return
        if hasattr(self, "pick"):
            self.pick(e.position())
            return
        self.anchor = self.cursor_pos = e.position()

    def mouseMoveEvent(self, e):
        if self.anchor is not None:
            self.cursor_pos = e.position()
            self.update()

    def mouseReleaseEvent(self, e):
        if self.anchor is None:
            return
        rect = (
            QRectF(self.anchor, e.position())
            .normalized()
            .intersected(QRectF(self.rect()))
        )
        if rect.width() >= 4 and rect.height() >= 4:
            self.regions.append(
                (
                    rect.left() / self.width(),
                    rect.top() / self.height(),
                    rect.right() / self.width(),
                    rect.bottom() / self.height(),
                )
            )
        self.anchor = None
        self.update()


class Editor(QDialog):
    def __init__(self, parent, path, regions, person=None):
        super().__init__(parent)
        self.selected = None
        if person:
            self.setWindowTitle(msg("人物 {} · 从视频补充", person))
        else:
            self.setWindowTitle(msg("固定保护区"))
        self.cap = cv2.VideoCapture(str(path))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        self.canvas = Canvas(regions)
        v = QVBoxLayout(self)
        if person:
            self.canvas.pick = self.pick
            v.addWidget(
                QLabel(
                    msg(
                        "拖动时间轴，点击同一人的脸，再核对左下角预览。方向键可逐帧微调。"
                    )
                )
            )
        else:
            v.addWidget(
                QLabel(
                    msg(
                        "拖出矩形，可画多个。橙色区域全程打码，包括进入区域的免打码人物。"
                    )
                )
            )
        v.addWidget(self.canvas, 0, Qt.AlignCenter)
        line = QHBoxLayout()
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, max(0, int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)) - 1))
        self.slider.setTracking(False)
        self.time = QLabel()
        self.slider.valueChanged.connect(self.seek)
        line.addWidget(self.slider)
        line.addWidget(self.time)
        v.addLayout(line)
        actions = QHBoxLayout()
        v.addLayout(actions)
        if person:
            self.preview = QLabel(msg("等待选取人脸"))
            self.preview.setFixedHeight(64)
            actions.addWidget(self.preview)
            actions.addStretch()
            cancel = QPushButton(msg("取消"))
            cancel.clicked.connect(self.reject)
            actions.addWidget(cancel)
            self.confirm = QPushButton(msg("添加到人物 {}", person))
            self.confirm.setObjectName("go")
            self.confirm.setEnabled(False)
            self.confirm.clicked.connect(self.accept)
            actions.addWidget(self.confirm)
        for label, func in (
            []
            if person
            else [
                (msg("撤销上一个"), self.undo),
                (msg("清空"), self.clear),
                (msg("取消"), self.reject),
                (msg("应用保护区"), self.accept),
            ]
        ):
            if label == msg("取消"):
                actions.addStretch()
            b = QPushButton(label)
            if label == msg("应用保护区"):
                b.setObjectName("go")
            b.clicked.connect(func)
            actions.addWidget(b)
        self.finished.connect(lambda _: self.cap.release())
        self.seek(0)

    def pick(self, pos):
        if self.frame is None:
            return
        from processor import VideoFace

        h, w = self.frame.shape[:2]
        self.confirm.setEnabled(False)
        self.selected = None
        try:
            face = VideoFace(
                self.frame,
                pos.x() * w / self.canvas.width(),
                pos.y() * h / self.canvas.height(),
            )
        except Exception as exc:
            self.preview.setWordWrap(True)
            self.preview.setText(str(exc))
            self.canvas.regions = []
            self.canvas.update()
            return
        crop = face.preview
        image = QImage(
            crop.data,
            crop.shape[1],
            crop.shape[0],
            crop.strides[0],
            QImage.Format_BGR888,
        )
        self.thumb = QPixmap.fromImage(image).scaled(
            80, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self.preview.setPixmap(self.thumb)
        self.selected = face
        self.confirm.setEnabled(True)

    def seek(self, n):
        if hasattr(self, "confirm"):
            self.selected = None
            self.confirm.setEnabled(False)
            self.preview.setText(msg("等待选取人脸"))
        self.frame = None
        self.canvas.setEnabled(False)
        sought = self.cap.set(cv2.CAP_PROP_POS_FRAMES, n)
        ok, f = (
            self.cap.read()
            if sought or n == 0 and not hasattr(self.canvas, "pic")
            else (False, None)
        )
        if not ok:
            self.time.setText(msg("读取失败"))
            if not hasattr(self.canvas, "pic"):
                self.cap.release()
                raise ValueError(msg("无法打开视频"))
            return
        self.canvas.setEnabled(True)
        self.frame = f
        self.canvas.set_frame(f)
        self.time.setText(f"{int(n / self.fps) // 60:02}:{int(n / self.fps) % 60:02}")

    def undo(self):
        if self.canvas.regions:
            self.canvas.regions.pop()
        self.canvas.update()

    def clear(self):
        self.canvas.regions.clear()
        self.canvas.update()
