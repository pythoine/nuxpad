"""Visual convergence guards; Qt checks are optional on source-only builders."""
import ast
import importlib.util
import sys
import os
from pathlib import Path
import unittest
from html.parser import HTMLParser
from types import SimpleNamespace
from unittest.mock import Mock

from test_theme_236 import SOURCE, APPEARANCE_TREE, WINDOW, extract


class AnchorParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchors = []
        self.current = None

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.current = [dict(attrs), '']

    def handle_data(self, data):
        if self.current is not None:
            self.current[1] += data

    def handle_endtag(self, tag):
        if tag == 'a' and self.current is not None:
            self.anchors.append(self.current)
            self.current = None


class FakePalette:
    ColorRole = SimpleNamespace(Link='Link', LinkVisited='LinkVisited')
    def __init__(self, *args):
        self.roles = {}
    def setColor(self, role, color):
        self.roles[role] = color


class VisualTests(unittest.TestCase):
    def test_about_exact_anchor_and_four_colours(self):
        import html
        fn = extract('apply_about_link_palette', {'html': html, 'QPalette': FakePalette, 'QColor': str}, WINDOW)
        for retro, mode, expected in ((False, 'dark', '#9cdcfe'), (False, 'light', '#0b64a0'),
                                      (True, 'dark', '#7777ff'), (True, 'light', '#0000ff')):
            details = Mock()
            owner = SimpleNamespace(about_details_label=details, retro_theme=retro, retro_theme_available=True,
                                    application_theme=mode, config_file='a<&b')
            fn(owner)
            rendered = details.setText.call_args.args[0]
            parser = AnchorParser()
            parser.feed(rendered)
            author = [(attrs, label) for attrs, label in parser.anchors if attrs['href'] == 'https://github.com/brunonlinespace/']
            self.assertEqual(author, [({'style': f'color:{expected};', 'href': 'https://github.com/brunonlinespace/'}, 'brunonlinespace')])
            self.assertIn('Bruno Machado (<a', rendered)
            self.assertIn('brunonlinespace</a>)<br>', rendered)
            self.assertIn('Retro appearance:', rendered)
            self.assertNotIn('Themes:', rendered)
            self.assertIn('a&lt;&amp;b', rendered)
            self.assertTrue(all(attrs['style'] == f'color:{expected};' for attrs, _ in parser.anchors))
            self.assertEqual(details.setPalette.call_args.args[0].roles, {'Link': expected, 'LinkVisited': expected})

    def test_popup_colours(self):
        assignment = next(node for node in APPEARANCE_TREE.body if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '_POPUP_PALETTES' for t in node.targets))
        palette = ast.literal_eval(assignment.value)
        fn = extract('_popup_colours', {'_POPUP_PALETTES': palette}, APPEARANCE_TREE)
        self.assertEqual(fn(False, 'light', True), ('#ffffff', '#202020', '#0b64a0', '#aaaaaa'))
        self.assertEqual(fn(True, 'dark'), ('#434444', '#ffffff', '#49667f', None))
        self.assertEqual(len(palette), 4)

    def test_shortcut_table_and_combo_wired(self):
        method = next(n for n in WINDOW.body if isinstance(n, ast.FunctionDef) and n.name == 'show_keyboard_shortcuts_dialog')
        text = ast.unparse(method)
        self.assertIn('category = ThemedComboBox(dialog)', text)
        self.assertIn('dialog.table = table', text)
        self.assertIn('table.setAlternatingRowColors(True)', text)

    def test_popup_safety_and_disabled_palette(self):
        combo = next(n for n in APPEARANCE_TREE.body if isinstance(n, ast.ClassDef) and n.name == 'ThemedComboBox')
        method = next(n for n in combo.body if isinstance(n, ast.FunctionDef) and n.name == 'showPopup')
        text = ast.unparse(method)
        self.assertIn('popup is not self.window() and popup.windowType() == Qt.WindowType.Popup', text)
        self.assertIn('palette.setColor(QPalette.ColorGroup.Disabled, role, disabled)', text)
        self.assertIn('super().showPopup()', text)


@unittest.skipUnless(importlib.util.find_spec('PyQt6'), 'PyQt6 unavailable')
class QtVisualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])
        sys.path.insert(0, str(SOURCE.parents[2]))
        from nuxpad2.source import appearance
        cls.module = appearance

    def test_shortcut_table_palette(self):
        from PyQt6.QtGui import QPalette
        from PyQt6.QtWidgets import QDialog, QTableWidget, QWidget
        owner = QWidget()
        owner.retro_theme_available = True
        dialog = QDialog(owner)
        dialog.setObjectName('keyboardShortcutsDialog')
        dialog.table = QTableWidget(dialog)
        for retro, mode, expected in ((False, 'dark', '#252526'), (False, 'light', '#f0f0f0'),
                                      (True, 'dark', '#333333'), (True, 'light', '#c0c0c0')):
            owner.retro_theme = retro
            owner.application_theme = mode
            if retro:
                self.module.apply_retro_theme(owner, mode, self.module.retro_theme_resources())
            else:
                self.module.apply_linspectacles_theme(owner, mode)
            self.module.apply_dialog_appearance(dialog, owner)
            self.assertEqual(dialog.table.palette().color(QPalette.ColorRole.AlternateBase).name(), expected)
        dialog.close()
        owner.close()

    def test_popup_transition_disabled_and_shell_ownership(self):
        from PyQt6.QtGui import QPalette
        from PyQt6.QtWidgets import QWidget
        owner = QWidget()
        owner.retro_theme_available = True
        combo = self.module.ThemedComboBox(owner)
        combo.addItems(['Enabled', 'Disabled'])
        combo.model().item(1).setEnabled(False)
        original_owner = self.module._shell_owner
        self.module._shell_owner = lambda widget: owner
        try:
            owner.show()
            combo.show()
            for retro, mode, surface in ((True, 'light', '#ffffff'), (False, 'dark', '#252526'),
                                         (True, 'dark', '#434444'), (False, 'light', '#f4f4f4')):
                owner.retro_theme = retro
                owner.application_theme = mode
                if retro:
                    self.module.apply_retro_theme(owner, mode, self.module.retro_theme_resources())
                else:
                    self.module.apply_linspectacles_theme(owner, mode)
                before = owner.styleSheet()
                combo.showPopup()
                self.assertEqual(owner.styleSheet(), before)
                palette = combo.view().palette()
                self.assertEqual(palette.color(QPalette.ColorRole.Base).name(), surface)
                self.assertEqual(palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text),
                                 owner.palette().color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text))
                combo.hidePopup()
        finally:
            self.module._shell_owner = original_owner
            owner.close()


if __name__ == '__main__':
    unittest.main()
