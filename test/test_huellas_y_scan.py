"""Pruebas de la etapa 7A: huellas (fingerprints) en el reporte y clave de escaneo exportable (spscan/tspscan).

Solo material ficticio o publico. Los vectores de la mnemonic publica de pruebas (huellas, direccion y tspscan) se
contrastaron con Sparrow 2.5.7 y con una derivacion BIP32 independiente en Python puro; los de BIP32 son el vector 1
publicado.
"""
import argparse
import hashlib
import json
import unittest
from unittest import mock

import bip39_seed_report as core
import inspeccionar_reporte_cifrado as inspector

PHRASE = " ".join(["abandon"] * 11 + ["about"])
SEED0 = bytes(range(64))
BIP32_V1_PUBLIC = bytes.fromhex("0339a36013301597daef41fbe593a02cc513d0b55527ec2df1050e2e8ff49c85c2")
SPARROW_ADDRESS = ("tsp1qqdpels3srq45dlezqvk20t3dlueftry6p5thc7msjm0s6jm3g84jzq5rxzzunfck6d45va2jcqxk429agt3e4klf3vzmc"
                   "gp3zqthryhhqgnz4k3n")
SPARROW_SCAN = ("tspscan1q8pjcdy7qzlzxl44chw2tsanvzg7dtwhkqf3nsvzmdavls2ekl8qq9qesshy6w9knddr825kqp442302zuwddh6vtqk7zq"
                "vgszace9aczgnuqn3")
ABANDON_TESTNET = {"BIP44": "4334c988", "BIP49": "0a55db61", "BIP84": "e99b8628", "BIP86": "37acd76e",
                   "BIP32_LEGACY": "2e5aec06"}
ABANDON_MAINNET = {"BIP44": "6cc9f252", "BIP49": "3a161284", "BIP84": "fd13aac9", "BIP86": "a7bea80d",
                   "BIP32_LEGACY": "2e5aec06"}
PROFILE = core.SILENT_PAYMENTS_PROFILE


def _args(**overrides):
    values = dict(words=None, entropy_bin=None, entropy_hex=None, mnemonic=PHRASE, mnemonic_incomplete=None,
                  network="testnet", passphrase="", audit_passphrase=False, bitcoin_core_legacy=False,
                  silent_payments=False)
    values.update(overrides)
    return argparse.Namespace(**values)


def _options():
    return argparse.Namespace(format="json", network=None, input_mode=None, words=None)


def _extended_key(seed=SEED0, network="testnet", name="root"):
    return core.build_bip32_extended_keys(seed, network)[name]["extended_private_key"]


class HashTests(unittest.TestCase):
    def test_01_ripemd160_pure(self):
        vectors = {
            b"": "9c1185a5c5e9fc54612808977ee8f548b2258d31",
            b"abc": "8eb208f7e05d987a9b044a8e98c6b087f15a0bfc",
            b"message digest": "5d0689ef49d2fae572b881b123a85ffa21595f36",
            b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq": "12a053384a9c0c88e405a06c27dcf49ada62eb2b",
        }
        for data, expected in vectors.items():
            with self.subTest(length=len(data)):
                self.assertEqual(core._ripemd160_pure(data).hex(), expected)
        if "ripemd160" in hashlib.algorithms_available:
            for size in range(0, 135):
                data = bytes(range(size % 256)) * 1 + bytes([size]) * (size // 2)
                self.assertEqual(core._ripemd160_pure(data), hashlib.new("ripemd160", data).digest())

    def test_02_key_fingerprint_bip32_vector_1(self):
        self.assertEqual(core.key_fingerprint(BIP32_V1_PUBLIC), "3442193e")
        with mock.patch.object(core.hashlib, "new", side_effect=ValueError("sin ripemd160")):
            self.assertEqual(core.key_fingerprint(BIP32_V1_PUBLIC), "3442193e")
        for bad in (b"", bytes(33), BIP32_V1_PUBLIC[:-1], BIP32_V1_PUBLIC.hex(), None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    core.key_fingerprint(bad)


class DerivationTests(unittest.TestCase):
    def test_03_public_mnemonic_fingerprints(self):
        seed = core.mnemonic_seed(PHRASE, "")
        for network, expected, coin in (("testnet", ABANDON_TESTNET, 1), ("mainnet", ABANDON_MAINNET, 0)):
            with self.subTest(network=network):
                fingerprints = core.derive_fingerprints(
                    core.bip32_root_node(seed, network), core.derive_report_sections(seed, network))
                self.assertEqual(fingerprints["master"], "73c5da0a")
                self.assertEqual(set(fingerprints["accounts"]), set(expected))
                for name, value in expected.items():
                    self.assertEqual(fingerprints["accounts"][name]["fingerprint"], value)
                self.assertEqual(fingerprints["accounts"]["BIP84"]["origin"], f"[73c5da0a/84'/{coin}'/0']")
                self.assertEqual(fingerprints["accounts"]["BIP84"]["path"], f"m/84'/{coin}'/0'")
                self.assertEqual(fingerprints["accounts"]["BIP32_LEGACY"]["origin"], "[73c5da0a/0']")

    def test_04_direct_seed_fingerprints(self):
        fingerprints = core.derive_fingerprints(
            core.bip32_root_node(SEED0, "testnet"), core.derive_report_sections(SEED0, "testnet"))
        self.assertEqual(fingerprints["master"], "dc2ca4b2")
        self.assertEqual(fingerprints["accounts"]["BIP44"]["fingerprint"], "3901ee90")
        self.assertEqual(fingerprints["accounts"]["BIP84"]["fingerprint"], "520d5a61")
        self.assertEqual(fingerprints["accounts"]["BIP32_LEGACY"]["fingerprint"], "e6a124c5")

    def test_05_unexpected_sections_are_skipped(self):
        root = core.bip32_root_node(SEED0, "testnet")
        fingerprints = core.derive_fingerprints(
            root, {"X": {"path_template": "m/bad"}, "Y": {}, "Z": 5, "W": {"path_template": "44'/1'/0'/0/i"}})
        self.assertEqual(fingerprints, {"master": "dc2ca4b2", "accounts": {}})


class ContextTests(unittest.TestCase):
    def test_06_contexts_carry_fingerprints(self):
        mnemonic = core.build_context(_args())
        direct = core.build_bip32_direct_context(SEED0, "testnet")
        extended = core.build_extended_key_context(_extended_key())
        self.assertEqual(mnemonic["fingerprints"]["master"], "73c5da0a")
        self.assertEqual(mnemonic["fingerprints"]["accounts"]["BIP84"]["fingerprint"], "e99b8628")
        self.assertEqual(direct["fingerprints"]["master"], "dc2ca4b2")
        self.assertEqual(extended["fingerprints"], direct["fingerprints"])
        child = core.build_extended_key_context(_extended_key(name="legacy_account"))
        self.assertNotIn("fingerprints", child)

    def test_07_fingerprints_are_rendered(self):
        contexts = {
            "mnemonic": (core.build_context(_args()), "73c5da0a"),
            "direct": (core.build_bip32_direct_context(SEED0, "testnet"), "dc2ca4b2"),
            "extended": (core.build_extended_key_context(_extended_key()), "dc2ca4b2"),
        }
        for name, (context, master) in contexts.items():
            with self.subTest(name=name):
                compact = core.format_report(context, terminal_mode=True, hide_sensitive=True)
                self.assertIn("Red: testnet · Moneda: Bitcoin · Huella maestra: " + master, compact)
                export = core.format_report(context, terminal_mode=False, hide_sensitive=False)
                self.assertIn("Master fingerprint: " + master, export)
                self.assertIn("[" + master + "/84'/1'/0'] huella", export)
                bare = {key: value for key, value in context.items() if key != "fingerprints"}
                self.assertNotIn("Huella", core.format_report(bare, terminal_mode=True, hide_sensitive=True))
                self.assertNotIn("Master fingerprint", core.format_report(bare, terminal_mode=False, hide_sensitive=False))


    def test_14_fingerprints_follow_input_mode_in_json(self):
        contexts = (core.build_context(_args()), core.build_bip32_direct_context(SEED0, "testnet"),
                    core.build_extended_key_context(_extended_key()))
        for context in contexts:
            with self.subTest(mode=context["input_mode"]):
                self.assertEqual(list(context)[:4], ["coin_type_label", "network", "input_mode", "fingerprints"])
                text = json.dumps(context)
                self.assertLess(text.index('"fingerprints"'), text.index('"derivations"'))
        child = core.build_extended_key_context(_extended_key(name="legacy_account"))
        self.assertNotIn("fingerprints", child)
        self.assertEqual(list(child)[:3], ["coin_type_label", "network", "input_mode"])

    def test_15_insert_after_key_rules(self):
        data = {"a": 1, "b": 2, "c": 3}
        result = core._insert_after_key(data, "b", "x", 9)
        self.assertEqual(list(result), ["a", "b", "x", "c"])
        self.assertEqual(data, {"a": 1, "b": 2, "c": 3})
        for after, key in (("z", "x"), ("a", "b")):
            with self.assertRaises(ValueError):
                core._insert_after_key(data, after, key, 0)


class InspectorTests(unittest.TestCase):
    def test_08_inspector_verifies_and_detects_changes(self):
        with mock.patch.object(inspector, "report", core):
            for name, context in (("mnemonic", core.build_context(_args())),
                                  ("direct", core.build_bip32_direct_context(SEED0, "testnet")),
                                  ("extended", core.build_extended_key_context(_extended_key()))):
                with self.subTest(name=name):
                    scope = inspector.verify_plain(json.dumps(context), _options())
                    self.assertIn("Huellas re-derivadas y comparadas", scope)
                    for change in ("master", "account"):
                        tampered = json.loads(json.dumps(context))
                        if change == "master":
                            tampered["fingerprints"]["master"] = "00000000"
                        else:
                            tampered["fingerprints"]["accounts"]["BIP44"]["fingerprint"] = "00000000"
                        with self.assertRaises(inspector.InspectionError) as caught:
                            inspector.verify_plain(json.dumps(tampered), _options())
                        self.assertIn("versión anterior", str(caught.exception))

    def test_09_old_reports_without_fingerprints_still_verify(self):
        with mock.patch.object(inspector, "report", core):
            for context in (core.build_context(_args()), core.build_bip32_direct_context(SEED0, "testnet")):
                old = {key: value for key, value in context.items() if key != "fingerprints"}
                scope = inspector.verify_plain(json.dumps(old), _options())
                self.assertIn("no incluye huellas", scope)
            child = core.build_extended_key_context(_extended_key(name="legacy_account"))
            scope = inspector.verify_plain(json.dumps(child), _options())
            self.assertNotIn("huellas", scope)

    def test_10_fingerprints_are_a_known_report_key(self):
        self.assertIn("fingerprints", inspector.KNOWN_REPORT_KEYS)


class ScanKeyTests(unittest.TestCase):
    def test_11_matches_sparrow_2_5_7(self):
        seed = core.mnemonic_seed(PHRASE, "")
        keys = core.derive_silent_payment_keys(seed, "testnet")
        self.assertEqual(keys["address"], SPARROW_ADDRESS)
        exported = core.silent_payment_scan_key(
            bytes.fromhex(keys["scan_private_key_hex"]), bytes.fromhex(keys["spend_public_key_hex"]), "testnet")
        self.assertEqual(exported, SPARROW_SCAN)
        profile = core.derive_optional_profiles(seed, "testnet", (PROFILE,))[PROFILE]
        self.assertEqual(profile["scan_key_export"], SPARROW_SCAN)
        self.assertTrue(any("spscan" in note for note in profile["notes"]))

    def test_12_roundtrip_and_errors(self):
        seed = core.mnemonic_seed(PHRASE, "")
        keys = core.derive_silent_payment_keys(seed, "mainnet")
        scan_private = bytes.fromhex(keys["scan_private_key_hex"])
        spend_public = bytes.fromhex(keys["spend_public_key_hex"])
        exported = core.silent_payment_scan_key(scan_private, spend_public, "mainnet")
        self.assertTrue(exported.startswith("spscan1q"))
        hrp, data = core.bech32m_decode(exported)
        self.assertEqual((hrp, data[0]), ("spscan", 0))
        self.assertEqual(bytes(core._convert_bits(data[1:], 5, 8, False)), scan_private + spend_public)
        for args in (("regtest", scan_private, spend_public), ("mainnet", scan_private[:31], spend_public),
                     ("mainnet", scan_private.hex(), spend_public), ("mainnet", scan_private, spend_public[:-1]),
                     ("mainnet", scan_private, bytes(33))):
            with self.subTest(network=args[0]):
                with self.assertRaises(ValueError):
                    core.silent_payment_scan_key(args[1], args[2], args[0])

    def test_13_scan_key_is_secret_in_the_report(self):
        context = core.build_context(_args(silent_payments=True))
        item = context["optional_profiles"][PROFILE]
        compact = core.format_report(context, terminal_mode=True, hide_sensitive=True)
        self.assertNotIn(item["scan_key_export"], compact)
        export = core.format_report(context, terminal_mode=False, hide_sensitive=False)
        self.assertIn("Scan key (spscan) : " + item["scan_key_export"], export)
        shown = core.format_report(context, terminal_mode=True, hide_sensitive=False, show_all=True)
        self.assertIn(item["scan_key_export"], shown)
        self.assertEqual(item["scan_key_export"], SPARROW_SCAN)
        with mock.patch.object(inspector, "report", core):
            self.assertIn("Perfiles opcionales", inspector.verify_plain(json.dumps(context), _options()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
