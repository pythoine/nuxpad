"""Architectural convergence: exact 2.3.7 preservation and resource tests."""
import ast
import hashlib
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_theme_236 import SOURCE, APPEARANCE, APPEARANCE_TREE, TREE, WINDOW, extract

ROOT = SOURCE.parents[2]
ASSETS = ROOT / 'nuxpad2/assets'
# Fingerprints from the exact approved 2.3.7 donor archive, not generated from 2.4.0.
PROTECTED_METHODS = ['_apply_queued_shell_theme', '_choose_fallback_encoding', '_content_signature', '_decode_bom_text', '_default_created_file_mode', '_detect_newline_style', '_disk_signature', '_draw_print_line', '_ensure_search_matches', '_expand_print_template', '_external_change_action', '_find_replace_match', '_looks_binary_text', '_normalise_newlines', '_print_document_with_header_footer', '_queue_shell_theme_apply', '_replace_dialog_closed', '_replace_flags', '_selection_matches_replace_query', '_shortcut_catalog', '_show_search_match', 'active_search_text', 'add_menu_action', 'append_log_timestamp', 'apply_about_link_palette', 'apply_editor_canvas_style', 'apply_editor_font', 'apply_layout_mode', 'apply_menu_style', 'bind_portable_icon', 'bind_shortcuts', 'build_ui', 'changeEvent', 'check_save_changes', 'clear_search_results', 'closeEvent', 'cycle_editor_colour_scheme', 'dragEnterEvent', 'dropEvent', 'eventFilter', 'find_next', 'find_previous', 'find_text', 'find_text_and_refocus', 'focus_search', 'formatted_system_date', 'formatted_system_time', 'formatted_system_timestamp', 'go_to_line', 'insert_bullet_point', 'insert_date', 'insert_symbol', 'insert_text_at_cursor', 'insert_time', 'insert_time_date', 'inspect_text_file', 'is_log_document', 'load_file', 'make_edit_menu', 'make_file_menu', 'make_help_menu', 'new_file', 'new_window', 'on_document_text_changed', 'on_modification_changed', 'on_search_text_changed', 'open_documentation', 'open_dropped_files', 'open_external_url', 'open_file', 'open_font_dialog', 'open_more_symbols', 'print_document', 'refresh_shell_theme_state', 'rename_current_file', 'replace_all', 'replace_next', 'save_as_file', 'save_file', 'set_application_theme', 'set_drop_open_mode', 'set_editor_colour_scheme', 'set_layout_mode', 'set_word_wrap_mode', 'show_about_dialog', 'show_keyboard_shortcuts_dialog', 'show_page_setup_dialog', 'show_properties_dialog', 'show_replace_dialog', 'show_symbols_popup', 'sync_toolbar_control_heights', 'text_area_redo', 'text_area_undo', 'tint_icon', 'toggle_line_numbers', 'toggle_menu_style', 'toggle_retro_theme', 'toggle_status_bar', 'toggle_word_wrap', 'update_search_counter', 'update_status_counts', 'update_title']
METHODS_SHA256 = 'c7ec08db5c0a1459fdd0eaba83e79669908cf320ecf43775eacab7239b97998d'
TOP_SHA256 = {'DropTextEdit': '1333b9a58f35e6ca3a2e4577768588a3f9ec452ff6154eb90ef1c1bc485c9ad5', 'LineNumberArea': 'db0dfd1f48e0632cb7042ccc58f080340057154878ed92e1e570860baf471e0a', 'EDITOR_COLOUR_SCHEMES': 'eb2c7b9a4c025303b675216b94dc1b77655093e324ac4a541e6fe6cf6a79e570', 'host_process_environment': '0f483648eee9c090ab0764243615b7c6576d76dbe019efc9e65c6f08e6afe4ae', 'platform_config_locations': 'bcf345a72352f73c95ab892a5ba0be5247a2dafc17efa4778368ff73ad8fcdc4', 'documentation_path': '296fb4b6d6a5f1e643719cb90ce7f0f87950987556cf2aebb999391570f37246'}
QSS_SHA256 = {'raleigh-dark/raleigh-dark.qss': '0fd370870bbf601f18e2b5f8f0b80c880c760981c5e488225b63220cd5b20081', 'chicago95/chicago95.qss': '4ecce27bd848190bb8f24832f79a89e0a71432a9e996746ff1b4a99c863d1aca', 'editor-canvas-amber-on-black.qss': '412e0c74de7d07b5dc48e270b5b13b075d9feab127e4f2f463b9c0fbb07d5910', 'editor-canvas-black-on-white.qss': '87a2d64d1a3597432e9651bdc78e899348609e55ccc7b2234b74ab59a4bc1a69', 'editor-canvas-blue-on-cyan.qss': '0d0d66966a1c0c97e5c74a2a16c5bc81f386812885209925b324c75fba8259d1', 'editor-canvas-dark.qss': '8176aa183fcc12e689b8331c847bd83b8a776ae552a7d0eaa084213401612b0f', 'editor-canvas-green-on-black.qss': 'e83b584fb5b70a80fe87b0e3ddfc650d3f52a81a41c51a31d72d9c4c5fc7a6f1', 'editor-canvas-green-on-dark-green.qss': '9229300dab9352f4fd674b8c80f98ba93215f97656149f88a41ef68d389c04b6', 'editor-canvas-light.qss': '496d8222c9f7c15e1144c6d1dda93a9b2a81af61a4894e0b6824fd64137bfa64', 'editor-canvas-salmon-on-red-brown.qss': 'f17f0e7d17392f51a0b8c106b41745342ac613f7ffc253c4cfe240d331a99ad5', 'editor-canvas-white-on-black.qss': 'c5be6b482931e1dc91d4833c2461df6790a4634f8b6b24f6cf397134f6471420', 'editor-canvas-white-on-blue.qss': '87bbbedfd86db2f2d1917a62a9bc7976e0579b2254499cee82bbe32fc7b3ad1b', 'linspectacles-dark.qss': '11dbf02a14092ab3b0f14a0eb5df688d7b32aac499a49a89b376d540e829121c', 'linspectacles-light.qss': 'c4ab6ed541454141aebd556b4c7a3f0e423612cf8f012386ee735d4ef2d7546d'}
ARTWORK_SHA256 = {'icons/nuxpad-48.png': 'fc5d06b43a6b49ae02dad2c5ee4ad3c7dd613ad668c12afa6ce42cad98c1f945', 'icons/nuxpad-256.png': '5b59d99766d0d5fd3d14a04740bf3f76465155716a33db3e518ae1476c72941d', 'icons/nuxpad-22.png': 'eba945d4987d2a802121244b03213de2c55735e91f52e5c742647a2623f7276a', 'icons/nuxpad.ico': '57bb32122836ad32d10e9fef46a5e595502707ef5c2b886bf9c77e831f102b6f', 'icons/nuxpad-32.png': 'f2dffab824b623e8274b76fe3c7b7ff8468f065666f0e125fb48aa0c239c1398', 'icons/nuxpad.png': '0ab97d822e0a16a4268ab027a1b545c093a0faf33f31af1f663d57846b6a8743', 'icons/nuxpad-512.png': '4fbd994d213b5fbcd4cb66e91f514e5ade9a3c13a4b33b739d8d97d7f8ead984', 'icons/nuxpad.svg': '709cb06372f68c0718575f951593017bde82c241316eb0d2270e315e10b9a828', 'icons/nuxpad-64.png': '3ab17376cca6d7c706f0034c4a594cbd2eff1ae1414e6df6320297e2a4dea568', 'icons/nuxpad-128.png': '182c7016a35f4fa5a7743b608b98a3aae23ff48140ff61358406eb6d69931690', 'icons/nuxpad-about.png': '4fb59e36c20568bb6bfa28f93e88f1b952cf34116723490752c2fa3b6892c64f', 'icons/nuxpad-16.png': 'a8ed5d1232ec5d33d966e71b0b2891c4569cd8fd6ad694c1ea866593236289bd', 'icons/nuxpad-24.png': '07824b7150b976e29d3653dd2fab3d0ff96d76c7d623bccca4061e2411f22618', 'hicolor/48x48/apps/nuxpad.png': 'fc5d06b43a6b49ae02dad2c5ee4ad3c7dd613ad668c12afa6ce42cad98c1f945', 'hicolor/256x256/apps/nuxpad.png': '5b59d99766d0d5fd3d14a04740bf3f76465155716a33db3e518ae1476c72941d', 'hicolor/16x16/apps/nuxpad.png': 'a8ed5d1232ec5d33d966e71b0b2891c4569cd8fd6ad694c1ea866593236289bd', 'hicolor/24x24/apps/nuxpad.png': '07824b7150b976e29d3653dd2fab3d0ff96d76c7d623bccca4061e2411f22618', 'hicolor/128x128/apps/nuxpad.png': '182c7016a35f4fa5a7743b608b98a3aae23ff48140ff61358406eb6d69931690', 'hicolor/512x512/apps/nuxpad.png': '4fbd994d213b5fbcd4cb66e91f514e5ade9a3c13a4b33b739d8d97d7f8ead984', 'hicolor/22x22/apps/nuxpad.png': 'eba945d4987d2a802121244b03213de2c55735e91f52e5c742647a2623f7276a', 'hicolor/32x32/apps/nuxpad.png': 'f2dffab824b623e8274b76fe3c7b7ff8468f065666f0e125fb48aa0c239c1398', 'hicolor/64x64/apps/nuxpad.png': '3ab17376cca6d7c706f0034c4a594cbd2eff1ae1414e6df6320297e2a4dea568', 'hicolor/scalable/apps/nuxpad.svg': '709cb06372f68c0718575f951593017bde82c241316eb0d2270e315e10b9a828', 'themes/chicago95/original/icons/actions/16/go-next.png': '8d767349184852cac164ec1ef17e6f69ead365ac206880f7425e3ac8d753e64b', 'themes/chicago95/original/icons/actions/16/edit-find.png': '7fdb555a09ed26be461a5e6b9b46a2b67d243c797a1b9a03e25db7b17a60f282', 'themes/chicago95/original/icons/actions/16/go-previous.png': '510a9f6ceb62dcf590f135cd25f21e4572137fede3bffb10d520b992a821c248', 'themes/chicago95/original/gtk-3.0/assets/checkbox-checked-insensitive.png': '5a8b028aad0ce41dabd074bc704587306125b975e4ee7d32083112aa7a3be0b6', 'themes/chicago95/original/gtk-3.0/assets/radio-unselected.png': 'd5be64d3573fcd8c58f45f235f79f1c48e2eda987ed708882fb109975ec7b641', 'themes/chicago95/original/gtk-3.0/assets/checkbox-unchecked-insensitive.png': '263039203baa32b002b08528223c2931fd01d4f1096339d15877aab57894559c', 'themes/chicago95/original/gtk-3.0/assets/checkbox-checked.png': '47d40da7a33cb26ea5b58815352ff2ff632ff414ef3c3ee4cb00ec8f4ad74aa2', 'themes/chicago95/original/gtk-3.0/assets/radio-unselected-insensitive.png': 'c064b4b6e452670353a2ace3ec0ef7b1d5cf5ffd93a35ae0dfd26718fe0efffc', 'themes/chicago95/original/gtk-3.0/assets/vcl-combobox-arrow-down.png': 'e75fd224aeb2eb6e8a440c739729c162c2572acb957d65e2229ece759756dd69', 'themes/chicago95/original/gtk-3.0/assets/radio-selected.png': '0d12d33c010dc576871d810c3f000c3690e6d1ece42508ba5dc12a6c2efdb283', 'themes/chicago95/original/gtk-3.0/assets/radio-selected-insensitive.png': '5ab18a6e11b846fd515edef788f926e54fd09c60b0f252e7871f234136b57ac4', 'themes/chicago95/original/gtk-3.0/assets/arrow-right-selected.png': '14deec2b1cdcbb4b85ec99f0660f10328ca5f2d727774f6214a5ed1fe20db8c9', 'themes/chicago95/original/gtk-3.0/assets/checkbox-unchecked.png': 'c60107199c8b97c6f4ff3a16871e1dfadfe7acf0447c69602299713dfe008810', 'themes/chicago95/original/gtk-3.0/assets/arrow-right.png': '06fe42e78042a66d51e95c1eaebb99f95075be77cccc5edb2dc0e4b5dd422a92', 'themes/chicago95/original/gtk-3.0/scrollbar/stepper-down.png': 'c5db99eb0dad87e1633ad956386a8db77607f66950b88933f924d9c3cc64dfe8', 'themes/chicago95/original/gtk-3.0/scrollbar/stepper-left-active.png': '71b57299054072e9d60f3b050239f61aec6ceba2c1c73c2ba1a42d7b94f47c7a', 'themes/chicago95/original/gtk-3.0/scrollbar/stepper-right.png': '4041db5857a18c1c84ce8e6fefaac29760bd06f262a01d9b9448d2f716f99c64', 'themes/chicago95/original/gtk-3.0/scrollbar/stepper-up.png': '178a2115622fd8525287d62d3bb084fe13a943c4b4dc642fc233831b0f46b4da', 'themes/chicago95/original/gtk-3.0/scrollbar/stepper-down-active.png': '47fe7e6b981f6dd17539271ea90a600178f426d9d967e0613d4ba5b0dc4f5fd1', 'themes/chicago95/original/gtk-3.0/scrollbar/stepper-right-active.png': '353a3ce480dc75d34b75883831b91d84c4d26fc45a482c57e2ffe1a4105506b8', 'themes/chicago95/original/gtk-3.0/scrollbar/stepper-up-active.png': 'b00c84dd55eb25e42ec0f9b17978ab6e3d69ded575638d3c6cadad2eecacb880', 'themes/chicago95/original/gtk-3.0/scrollbar/stepper-left.png': '965e06928b8d80e3a51c9c8bbd7b4c070cdb28c3a44b0344e546432aaa7bbc5a', 'themes/raleigh-dark/gtk-assets/dark/arrows/arrow-up.png': '35a2e7fe4df0c493cb335cece5d3fa429a9745adc4e6ce8ba88b275a5f260d66', 'themes/raleigh-dark/gtk-assets/dark/arrows/arrow-left.png': 'ed9695ae8934d2e4fcd68e8fa7fd459ec716a773b8d6a9a8433010ef02c2482f', 'themes/raleigh-dark/gtk-assets/dark/arrows/arrow-down-disabled.png': 'cfeb2f83b465e008cfb46fe20f4c219263f55d1517165adab1f01582bbd767e0', 'themes/raleigh-dark/gtk-assets/dark/arrows/arrow-down.png': 'ea0069526be4bac41f36468c2b6769aa9c779b363f4afbb5d1bfdcce1a6cfccb', 'themes/raleigh-dark/gtk-assets/dark/arrows/arrow-right.png': 'b06f5d38a1f1305ddc5ebda22b928d50672987dcad2dcadce2699b0242fb0834'}
README_SHA256 = 'c8068521806c5cec1517414b59a29edff209d3266ecbaa6c1cb2517d965ac5ab'


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


class ArchitectureTests(unittest.TestCase):
    def test_editor_and_unrelated_methods_unchanged(self):
        source = SOURCE.read_text(encoding='utf-8')
        methods = {n.name: ast.get_source_segment(source, n) for n in WINDOW.body if isinstance(n, ast.FunctionDef)}
        # Only the approved 2.4.1 public-name change may differ from the donor.
        self.assertEqual(methods['make_help_menu'].count('"About Nuxpad"'), 1)
        methods['make_help_menu'] = methods['make_help_menu'].replace(
            '"About Nuxpad"', '"About Nuxpad 2"', 1)
        self.assertEqual(digest('\n'.join(k+'\n'+methods[k] for k in PROTECTED_METHODS)), METHODS_SHA256)
        for name, expected in TOP_SHA256.items():
            node = next(n for n in TREE.body if getattr(n, 'name', None) == name or
                        (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets)))
            self.assertEqual(digest(ast.get_source_segment(source, node)), expected, name)

    def test_all_stylesheet_declarations_unchanged(self):
        actual = {p.relative_to(ASSETS/'themes').as_posix() for p in (ASSETS/'themes').rglob('*.qss')}
        self.assertEqual(actual, set(QSS_SHA256))
        for name, expected in QSS_SHA256.items():
            qss = (ASSETS/'themes'/name).read_text(encoding='utf-8')
            self.assertEqual(digest(re.sub(r'/\*.*?\*/', '', qss, flags=re.S)), expected, name)

    def test_artwork_and_locked_readme(self):
        actual = {p.relative_to(ASSETS).as_posix() for p in ASSETS.rglob('*') if p.is_file() and p.suffix.lower() in {'.png','.ico','.svg'}}
        self.assertEqual(actual, set(ARTWORK_SHA256))
        for name, expected in ARTWORK_SHA256.items():
            self.assertEqual(hashlib.sha256((ASSETS/name).read_bytes()).hexdigest(), expected, name)
        self.assertEqual(hashlib.sha256((ROOT/'README.md').read_bytes()).hexdigest(), README_SHA256)

    def test_real_resource_loader_and_all_retro_urls(self):
        namespace = {'os': os, '__file__': str(APPEARANCE)}
        resource_path = extract('resource_path', namespace, APPEARANCE_TREE)
        resources = extract('retro_theme_resources', namespace, APPEARANCE_TREE)
        with patch.dict(os.environ, {'APPDIR': ''}):
            result = resources()
            self.assertEqual(Path(result['stylesheets']['dark']), ASSETS/'themes/raleigh-dark/raleigh-dark.qss')
            self.assertEqual(Path(result['stylesheets']['light']), ASSETS/'themes/chicago95/chicago95.qss')
            for mode in ('dark', 'light'):
                self.assertTrue(Path(resource_path('themes', f'linspectacles-{mode}.qss')).is_file())
                qss = Path(result['stylesheets'][mode]).read_text(encoding='utf-8')
                qss = qss.replace('__CHICAGO95_ROOT__', result['root']).replace('__RALEIGH_ROOT__', result['raleigh_root'])
                for url in re.findall(r'url\(([^)]+)\)', qss):
                    self.assertTrue(Path(url.strip().strip('"\'')).is_file(), url)
            self.assertTrue(Path(result['icons']).is_dir())

    def test_appimage_resource_fallback_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            asset = root/'appdir/usr/share/nuxpad/themes/linspectacles-dark.qss'
            asset.parent.mkdir(parents=True)
            asset.write_text('test', encoding='utf-8')
            namespace = {'os': os, '__file__': str(root/'fake/source/appearance.py')}
            fn = extract('resource_path', namespace, APPEARANCE_TREE)
            with patch.dict(os.environ, {'APPDIR': str(root/'appdir')}):
                self.assertEqual(Path(fn('themes', 'linspectacles-dark.qss')), asset)

    def test_live_registry_owner_lookup(self):
        class Widget:
            def __init__(self, parent=None): self.parent = parent
            def parentWidget(self): return self.parent
        owner, other = Widget(), Widget()
        registry = {owner, other}
        lookup = extract('_shell_owner', {'OPEN_WINDOWS': registry}, APPEARANCE_TREE)
        child = Widget(Widget(owner))
        self.assertIs(lookup(child), owner)
        registry.remove(owner)
        self.assertIsNone(lookup(child))
        self.assertIs(lookup(Widget(other)), other)

    def test_no_circular_import_or_dead_theme_engine(self):
        main = SOURCE.read_text(encoding='utf-8')
        appearance = APPEARANCE.read_text(encoding='utf-8')
        self.assertNotIn('from .nuxpad import', appearance)
        self.assertNotIn('KERNEL_MODULES_THEME_EXPERIMENT', main + appearance)
        self.assertNotIn('NUXPAD_APPIMAGE_THEME', main + appearance)
        self.assertNotIn('def apply_appimage_theme', main + appearance)
        for fn in ('apply_retro_theme', 'apply_linspectacles_theme', 'apply_dialog_appearance', 'resource_path'):
            self.assertTrue(any(isinstance(n, ast.FunctionDef) and n.name == fn for n in APPEARANCE_TREE.body))
            self.assertFalse(any(isinstance(n, ast.FunctionDef) and n.name == fn for n in TREE.body))


class UniversalEntryTests(unittest.TestCase):
    def test_dependency_free_version_and_no_preferences(self):
        with tempfile.TemporaryDirectory(prefix='Nuxpad 2.4.2 ') as home:
            env = dict(os.environ, HOME=home, USERPROFILE=home, APPDATA=home,
                       XDG_CONFIG_HOME=home, XDG_DATA_HOME=home,
                       PYTHONDONTWRITEBYTECODE='1')
            result = subprocess.run(
                [sys.executable, '-S', str(ROOT/'main.py'), '--version'],
                cwd=home, env=env, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, 'Nuxpad 2.4.2\n')
            self.assertEqual(result.stderr, '')
            self.assertEqual(list(Path(home).iterdir()), [])


@unittest.skipUnless(importlib.util.find_spec('PyQt6'), 'PyQt6 unavailable')
class QtIntegrationTests(unittest.TestCase):
    def test_both_source_entrypoints(self):
        with tempfile.TemporaryDirectory() as home:
            env = dict(os.environ, HOME=home, USERPROFILE=home, APPDATA=home, QT_QPA_PLATFORM='offscreen')
            for entry in (ROOT/'main.py', SOURCE):
                version = subprocess.run([sys.executable, str(entry), '--version'], cwd=ROOT, env=env, capture_output=True, text=True, timeout=20)
                self.assertEqual(version.returncode, 0, version.stderr)
                self.assertEqual(version.stdout, 'Nuxpad 2.4.2\n')
                result = subprocess.run([sys.executable, str(entry), '--nuxpad-smoke-test'], cwd=ROOT, env=env, capture_output=True, text=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('GUI smoke test passed.', result.stdout)


if __name__ == '__main__':
    unittest.main()
