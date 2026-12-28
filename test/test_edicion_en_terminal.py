"""Etapa 7C: edicion del valor en la misma terminal (V = Ver y editar) con un editor de linea propio.

Solo material ficticio. No abre ventanas ni necesita una terminal real: el dibujo se comprueba con un emulador minimo
de terminal; la lectura de teclas real se prueba con un seudoterminal (pty) dentro del propio proceso.
La edicion solo se activa en Linux; en otros sistemas V sigue siendo de solo lectura.
"""
import contextlib
import io
import os
import pathlib
import random
import sys
import time
import unicodedata
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bip39_seed_report as core  # noqa: E402

WORDS24 = " ".join(["abandon"] * 23 + ["art"])
WIDE = "我的密码短语" * 12


class Emulator:
    """Terminal minima: ancho fijo, ajuste de linea diferido, \n, \r, ESC[nA, ESC[nG, ESC[J, ESC[K y ESC[2K."""

    def __init__(self, columns, rows=300):
        self.columns = columns
        self.grid = [[" "] * columns for _ in range(rows)]
        self.row = self.column = 0
        self.pending = False

    def feed(self, text):
        index = 0
        while index < len(text):
            char = text[index]
            if char == "\x1b":
                end = index + 2
                while text[end] in "0123456789;?":
                    end += 1
                parameters, final = text[index + 2:end], text[end]
                number = int(parameters) if parameters.isdigit() else None
                if final == "A":
                    self.row, self.pending = max(0, self.row - (number or 1)), False
                elif final == "G":
                    self.column, self.pending = (number or 1) - 1, False
                elif final == "J":
                    for column in range(self.column, self.columns):
                        self.grid[self.row][column] = " "
                    for row in range(self.row + 1, len(self.grid)):
                        self.grid[row] = [" "] * self.columns
                elif final == "K":
                    start = 0 if number == 2 else self.column
                    for column in range(start, self.columns):
                        self.grid[self.row][column] = " "
                index = end + 1
                continue
            if char == "\r":
                self.column, self.pending = 0, False
            elif char == "\n":
                self.row, self.column, self.pending = self.row + 1, 0, False
            else:
                width = core._display_width(char)
                if self.pending:
                    self.row, self.column, self.pending = self.row + 1, 0, False
                if width and self.column + width > self.columns:
                    self.row, self.column = self.row + 1, 0
                self.grid[self.row][self.column] = char
                if width == 2 and self.column + 1 < self.columns:
                    self.grid[self.row][self.column + 1] = ""
                self.column += width
                if self.column >= self.columns:
                    self.column, self.pending = self.columns - 1, True
            index += 1

    def rows_text(self, count):
        return ["".join(row).rstrip() for row in self.grid[:count]]

    def everything(self):
        return "\n".join(self.rows_text(len(self.grid)))


class FakeKeys:
    """Teclas guiadas: cada lectura devuelve la siguiente lista o lanza la excepcion indicada."""

    def __init__(self, *reads):
        self.reads = list(reads)
        self.entered = self.exited = False

    def __enter__(self):
        self.entered = True
        return self

    def __exit__(self, *exc_info):
        self.exited = True
        return False

    def read(self, deadline):
        item = self.reads.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


class FakeOut(io.StringIO):
    def isatty(self):
        return True

    def flush(self):
        pass


def sized(columns, rows=40):
    return mock.patch("os.get_terminal_size", return_value=os.terminal_size((columns, rows)))


def quiet():
    return contextlib.redirect_stdout(io.StringIO())


class LayoutTests(unittest.TestCase):
    def test_01_wrap_wide_characters_and_full_rows(self):
        positions, full = core._line_layout(list("abcde"), 5)
        self.assertEqual(positions, [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (1, 0)])
        self.assertTrue(full)
        positions, full = core._line_layout(list("a我b"), 3)
        self.assertEqual(positions[:3], [(0, 0), (0, 1), (1, 0)])
        self.assertEqual(positions[3], (1, 1))
        positions, full = core._line_layout(list("ab我"), 3)
        self.assertEqual(positions, [(0, 0), (0, 1), (1, 0), (1, 2)])
        positions, full = core._line_layout([], 10)
        self.assertEqual((positions, full), ([(0, 0)], False))

    def test_02_rows_counts_the_prompt(self):
        editor = core.LineEditor("Valor> ", "x" * 13, 20, 10)
        self.assertEqual(editor.rows(), 2)
        self.assertEqual(core.LineEditor("Valor> ", "", 20, 10).rows(), 1)


class EditorLogicTests(unittest.TestCase):
    def make(self, text="abc def", max_rows=10):
        return core.LineEditor("> ", text, 40, max_rows)

    def test_03_movement_and_deletion(self):
        editor = self.make()
        for key in ("HOME", "RIGHT", "RIGHT", "DELETE"):
            editor.apply(key)
        self.assertEqual("".join(editor.text), "ab def")
        editor.apply("BACKSPACE")
        self.assertEqual("".join(editor.text), "a def")
        editor.apply("END")
        editor.apply("LEFT")
        self.assertEqual(editor.cursor, 4)
        editor.apply("BACKSPACE")
        self.assertEqual("".join(editor.text), "a df")
        editor.apply("HOME")
        editor.apply("LEFT")
        editor.apply("BACKSPACE")
        self.assertEqual(editor.cursor, 0)
        editor.apply("END")
        editor.apply("DELETE")
        self.assertEqual("".join(editor.text), "a df")

    def test_04_kill_commands(self):
        editor = self.make("uno dos tres")
        editor.apply("KILL_WORD")
        self.assertEqual("".join(editor.text), "uno dos ")
        editor.apply("KILL_WORD")
        self.assertEqual("".join(editor.text), "uno ")
        editor.apply("LEFT")
        editor.apply("KILL_EOL")
        self.assertEqual("".join(editor.text), "uno")
        editor.apply("KILL_BOL")
        self.assertEqual(("".join(editor.text), editor.cursor), ("", 0))

    def test_05_insertion_filters_control_characters_and_rows(self):
        editor = self.make("ab")
        for key in ("\x07", "\x00", "é", "我"):
            editor.apply(key)
        self.assertEqual("".join(editor.text), "abé我")
        small = core.LineEditor("> ", "x" * 37, 40, 1)
        small.apply("y")
        self.assertEqual(len(small.text), 37)
        self.assertEqual(self.make().apply("ENTER"), "enter")
        self.assertEqual(self.make().apply("CANCEL"), "cancel")
        self.assertIsNone(self.make().apply("LEFT"))


class RenderTests(unittest.TestCase):
    def check(self, editor, emulator, columns):
        positions, full = editor._layout()
        chars = list(editor.prompt) + editor.text
        expected = {}
        for (row, column), char in zip(positions, chars):
            expected.setdefault(row, {})[column] = char
        count = positions[-1][0] + 1
        shown = []
        for row in range(count):
            cells = [" "] * columns
            for column, char in expected.get(row, {}).items():
                cells[column] = char
                if core._display_width(char) == 2 and column + 1 < columns:
                    cells[column + 1] = ""
            shown.append("".join(cells).rstrip())
        self.assertEqual(emulator.rows_text(count + 1)[1:], shown)
        target = positions[len(editor.prompt) + editor.cursor]
        self.assertEqual((emulator.row - 1, emulator.column), target)

    def test_06_random_edits_match_the_screen_and_erase_cleanly(self):
        rng = random.Random(7)
        alphabet = ["a", "b", "c", " ", "我", "的", "é"]
        keys = ["LEFT", "RIGHT", "HOME", "END", "BACKSPACE", "DELETE", "KILL_EOL", "KILL_WORD"]
        for trial in range(120):
            columns = rng.choice([20, 21, 23, 40, 41, 80])
            initial = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 120)))
            editor = core.LineEditor("Valor> ", initial, columns, 60)
            emulator = Emulator(columns)
            emulator.feed("previa")
            emulator.row, emulator.column = 1, 0
            emulator.feed(editor.frame())
            self.check(editor, emulator, columns)
            for _ in range(15):
                editor.apply(rng.choice(keys + [rng.choice(alphabet) for _ in range(6)]))
                emulator.feed(editor.frame())
                self.check(editor, emulator, columns)
            emulator.feed(editor.erase())
            self.assertEqual(emulator.rows_text(80)[1:], [""] * 79)
            self.assertEqual((emulator.row, emulator.column), (1, 0))


class ParseTests(unittest.TestCase):
    def test_07_arrow_home_end_delete_sequences(self):
        tokens, rest = core._parse_editor_keys("\x1b[D\x1b[C\x1b[H\x1b[F\x1b[3~\x1b[1~\x1b[4~\x1b[7~\x1b[8~\x1b[1;5C")
        self.assertEqual(tokens, ["LEFT", "RIGHT", "HOME", "END", "DELETE", "HOME", "END", "HOME", "END", "RIGHT"])
        self.assertEqual(rest, "")
        tokens, _ = core._parse_editor_keys("\x1bOH\x1bOF\x1b[A\x1b[B\x1b[5~")
        self.assertEqual(tokens, ["HOME", "END"])

    def test_08_control_keys_and_text(self):
        tokens, _ = core._parse_editor_keys("a\x01\x05\x0b\x15\x17\x7f\x08\x04\x03\r\né我")
        self.assertEqual(tokens, ["a", "HOME", "END", "KILL_EOL", "KILL_BOL", "KILL_WORD", "BACKSPACE",
                                  "BACKSPACE", "DELETE", "CANCEL", "ENTER", "ENTER", "é", "我"])

    def test_09_paste_between_markers_joins_lines_with_spaces(self):
        tokens, rest = core._parse_editor_keys("\x1b[200~uno dos\r\n\r\ntres\ncuatro\n\x1b[201~x")
        self.assertEqual("".join(tokens), "uno dos tres cuatrox")
        tokens, rest = core._parse_editor_keys("\x1b[200~parcial")
        self.assertEqual((tokens, rest), ([], "\x1b[200~parcial"))

    def test_10_incomplete_sequences_wait_and_alt_keys_are_ignored(self):
        for partial in ("\x1b", "\x1b[", "\x1b[1;", "\x1bO"):
            self.assertEqual(core._parse_editor_keys(partial), ([], partial))
        tokens, rest = core._parse_editor_keys("\x1bbq")
        self.assertEqual((tokens, rest), (["q"], ""))


class EditLineTests(unittest.TestCase):
    def run_edit(self, initial, keys, columns=40, rows=40, **kwargs):
        emulator = Emulator(columns)
        emulator.feed("previa\r\n")
        with sized(columns, rows):
            result = core.edit_line_in_place("Valor> ", initial, keys=keys, write=emulator.feed, **kwargs)
        return result, emulator

    def test_11_accept_edits_and_leave_nothing_on_screen(self):
        for columns in (20, 40, 100):
            for initial in ("abandon about", WORDS24, WIDE):
                with self.subTest(columns=columns, valor=initial[:6]):
                    keys = FakeKeys(["HOME", "Z", "Z"], ["RIGHT", "RIGHT", "BACKSPACE"], ["ENTER"])
                    result, emulator = self.run_edit(initial, keys, columns)
                    self.assertEqual(result, "ZZ" + initial[0] + initial[2:])
                    self.assertEqual(emulator.rows_text(60)[1:], [""] * 59)
                    self.assertTrue(keys.entered and keys.exited)

    def test_12_clear_and_retype(self):
        keys = FakeKeys(["KILL_BOL"], list("uno dos"), ["ENTER"])
        result, emulator = self.run_edit("abandon about", keys)
        self.assertEqual(result, "uno dos")
        self.assertEqual(emulator.rows_text(10)[1:], [""] * 9)

    def test_13_cancel_keyboard_interrupt_and_erase(self):
        for reads in ([["x"], ["CANCEL"]], [["x"], KeyboardInterrupt()]):
            result, emulator = self.run_edit(WORDS24, FakeKeys(*reads))
            self.assertIsNone(result)
            self.assertEqual(emulator.rows_text(60)[1:], [""] * 59)

    def test_14_timeout_erases_and_propagates(self):
        emulator = Emulator(40)
        emulator.feed("previa\r\n")
        keys = FakeKeys(["x"], core.InputTimeoutError("plazo"))
        with sized(40), self.assertRaises(core.InputTimeoutError):
            core.edit_line_in_place("Valor> ", WORDS24, keys=keys, write=emulator.feed)
        self.assertEqual(emulator.rows_text(60)[1:], [""] * 59)
        self.assertTrue(keys.exited)

    def test_15_low_window_is_refused_before_drawing(self):
        written = []
        with sized(40, 7), self.assertRaises(core.EditorUnsupported):
            core.edit_line_in_place("Valor> ", WORDS24, keys=FakeKeys(), write=written.append)
        self.assertEqual(written, [])
        with sized(40, 12), self.assertRaises(core.EditorUnsupported):
            core.edit_line_in_place("Valor> ", WORDS24, keys=FakeKeys(), write=written.append, reserved_rows=6)
        self.assertEqual(written, [])

    def test_16_typing_stops_when_the_block_would_not_fit(self):
        keys = FakeKeys(["y"] * 250, ["ENTER"])
        result, _ = self.run_edit("x" * 30, keys, columns=40, rows=8)
        self.assertEqual(len(result), 192)
        self.assertEqual(core.LineEditor("Valor> ", result, 40, 5).rows(), 5)


class PosixKeysTests(unittest.TestCase):
    def setUp(self):
        try:
            import pty
            import termios
        except ImportError:
            self.skipTest("sin pty/termios")
        self.termios = termios
        self.master, self.slave = pty.openpty()
        self.addCleanup(os.close, self.master)
        self.addCleanup(os.close, self.slave)

    def test_17_reads_keys_restores_the_terminal_and_enables_paste_markers(self):
        before = self.termios.tcgetattr(self.slave)
        out = io.StringIO()
        keys = core._EditorKeys(fd=self.slave)
        with contextlib.redirect_stdout(out), keys:
            self.assertNotEqual(self.termios.tcgetattr(self.slave)[3], before[3])
            os.write(self.master, "ab\x1b[D".encode())
            tokens = keys.read(time.monotonic() + 2)
            self.assertEqual(tokens, ["a", "b", "LEFT"])
            os.write(self.master, "é我".encode())
            self.assertEqual(keys.read(time.monotonic() + 2), ["é", "我"])
            os.write(self.master, b"\x1b[200~pegado\n")
            os.write(self.master, b"\x1b[201~")
            self.assertEqual("".join(keys.read(time.monotonic() + 2)), "pegado")
        self.assertEqual(self.termios.tcgetattr(self.slave), before)
        self.assertIn("\x1b[?2004h", out.getvalue())
        self.assertIn("\x1b[?2004l", out.getvalue())

    def test_18_lone_escape_cancels_and_silence_times_out(self):
        keys = core._EditorKeys(fd=self.slave)
        with contextlib.redirect_stdout(io.StringIO()), keys:
            os.write(self.master, b"\x1b")
            self.assertEqual(keys.read(time.monotonic() + 2), ["CANCEL"])
            with self.assertRaises(core.InputTimeoutError):
                keys.read(time.monotonic() + 0.2)

    def test_19_closed_input_cancels(self):
        keys = core._EditorKeys(fd=self.slave)
        with contextlib.redirect_stdout(io.StringIO()), keys:
            with mock.patch("select.select", return_value=([self.slave], [], [])), \
                    mock.patch("os.read", return_value=b""), self.assertRaises(core.InputCancelledError):
                keys.read(time.monotonic() + 2)


class AvailabilityTests(unittest.TestCase):
    def tty(self, value=True):
        return mock.patch.object(sys, "stdin", mock.Mock(isatty=lambda: value)), \
            mock.patch.object(sys, "stdout", mock.Mock(isatty=lambda: value))

    def test_20_only_linux_with_a_real_terminal(self):
        stdin, stdout = self.tty(True)
        with stdin, stdout, mock.patch.dict(os.environ, {"TERM": "xterm-256color"}):
            for platform, expected in (("linux", True), ("win32", False), ("darwin", False), ("freebsd13", False)):
                with mock.patch.object(sys, "platform", platform):
                    self.assertIs(core._editing_available(), expected, platform)
            with mock.patch.object(sys, "platform", "linux"), mock.patch.dict(os.environ, {"TERM": "dumb"}):
                self.assertFalse(core._editing_available())
        stdin, stdout = self.tty(False)
        with stdin, stdout, mock.patch.object(sys, "platform", "linux"), mock.patch.dict(os.environ, {"TERM": "xterm"}):
            self.assertFalse(core._editing_available())

    def test_21_make_keys_refuses_when_unavailable(self):
        with mock.patch.object(core, "_editing_available", return_value=False), self.assertRaises(core.EditorUnsupported):
            core._make_editor_keys()
        with mock.patch.object(core, "_editing_available", return_value=True):
            self.assertIsInstance(core._make_editor_keys(), core._EditorKeys)

    def test_22_editing_is_off_by_default(self):
        self.assertIs(core._EDITING["enabled"], False)


class ReviewChoiceTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(core._EDITING.update, {"enabled": False})
        core._EDITING["enabled"] = True
        patcher = mock.patch.object(core, "_editing_available", return_value=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def choose(self, answers, edited=None, edit_text="valor", **kwargs):
        out = io.StringIO()
        with mock.patch.object(core, "timed_menu_choice", side_effect=list(answers)), \
                mock.patch.object(core, "edit_sensitive_value_temporarily", side_effect=edited or []) as edit, \
                mock.patch.object(core, "show_sensitive_value_temporarily") as show, contextlib.redirect_stdout(out):
            result = core._review_choice("valor", "prueba", True, 5, True, edit_text=edit_text, **kwargs)
        return result, edit, show, out.getvalue()

    def test_23_view_edits_and_returns_the_new_text(self):
        result, edit, show, text = self.choose(["v"], edited=["otro"])
        self.assertEqual(result, ("e", "otro"))
        edit.assert_called_once_with("valor", "prueba", 5)
        show.assert_not_called()
        self.assertIn("[V] Ver y editar", text)

    def test_24_unchanged_or_cancelled_edit_returns_to_the_menu(self):
        result, edit, _, text = self.choose(["v", "v", "c"], edited=["valor", None])
        self.assertEqual(result, ("c", None))
        self.assertEqual(edit.call_count, 2)
        self.assertEqual(text.count("[V] Ver y editar"), 3)

    def test_25_unsupported_window_falls_back_to_read_only_view(self):
        result, edit, show, _ = self.choose(["v", "r"], edited=[core.EditorUnsupported("baja")])
        self.assertEqual(result, ("r", None))
        show.assert_called_once_with("valor", "prueba")

    def test_26_without_edit_text_or_when_disabled_the_view_is_read_only(self):
        result, edit, show, text = self.choose(["v", "c"], edit_text=None)
        self.assertEqual(result, ("c", None))
        edit.assert_not_called()
        show.assert_called_once()
        self.assertIn("[V] Ver temporalmente", text)
        core._EDITING["enabled"] = False
        result, edit, show, text = self.choose(["v", "c"])
        edit.assert_not_called()
        self.assertIn("[V] Ver temporalmente", text)
        core._EDITING["enabled"] = True
        with mock.patch.object(core, "_editing_available", return_value=False):
            result, edit, show, text = self.choose(["v", "c"])
        edit.assert_not_called()

    def test_27_invalid_entries_offer_edit_but_not_confirm(self):
        out = io.StringIO()
        with mock.patch.object(core, "timed_menu_choice", side_effect=["v"]) as menu, \
                mock.patch.object(core, "edit_sensitive_value_temporarily", return_value="nuevo"), contextlib.redirect_stdout(out):
            result = core._review_choice("x", "prueba", False, 5, True, edit_text="x")
        self.assertEqual(result, ("e", "nuevo"))
        self.assertEqual(menu.call_args.args[1], {"v", "r", "q"})
        self.assertIn("[V] Ver y editar  [R] Reingresar  [Q] Cancelar", out.getvalue())

    def test_28_quit_and_disabled_view(self):
        with self.assertRaises(core.InputCancelledError):
            self.choose(["q"])
        out = io.StringIO()
        with mock.patch.object(core, "timed_menu_choice", side_effect=["v", "c"]), contextlib.redirect_stdout(out):
            result = core._review_choice("x", "prueba", True, 5, False, edit_text="x")
        self.assertEqual(result, ("c", None))
        self.assertIn("no está habilitada", out.getvalue())


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(core._EDITING.update, {"enabled": False})

    def test_29_a_typo_is_fixed_by_editing_without_reading_again(self):
        core._EDITING["enabled"] = True

        def validate(text):
            if text != "bien":
                raise ValueError("dato ficticio invalido")
            return text.upper()

        with mock.patch.object(core, "_editing_available", return_value=True), \
                mock.patch.object(core, "read_hidden_secret", side_effect=["mal"]) as reader, \
                mock.patch.object(core, "timed_menu_choice", side_effect=["v", "c"]), \
                mock.patch.object(core, "edit_sensitive_value_temporarily", return_value="bien"), quiet():
            result = core.get_reviewable_secure_input("", validate, "prueba", review_invalid=True)
        self.assertEqual(result, "BIEN")
        self.assertEqual(reader.call_count, 1)

    def test_30_an_edit_that_is_still_invalid_returns_to_the_invalid_menu(self):
        core._EDITING["enabled"] = True

        def validate(text):
            if text != "bien":
                raise ValueError("dato ficticio invalido")
            return text

        out = io.StringIO()
        with mock.patch.object(core, "_editing_available", return_value=True), \
                mock.patch.object(core, "read_hidden_secret", side_effect=["mal"]), \
                mock.patch.object(core, "timed_menu_choice", side_effect=["v", "v", "c"]) as menu, \
                mock.patch.object(core, "edit_sensitive_value_temporarily", side_effect=["peor", "bien"]), \
                contextlib.redirect_stdout(out):
            self.assertEqual(core.get_reviewable_secure_input("", validate, "prueba", review_invalid=True), "bien")
        self.assertEqual(out.getvalue().count("Entrada inválida"), 2)
        self.assertEqual([call.args[1] for call in menu.call_args_list],
                         [{"v", "r", "q"}, {"v", "r", "q"}, {"v", "c", "r", "q"}])

    def test_31_without_editing_nothing_changes(self):
        with mock.patch.object(core, "read_hidden_secret", side_effect=["a", "b"]) as reader, \
                mock.patch.object(core, "timed_menu_choice", side_effect=["v", "r", "c"]), \
                mock.patch.object(core, "show_sensitive_value_temporarily") as show, \
                mock.patch.object(core, "edit_sensitive_value_temporarily") as edit, quiet():
            self.assertEqual(core.get_reviewable_secure_input("", str.upper, "prueba"), "B")
        show.assert_called_once_with("a", "prueba")
        edit.assert_not_called()
        self.assertEqual(reader.call_count, 2)

    def test_32_passphrase_edit_is_normalized_and_can_be_emptied(self):
        core._EDITING["enabled"] = True
        out = io.StringIO()
        with mock.patch.object(core, "_editing_available", return_value=True), \
                mock.patch.object(core, "get_confirmed_secret", return_value="clave"), \
                mock.patch.object(core, "timed_menu_choice", side_effect=["v", "c"]), \
                mock.patch.object(core, "edit_sensitive_value_temporarily", return_value="cla\u0301ve "), \
                contextlib.redirect_stdout(out):
            result = core.get_secure_passphrase(review=True)
        self.assertEqual(result, unicodedata.normalize("NFKD", "cla\u0301ve "))
        self.assertIn("Passphrase editada: 7 caracteres", out.getvalue())
        with mock.patch.object(core, "_editing_available", return_value=True), \
                mock.patch.object(core, "get_confirmed_secret", return_value="clave"), \
                mock.patch.object(core, "timed_menu_choice", side_effect=["v"]), \
                mock.patch.object(core, "edit_sensitive_value_temporarily", return_value=""), quiet():
            self.assertEqual(core.get_secure_passphrase(review=True), "")

    def test_33_passphrase_reenter_and_legacy_paths_are_unchanged(self):
        with mock.patch.object(core, "get_confirmed_secret", side_effect=["a", "b"]), \
                mock.patch.object(core, "timed_menu_choice", side_effect=["r", "c"]), \
                mock.patch.object(core, "show_sensitive_value_temporarily"), quiet():
            self.assertEqual(core.get_secure_passphrase(review=True), "b")
        with mock.patch.object(core, "get_confirmed_secret", return_value="a"), \
                mock.patch.object(core, "timed_menu_choice", side_effect=AssertionError("sin menu")), quiet():
            self.assertEqual(core.get_secure_passphrase(), "a")


class ViewTests(unittest.TestCase):
    def view(self, columns, rows, keys, value=WORDS24):
        out = FakeOut()
        with mock.patch.object(sys, "stdout", out), sized(columns, rows), \
                mock.patch.object(core, "_editing_available", return_value=True), \
                mock.patch.object(core, "_make_editor_keys", return_value=keys):
            try:
                result = core.edit_sensitive_value_temporarily(value, "mnemonic", 30)
                error = None
            except core.EditorUnsupported as exc:
                result, error = None, exc
        emulator = Emulator(columns)
        emulator.feed("previa\r\n" + out.getvalue())
        return result, error, emulator, out.getvalue()

    def test_34_warning_value_and_editor_are_all_erased(self):
        for columns in (40, 80, 120):
            with self.subTest(columns=columns):
                keys = FakeKeys(["HOME", "Z"], ["ENTER"])
                result, error, emulator, raw = self.view(columns, 50, keys)
                self.assertEqual(result, "Z" + WORDS24)
                screen = emulator.everything()
                self.assertNotIn("abandon", screen)
                self.assertNotIn("ADVERTENCIA", screen)
                self.assertIn("previa", screen)
                self.assertIn("ADVERTENCIA", raw)

    def test_35_cancel_and_timeout(self):
        result, error, emulator, raw = self.view(60, 50, FakeKeys(["CANCEL"]))
        self.assertIsNone(result)
        self.assertNotIn("abandon", emulator.everything())
        result, error, emulator, raw = self.view(60, 50, FakeKeys(core.InputTimeoutError("plazo")))
        self.assertIsNone(result)
        self.assertIn("Tiempo agotado: se oculta la vista temporal.", emulator.everything())
        self.assertNotIn("abandon", emulator.everything())

    def test_36_low_window_or_no_editing_shows_nothing(self):
        result, error, emulator, raw = self.view(40, 10, FakeKeys())
        self.assertIsInstance(error, core.EditorUnsupported)
        self.assertEqual(raw, "")
        with mock.patch.object(core, "_editing_available", return_value=False), self.assertRaises(core.EditorUnsupported):
            core.edit_sensitive_value_temporarily("x", "y")


class WiringTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(core._EDITING.update, {"enabled": False})

    def args(self, **values):
        base = dict(words=None, entropy_bin=None, entropy_hex=None, mnemonic=None, mnemonic_incomplete=None,
                    passphrase="", network="testnet", silent_payments=None, audit_passphrase=False,
                    _sensitive_cli_options=())
        base.update(values)
        return SimpleNamespace(**base)

    def test_37_resolve_input_enables_editing_only_when_both_flags_are_true(self):
        for values, expected in (
                (dict(review_entries=True, edit_entries=True), True),
                (dict(review_entries=True, edit_entries=False), False),
                (dict(review_entries=True), False),
                (dict(review_entries=False, edit_entries=True), False),
                (dict(), False)):
            with self.subTest(values=values):
                core._EDITING["enabled"] = not expected
                with mock.patch.object(core, "timed_input", side_effect=core.InputCancelledError("fin")), quiet(), \
                        self.assertRaises(core.InputCancelledError):
                    core.resolve_input(self.args(**values), interactive=True)
                self.assertIs(core._EDITING["enabled"], expected)

    def test_38_main_sets_edit_entries_after_review_entries(self):
        import inspect
        source = inspect.getsource(core.main)
        line = "args.edit_entries = args.review_entries and _editing_available()"
        self.assertEqual(source.count(line), 1)
        self.assertLess(source.index("args.review_entries = _review_enabled(args.interactive)"), source.index(line))
        self.assertNotIn("get_reviewable", source)

    def test_39_export_password_never_uses_the_editor(self):
        import inspect
        source = inspect.getsource(core.main)
        for name in ("edit_line_in_place", "edit_sensitive_value_temporarily", "_EDITING", "LineEditor"):
            self.assertNotIn(name, source)


class EntryHelpTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(core._EDITING.update, {"enabled": False})

    def enable(self, available=True):
        core._EDITING["enabled"] = True
        patcher = mock.patch.object(core, "_editing_available", return_value=available)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_40_help_text_only_when_editing_is_active(self):
        self.assertEqual(core._entry_help_lines(), [])
        self.enable(available=False)
        self.assertEqual(core._entry_help_lines(), [])
        self.assertFalse(core._editing_active())
        self.enable(available=True)
        text = "\n".join(core._entry_help_lines())
        self.assertTrue(core._editing_active())
        for fragment in ("Pégalo o escríbelo: no se verá en pantalla.", "Pulsa Enter sin escribir nada para abrir el menú",
                         "usa V", "con flechas para corregir", "revisarlo y editarlo con V"):
            self.assertIn(fragment, text)

    def test_41_help_is_printed_once_before_the_hidden_prompt(self):
        self.enable()
        out = io.StringIO()
        seen = []

        def read(prompt):
            seen.append(out.getvalue())
            return "bien"

        with mock.patch.object(core, "read_hidden_secret", side_effect=read), \
                mock.patch.object(core, "timed_menu_choice", side_effect=["r", "c"]), contextlib.redirect_stdout(out):
            core.get_reviewable_secure_input("", str.upper, "prueba")
        self.assertIn("Cómo introducir el valor:", seen[0])
        self.assertEqual(out.getvalue().count("Cómo introducir el valor:"), 1)

    def test_42_empty_enter_shows_the_neutral_notice_and_v_types_the_value(self):
        self.enable()
        out = io.StringIO()
        with mock.patch.object(core, "read_hidden_secret", return_value="") as reader, \
                mock.patch.object(core, "timed_menu_choice", side_effect=["v", "c"]) as menu, \
                mock.patch.object(core, "edit_sensitive_value_temporarily", return_value="00" * 16) as edit, \
                contextlib.redirect_stdout(out):
            result = core.get_reviewable_entropy_hex()
        self.assertEqual(result, "00" * 16)
        edit.assert_called_once_with("", "entropía hexadecimal", core.DEFAULT_DECISION_TIMEOUT_SECONDS)
        self.assertEqual(reader.call_count, 1)
        text = out.getvalue()
        self.assertIn("No escribiste nada. Elige V para escribir el valor viendo el texto,", text)
        self.assertIn("R para volver a intentarlo a ciegas o Q para cancelar.", text)
        self.assertNotIn("Entrada inválida", text)
        self.assertEqual(menu.call_args_list[0].args[1], {"v", "r", "q"})
        self.assertEqual(menu.call_args_list[1].args[1], {"v", "c", "r", "q"})

    def test_43_without_editing_the_empty_entry_keeps_the_classic_message(self):
        out = io.StringIO()
        with mock.patch.object(core, "read_hidden_secret", return_value=""), \
                mock.patch.object(core, "timed_menu_choice", side_effect=["q"]), contextlib.redirect_stdout(out), \
                self.assertRaises(core.InputCancelledError):
            core.get_reviewable_entropy_hex()
        text = out.getvalue()
        self.assertIn("❌ Entrada inválida: La entropía hexadecimal está vacía.", text)
        self.assertNotIn("Cómo introducir el valor", text)
        self.assertNotIn("No escribiste nada", text)

    def test_44_a_typed_invalid_value_keeps_the_error_and_the_empty_notice_needs_review(self):
        self.enable()
        out = io.StringIO()
        with mock.patch.object(core, "read_hidden_secret", return_value="zz"), \
                mock.patch.object(core, "timed_menu_choice", side_effect=["q"]), contextlib.redirect_stdout(out), \
                self.assertRaises(core.InputCancelledError):
            core.get_reviewable_entropy_hex()
        self.assertIn("❌ Entrada inválida", out.getvalue())
        self.assertNotIn("No escribiste nada", out.getvalue())
        out = io.StringIO()
        with mock.patch.object(core, "read_hidden_secret", side_effect=["", "bien"]), \
                mock.patch.object(core, "timed_menu_choice", side_effect=["c"]), contextlib.redirect_stdout(out):
            core.get_reviewable_secure_input("", str.upper, "prueba", review_invalid=False)
        self.assertNotIn("No escribiste nada", out.getvalue())

    def test_45_the_passphrase_flow_has_no_entry_help(self):
        self.enable()
        out = io.StringIO()
        with mock.patch.object(core, "get_confirmed_secret", return_value="clave"), \
                mock.patch.object(core, "timed_menu_choice", side_effect=["c"]), contextlib.redirect_stdout(out):
            core.get_secure_passphrase(review=True)
        self.assertNotIn("Cómo introducir el valor", out.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
