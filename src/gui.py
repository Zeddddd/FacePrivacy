import os
import sys
import threading
from pathlib import Path

import language
from language import t as msg
from PySide6.QtCore import (
    QLibraryInfo,
    QSettings,
    QSize,
    Qt,
    QThread,
    QTranslator,
    Signal,
)
from PySide6.QtGui import QIcon, QImage, QPixmap
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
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
        except language.UserError as e:
            self.result = language.UserError(*e.args)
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
            msg("＋  拖入多张参考照或点击选择\n\n每张照片只含一张清晰人脸")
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
        self.add = QPushButton(msg("新增人物"))
        self.angle = QPushButton(msg("补充角度"))
        self.angle.setToolTip(
            msg("选中一张照片，为同一人物添加侧脸或低头照，也可按住 Shift 拖入")
        )
        self.angle.clicked.connect(self.add_angle)
        self.remove = QPushButton(msg("移除"))
        self.add.clicked.connect(self.choose)
        self.remove.clicked.connect(self.delete)
        row.addWidget(self.add)
        row.addWidget(self.angle)
        row.addWidget(self.remove)
        layout.addWidget(self.tools)
        self.refresh()

    def refresh(self):
        self.count.setText(msg("{} 人 · {} 张", len(set(self.people)), len(self.paths)))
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
            msg("为人物 {} 补充角度（可多选）", who),
            "",
            msg("照片 (*.jpg *.jpeg *.png *.bmp *.webp)"),
        )[0]
        if files:
            self.load(map(Path, files), who)

    def choose(self):
        paths = QFileDialog.getOpenFileNames(
            self,
            msg("添加单人参考照（可多选）"),
            "",
            msg("照片 (*.jpg *.jpeg *.png *.bmp *.webp)"),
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
            item.setText(msg("人物 {}   ·   {}", person, path.name))
            item.setToolTip(msg("人物 {}  {}", person, path))
            self.paths.append(path)
            self.items.addItem(item)
            self.items.setCurrentItem(item)
        self.refresh()
        self.window().ready()
        if invalid:
            QMessageBox.warning(self, msg("未添加以下文件"), "、".join(invalid))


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
        self.name = QLabel(
            msg("拖入参考照或点击选择") if image else msg("拖入视频或点击选择")
        )
        self.note = QLabel(
            msg("只含一张清晰正脸") if image else msg("MP4、MOV、MKV 等")
        )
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
            msg("选择文件"),
            "",
            msg("支持的文件 (") + " ".join("*." + x for x in self.ext.split()) + ")",
        )[0]
        if file:
            self.load(Path(file))

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        urls = e.mimeData().urls()
        if len(urls) != 1:
            return QMessageBox.warning(self, msg("文件数量"), msg("每次请拖入一个文件"))
        self.load(Path(urls[0].toLocalFile()))
        e.acceptProposedAction()

    def load(self, path):
        if not path.is_file() or path.suffix.lower()[1:] not in self.ext.split():
            QMessageBox.warning(
                self,
                msg("格式不支持"),
                msg("请选择") + (msg("参考照片") if self.image else msg("视频文件")),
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
            QMessageBox.warning(
                self, msg("无法预览"), msg("请检查文件是否损坏或更换格式")
            )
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
        self.note.setText(msg("点击或拖入文件更换"))
        self.window().ready()


class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.preferences = QSettings("FacePrivacy", "Desktop")
        language.current = self.preferences.value("language", "zh_CN")
        if language.current not in ("zh_CN", "en"):
            language.current = "zh_CN"
        self.last_report = None
        self.saved = None
        self.failure = None
        self.setWindowTitle(msg("FacePrivacy  ·  本地视频人脸打码"))
        self.resize(920, 690)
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
        title = QLabel(msg("视频人脸打码"))
        title.setStyleSheet("font-size:16px;font-weight:600;color:#536b80")
        top.addWidget(title)
        top.addStretch()
        self.badge = badge = QLabel(msg("本地处理  ·  GPU 优先"))
        badge.setStyleSheet("color:#06776b;font-weight:600")
        top.addWidget(badge)
        self.locale_box = QComboBox()
        self.locale_box.setAccessibleName("Language / 语言")
        self.locale_box.addItem("简体中文", "zh_CN")
        self.locale_box.addItem("English", "en")
        self.locale_box.setCurrentIndex(self.locale_box.findData(language.current))
        self.locale_box.setStyleSheet(
            "QComboBox {background:white; border:1px solid #aac0cf; border-radius:6px; padding:6px 10px; min-width:96px}"
        )
        top.addWidget(self.locale_box)
        v.addWidget(
            QLabel(
                msg(
                    "拖入单人照，每张新增一人。选中人物后，点「补充角度」或按住 Shift 拖入同一人的照片。"
                )
            )
        )
        v.addSpacing(3)
        cols = row()
        self.a, self.b = References(), Drop(False)
        for label, card in [
            (msg("01   保留清晰的人物"), self.a),
            (msg("02   待处理视频"), self.b),
        ]:
            c = QVBoxLayout()
            c.setSpacing(9)
            cols.addLayout(c, 1)
            t = QLabel(label)
            t.setStyleSheet("font-weight:600")
            c.addWidget(t)
            c.addWidget(card, 1)
        controls = row()
        self.track = QCheckBox(msg("连续身份追踪 · 侧脸增强"))
        self.track.setChecked(True)
        self.track.setToolTip(
            msg(
                "短暂侧脸或低头时，脸部细节连续匹配可延续至 2 秒。取消勾选后逐帧独立判断。"
            )
        )
        controls.addWidget(self.track)
        controls.addStretch()
        controls.addWidget(QLabel(msg("识别阈值")))
        self.threshold = QDoubleSpinBox()
        self.threshold.setRange(0.4, 0.85)
        self.threshold.setSingleStep(0.01)
        self.threshold.setValue(0.60)
        self.threshold.setStyleSheet(
            "background:white;border:1px solid #aac0cf;border-radius:5px;padding:6px;min-width:76px"
        )
        controls.addWidget(self.threshold)
        note = QLabel(msg("越高越严格，调低可能让其他人露脸"))
        note.setObjectName("note")
        controls.addWidget(note)
        extra = row()
        self.body = QCheckBox(msg("人体追踪辅助"))
        self.body.setChecked(True)
        self.body.setToolTip(msg("先确认人脸，再结合人体轨迹与服装变化辅助短时跟踪。"))
        self.track.toggled.connect(self.body.setEnabled)
        extra.addWidget(self.body)
        self.capture = QPushButton(msg("从视频补充"))
        self.capture.clicked.connect(self.pick_face)
        self.capture.setEnabled(False)
        extra.addWidget(self.capture)
        extra.addStretch()
        self.status = QLabel(msg("可框选固定区域，全程打码"))
        self.status.setObjectName("note")
        extra.addWidget(self.status)
        self.zonebtn = QPushButton(msg("设置保护区"))
        self.zonebtn.setEnabled(False)
        self.zonebtn.clicked.connect(self.edit_zones)
        extra.addWidget(self.zonebtn)
        line = row()
        self.state = QLabel(msg("等待选择文件"))
        self.percent = QLabel("0%")
        line.addWidget(self.state, 1)
        line.addWidget(self.percent)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        v.addWidget(self.bar)
        self.info = QLabel(msg("输出到原视频目录，保留原声。分享前请检查是否漏码。"))
        self.info.setWordWrap(True)
        self.info.setObjectName("note")
        v.addWidget(self.info)
        actions = row()
        self.folder = QPushButton(msg("打开输出目录"))
        self.folder.clicked.connect(lambda: os.startfile(self.b.path.parent))
        self.folder.setEnabled(False)
        actions.addWidget(self.folder)
        actions.addStretch()
        self.go = QPushButton(msg("开始处理"))
        self.go.setObjectName("go")
        self.go.setEnabled(False)
        self.go.clicked.connect(self.toggle)
        actions.addWidget(self.go)
        self.locale_box.currentIndexChanged.connect(self.change_language)
        self.set_dialog_language()

    def set_dialog_language(self):
        app = QApplication.instance()
        if hasattr(app, "base_translator"):
            app.removeTranslator(app.base_translator)
        app.base_translator = QTranslator(app)
        if language.current == "zh_CN" and app.base_translator.load(
            "qtbase_zh_CN", QLibraryInfo.path(QLibraryInfo.TranslationsPath)
        ):
            app.installTranslator(app.base_translator)

    def change_language(self):
        old = language.current
        language.current = self.locale_box.currentData()
        self.preferences.setValue("language", language.current)
        self.preferences.sync()
        self.set_dialog_language()
        translation = (
            language.EN if old == "zh_CN" else {v: k for k, v in language.EN.items()}
        )
        self.setWindowTitle(translation.get(self.windowTitle(), self.windowTitle()))
        # Only exact, known interface strings are translated. Never edit a file name.
        for w in self.findChildren(QWidget):
            if w is self.b.name and self.b.path:
                continue
            if (
                isinstance(w, (QLabel, QCheckBox, QPushButton))
                and w.text() in translation
            ):
                w.setText(translation[w.text()])
            if w.toolTip() in translation:
                w.setToolTip(translation[w.toolTip()])
        self.a.refresh()
        for i, (who, path) in enumerate(zip(self.a.people, self.a.paths, strict=True)):
            item = self.a.items.item(i)
            if isinstance(path, Path):
                item.setText(msg("人物 {}   ·   {}", who, path.name))
                item.setToolTip(msg("人物 {}  {}", who, path))
            else:
                item.setText(
                    msg("人物 {}   ·   视频 {:.2f} 秒", who, item.data(Qt.UserRole))
                )
        if self.zones:
            self.status.setText(
                msg("{} 个固定区域全程打码，优先于免打码", len(self.zones))
            )
        if self.job and self.last_report:
            self.updateProgress(*self.last_report)
        if self.failure is not None:
            self.info.setText(str(self.failure))
        if self.saved:
            self.show_saved(*self.saved)

    def pick_face(self):
        from regions import Editor

        i = self.a.items.currentRow()
        if i < 0:
            return
        person = self.a.people[i]
        try:
            dialog = Editor(self, self.b.path, [], person)
        except ValueError as error:
            QMessageBox.warning(self, msg("无法预览"), str(error))
            return
        if dialog.exec() and dialog.selected is not None:
            n = dialog.slider.value()
            item = QListWidgetItem(
                QIcon(dialog.thumb),
                msg("人物 {}   ·   视频 {:.2f} 秒", person, n / dialog.fps),
            )
            item.setData(Qt.UserRole, n / dialog.fps)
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
            QMessageBox.warning(self, msg("无法预览"), str(error))
            return
        if dialog.exec():
            self.zones = tuple(dialog.canvas.regions)
            self.ready()
        dialog.deleteLater()

    def ready(self):
        self.saved = None
        self.failure = None
        self.last_report = None
        self.capture.setEnabled(bool(self.b.path and self.a.paths))
        self.zonebtn.setEnabled(bool(self.b.path))
        self.status.setText(
            msg("{} 个固定区域全程打码，优先于免打码", len(self.zones))
            if self.zones
            else msg("可框选固定区域，全程打码")
        )
        self.go.setEnabled(bool(self.a.paths and self.b.path))
        self.folder.setEnabled(bool(self.b.path))
        self.state.setText(
            msg("准备就绪") if self.go.isEnabled() else msg("等待选择文件")
        )
        self.bar.setValue(0)
        self.percent.setText("0%")
        self.info.setText(
            msg("保存到原视频目录，文件名末尾添加“_打码”。分享前请检查是否漏码。")
        )

    def toggle(self):
        if self.job:
            self.job.stop.set()
            self.go.setEnabled(False)
            self.state.setText(msg("正在停止并保存，请稍候…"))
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
        self.state.setText(msg("正在载入模型和参考照…"))
        self.go.setText(msg("停止并保存"))
        self.job.start()

    def updateProgress(self, n, total, speed, masked, kept):
        if not self.job or self.job.stop.is_set():
            return
        self.last_report = (n, total, speed, masked, kept)
        p = min(100, int(n * 100 / total)) if total else 0
        self.bar.setValue(p)
        self.percent.setText(f"{p}%" if total else "—")
        seconds = max(0, int((total - n) / speed))
        eta = (
            msg("预计剩余 {} 分 {:02} 秒", seconds // 60, seconds % 60) if total else ""
        )
        self.state.setText(
            msg("已处理 {} 帧    ·    {:.1f} 帧/秒    ·    {}", n, speed, eta)
        )
        self.info.setText(
            msg(
                "累计打码 {} 人次，保留 {} 人次。停止后会保存已处理的片段。",
                masked,
                kept,
            )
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
        self.go.setText(msg("开始处理"))
        if isinstance(result, (str, language.UserError)):
            self.failure = result
            self.state.setText(msg("未完成"))
            self.info.setText(str(result))
            return
        self.saved = result
        self.show_saved(*result)

    def show_saved(self, file, part, masked):
        self.state.setText(msg("已保存部分视频") if part else msg("处理完成"))
        if not part:
            self.bar.setValue(100)
            self.percent.setText("100%")
        if self.zones and not masked:
            self.info.setText(
                file.name + msg("  ·  仅固定区域已打码，请检查区域外是否有人脸。")
            )
            return
        self.info.setText(
            file.name
            + (
                msg("  ·  分享前请检查是否漏码。")
                if masked or self.zones
                else msg("  ·  注意！未添加马赛克，请核对所有露脸人物。")
            )
        )

    def closeEvent(self, e):
        if self.job:
            e.ignore()
            pending = self.job
            if (
                not self.job.stop.is_set()
                and QMessageBox.question(
                    self,
                    msg("正在处理"),
                    msg("停止并保存当前片段？保存完成后可关闭窗口。"),
                )
                == QMessageBox.Yes
                and self.job is pending
                and not pending.stop.is_set()
            ):
                self.toggle()
        else:
            e.accept()


def create():
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "FacePrivacy.Desktop"
        )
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
