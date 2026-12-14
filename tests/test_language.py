"""Check locale switching with temporary preferences and no user media."""

import sys
import tempfile
import unittest
from pathlib import Path
from string import Formatter
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import gui
import language
from PySide6.QtCore import QSettings


class LanguageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = gui.QApplication.instance() or gui.create()

    def test_placeholder_consistency(self):
        def fields(pattern):
            return [
                (field, spec)
                for _, field, spec, _ in Formatter().parse(pattern)
                if field is not None
            ]

        for source, target in language.EN.items():
            self.assertEqual(fields(source), fields(target), source)

    def test_switch_during_job_and_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            prefs = QSettings(str(Path(tmp) / "test.ini"), QSettings.IniFormat)
            with patch.object(gui, "QSettings", return_value=prefs):
                w = gui.Window()
                self.assertEqual(w.go.text(), "开始处理")
                w.zones = ((0, 0, 0.3, 0.4),)
                w.ready()
                w.job = SimpleNamespace(stop=Event())
                w.updateProgress(30, 100, 10, 2, 4)
                w.locale_box.setCurrentIndex(1)
                self.assertIn("30 frames", w.state.text())
                self.assertEqual(w.bar.value(), 30)
                self.assertIn("Active zones: 1", w.status.text())
                w.job = None
                w.close()
                w = gui.Window()
                self.assertEqual(w.go.text(), "Start processing")
                w.locale_box.setCurrentIndex(0)
                self.assertEqual(w.go.text(), "开始处理")
                w.close()

    def test_job_finished_during_confirmation(self):
        from PySide6.QtGui import QCloseEvent

        w = gui.Window()
        w.job = SimpleNamespace(stop=Event())

        def complete(*args):
            w.job = None
            return gui.QMessageBox.Yes

        with (
            patch.object(gui.QMessageBox, "question", side_effect=complete),
            patch.object(w, "toggle") as toggle,
        ):
            w.closeEvent(QCloseEvent())
            toggle.assert_not_called()
        w.close()

    def test_unreadable_frame_blocks_selection(self):
        from unittest.mock import Mock

        import regions

        editor = SimpleNamespace(
            canvas=Mock(), time=Mock(), cap=Mock(), frame=object(), fps=25
        )
        editor.cap.read.return_value = (False, None)
        regions.Editor.seek(editor, 5)
        self.assertIsNone(editor.frame)
        editor.canvas.setEnabled.assert_called_with(False)
        regions.Editor.pick(editor, None)

    def test_zones_only_and_dynamic_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            prefs = QSettings(str(Path(tmp) / "prefs.ini"), QSettings.IniFormat)
            with patch.object(gui, "QSettings", return_value=prefs):
                w = gui.Window()
                w.zones = ((0, 0, 0.3, 0.4),)
                w.show_saved(Path("clip.mp4"), False, 0)
                self.assertIn("仅固定区域", w.info.text())
                w.failure = language.UserError("{} 无法读取", "photo.png")
                w.locale_box.setCurrentIndex(1)
                self.assertEqual(w.info.text(), "Cannot read photo.png")
                w.locale_box.setCurrentIndex(0)
                w.close()
