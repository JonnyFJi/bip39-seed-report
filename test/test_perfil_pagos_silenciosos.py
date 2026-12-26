"""Pruebas de la etapa 6B: perfil opcional SILENT_PAYMENTS (BIP-352, receptor sin etiquetas).

Solo material ficticio. Comprueba la derivacion del perfil, su registro junto al perfil de Bitcoin Core, el rechazo
claro con una clave extendida, la vista compacta (direccion sin claves), la exportacion completa y la verificacion
del inspector, incluido el mensaje especifico para un perfil de una version anterior.
"""
import argparse
import json
import unittest
from unittest import mock

import bip39_seed_report as core
import inspeccionar_reporte_cifrado as inspector

SEED = bytes(range(64))
PHRASE = " ".join(["abandon"] * 11 + ["about"])
PROFILE = core.SILENT_PAYMENTS_PROFILE
SECRET_FIELDS = ("scan_private_key_hex", "spend_private_key_hex")


def _args(**overrides):
    values = dict(words=None, entropy_bin=None, entropy_hex=None, mnemonic=None, mnemonic_incomplete=None,
                  network="mainnet", passphrase="", audit_passphrase=False, bitcoin_core_legacy=False,
                  silent_payments=False)
    values.update(overrides)
    return argparse.Namespace(**values)


def _options():
    return argparse.Namespace(format="json", network=None, input_mode=None, words=None)


def _contexts():
    return {
        "mnemonic": core.build_context(_args(mnemonic=PHRASE, silent_payments=True)),
        "mnemonic_passphrase": core.build_context(
            _args(mnemonic=PHRASE, passphrase="ficticia", silent_payments=True)),
        "direct": core.build_bip32_direct_context(SEED, "mainnet", (PROFILE,)),
    }


class ProfileDerivationTests(unittest.TestCase):
    def test_01_profile_matches_silent_payment_keys(self):
        for network, prefix in (("mainnet", "sp1"), ("testnet", "tsp1")):
            with self.subTest(network=network):
                item = core.derive_optional_profiles(SEED, network, (PROFILE,))[PROFILE]
                keys = core.derive_silent_payment_keys(SEED, network)
                self.assertEqual(item["address"], keys["address"])
                self.assertTrue(item["address"].startswith(prefix))
                for name in ("scan_path", "spend_path", "scan_private_key_hex", "scan_public_key_hex",
                             "spend_private_key_hex", "spend_public_key_hex"):
                    self.assertEqual(item[name], keys[name])
                self.assertEqual(item["account"], 0)
                self.assertEqual(item["address_type"], "SILENT_PAYMENT_V0")
                self.assertTrue(any("vuelve a derivar" in note for note in item["notes"]))

    def test_02_registry_and_flags(self):
        self.assertEqual(core.OPTIONAL_PROFILES, (core.BITCOIN_CORE_LEGACY_PROFILE, PROFILE))
        both = core._requested_profiles(_args(bitcoin_core_legacy=True, silent_payments=True))
        self.assertEqual(both, (core.BITCOIN_CORE_LEGACY_PROFILE, PROFILE))
        self.assertEqual(core._requested_profiles(_args(silent_payments=True)), (PROFILE,))
        self.assertEqual(core._requested_profiles(_args()), ())
        self.assertEqual(core._requested_profiles(argparse.Namespace()), ())

    def test_03_both_profiles_coexist(self):
        result = core.derive_optional_profiles(SEED, "mainnet", (core.BITCOIN_CORE_LEGACY_PROFILE, PROFILE))
        self.assertEqual(list(result), [core.BITCOIN_CORE_LEGACY_PROFILE, PROFILE])
        self.assertIn("addresses", result[core.BITCOIN_CORE_LEGACY_PROFILE])
        self.assertNotIn("addresses", result[PROFILE])

    def test_04_extended_key_is_rejected_clearly(self):
        key = core.build_bip32_extended_keys(SEED, "mainnet")["root"]["extended_private_key"]
        with self.assertRaises(core.ExtendedKeyError) as caught:
            core.derive_from_extended_key(key, "mainnet", 2, (PROFILE,))
        self.assertIn("SILENT_PAYMENTS", str(caught.exception))
        self.assertNotIn(key, str(caught.exception))
        with self.assertRaises(ValueError):
            core.build_extended_key_context(key, None, (PROFILE,))


class RenderingTests(unittest.TestCase):
    def test_05_compact_view_shows_address_not_keys(self):
        for name, context in _contexts().items():
            with self.subTest(name=name):
                item = context["optional_profiles"][PROFILE]
                text = core.format_report(context, terminal_mode=True, hide_sensitive=True)
                self.assertIn(item["address"], text)
                for field in SECRET_FIELDS:
                    self.assertNotIn(item[field], text)

    def test_06_export_and_show_all_include_keys(self):
        for name, context in _contexts().items():
            with self.subTest(name=name):
                item = context["optional_profiles"][PROFILE]
                export = core.format_report(context, terminal_mode=False, hide_sensitive=False)
                for field in SECRET_FIELDS + ("scan_public_key_hex", "spend_public_key_hex", "address"):
                    self.assertIn(item[field], export)
        mnemonic = _contexts()["mnemonic"]
        item = mnemonic["optional_profiles"][PROFILE]
        shown = core.format_report(mnemonic, terminal_mode=True, hide_sensitive=False, show_all=True)
        for field in SECRET_FIELDS:
            self.assertIn(item[field], shown)
        hidden = "\n".join(core.optional_profile_report_lines(mnemonic, True, True))
        self.assertIn("OCULTO", hidden)
        for field in SECRET_FIELDS:
            self.assertNotIn(item[field], hidden)


class InspectorTests(unittest.TestCase):
    def test_07_inspector_verifies_profile_and_detects_changes(self):
        with mock.patch.object(inspector, "report", core):
            for name, context in _contexts().items():
                with self.subTest(name=name):
                    scope = inspector.verify_plain(json.dumps(context), _options())
                    self.assertIn("Perfiles opcionales", scope)
                    for field, value in (("address", "sp1qq-alterada"), ("scan_private_key_hex", "00" * 32)):
                        tampered = json.loads(json.dumps(context))
                        tampered["optional_profiles"][PROFILE][field] = value
                        with self.assertRaises(inspector.InspectionError):
                            inspector.verify_plain(json.dumps(tampered), _options())

    def test_08_old_profile_gets_specific_message(self):
        context = core.build_context(_args(mnemonic=PHRASE, bitcoin_core_legacy=True))
        notes = context["optional_profiles"][core.BITCOIN_CORE_LEGACY_PROFILE]["notes"]
        notes[-1] = "El inspector no verifica este perfil opcional."
        with mock.patch.object(inspector, "report", core):
            with self.assertRaises(inspector.InspectionError) as caught:
                inspector.verify_plain(json.dumps(context), _options())
        self.assertIn("versión anterior", str(caught.exception))
        self.assertIn("no indica una contraseña incorrecta", str(caught.exception))


if __name__ == "__main__":
    unittest.main(verbosity=2)
