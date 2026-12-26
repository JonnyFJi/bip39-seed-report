"""Pruebas de la etapa 6-0: coherencia de modos de entrada, perfiles opcionales y claves del reporte.

Solo material ficticio. Comprueba que el nucleo y el inspector comparten el registro de modos, que un perfil
opcional registrado sin implementacion falla de forma explicita y que el inspector informa de las claves de
primer nivel que no verifica en lugar de ignorarlas.
"""
import argparse
import json
import unittest
from unittest import mock

import bip39_seed_report as core
import inspeccionar_reporte_cifrado as inspector

SEED = bytes(range(64))
PHRASE = " ".join(["abandon"] * 11 + ["about"])


def _args(**overrides):
    values = dict(words=None, entropy_bin=None, entropy_hex=None, mnemonic=None, mnemonic_incomplete=None,
                  network="mainnet", passphrase="", audit_passphrase=False, bitcoin_core_legacy=False)
    values.update(overrides)
    return argparse.Namespace(**values)


def _root_key(network="mainnet"):
    return core.build_bip32_extended_keys(SEED, network)["root"]["extended_private_key"]


class InputModeTests(unittest.TestCase):
    def test_01_modes_match_between_core_and_inspector(self):
        self.assertEqual(tuple(core.INPUT_MODES), tuple(inspector.KNOWN_INPUT_MODES))
        self.assertEqual(len(set(core.INPUT_MODES)), len(core.INPUT_MODES))
        self.assertEqual(set(core.INPUT_MODE_LABELS), set(core.MNEMONIC_INPUT_MODES))
        self.assertEqual(set(core.INPUT_MODES) - set(core.MNEMONIC_INPUT_MODES),
                         {core.BIP32_DIRECT_MODE, core.EXTENDED_KEY_MODE})


class ProfileDispatchTests(unittest.TestCase):
    def test_02_unknown_profile_is_rejected(self):
        with self.assertRaises(ValueError):
            core.derive_optional_profiles(SEED, "mainnet", ("NO_EXISTE",))
        with self.assertRaises(ValueError):
            core.derive_from_extended_key(_root_key(), "mainnet", 2, ("NO_EXISTE",))

    def test_03_registered_profile_without_implementation_fails_loudly(self):
        patched = core.OPTIONAL_PROFILES + ("SIN_IMPLEMENTAR",)
        with mock.patch.object(core, "OPTIONAL_PROFILES", patched):
            with self.assertRaises(RuntimeError):
                core.derive_optional_profiles(SEED, "mainnet", ("SIN_IMPLEMENTAR",))
            with self.assertRaises(RuntimeError):
                core.derive_from_extended_key(_root_key(), "mainnet", 2, ("SIN_IMPLEMENTAR",))

    def test_04_core_profile_still_derives_in_both_paths(self):
        profile = core.BITCOIN_CORE_LEGACY_PROFILE
        from_seed = core.derive_optional_profiles(SEED, "mainnet", (profile,))
        from_key = core.derive_from_extended_key(_root_key(), "mainnet", 2, (profile,))
        self.assertEqual(set(from_seed), {profile})
        self.assertEqual(set(from_key["optional_profiles"]), {profile})
        self.assertEqual(from_seed[profile]["address_type"], "P2PKH")
        self.assertEqual(from_key["optional_profiles"][profile]["address_type"], "P2PKH")
        self.assertEqual(len(from_key["optional_profiles"][profile]["addresses"]), 2)


class ReportKeyTests(unittest.TestCase):
    def test_05_emitted_keys_are_known_to_inspector(self):
        profile = (core.BITCOIN_CORE_LEGACY_PROFILE,)
        contexts = {
            "direct": core.build_bip32_direct_context(SEED, "mainnet", profile),
            "extended": core.build_extended_key_context(_root_key(), None, profile),
            "mnemonic": core.build_context(_args(mnemonic=PHRASE)),
            "mnemonic_full": core.build_context(_args(
                mnemonic=PHRASE, passphrase="ficticia", audit_passphrase=True, bitcoin_core_legacy=True)),
        }
        for name, context in contexts.items():
            with self.subTest(name=name):
                self.assertLessEqual(set(context), inspector.KNOWN_REPORT_KEYS)
                self.assertIn(context["input_mode"], core.INPUT_MODES)

    def test_06_unknown_section_is_reported_not_ignored(self):
        context = core.build_bip32_direct_context(SEED, "mainnet")
        options = argparse.Namespace(format="json", network=None, input_mode=None, words=None)
        with mock.patch.object(inspector, "report", core):
            clean = inspector.verify_plain(json.dumps(context), options)
            context["seccion_futura"] = {"x": 1}
            flagged = inspector.verify_plain(json.dumps(context), options)
        self.assertNotIn("no verificadas", clean)
        self.assertIn("seccion_futura", flagged)
        self.assertIn("no verificadas", flagged)


class SilentPaymentRootTests(unittest.TestCase):
    def test_07_root_function_matches_seed_function(self):
        for network in ("mainnet", "testnet"):
            with self.subTest(network=network):
                root = core.bip32_root_node(SEED, network)
                self.assertEqual(core.derive_silent_payment_keys_from_root(root, network, 3),
                                 core.derive_silent_payment_keys(SEED, network, 3))

    def test_08_root_function_rejects_bad_input(self):
        for bad in (None, "x", b"seed"):
            with self.subTest(root=repr(bad)):
                with self.assertRaises(ValueError):
                    core.derive_silent_payment_keys_from_root(bad, "mainnet")
        root = core.bip32_root_node(SEED, "mainnet")
        for account in (-1, 2**31, True, "0"):
            with self.subTest(account=account):
                with self.assertRaises(ValueError):
                    core.derive_silent_payment_keys_from_root(root, "mainnet", account)
        with self.assertRaises(ValueError):
            core.derive_silent_payment_keys_from_root(root, "regtest")


class OptionalProfileVerificationTests(unittest.TestCase):
    @staticmethod
    def _options():
        return argparse.Namespace(format="json", network=None, input_mode=None, words=None)

    def test_09_inspector_verifies_core_profile_and_detects_tampering(self):
        profile = core.BITCOIN_CORE_LEGACY_PROFILE
        contexts = (
            core.build_bip32_direct_context(SEED, "mainnet", (profile,)),
            core.build_context(_args(mnemonic=PHRASE, bitcoin_core_legacy=True)),
            core.build_context(_args(mnemonic=PHRASE, passphrase="ficticia", bitcoin_core_legacy=True)),
        )
        with mock.patch.object(inspector, "report", core):
            for index, context in enumerate(contexts):
                with self.subTest(index=index):
                    scope = inspector.verify_plain(json.dumps(context), self._options())
                    self.assertIn("Perfiles opcionales", scope)
                    tampered = json.loads(json.dumps(context))
                    tampered["optional_profiles"][profile]["addresses"][0]["address"] = "no-es-la-direccion"
                    with self.assertRaises(inspector.InspectionError):
                        inspector.verify_plain(json.dumps(tampered), self._options())

    def test_10_profile_notes_describe_the_inspector_accurately(self):
        profile = core.BITCOIN_CORE_LEGACY_PROFILE
        notes = (core.derive_optional_profiles(SEED, "mainnet", (profile,))[profile]["notes"]
                 + core.derive_from_extended_key(_root_key(), "mainnet", 2, (profile,))["optional_profiles"][profile]["notes"])
        self.assertFalse(any("no verifica" in note for note in notes))
        self.assertEqual(sum("vuelve a derivar este perfil" in note for note in notes), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
