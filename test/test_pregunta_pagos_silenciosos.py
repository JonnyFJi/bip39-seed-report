"""Pruebas de la etapa 6C: pregunta interactiva por el perfil SILENT_PAYMENTS.

Solo material ficticio. La pregunta aparece despues de la red, solo con mnemonic o seed BIP32 directa, solo si la
bandera no se indico y vale False; por omision la respuesta es no. Una clave extendida no la activa.
"""
import argparse
import contextlib
import io
import unittest
from unittest.mock import patch

import bip39_seed_report as core

PHRASE = " ".join(["abandon"] * 11 + ["about"])
SEED = bytes(range(64))
PROFILE = core.SILENT_PAYMENTS_PROFILE
NETWORK_PROMPT = "Opción [1-2]: "


def _args(**changes):
    values = dict(words=None, entropy_bin="", entropy_hex="", mnemonic=PHRASE, mnemonic_incomplete="",
                  network=None, passphrase="", audit_passphrase=False, bitcoin_core_legacy=False,
                  silent_payments=False)
    values.update(changes)
    return argparse.Namespace(**values)


def _run(args, answers, hidden=None, build=False):
    output = io.StringIO()
    hidden_patch = patch.object(core, "read_hidden_secret", return_value=hidden)
    with patch.object(core, "timed_input", side_effect=list(answers)) as menu, \
            patch.object(core, "select_passphrase_source", return_value=("", None)), \
            hidden_patch, contextlib.redirect_stdout(output):
        result = core.build_context(args, interactive=True) if build else core.resolve_input(args, True)
    return result, menu, output.getvalue()


class PromptTests(unittest.TestCase):
    def test_01_affirmative_answers_enable_the_profile(self):
        for answer in ("s", "S", "si", "sí", " Sí ", "SI"):
            with self.subTest(answer=answer):
                args = _args()
                _, menu, text = _run(args, ["2", answer])
                self.assertIs(args.silent_payments, True)
                self.assertEqual([call.args[0] for call in menu.call_args_list],
                                 [NETWORK_PROMPT, core.SILENT_PAYMENTS_PROMPT])
                self.assertIn("BIP-352", text)

    def test_02_default_and_negative_answers_do_not(self):
        for answer in ("", "n", "N", "no", "No", "  "):
            with self.subTest(answer=answer):
                args = _args()
                _run(args, ["2", answer])
                self.assertIs(args.silent_payments, False)

    def test_03_invalid_answer_repeats_the_question(self):
        args = _args()
        _, menu, text = _run(args, ["2", "x", "7", "s"])
        self.assertIs(args.silent_payments, True)
        self.assertEqual(menu.call_count, 4)
        self.assertEqual(text.count("Opción inválida"), 2)

    def test_04_timeout_cancels(self):
        args = _args()
        with self.assertRaises(core.InputTimeoutError):
            _run(args, ["2", core.InputTimeoutError("Tiempo agotado.")])

    def test_05_flag_given_or_attribute_missing_skips_the_question(self):
        given = _args(network="mainnet", silent_payments=True)
        _, menu, _ = _run(given, [])
        self.assertIs(given.silent_payments, True)
        menu.assert_not_called()
        legacy = _args()
        del legacy.silent_payments
        _, menu, _ = _run(legacy, ["2"])
        self.assertEqual([call.args[0] for call in menu.call_args_list], [NETWORK_PROMPT])
        self.assertFalse(hasattr(legacy, "silent_payments"))

    def test_06_direct_seed_is_asked_after_the_network(self):
        for answer, expected in (("s", True), ("", False)):
            with self.subTest(answer=answer):
                args = _args(mnemonic="")
                result, menu, _ = _run(args, ["6", "1", answer], hidden=SEED.hex())
                self.assertEqual(result[3], core.BIP32_DIRECT_MODE)
                self.assertIs(args.silent_payments, expected)
                self.assertEqual([call.args[0] for call in menu.call_args_list][1:],
                                 [NETWORK_PROMPT, core.SILENT_PAYMENTS_PROMPT])

    def test_07_extended_key_is_never_asked(self):
        key = core.build_bip32_extended_keys(SEED, "testnet")["root"]["extended_private_key"]
        args = _args(mnemonic="")
        result, menu, _ = _run(args, ["7"], hidden=key)
        self.assertEqual(result[3], core.EXTENDED_KEY_MODE)
        self.assertEqual(menu.call_count, 1)
        self.assertIs(args.silent_payments, False)


class ContextTests(unittest.TestCase):
    def test_08_answer_yes_adds_the_profile_and_keeps_core(self):
        args = _args(bitcoin_core_legacy=True)
        context, _, _ = _run(args, ["2", "s"], build=True)
        self.assertEqual(list(context["optional_profiles"]),
                         [core.BITCOIN_CORE_LEGACY_PROFILE, PROFILE])
        text = core.format_report(context, terminal_mode=True, hide_sensitive=True)
        item = context["optional_profiles"][PROFILE]
        self.assertIn(item["address"], text)
        self.assertNotIn(item["scan_private_key_hex"], text)
        self.assertTrue(item["address"].startswith("tsp1"))

    def test_09_answer_no_adds_nothing(self):
        context, _, _ = _run(_args(), ["1", ""], build=True)
        self.assertNotIn("optional_profiles", context)

    def test_10_direct_seed_with_yes_adds_the_profile(self):
        context, _, _ = _run(_args(mnemonic=""), ["6", "1", "s"], hidden=SEED.hex(), build=True)
        self.assertEqual(context["input_mode"], core.BIP32_DIRECT_MODE)
        self.assertIn(PROFILE, context["optional_profiles"])
        self.assertTrue(context["optional_profiles"][PROFILE]["address"].startswith("sp1"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
