"""First-run checks for the self-contained Windows CPU build."""

import os
import subprocess
import sys
import tempfile
import traceback
import zipfile
from pathlib import Path

import model_manager as mm

WHEEL = "imageio_ffmpeg-0.6.0-py3-none-win_amd64.whl"
URL = (
    "https://files.pythonhosted.org/packages/2c/c6/fa760e12a2483469e2bf5058c5faff664acf66cadb4df2ad6205b016a73d/"
    + WHEEL
)
WHEEL_HASH = "02fa47c83703c37df6bfe4896aab339013f62bf02c5ebf2dce6da56af04ffc0a"
EXE_HASH = "2ce797a0f88d7f067180338fb227f7b1928ea727bd9a4d7a1d022f7c52af71a3"


def ensure_encoder():
    path = mm.CACHE / "ffmpeg.exe"
    if not mm.valid(path, EXE_HASH):
        wheel = mm.download(WHEEL, URL, WHEEL_HASH)
        with tempfile.TemporaryDirectory(dir=mm.CACHE) as tmp:
            binary = Path(tmp) / "ffmpeg.exe"
            with zipfile.ZipFile(wheel) as archive:
                binary.write_bytes(
                    archive.read("imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe")
                )
            if not mm.valid(binary, EXE_HASH):
                raise ValueError("FFmpeg SHA-256 mismatch")
            binary.replace(path)
    os.environ["FACEPRIVACY_FFMPEG"] = str(path)
    return path


def prepare(progress):
    for n, name in enumerate(mm.FILES, 1):
        progress(f"{n}/4  {name}")
        mm.ensure(name)
    progress("4/4  FFmpeg")
    ensure_encoder()


def self_test():
    import body_tracks
    import gui
    import processor
    import regions  # noqa: F401

    app = gui.create()
    window = gui.Window()
    assert not window.windowIcon().isNull()
    assert window.findChild(gui.QSvgWidget).renderer().isValid()
    assert processor.models()[2] == "CPU"
    assert body_tracks.detector()[2] == 416
    subprocess.run(
        [os.environ["FACEPRIVACY_FFMPEG"], "-version"],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    window.close()
    app.quit()


def launch():
    from PySide6.QtCore import QThread, Signal
    from PySide6.QtWidgets import QMessageBox, QProgressDialog

    import gui

    app = gui.create()
    app.setQuitOnLastWindowClosed(False)

    class Setup(QThread):
        status = Signal(str)
        error = None

        def run(self):
            try:
                prepare(self.status.emit)
            except Exception as exc:
                self.error = str(exc)

    while True:
        dialog = QProgressDialog("Checking files / 正在校验文件", "Cancel / 取消", 0, 0)
        dialog.setWindowTitle("FacePrivacy")
        dialog.setMinimumWidth(460)
        job = Setup()
        job.status.connect(
            lambda line: dialog.setLabelText(
                "Preparing local files / 准备本地文件\n" + line
            )
        )
        job.finished.connect(dialog.accept)
        dialog.setCancelButton(None)
        job.start()
        dialog.exec()
        job.wait()
        if not job.error:
            break
        if (
            QMessageBox.warning(
                None,
                "FacePrivacy",
                "Check your connection and folder permissions.\n请检查网络与目录写入权限。\n"
                + job.error,
                QMessageBox.Retry | QMessageBox.Close,
            )
            != QMessageBox.Retry
        ):
            return 1
    app.setQuitOnLastWindowClosed(True)
    win = gui.Window()
    win.show()
    return app.exec()


if __name__ == "__main__":
    test = "--self-test" in sys.argv
    try:
        if test:
            prepare(print)
            self_test()
        else:
            sys.exit(launch())
    except Exception:
        if not test:
            import ctypes

            ctypes.windll.user32.MessageBoxW(
                None, traceback.format_exc()[-1500:], "FacePrivacy", 16
            )
        raise
