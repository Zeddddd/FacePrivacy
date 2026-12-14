import os
import sys
import threading
from pathlib import Path

from PySide6.QtCore import QSize, Qt, QThread, Signal
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


ASSETS = Path(__file__).resolve().parents[1] / "assets"


class Job(QThread):
    device = Signal(str)
    report = Signal(int, int, float, int, int)

    def run(self):
        try:
            from processor import process

            self.result = process(
                *self.paths,
                self.stop.is_set,
                self.report.emit,
                self.device.emit,
                self.threshold,
                self.tracking,
                self.body,
                self.zones,
            )
        except Exception as e:
            self.result = str(e) or type(e).__name__


class References(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("refs")
        self.setAcceptDrops(True)
        self.setMinimumSize(290, 178)
        self.paths = []
        self.people = []
        self.next_id = 1
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        self.empty = QPushButton(
            "＋  拖入多张参考照或点击选择\n\n每张照片只含一张清晰人脸"
        )
        self.empty.setStyleSheet("background:transparent;color:#08796e")
        self.empty.setCursor(Qt.PointingHandCursor)
        self.empty.clicked.connect(self.choose)
        layout.addWidget(self.empty, 1)
        self.items = QListWidget()
        self.items.setAcceptDrops(False)
        self.items.viewport().setAcceptDrops(False)
        self.items.setIconSize(QSize(42, 42))
        self.items.setStyleSheet(
            "QListWidget{background:white;border:0} QListWidget::item{padding:3px} QListWidget::item:selected{background:#d9f3ee;color:#124e47}"
        )
        self.items.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.items.setTextElideMode(Qt.ElideMiddle)
        self.items.setMinimumHeight(90)
        layout.addWidget(self.items, 1)
        self.tools = QWidget()
        self.tools.setStyleSheet(
            "QWidget{background:white} QPushButton{color:#08796e;padding:6px} QPushButton:hover{background:#edf7f6}"
        )
        row = QHBoxLayout(self.tools)
        row.setContentsMargins(0, 0, 0, 0)
        self.count = QLabel()
        row.addWidget(self.count, 1)
        self.add = QPushButton("新增人物")
        self.angle = QPushButton("补充角度")
        self.angle.setToolTip(
            "选中一张照片，为同一人物添加侧脸或低头照，也可按住 Shift 拖入"
        )
        self.angle.clicked.connect(self.add_angle)
        self.remove = QPushButton("移除")
        self.add.clicked.connect(self.choose)
        self.remove.clicked.connect(self.delete)
        row.addWidget(self.add)
        row.addWidget(self.angle)
        row.addWidget(self.remove)
        layout.addWidget(self.tools)
        self.refresh()

    def refresh(self):
        self.count.setText(f"{len(set(self.people))} 人 · {len(self.paths)} 张")
        self.empty.setVisible(not self.paths)
        self.items.setVisible(bool(self.paths))
        self.tools.setVisible(bool(self.paths))

    def delete(self):
        i = self.items.currentRow()
        if i < 0:
            return
        self.paths.pop(i)
        self.people.pop(i)
        self.items.takeItem(i)
        if self.paths:
            self.items.setCurrentRow(min(i, len(self.paths) - 1))
        self.refresh()
        self.window().ready()

    def groups(self):
        grouped = {}
        for person, path in zip(self.people, self.paths, strict=True):
            grouped.setdefault(person, []).append(path)
        return tuple(tuple(g) for g in grouped.values())

    def add_angle(self):
        i = self.items.currentRow()
        if i < 0:
            return
        who = self.people[i]
        files = QFileDialog.getOpenFileNames(
            self,
            f"为人物 {who} 补充角度（可多选）",
            "",
            "照片 (*.jpg *.jpeg *.png *.bmp *.webp)",
        )[0]
        if files:
            self.load(map(Path, files), who)

    def choose(self):
        paths = QFileDialog.getOpenFileNames(
            self,
            "添加单人参考照（可多选）",
            "",
            "照片 (*.jpg *.jpeg *.png *.bmp *.webp)",
        )[0]
        if paths:
            self.load(map(Path, paths))

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        i = self.items.currentRow()
        who = self.people[i] if i >= 0 and e.modifiers() & Qt.ShiftModifier else None
        self.load((Path(u.toLocalFile()) for u in e.mimeData().urls()), who)
        e.acceptProposedAction()

    def load(self, paths, who=None):
        invalid = []
        for path in paths:
            path = path.resolve()
            if path in self.paths:
                continue
            pix = QPixmap(str(path)) if path.is_file() else QPixmap()
            if pix.isNull():
                invalid.append(path.name)
                continue
            item = QListWidgetItem(
                QIcon(pix.scaled(90, 90, Qt.KeepAspectRatio, Qt.SmoothTransformation)),
                path.name,
            )
            person = self.next_id if who is None else who
            if who is None:
                self.next_id += 1
            self.people.append(person)
            item.setText(f"人物 {person}   ·   {path.name}")
            item.setToolTip(f"人物 {person}  {path}")
            self.paths.append(path)
            self.items.addItem(item)
            self.items.setCurrentItem(item)
        self.refresh()
        self.window().ready()
        if invalid:
            QMessageBox.warning(self, "未添加以下文件", "、".join(invalid))


class Drop(QPushButton):
    def __init__(self, image):
        super().__init__()
        self.image = image
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.ext = "jpg jpeg png bmp webp" if image else "mp4 mov mkv avi m4v webm"
        self.path = None
        self.setAcceptDrops(True)
        self.setObjectName("drop")
        self.setMinimumSize(290, 178)
        self.setCursor(Qt.PointingHandCursor)
        self.clicked.connect(self.choose)
        self.box = QVBoxLayout(self)
        self.pic = QLabel("＋")
        self.name = QLabel("拖入参考照或点击选择" if image else "拖入视频或点击选择")
        self.note = QLabel("只含一张清晰正脸" if image else "MP4、MOV、MKV 等")
        self.note.setObjectName("note")
        self.box.setSpacing(6)
        self.box.addStretch()
        for l in (self.pic, self.name, self.note):
            l.setAlignment(Qt.AlignCenter)
            l.setAttribute(Qt.WA_TransparentForMouseEvents)
            self.box.addWidget(l)
        self.box.addStretch()
        self.pic.setStyleSheet("font-size:30px;color:#087e72")

    def choose(self):
        file = QFileDialog.getOpenFileName(
            self,
            "选择文件",
            "",
            "支持的文件 (" + " ".join("*." + x for x in self.ext.split()) + ")",
        )[0]
        if file:
            self.load(Path(file))

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        urls = e.mimeData().urls()
        if len(urls) != 1:
            return QMessageBox.warning(self, "文件数量", "每次请拖入一个文件")
        self.load(Path(urls[0].toLocalFile()))
        e.acceptProposedAction()

    def load(self, path):
        if not path.is_file() or path.suffix.lower()[1:] not in self.ext.split():
            QMessageBox.warning(
                self,
                "格式不支持",
                "请选择" + ("参考照片" if self.image else "视频文件"),
            )
            return
        if self.image:
            pix = QPixmap(str(path))
        else:
            import cv2

            cap = cv2.VideoCapture(str(path))
            ok, f = cap.read()
            cap.release()
            pix = (
                QPixmap.fromImage(
                    QImage(
                        f.data,
                        f.shape[1],
                        f.shape[0],
                        f.strides[0],
                        QImage.Format_BGR888,
                    )
                )
                if ok
                else QPixmap()
            )
        if pix.isNull():
            QMessageBox.warning(self, "无法预览", "请检查文件是否损坏或更换格式")
            return
        self.pic.setPixmap(
            pix.scaled(210, 90, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        )
        if self.path != path:
            window = self.window()
            window.zones = ()
            for i in reversed(range(len(window.a.paths))):
                if not isinstance(window.a.paths[i], Path):
                    window.a.items.setCurrentRow(i)
                    window.a.delete()
        self.path = path
        self.setToolTip(str(path))
        self.name.setText(self.fontMetrics().elidedText(path.name, Qt.ElideMiddle, 240))
        self.note.setText("点击或拖入文件更换")
        self.window().ready()


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FacePrivacy  ·  本地视频人脸打码")
        self.resize(840, 690)
        self.zones = ()
        self.job = None
        v = QVBoxLayout(self)
        v.setContentsMargins(32, 26, 32, 28)
        v.setSpacing(13)

        def row():
            h = QHBoxLayout()
            h.setSpacing(18)
            v.addLayout(h)
            return h

        top = row()
        logo = QSvgWidget(str(ASSETS / "logo.svg"))
        logo.setFixedSize(240, 48)
        logo.setAccessibleName("FacePrivacy")
        top.addWidget(logo)
        title = QLabel("视频人脸打码")
        title.setStyleSheet("font-size:16px;font-weight:600;color:#536b80")
        top.addWidget(title)
        top.addStretch()
        self.badge = badge = QLabel("本地处理  ·  GPU 优先")
        badge.setStyleSheet("color:#06776b;font-weight:600")
        top.addWidget(badge)
        v.addWidget(
            QLabel(
                "拖入单人照，每张新增一人。选中人物后，点「补充角度」或按住 Shift 拖入同一人的照片。"
            )
        )
        v.addSpacing(3)
        cols = row()
        self.a, self.b = References(), Drop(False)
        for label, card in [
            ("01   保留清晰的人物", self.a),
            ("02   待处理视频", self.b),
        ]:
            c = QVBoxLayout()
            c.setSpacing(9)
            cols.addLayout(c, 1)
            t = QLabel(label)
            t.setStyleSheet("font-weight:600")
            c.addWidget(t)
            c.addWidget(card, 1)
        controls = row()
        self.track = QCheckBox("连续身份追踪 · 侧脸增强")
        self.track.setChecked(True)
        self.track.setToolTip(
            "短暂侧脸或低头时，脸部细节连续匹配可延续至 2 秒。取消勾选后逐帧独立判断。"
        )
        controls.addWidget(self.track)
        controls.addStretch()
        controls.addWidget(QLabel("识别阈值"))
        self.threshold = QDoubleSpinBox()
        self.threshold.setRange(0.4, 0.85)
        self.threshold.setSingleStep(0.01)
        self.threshold.setValue(0.60)
        self.threshold.setStyleSheet(
            "background:white;border:1px solid #aac0cf;border-radius:5px;padding:6px;min-width:76px"
        )
        controls.addWidget(self.threshold)
        note = QLabel("越高越严格，调低可能让其他人露脸")
        note.setObjectName("note")
        controls.addWidget(note)
        extra = row()
        self.body = QCheckBox("人体追踪辅助")
        self.body.setChecked(True)
        self.body.setToolTip("先确认人脸，再结合人体轨迹与服装变化辅助短时跟踪。")
        self.track.toggled.connect(self.body.setEnabled)
        extra.addWidget(self.body)
        self.capture = QPushButton("从视频补充")
        self.capture.clicked.connect(self.pick_face)
        self.capture.setEnabled(False)
        extra.addWidget(self.capture)
        extra.addStretch()
        self.status = QLabel("可框选固定区域，全程打码")
        self.status.setObjectName("note")
        extra.addWidget(self.status)
        self.zonebtn = QPushButton("设置保护区")
        self.zonebtn.setEnabled(False)
        self.zonebtn.clicked.connect(self.edit_zones)
        extra.addWidget(self.zonebtn)
        line = row()
        self.state = QLabel("等待选择文件")
        self.percent = QLabel("0%")
        line.addWidget(self.state, 1)
        line.addWidget(self.percent)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        v.addWidget(self.bar)
        self.info = QLabel("输出到原视频目录，保留原声。分享前请检查是否漏码。")
        self.info.setWordWrap(True)
        self.info.setObjectName("note")
        v.addWidget(self.info)
        actions = row()
        self.folder = QPushButton("打开输出目录")
        self.folder.clicked.connect(lambda: os.startfile(self.b.path.parent))
        self.folder.setEnabled(False)
        actions.addWidget(self.folder)
        actions.addStretch()
        self.go = QPushButton("开始处理")
        self.go.setObjectName("go")
        self.go.setEnabled(False)
        self.go.clicked.connect(self.toggle)
        actions.addWidget(self.go)

    def pick_face(self):
        from regions import Editor

        i = self.a.items.currentRow()
        if i < 0:
            return
        person = self.a.people[i]
        try:
            dialog = Editor(self, self.b.path, [], person)
        except ValueError as error:
            QMessageBox.warning(self, "无法预览", str(error))
            return
        if dialog.exec() and dialog.selected is not None:
            n = dialog.slider.value()
            item = QListWidgetItem(
                QIcon(dialog.thumb), f"人物 {person}   ·   视频 {n / dialog.fps:.2f} 秒"
            )
            item.setToolTip(str(self.b.path))
            self.a.paths.append(dialog.selected)
            self.a.people.append(person)
            self.a.items.addItem(item)
            self.a.items.setCurrentItem(item)
            self.a.refresh()
            self.ready()
        dialog.deleteLater()

    def edit_zones(self):
        from regions import Editor

        try:
            dialog = Editor(self, self.b.path, self.zones)
        except ValueError as error:
            QMessageBox.warning(self, "无法预览", str(error))
            return
        if dialog.exec():
            self.zones = tuple(dialog.canvas.regions)
            self.ready()
        dialog.deleteLater()

    def ready(self):
        self.capture.setEnabled(bool(self.b.path and self.a.paths))
        self.zonebtn.setEnabled(bool(self.b.path))
        self.status.setText(
            f"{len(self.zones)} 个固定区域全程打码，优先于免打码"
            if self.zones
            else "可框选固定区域，全程打码"
        )
        self.go.setEnabled(bool(self.a.paths and self.b.path))
        self.folder.setEnabled(bool(self.b.path))
        self.state.setText("准备就绪" if self.go.isEnabled() else "等待选择文件")
        self.bar.setValue(0)
        self.percent.setText("0%")
        self.info.setText(
            "保存到原视频目录，文件名末尾添加“_打码”。分享前请检查是否漏码。"
        )

    def toggle(self):
        if self.job:
            self.job.stop.set()
            self.go.setEnabled(False)
            self.state.setText("正在停止并保存，请稍候…")
            return
        self.ready()
        self.job = Job(self)
        self.job.paths = (self.a.groups(), self.b.path)
        self.job.threshold = self.threshold.value()
        self.job.tracking = self.track.isChecked()
        self.job.body = self.body.isChecked() and self.job.tracking
        self.job.zones = self.zones
        self.capture.setEnabled(False)
        self.body.setEnabled(False)
        self.zonebtn.setEnabled(False)
        self.track.setEnabled(False)
        self.threshold.setEnabled(False)
        self.job.stop = threading.Event()
        self.job.device.connect(self.badge.setText)
        self.job.report.connect(self.updateProgress)
        self.job.finished.connect(self.done)
        self.a.setEnabled(False)
        self.b.setEnabled(False)
        self.state.setText("正在载入模型和参考照…")
        self.go.setText("停止并保存")
        self.job.start()

    def updateProgress(self, n, total, speed, masked, kept):
        if not self.job or self.job.stop.is_set():
            return
        p = min(100, int(n * 100 / total)) if total else 0
        self.bar.setValue(p)
        self.percent.setText(f"{p}%" if total else "—")
        seconds = max(0, int((total - n) / speed))
        eta = f"预计剩余 {seconds // 60} 分 {seconds % 60:02} 秒" if total else ""
        self.state.setText(f"已处理 {n} 帧    ·    {speed:.1f} 帧/秒    ·    {eta}")
        self.info.setText(
            f"累计打码 {masked} 人次，保留 {kept} 人次。停止后会保存已处理的片段。"
        )

    def done(self):
        result = self.job.result
        self.job.deleteLater()
        self.job = None
        for w in (self.a, self.b, self.go, self.track, self.threshold):
            w.setEnabled(True)
        self.body.setEnabled(self.track.isChecked())
        self.capture.setEnabled(True)
        self.zonebtn.setEnabled(True)
        self.go.setText("开始处理")
        if isinstance(result, str):
            self.state.setText("未完成")
            self.info.setText(result)
            return
        file, part, masked = result
        self.state.setText("已保存部分视频" if part else "处理完成")
        if not part:
            self.bar.setValue(100)
            self.percent.setText("100%")
        self.info.setText(
            file.name
            + (
                "  ·  分享前请检查是否漏码。"
                if masked or self.zones
                else "  ·  注意！未添加马赛克，请核对所有露脸人物。"
            )
        )

    def closeEvent(self, e):
        if self.job:
            e.ignore()
            if (
                not self.job.stop.is_set()
                and QMessageBox.question(
                    self, "正在处理", "停止并保存当前片段？保存完成后可关闭窗口。"
                )
                == QMessageBox.Yes
            ):
                self.toggle()
        else:
            e.accept()


def create():
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("FacePrivacy.Desktop")
    app = QApplication(sys.argv)
    app.setApplicationName("FacePrivacy")
    app.setWindowIcon(QIcon(str(ASSETS / "FacePrivacy.ico")))
    app.setStyle("Fusion")
    app.setStyleSheet("""
    QWidget{background:#f4f7fa;color:#162e42;font:14px "Microsoft YaHei UI"}
    QLabel{background:transparent}
    #note{font-size:13px;color:#536b80}
    QPushButton{padding:11px 20px;border-radius:8px;background:#e3eaf0;font-weight:600}
    QPushButton:hover{background:#d5e4ed}
    QPushButton:disabled{color:#788d9d}
    #go{background:#08796e;color:white;min-width:119px}
    #go:hover{background:#006059}
    #go:disabled{background:#a0b6bb}
    #refs,#drop{padding:0;background:white;border:1px dashed #93aabe;border-radius:12px}
    #drop:hover{background:#eefbf7;border-color:#008273}
    QProgressBar{border:0;border-radius:4px;background:#dfe7ed}
    QProgressBar::chunk{background:#078679;border-radius:4px}
    """)
    return app


if __name__ == "__main__":
    app = create()
    win = Window()
    win.show()
    sys.exit(app.exec())
