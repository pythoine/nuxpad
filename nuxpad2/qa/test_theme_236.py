"""Technical theme regressions. Pure-Python lifecycle tests and optional Qt tests."""
import ast
import importlib.util
import sys
import os
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

SOURCE = Path(__file__).resolve().parents[1] / 'source' / 'nuxpad.py'
APPEARANCE = SOURCE.with_name("appearance.py")
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"))
APPEARANCE_TREE = ast.parse(APPEARANCE.read_text(encoding="utf-8"))
WINDOW = next(node for node in TREE.body if isinstance(node, ast.ClassDef) and node.name == 'Nuxpad')


def extract(name, namespace, owner=TREE):
    node = next(node for node in owner.body if isinstance(node, ast.FunctionDef) and node.name == name)
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(SOURCE), 'exec'), namespace)
    return namespace[name]


class LifecycleTests(unittest.TestCase):
    def test_switch_waits_for_any_popup(self):
        app = SimpleNamespace(activePopupWidget=lambda: object())
        fn = extract('_apply_queued_shell_theme', {'QApplication': app}, WINDOW)
        window = Mock(_closing=False, _applying_shell_theme=False)
        fn(window)
        window._shell_theme_timer.start.assert_called_once_with(20)
        window.apply_selected_shell_theme.assert_not_called()

    def test_switch_refreshes_open_dialogs_and_releases_guard(self):
        dialog = object()
        apply = Mock()
        app = SimpleNamespace(activePopupWidget=lambda: None)
        fn = extract('_apply_queued_shell_theme', {'QApplication': app, 'QDialog': object,
                                                    'apply_dialog_appearance': apply}, WINDOW)
        window = Mock(_closing=False, _applying_shell_theme=False)
        window.findChildren.return_value = [dialog]
        fn(window)
        window.apply_selected_shell_theme.assert_called_once_with()
        window.refresh_shell_theme_state.assert_called_once_with()
        apply.assert_called_once_with(dialog, window)
        self.assertFalse(window._applying_shell_theme)
        window.apply_selected_shell_theme.side_effect = RuntimeError('test')
        with self.assertRaises(RuntimeError):
            fn(window)
        self.assertFalse(window._applying_shell_theme)

    def test_closing_and_recursive_windows_do_not_switch(self):
        fn = extract('_apply_queued_shell_theme', {}, WINDOW)
        for closing, applying in ((True, False), (False, True)):
            window = Mock(_closing=closing, _applying_shell_theme=applying)
            fn(window)
            window.apply_selected_shell_theme.assert_not_called()

    def test_host_refresh_guard(self):
        fn = extract('_queue_host_appearance_refresh', {}, WINDOW)
        for restoring, applying, closing in ((True, False, False), (False, True, False), (False, False, True)):
            window = Mock(_restoring_ui=restoring, _applying_shell_theme=applying, _closing=closing)
            fn(window)
            window._queue_shell_theme_apply.assert_not_called()
        window = Mock(_restoring_ui=False, _applying_shell_theme=False, _closing=False)
        fn(window)
        window._queue_shell_theme_apply.assert_called_once_with()

    def test_theme_choice_queues_all_live_windows(self):
        first, second, closing = (Mock(_closing=value) for value in (False, False, True))
        fn = extract('set_application_theme', {'OPEN_WINDOWS': {first, second, closing}}, WINDOW)
        fn(first, 'light')
        for window in (first, second):
            self.assertEqual(window.application_theme, 'light')
            window._queue_shell_theme_apply.assert_called_once_with()
        closing._queue_shell_theme_apply.assert_not_called()
        first.save_preferences.assert_called_once_with()

    def test_cancelled_close_keeps_timer_and_registry(self):
        window = Mock(_closing=False)
        registry = {window}
        uninstall = Mock()
        fn = extract('closeEvent', {'OPEN_WINDOWS': registry, 'uninstall_dialog_theme_filter': uninstall}, WINDOW)
        event = Mock()
        window.check_save_changes.return_value = False
        fn(window, event)
        self.assertIn(window, registry)
        window._shell_theme_timer.stop.assert_not_called()
        event.ignore.assert_called_once_with()
        uninstall.assert_not_called()
        window.check_save_changes.return_value = True
        fn(window, event)
        self.assertTrue(window._closing)
        self.assertNotIn(window, registry)
        window._shell_theme_timer.stop.assert_called_once_with()
        uninstall.assert_called_once_with()
        event.accept.assert_called_once_with()


@unittest.skipUnless(importlib.util.find_spec('PyQt6'), 'PyQt6 unavailable')
class QtThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])
        sys.path.insert(0, str(SOURCE.parents[2]))
        from nuxpad2.source import appearance
        cls.module = appearance

    def test_modern_palettes_are_window_scoped(self):
        from PyQt6.QtGui import QPalette
        from PyQt6.QtWidgets import QWidget
        host = QPalette(self.app.palette())
        window = QWidget()
        for theme, foreground in [('dark', '#dcdcdc'), ('light', '#202020')]:
            self.module.apply_linspectacles_theme(window, theme)
            self.assertEqual(window.palette().color(QPalette.ColorRole.WindowText).name(), foreground)
            self.assertEqual(self.app.palette(), host)
        window.close()

    def test_retro_style_is_shared_and_application_owned(self):
        from PyQt6.QtWidgets import QWidget
        first, second = QWidget(), QWidget()
        resources = self.module.retro_theme_resources()
        self.assertTrue(resources)
        for window in (first, second):
            self.module.apply_retro_theme(window, 'light', resources)
        style = self.app._nuxpad_retro_style
        self.assertIs(style.parent(), self.app)
        first.close()
        self.module.apply_linspectacles_theme(second, 'dark')
        second.close()

    def test_dialog_palette_and_native_chooser_exclusion(self):
        from PyQt6.QtGui import QPalette
        from PyQt6.QtWidgets import QDialog, QFileDialog, QWidget
        owner = QWidget()
        owner.retro_theme = False
        owner.retro_theme_available = True
        self.module.apply_linspectacles_theme(owner, 'dark')
        dialog = QDialog(owner)
        self.module.apply_dialog_appearance(dialog, owner)
        self.assertEqual(dialog.palette().color(QPalette.ColorRole.WindowText).name(), '#dcdcdc')
        chooser = QFileDialog()
        palette = QPalette(chooser.palette())
        self.module.apply_dialog_appearance(chooser, owner)
        self.assertEqual(chooser.palette(), palette)
        chooser.close()
        dialog.close()
        owner.close()


if __name__ == '__main__':
    unittest.main()
