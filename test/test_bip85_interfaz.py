"""Etapa 8B-1: BIP-85 en el programa (opcion de menu, banderas, contexto y vista del reporte).

Solo material ficticio. La derivacion BIP-85 ya esta cubierta por test_bip85.py; aqui se comprueba que el hijo se integra
como una entrada ordinaria (mnemonic, seed BIP32 directa o clave extendida) con un bloque `bip85` y que el padre no se guarda.
"""
import argparse
import contextlib
import io
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
for path in (str(ROOT), str(pathlib.Path(__file__).resolve().parent)):
    if path not in sys.path:
        sys.path.insert(0, path)

import bip39_seed_report as core  # noqa: E402
from test_bip85 import ABANDON, Reference, b58encode  # noqa: E402

SCRIPT = ROOT / "bip39_seed_report.py"
ABANDON_FINGERPRINT = "73c5da0a"


def make_args(**overrides):
    values = dict(
        words=None, entropy_bin="", entropy_hex="", mnemonic="", mnemonic_incomplete="", passphrase="", network="mainnet",
        bitcoin_core_legacy=False, silent_payments=False, audit_passphrase=False, interactive=False, show_all=False,
        review_entries=False, edit_entries=False, bip85=None, bip85_words=None, bip85_index=None,
    )
    values.update(overrides)
    return argparse.Namespace(**values)


def selection(application="bip39", words=12, index=0, passphrase="", parent=ABANDON):
    return {"application": application, "words": words, "index": index, "parent_mnemonic": parent, "parent_passphrase": passphrase}


def reference_for(passphrase=""):
    return Reference.from_seed(core.mnemonic_seed(ABANDON, passphrase))


def run_cli(*arguments):
    result = subprocess.run([sys.executable, "-B", str(SCRIPT), *arguments], capture_output=True, text=True, timeout=120,
                            stdin=subprocess.DEVNULL, cwd=str(ROOT))
    return result.returncode, result.stdout + result.stderr


class ArgumentTests(unittest.TestCase):
    def test_01_index_parser(self):
        self.assertEqual(core.parse_bip85_index("0"), 0)
        self.assertEqual(core.parse_bip85_index(" 2147483647 "), 2147483647)
        for bad in ("", "-1", "2147483648", "01x", "1.0", "１２", "12345678901", None, "٣"):
            with self.subTest(bad=bad), self.assertRaises(argparse.ArgumentTypeError):
                core.parse_bip85_index(bad)

    def test_02_argument_validation(self):
        core.validate_bip85_arguments(make_args())
        core.validate_bip85_arguments(make_args(bip85="bip39", bip85_words=24, bip85_index=3, mnemonic=ABANDON, passphrase="x"))
        core.validate_bip85_arguments(make_args(bip85="xprv"))
        bad_cases = (
            make_args(bip85_words=12), make_args(bip85_index=1), make_args(bip85="wif"),
            make_args(bip85="hd-seed-wif", bip85_words=12), make_args(bip85="xprv", bip85_words=18),
            make_args(bip85="bip39", words=12), make_args(bip85="bip39", entropy_hex="00" * 16),
            make_args(bip85="bip39", entropy_bin="0" * 128), make_args(bip85="bip39", mnemonic_incomplete="abandon"),
            make_args(bip85="bip39", audit_passphrase=True),
        )
        for index, args in enumerate(bad_cases):
            with self.subTest(case=index), self.assertRaises(ValueError):
                core.validate_bip85_arguments(args)

    def test_03_command_line_rejects_inconsistent_options(self):
        for arguments, expected in (
            (("--bip85-index", "3"), "requieren --bip85"),
            (("--bip85", "bip39", "-w", "12"), "no se combina"),
            (("--bip85", "xprv", "--bip85-words", "12"), "solo aplica a --bip85 bip39"),
            (("--bip85", "bip39", "--bip85-index", "2147483648"), "entre 0 y 2147483647"),
            (("--bip85", "bip39", "--bip85-index", "-1"), "entre 0 y 2147483647"),
            (("--bip85", "bip39", "--bip85-words", "15"), "invalid choice"),
            (("--bip85", "otro"), "invalid choice"),
        ):
            with self.subTest(arguments=arguments):
                code, output = run_cli(*arguments)
                self.assertEqual(code, 2)
                self.assertIn(expected, output)

    def test_04_help_lists_the_options(self):
        code, output = run_cli("--help")
        self.assertEqual(code, 0)
        for option in ("--bip85 ", "--bip85-words", "--bip85-index"):
            self.assertIn(option, output)


class ContextTests(unittest.TestCase):
    def test_05_mnemonic_child_is_an_ordinary_mnemonic_report(self):
        data = core.build_bip85_context(make_args(), selection(words=12, index=0))
        expected = core.entropy_to_mnemonic(reference_for().entropy("m/83696968'/39'/0'/12'/0'")[:16])
        self.assertEqual(data["input_mode"], "mnemonic")
        self.assertEqual(data["mnemonic"], expected)
        self.assertFalse(data["passphrase_used"])
        self.assertEqual(data["network"], "mainnet")
        block = data["bip85"]
        self.assertEqual(block["application"], "bip39")
        self.assertEqual((block["index"], block["path"]), (0, "m/83696968'/39'/0'/12'/0'"))
        self.assertEqual(block["parameters"], {"language": "english", "words": 12})
        self.assertEqual(block["parent"], {"fingerprint": ABANDON_FINGERPRINT, "input": "mnemonic", "passphrase_used": False})
        keys = list(data)
        self.assertEqual(keys.index("bip85"), keys.index("fingerprints") + 1)
        self.assertIn("derivations", data)

    def test_06_other_lengths_indexes_passphrase_and_testnet(self):
        for words, size in ((18, 24), (24, 32)):
            for index in (5, 2 ** 31 - 1):
                for network in ("mainnet", "testnet"):
                    with self.subTest(words=words, index=index, network=network):
                        data = core.build_bip85_context(make_args(network=network), selection(words=words, index=index, passphrase="TREZOR"))
                        path = f"m/83696968'/39'/0'/{words}'/{index}'"
                        entropy = reference_for("TREZOR").entropy(path)[:size]
                        self.assertEqual(data["mnemonic"], core.entropy_to_mnemonic(entropy))
                        self.assertEqual(data["bip85"]["path"], path)
                        self.assertTrue(data["bip85"]["parent"]["passphrase_used"])
                        self.assertNotEqual(data["bip85"]["parent"]["fingerprint"], ABANDON_FINGERPRINT)
                        self.assertFalse(data["passphrase_used"])
                        self.assertEqual(data["network"], network)

    def test_07_hd_seed_wif_child_is_a_direct_bip32_seed(self):
        for network, prefix, version in (("mainnet", "K", b"\x80"), ("testnet", "c", b"\xef")):
            data = core.build_bip85_context(make_args(network=network), selection("hd-seed-wif", None, 0))
            entropy = reference_for().entropy("m/83696968'/2'/0'")[:32]
            self.assertEqual(data["input_mode"], core.BIP32_DIRECT_MODE)
            self.assertEqual(data["bip32_seed_hex"], entropy.hex())
            wif = data["bip85"]["output"]["hd_seed_wif"]
            self.assertEqual(wif, b58encode(version + entropy + b"\x01"))
            self.assertEqual(wif, core.bitcoin_core_hdseed_wif(entropy, network))
            self.assertIn(wif[0], (prefix, "L") if network == "mainnet" else (prefix,))
            self.assertEqual(data["bip85"]["parameters"], {"entropy_bytes": 32})

    def test_08_xprv_child_is_a_master_extended_key(self):
        for network, prefix in (("mainnet", "xprv"), ("testnet", "tprv")):
            data = core.build_bip85_context(make_args(network=network), selection("xprv", None, 2))
            entropy = reference_for().entropy("m/83696968'/32'/2'")
            version = bytes.fromhex("0488ade4" if network == "mainnet" else "04358394")
            expected = b58encode(version + bytes(9) + entropy[:32] + b"\x00" + entropy[32:])
            self.assertEqual(data["input_mode"], core.EXTENDED_KEY_MODE)
            self.assertEqual(data["extended_key_input"], expected)
            self.assertTrue(expected.startswith(prefix))
            self.assertEqual(data["extended_key_mode"], "master")
            self.assertEqual(data["extended_key_info"]["depth"], 0)
            self.assertEqual(data["bip85"]["parameters"], {})
            self.assertNotIn("output", data["bip85"])

    def test_09_optional_profiles_follow_the_child_mode(self):
        args = make_args(bitcoin_core_legacy=True, silent_payments=True)
        for application, words in (("bip39", 12), ("hd-seed-wif", None)):
            data = core.build_bip85_context(args, selection(application, words, 1))
            self.assertEqual(set(data["optional_profiles"]), {core.BITCOIN_CORE_LEGACY_PROFILE, core.SILENT_PAYMENTS_PROFILE})
        with self.assertRaises((ValueError, core.ExtendedKeyError)):
            core.build_bip85_context(args, selection("xprv", None, 1))
        data = core.build_bip85_context(make_args(bitcoin_core_legacy=True), selection("xprv", None, 1))
        self.assertIn(core.BITCOIN_CORE_LEGACY_PROFILE, data["optional_profiles"])

    def test_10_the_parent_is_never_stored(self):
        parent_seed = core.mnemonic_seed(ABANDON, "secreto-padre")
        for application, words in (("bip39", 12), ("hd-seed-wif", None), ("xprv", None)):
            data = core.build_bip85_context(make_args(), selection(application, words, 0, "secreto-padre"))
            text = json.dumps(data, ensure_ascii=False)
            self.assertNotIn(ABANDON, text)
            self.assertNotIn("secreto-padre", text)
            self.assertNotIn(parent_seed.hex(), text)
            self.assertNotIn(core.bip32_root_node(parent_seed, "mainnet").PrivateKey().Raw().ToBytes().hex(), text)

    def test_11_notices_and_views(self):
        for application, words in (("bip39", 12), ("hd-seed-wif", None), ("xprv", None)):
            data = core.build_bip85_context(make_args(), selection(application, words, 4))
            for note in core.BIP85_REPORT_NOTES:
                self.assertIn(note, data["report_notices"]["input"])
            summary = core.format_report(data, terminal_mode=True, hide_sensitive=True)
            self.assertIn("[BIP-85 · clave hija]", summary)
            self.assertIn(data["bip85"]["path"], summary)
            self.assertIn("Huella del padre: " + ABANDON_FINGERPRINT, summary)
        for application, words in (("bip39", 12), ("hd-seed-wif", None), ("xprv", None)):
            data = core.build_bip85_context(make_args(), selection(application, words, 4))
            full = core.format_report(data, terminal_mode=False, hide_sensitive=False)
            self.assertIn("CLAVE HIJA BIP-85", full)
            self.assertIn("Parent fingerprint: " + ABANDON_FINGERPRINT, full)
        wif_data = core.build_bip85_context(make_args(), selection("hd-seed-wif", None, 4))
        wif = wif_data["bip85"]["output"]["hd_seed_wif"]
        self.assertNotIn(wif, core.format_report(wif_data, terminal_mode=True, hide_sensitive=True))
        self.assertIn(wif, core.format_report(wif_data, terminal_mode=False, hide_sensitive=False))
        self.assertEqual(core.bip85_summary_lines({}), [])
        self.assertEqual(core.bip85_report_lines({}, True), [])

    def test_12_unknown_application_is_rejected(self):
        with self.assertRaises(ValueError):
            core.build_bip85_context(make_args(), selection("nostr", None, 0))

    def test_13_encrypted_export_round_trip(self):
        data = core.build_bip85_context(make_args(network="testnet"), selection("bip39", 24, 7))
        with tempfile.TemporaryDirectory() as folder:
            final = core.export_seed_report(data, str(pathlib.Path(folder) / "reporte.json"), "json", password="contraseña de prueba")
            plain = core.decrypt_report_content(pathlib.Path(final).read_text(encoding="utf-8"), "contraseña de prueba")
        restored = json.loads(plain)
        self.assertEqual(restored["bip85"], data["bip85"])
        self.assertEqual(restored["mnemonic"], data["mnemonic"])
        self.assertNotIn(ABANDON, plain)


class FlowTests(unittest.TestCase):
    def interactive(self, args, answers, mnemonic=ABANDON, passphrase="pw", asks_sp=False):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), \
                mock.patch.object(core, "timed_input", side_effect=list(answers)) as asked, \
                mock.patch.object(core, "get_secure_mnemonic", return_value=mnemonic) as secure, \
                mock.patch.object(core, "get_reviewable_mnemonic", return_value=mnemonic) as reviewable, \
                mock.patch.object(core, "get_secure_passphrase", return_value=passphrase) as phrase, \
                mock.patch.object(core, "ask_silent_payments_profile", return_value=asks_sp) as sp:
            result = core.resolve_input(args, interactive=True)
        return result, printed.getvalue(), asked, secure, reviewable, phrase, sp

    def test_14_menu_lists_option_8_and_rejects_9(self):
        result, shown, asked, *_ = self.interactive(make_args(interactive=True, network=None), ["9", "8", "1", "1", "x", "5", "1"])
        self.assertIn("[8] Derivar una clave hija BIP-85", shown)
        self.assertIn("entre 1 y 8", shown)
        self.assertEqual(asked.call_args_list[0].args[0], "Opción [1-8]: ")

    def test_15_menu_flow_for_mnemonic_child(self):
        args = make_args(interactive=True, network=None)
        (result, shown, asked, secure, reviewable, phrase, sp) = self.interactive(args, ["8", "1", "3", "x", "5", "2"], passphrase="pw")
        picked, mnemonic, recovered, mode = result
        self.assertEqual(mode, core.BIP85_MODE)
        self.assertEqual((mnemonic, recovered), (None, None))
        self.assertEqual(picked, selection("bip39", 24, 5, "pw"))
        self.assertEqual(args.network, "testnet")
        self.assertEqual(args.passphrase, "")
        secure.assert_called_once()
        reviewable.assert_not_called()
        phrase.assert_called_once_with()
        sp.assert_called_once()
        self.assertIn("Índice inválido", shown)
        self.assertIn("PADRE", shown)

    def test_16_enter_selects_index_zero_and_wif_asks_about_silent_payments(self):
        args = make_args(interactive=True, network="mainnet")
        (result, _, _, _, _, _, sp) = self.interactive(args, ["8", "2", ""], asks_sp=True)
        self.assertEqual(result[0], selection("hd-seed-wif", None, 0, "pw"))
        sp.assert_called_once()
        self.assertTrue(args.silent_payments)

    def test_17_xprv_child_skips_the_silent_payments_question(self):
        args = make_args(interactive=True, network="mainnet")
        (result, _, _, _, _, _, sp) = self.interactive(args, ["8", "3", "7"])
        self.assertEqual(result[0], selection("xprv", None, 7, "pw"))
        sp.assert_not_called()
        self.assertFalse(args.silent_payments)

    def test_18_flag_skips_the_menu_and_asks_only_for_the_parent(self):
        args = make_args(interactive=True, network="mainnet", bip85="xprv", bip85_index=9)
        (result, shown, asked, secure, _, phrase, sp) = self.interactive(args, [])
        self.assertEqual(result[0], selection("xprv", None, 9, "pw"))
        asked.assert_not_called()
        secure.assert_called_once()
        self.assertNotIn("ENTRADA", shown)
        sp.assert_not_called()

    def test_19_review_mode_uses_the_reviewable_prompts(self):
        args = make_args(interactive=True, network="mainnet", bip85="bip39", review_entries=True)
        (result, _, _, secure, reviewable, phrase, _) = self.interactive(args, [])
        self.assertEqual(result[0], selection("bip39", 12, 0, "pw"))
        reviewable.assert_called_once_with()
        secure.assert_not_called()
        phrase.assert_called_once_with(review=True)

    def test_20_cli_parent_and_passphrase_skip_the_prompts(self):
        args = make_args(interactive=True, network="mainnet", bip85="bip39", bip85_words=18, mnemonic=ABANDON, passphrase="cli")
        (result, _, asked, secure, reviewable, phrase, _) = self.interactive(args, [])
        self.assertEqual(result[0], selection("bip39", 18, 0, "cli"))
        for mocked in (asked, secure, reviewable, phrase):
            mocked.assert_not_called()

    def test_21_non_interactive_selection(self):
        args = make_args(bip85="bip39", bip85_words=24, bip85_index=3, mnemonic=ABANDON, passphrase="x")
        picked, mnemonic, recovered, mode = core.resolve_input(args, interactive=False)
        self.assertEqual((picked, mnemonic, recovered, mode), (selection("bip39", 24, 3, "x"), None, None, core.BIP85_MODE))
        with self.assertRaises(ValueError) as caught:
            core.resolve_input(make_args(bip85="bip39"), interactive=False)
        self.assertIn("--mnemonic", str(caught.exception))
        with self.assertRaises(ValueError):
            core.resolve_input(make_args(bip85="bip39", mnemonic="abandon abandon abandon"), interactive=False)

    def test_22_build_context_dispatches_to_bip85(self):
        args = make_args(bip85="hd-seed-wif", bip85_index=2, mnemonic=ABANDON)
        data = core.build_context(args, interactive=False)
        self.assertEqual(data["bip85"]["path"], "m/83696968'/2'/2'")
        self.assertEqual(data["input_mode"], core.BIP32_DIRECT_MODE)
        self.assertEqual(args.passphrase, "")
        self.assertEqual(args.mnemonic, ABANDON)


class SilentPaymentsWithXprvTests(unittest.TestCase):
    """Detalle de la 8B: --silent-payments con --bip85 xprv se rechaza al validar los argumentos, antes de pedir secretos."""

    def test_01_xprv_rejects_silent_payments_in_the_argument_validation(self):
        with self.assertRaises(ValueError) as caught:
            core.validate_bip85_arguments(make_args(bip85="xprv", silent_payments=True))
        self.assertIn("--silent-payments", str(caught.exception))
        self.assertIn("--bip85 xprv", str(caught.exception))

    def test_02_the_other_applications_still_accept_silent_payments(self):
        core.validate_bip85_arguments(make_args(bip85="bip39", bip85_words=12, silent_payments=True))
        core.validate_bip85_arguments(make_args(bip85="hd-seed-wif", silent_payments=True))
        core.validate_bip85_arguments(make_args(bip85="xprv", silent_payments=False))

    def test_03_menu_path_rejects_silent_payments_with_xprv_before_asking_for_the_parent(self):
        from unittest import mock
        args = make_args(interactive=True, silent_payments=True)
        with mock.patch.object(core, "_bip85_menu_parameters", return_value=("xprv", None, 0)), \
                mock.patch.object(core, "get_secure_mnemonic") as asked, \
                mock.patch.object(core, "get_reviewable_mnemonic") as asked_review:
            with self.assertRaises(ValueError) as caught:
                core.collect_bip85_selection(args, False)
            with self.assertRaises(ValueError):
                core.collect_bip85_selection(args, True)
        asked.assert_not_called()
        asked_review.assert_not_called()
        self.assertIn("--silent-payments", str(caught.exception))

    def test_04_menu_path_still_accepts_the_other_applications_with_silent_payments(self):
        from unittest import mock
        args = make_args(interactive=True, silent_payments=True, mnemonic=ABANDON)
        for application, words in (("bip39", 12), ("hd-seed-wif", None)):
            with self.subTest(application=application):
                with mock.patch.object(core, "_bip85_menu_parameters", return_value=(application, words, 0)):
                    self.assertEqual(core.collect_bip85_selection(args, False)["application"], application)


if __name__ == "__main__":
    unittest.main(verbosity=2)
