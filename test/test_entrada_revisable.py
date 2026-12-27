"""Etapa 7B: entrada revisable de material sensible (V/C/R/Q), borrado de filas y respaldo de la entrada oculta.

Solo material ficticio o vectores publicos. No abre ventanas ni usa una terminal real: la limpieza de pantalla se
comprueba con un emulador minimo (saltos de linea, ajuste de linea y las secuencias que usa el programa).
Los ensayos en una terminal real se registran aparte.
"""
import contextlib
import inspect
import io
import os
import pathlib
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bip39_seed_report as core  # noqa: E402

MNEMONIC12 = "abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about"
WORDS24 = " ".join(["abandon"] * 23 + ["art"])
WORDS12 = " ".join(["abandon"] * 11 + ["about"])
WIDE = "我的密码短语" * 12
SEED_HEX = "000102030405060708090a0b0c0d0e0f"
XPRV = "xprv9s21ZrQH143K3QTDL4LXw2F7HEK3wJUD2nW2nRk4stbPy6cq3jPPqjiChkVvvNKmPGJxWUtg6LnF5kejMRNNU3TGtRBeJgk33yuGBxrMPHi"
PREVIOUS = "LINEA PREVIA NO SECRETA"


class Terminal:
    """Emulador minimo: ancho fijo, ajuste de linea diferido, \n, \r, ESC[nA y ESC[2K."""

    def __init__(self, columns, rows=300):
        self.columns = columns
        self.grid = [[" "] * columns for _ in range(rows)]
        self.row = self.col = self.last = 0
        self.pending = False

    def feed(self, text):
        index = 0
        while index < len(text):
            char = text[index]
            if char == "\x1b" and text[index + 1:index + 2] == "[":
                end = index + 2
                while text[end] not in "ABCDEFGHJKm":
                    end += 1
                code, command = text[index + 2:end], text[end]
                if command == "A":
                    self.row = max(0, self.row - int(code or 1))
                    self.pending = False
                elif command == "K" and code == "2":
                    self.grid[self.row] = [" "] * self.columns
                index = end + 1
                continue
            if char == "\n":
                self.row, self.col, self.pending = self.row + 1, 0, False
            elif char == "\r":
                self.col, self.pending = 0, False
            elif char in "\u200b\u200d\ufe0e\ufe0f":
                pass
            else:
                width = 2 if core._display_width(char) == 2 else 1
                if self.pending or self.col + width > self.columns:
                    self.row, self.col, self.pending = self.row + 1, 0, False
                self.grid[self.row][self.col] = char
                for extra in range(1, width):
                    self.grid[self.row][self.col + extra] = ""
                self.col += width
                if self.col >= self.columns:
                    self.col, self.pending = self.columns - 1, True
            self.last = max(self.last, self.row)
            index += 1

    def text(self):
        return "\n".join("".join(row).rstrip() for row in self.grid[:self.last + 1])


class FakeOut(io.StringIO):
    def isatty(self):
        return True

    def flush(self):
        pass


def screen_after(action, columns, lines=60, timeout=False):
    out = FakeOut()

    def fake_timed_input(prompt, timeout_seconds=360):
        out.write(prompt)
        if timeout:
            raise core.InputTimeoutError("plazo agotado")
        out.write("\n")
        return ""

    terminal = Terminal(columns)
    with mock.patch.object(sys, "stdout", out), \
            mock.patch.object(core, "timed_input", fake_timed_input), \
            mock.patch("os.get_terminal_size", return_value=os.terminal_size((columns, lines))):
        print(PREVIOUS)
        result = action()
    terminal.feed(out.getvalue())
    return terminal.text(), result


def quiet():
    return contextlib.redirect_stdout(io.StringIO())


def interactive_args(**overrides):
    values = dict(
        words=None, entropy_bin=None, entropy_hex=None, mnemonic=None, mnemonic_incomplete=None,
        passphrase="", network="testnet", silent_payments=None, audit_passphrase=False,
        _sensitive_cli_options=(),
    )
    values.update(overrides)
    return SimpleNamespace(**values)


class RowCountTests(unittest.TestCase):
    def test_01_display_width(self):
        self.assertEqual(core._display_width("abc"), 3)
        self.assertEqual(core._display_width("我"), 2)
        self.assertEqual(core._display_width("e\u0301"), 1)
        self.assertEqual(core._display_width("\u26a0\ufe0f"), 2)
        self.assertEqual(core._display_width("a\u200bb"), 2)

    def test_02_terminal_rows_and_size(self):
        with mock.patch("os.get_terminal_size", return_value=os.terminal_size((10, 30))):
            self.assertEqual(core._terminal_size(), (20, 30))
            self.assertEqual(core._terminal_rows(["x" * 45]), 3)
            self.assertEqual(core._terminal_rows(["", "a\nb"]), 3)
            self.assertEqual(core._terminal_rows(["x" * 20]), 1)
            self.assertEqual(core._terminal_rows(["x" * 21]), 2)
        with mock.patch("os.get_terminal_size", side_effect=OSError):
            self.assertEqual(core._terminal_size(), (80, 24))
            self.assertEqual(core._terminal_rows(["x" * 81]), 2)
        with mock.patch("os.get_terminal_size", return_value=SimpleNamespace(columns=50)):
            self.assertEqual(core._terminal_size(), (50, 24))
        with mock.patch("os.get_terminal_size", return_value=os.terminal_size((100, 2))):
            self.assertEqual(core._terminal_size(), (100, 5))

    def test_03_value_is_erased_at_every_width(self):
        for name, value in (("12 palabras", WORDS12), ("24 palabras", WORDS24), ("caracteres anchos", WIDE)):
            for columns in (40, 60, 80, 100, 120, 160):
                for timeout in (False, True):
                    with self.subTest(valor=name, columnas=columns, plazo_agotado=timeout):
                        screen, shown = screen_after(
                            lambda: core.show_sensitive_value_temporarily(value, "valor"), columns, timeout=timeout)
                        self.assertTrue(shown)
                        self.assertNotIn(value[:6], screen)
                        self.assertIn(PREVIOUS, screen)

    def test_04_old_fixed_clear_would_leak(self):
        def old_style():
            print("\nADVERTENCIA\n")
            print(f"valor:\n{WORDS24}")
            core.timed_input("\nPresiona Enter...")
            core.clear_sensitive_display(lines=4)

        screen, _ = screen_after(old_style, 80)
        self.assertIn("abandon", screen)

    def test_05_window_too_short_does_not_show_the_value(self):
        screen, shown = screen_after(lambda: core.show_sensitive_value_temporarily(WORDS24, "valor"), 120, lines=10)
        self.assertFalse(shown)
        self.assertNotIn("abandon", screen)
        self.assertIn("demasiado baja", screen)

    def test_06_timeout_message_after_clearing(self):
        screen, shown = screen_after(
            lambda: core.show_sensitive_value_temporarily(WORDS12, "valor"), 80, timeout=True)
        self.assertTrue(shown)
        self.assertIn("Tiempo agotado: se oculta la vista temporal.", screen)
        self.assertNotIn("abandon", screen)

    def test_07_clear_failure_is_reported(self):
        out = FakeOut()
        with mock.patch.object(sys, "stdout", out), \
                mock.patch("os.get_terminal_size", return_value=os.terminal_size((80, 40))), \
                mock.patch.object(core, "timed_input", return_value=""), \
                mock.patch.object(core, "clear_sensitive_display", return_value=False):
            self.assertTrue(core.show_sensitive_value_temporarily("dato ficticio", "valor"))
        self.assertIn("No fue posible limpiar visualmente", out.getvalue())


class ReviewMenuTests(unittest.TestCase):
    def run_input(self, hidden, choices, validator=str.upper, **kwargs):
        with mock.patch.object(core, "read_hidden_secret", side_effect=hidden) as reader, \
                mock.patch.object(core, "timed_menu_choice", side_effect=choices) as menu, \
                mock.patch.object(core, "show_sensitive_value_temporarily") as show, quiet():
            result = core.get_reviewable_secure_input("", validator, "prueba", **kwargs)
        return result, reader, menu, show

    def test_08_view_does_not_ask_for_the_value_again(self):
        result, reader, menu, show = self.run_input(["bien"], ["v", "c"])
        self.assertEqual(result, "BIEN")
        self.assertEqual(reader.call_count, 1)
        self.assertEqual(menu.call_count, 2)
        show.assert_called_once_with("bien", "prueba")

    def test_09_reenter_asks_again_and_cancel_raises(self):
        result, reader, _, _ = self.run_input(["uno", "dos"], ["r", "c"])
        self.assertEqual(result, "DOS")
        self.assertEqual(reader.call_count, 2)
        with self.assertRaises(core.InputCancelledError):
            self.run_input(["uno"], ["q"])

    def test_10_invalid_entry_without_review_asks_directly(self):
        def validate(value):
            if value != "bien":
                raise ValueError("dato ficticio invalido")
            return value.upper()

        result, reader, menu, _ = self.run_input(["mal", "bien"], ["c"], validator=validate)
        self.assertEqual(result, "BIEN")
        self.assertEqual(reader.call_count, 2)
        self.assertEqual(menu.call_count, 1)

    def test_11_invalid_entry_with_review_offers_view_without_confirm(self):
        def validate(value):
            if value != "bien":
                raise ValueError("dato ficticio invalido")
            return value.upper()

        result, reader, menu, show = self.run_input(
            ["mal", "bien"], ["v", "r", "c"], validator=validate, review_invalid=True)
        self.assertEqual(result, "BIEN")
        self.assertEqual(reader.call_count, 2)
        show.assert_called_once_with("mal", "prueba")
        self.assertEqual(menu.call_args_list[0].args[1], {"v", "r", "q"})
        self.assertEqual(menu.call_args_list[2].args[1], {"v", "c", "r", "q"})

    def test_12_confirm_is_not_accepted_for_an_invalid_entry(self):
        def validate(value):
            raise ValueError("siempre invalido")

        with self.assertRaises(core.InputCancelledError):
            self.run_input(["mal"], ["c", "q"], validator=validate, review_invalid=True)

    def test_13_visible_review_can_be_disabled(self):
        result, _, _, show = self.run_input(["bien"], ["v", "c"], allow_visible_review=False)
        self.assertEqual(result, "BIEN")
        show.assert_not_called()

    def test_14_menu_timeout_propagates(self):
        with self.assertRaises(core.InputTimeoutError):
            self.run_input(["bien"], core.InputTimeoutError("plazo"))


class ValidatorTests(unittest.TestCase):
    def test_15_mnemonic_validators(self):
        self.assertEqual(core.validate_mnemonic_entry("  " + MNEMONIC12 + " "), MNEMONIC12)
        with self.assertRaises(ValueError):
            core.validate_mnemonic_entry(MNEMONIC12.replace("about", "abandon"))
        self.assertEqual(core.validate_incomplete_mnemonic_entry(" ".join(["abandon"] * 11)), " ".join(["abandon"] * 11))
        for bad in (MNEMONIC12, "abandon " * 10, " ".join(["abandon"] * 10 + ["zzzz"])):
            with self.assertRaises(ValueError):
                core.validate_incomplete_mnemonic_entry(bad)
        try:
            core.validate_incomplete_mnemonic_entry(" ".join(["abandon"] * 10 + ["zzzzsecreto"]))
        except ValueError as exc:
            self.assertNotIn("zzzzsecreto", str(exc))
            self.assertIn("11", str(exc))

    def test_16_entropy_and_seed_validators(self):
        self.assertEqual(core.validate_entropy_hex_entry(" " + "00" * 16 + " "), "00" * 16)
        self.assertEqual(core.validate_entropy_bin_entry("0" * 128 + " "), "0" * 128)
        self.assertEqual(core.validate_bip32_seed_entry(SEED_HEX), bytes.fromhex(SEED_HEX))
        for function, bad in ((core.validate_entropy_hex_entry, "00" * 15), (core.validate_entropy_hex_entry, "zz" * 16),
                              (core.validate_entropy_bin_entry, "0" * 100), (core.validate_entropy_bin_entry, "2" * 128),
                              (core.validate_bip32_seed_entry, "00" * 3)):
            with self.assertRaises(ValueError):
                function(bad)

    def test_17_extended_key_validator_uses_the_expected_network(self):
        key, info = core.make_extended_key_validator(None)(" " + XPRV + " ")
        self.assertEqual((key, info["network"], info["is_private"]), (XPRV, "mainnet", True))
        with self.assertRaises(ValueError) as caught:
            core.make_extended_key_validator("testnet")(XPRV)
        self.assertNotIn(XPRV, str(caught.exception))


class EntryFlowTests(unittest.TestCase):
    def resolve(self, args, answers, hidden, menu=("c",), passphrase=("", None)):
        with mock.patch.object(core, "timed_input", side_effect=list(answers)), \
                mock.patch.object(core, "read_hidden_secret", side_effect=list(hidden)), \
                mock.patch.object(core, "timed_menu_choice", side_effect=list(menu)) as menu_mock, \
                mock.patch.object(core, "select_passphrase_source", return_value=passphrase) as source, quiet():
            result = core.resolve_input(args, interactive=True)
        return result, menu_mock, source

    def test_18_each_import_option_is_reviewed_when_enabled(self):
        cases = (
            ("2", "00" * 16, "entropy_hex"),
            ("3", "0" * 128, "entropy_bin"),
            ("4", MNEMONIC12, "mnemonic"),
        )
        for choice, text, mode in cases:
            with self.subTest(opcion=choice):
                args = interactive_args(review_entries=True)
                result, menu, source = self.resolve(args, [choice], [text])
                self.assertEqual(result[3], mode)
                self.assertEqual(menu.call_count, 1)
                source.assert_called_once_with(review=True)
        args = interactive_args(review_entries=True)
        result, menu, _ = self.resolve(args, ["6"], [SEED_HEX])
        self.assertEqual((result[0], result[3]), (bytes.fromhex(SEED_HEX), core.BIP32_DIRECT_MODE))
        self.assertEqual(menu.call_count, 1)
        args = interactive_args(review_entries=True, network=None)
        result, menu, _ = self.resolve(args, ["7"], [XPRV])
        self.assertEqual((result[0], result[3], args.network), (XPRV, core.EXTENDED_KEY_MODE, "mainnet"))
        self.assertEqual(menu.call_count, 1)

    def test_19_incomplete_mnemonic_is_reviewed(self):
        args = interactive_args(review_entries=True)
        result, menu, _ = self.resolve(args, ["5", "1"], [" ".join(["abandon"] * 11)])
        self.assertEqual(result[3], "mnemonic_incomplete")
        self.assertEqual(len(result[1].split()), 12)
        self.assertEqual(menu.call_count, 1)

    def test_20_typo_can_be_viewed_and_retyped_without_restarting(self):
        args = interactive_args(review_entries=True)
        bad = MNEMONIC12.replace("about", "abandon")
        with mock.patch.object(core, "show_sensitive_value_temporarily") as show:
            result, menu, _ = self.resolve(args, ["4"], [bad, MNEMONIC12], menu=("v", "r", "c"))
        self.assertEqual(result[1], MNEMONIC12)
        show.assert_called_once_with(bad, "mnemonic")

    def test_21_without_the_flag_the_legacy_hidden_read_is_unchanged(self):
        for args in (interactive_args(), interactive_args(review_entries=False)):
            result, _, source = self.resolve(args, ["4"], [" " + MNEMONIC12 + " "], menu=())
            self.assertEqual(result[3], "mnemonic")
            source.assert_called_once_with()

    def test_22_legacy_extended_key_read_is_unchanged(self):
        args = interactive_args(network=None)
        result, _, _ = self.resolve(args, ["7"], [XPRV], menu=())
        self.assertEqual(result[3], core.EXTENDED_KEY_MODE)


class PassphraseReviewTests(unittest.TestCase):
    def run_passphrase(self, hidden, menu, **kwargs):
        with mock.patch.object(core, "read_hidden_secret", side_effect=list(hidden)) as reader, \
                mock.patch.object(core, "timed_menu_choice", side_effect=list(menu)) as menu_mock, \
                mock.patch.object(core, "show_sensitive_value_temporarily") as show, quiet():
            result = core.get_secure_passphrase(**kwargs)
        return result, reader, menu_mock, show

    def test_23_legacy_passphrase_has_no_menu(self):
        with mock.patch.object(core, "timed_menu_choice", side_effect=AssertionError("sin menu")):
            result, reader, _, _ = self.run_passphrase(["a", "a"], [])
        self.assertEqual(result, "a")
        self.assertEqual(reader.call_count, 2)

    def test_24_review_shows_markers_and_length(self):
        result, _, _, show = self.run_passphrase(["pass ", "pass "], ["v", "c"], review=True)
        self.assertEqual(result, "pass ")
        shown = show.call_args.args[0]
        self.assertIn("«pass »", shown)
        self.assertIn("5 caracteres", shown)

    def test_25_reenter_repeats_both_hidden_fields_and_cancel_raises(self):
        result, reader, _, _ = self.run_passphrase(["a", "a", "b", "b"], ["r", "c"], review=True)
        self.assertEqual(result, "b")
        self.assertEqual(reader.call_count, 4)
        with self.assertRaises(core.InputCancelledError):
            self.run_passphrase(["a", "a"], ["q"], review=True)

    def test_26_empty_passphrase_skips_the_review(self):
        result, reader, menu, _ = self.run_passphrase(["", ""], [], review=True)
        self.assertEqual(result, "")
        menu.assert_not_called()

    def test_27_select_source_forwards_the_flag(self):
        for review, expected in ((True, mock.call(review=True)), (False, mock.call())):
            with mock.patch.object(core, "timed_input", return_value="1"), \
                    mock.patch.object(core, "get_secure_passphrase", return_value="p") as getter, quiet():
                result = core.select_passphrase_source(review=review) if review else core.select_passphrase_source()
            self.assertEqual(result, ("p", None))
            self.assertEqual(getter.call_args, expected)


class WiringTests(unittest.TestCase):
    def test_28_export_password_is_never_reviewable(self):
        source = inspect.getsource(core.main)
        self.assertRegex(source, r'get_secure_input\(\s*"Contraseña para cifrar el reporte')
        self.assertNotIn("get_reviewable", source)
        self.assertNotIn("review_invalid", source)

    def test_29_main_enables_the_review_only_in_interactive_mode(self):
        source = inspect.getsource(core.main)
        self.assertEqual(source.count("args.review_entries = _review_enabled(args.interactive)"), 1)
        self.assertLess(source.index("args = parser.parse_args()"), source.index("args.review_entries"))

    def test_30_legacy_secure_getters_keep_their_contract(self):
        for function in (core.get_secure_mnemonic, core.get_secure_entropy_hex, core.get_secure_entropy_bin):
            with mock.patch.object(core, "read_hidden_secret", return_value=" dato ficticio "), quiet():
                self.assertEqual(function(), "dato ficticio")

    def test_31_reviewable_getters_print_their_header(self):
        for function, kwargs, text in ((core.get_reviewable_mnemonic, {}, "Ingresa la mnemonic"),
                                       (core.get_reviewable_mnemonic, {"incomplete": True}, "incompleta")):
            out = io.StringIO()
            with mock.patch.object(core, "read_hidden_secret", return_value=MNEMONIC12 if not kwargs else " ".join(["abandon"] * 11)), \
                    mock.patch.object(core, "timed_menu_choice", return_value="c"), contextlib.redirect_stdout(out):
                function(**kwargs)
            self.assertIn(text, out.getvalue())


class SafetyTests(unittest.TestCase):
    """Regresion del bloqueo del equipo: una respuesta fija e invalida no puede dar un bucle sin fin."""

    def test_32_review_needs_an_interactive_session_with_a_real_terminal(self):
        def tty(value):
            return SimpleNamespace(isatty=lambda: value)

        for interactive, stdin_ok, stdout_ok, expected in (
                (True, True, True, True), (False, True, True, False), (True, False, True, False),
                (True, True, False, False), (True, False, False, False)):
            with self.subTest(interactive=interactive, stdin=stdin_ok, stdout=stdout_ok):
                with mock.patch.object(sys, "stdin", tty(stdin_ok)), mock.patch.object(sys, "stdout", tty(stdout_ok)):
                    self.assertIs(core._review_enabled(interactive), expected)

    def test_33_menu_gives_up_after_repeated_invalid_answers(self):
        reads = []

        def constant(prompt, timeout_seconds=360):
            reads.append(prompt)
            if len(reads) > 200:
                raise AssertionError("bucle sin fin")
            return "6"

        with mock.patch.object(core, "timed_input", constant), quiet():
            with self.assertRaises(core.InputCancelledError):
                core.timed_menu_choice("Opcion: ", {"c", "q"})
        self.assertEqual(len(reads), core.MAX_INVALID_MENU_ANSWERS)
        answers = iter(["x"] * 5 + ["C"])
        with mock.patch.object(core, "timed_input", lambda prompt, timeout_seconds=360: next(answers)), quiet():
            self.assertEqual(core.timed_menu_choice("Opcion: ", {"c", "q"}), "c")

    def run_main_with_fixed_answer(self, review):
        reads = []

        def constant(prompt, timeout_seconds=360):
            reads.append(prompt)
            if len(reads) > 200:
                raise AssertionError("bucle sin fin")
            return "6"

        import tempfile
        with tempfile.TemporaryDirectory(prefix="bip39-7b-") as directory:
            argv = ["bip39_seed_report.py", "-i", "-n", "testnet", "-o", os.path.join(directory, "reporte.json")]
            with mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(core, "timed_input", constant), \
                    mock.patch.object(core, "read_hidden_secret", return_value="zz"), \
                    mock.patch.object(core, "verify_against_bip39_official", return_value=True), \
                    mock.patch.object(core, "get_secure_input", return_value="clave-ficticia-larga"), \
                    mock.patch.object(core, "_review_enabled", return_value=review), \
                    mock.patch.object(core, "export_seed_report") as export, quiet():
                with self.assertRaises(SystemExit) as stopped:
                    core.main()
        export.assert_not_called()
        return stopped.exception.code, len(reads)

    def test_34_invalid_seed_with_a_fixed_answer_ends_without_exporting(self):
        for review in (False, True):
            with self.subTest(revision=review):
                code, reads = self.run_main_with_fixed_answer(review)
                self.assertEqual(code, 1)
                self.assertLessEqual(reads, core.MAX_INVALID_MENU_ANSWERS + 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
