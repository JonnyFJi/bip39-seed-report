"""Etapa 8B-2: el inspector reconoce el bloque `bip85`, comprueba su coherencia y puede volver a derivar el hijo desde el padre.

Solo material ficticio. El padre nunca esta en el reporte: la re-derivacion exige que el usuario aporte la mnemonic padre
(y su passphrase) por entrada oculta, y es opcional.
"""
import argparse
import contextlib
import copy
import io
import json
import pathlib
import sys
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
for path in (str(ROOT), str(pathlib.Path(__file__).resolve().parent)):
    if path not in sys.path:
        sys.path.insert(0, path)

import bip39_seed_report as core  # noqa: E402
import inspeccionar_reporte_cifrado as inspector  # noqa: E402
from test_bip85_interfaz import ABANDON, make_args, selection  # noqa: E402

OTHER_PARENT = core.entropy_to_mnemonic(bytes([1]) * 16)
APPLICATIONS = (("bip39", 12), ("hd-seed-wif", None), ("xprv", None))


def options(**overrides):
    values = dict(format="json", network=None, words=None, input_mode=None)
    values.update(overrides)
    return argparse.Namespace(**values)


def context(application, words, passphrase="", index=3, network="testnet", **flags):
    return core.build_bip85_context(make_args(network=network, **flags), selection(application, words, index, passphrase))


def verify(data, **overrides):
    with mock.patch.object(inspector, "report", core):
        return inspector.verify_plain(json.dumps(data), options(**overrides))


class CoherenceTests(unittest.TestCase):
    def test_01_known_key_and_scope(self):
        self.assertIn("bip85", inspector.KNOWN_REPORT_KEYS)
        for application, words in APPLICATIONS:
            with self.subTest(application=application):
                scope = verify(context(application, words))
                self.assertIn("Bloque BIP-85 comprobado por coherencia", scope)
                self.assertIn("El padre no se comprobó", scope)
                self.assertNotIn("Claves no verificadas", scope)

    def test_02_reports_without_the_block_are_unchanged(self):
        data = context("bip39", 12)
        del data["bip85"]
        scope = verify(data)
        self.assertNotIn("BIP-85", scope)
        self.assertNotIn("padre", scope)

    def test_03_tampered_blocks_are_rejected(self):
        def change(path, value):
            def apply(data):
                target = data
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
            return apply

        def drop(*path):
            def apply(data):
                target = data
                for key in path[:-1]:
                    target = target[key]
                del target[path[-1]]
            return apply

        common = (
            change(("bip85", "index"), 4), change(("bip85", "index"), True), change(("bip85", "index"), 2 ** 31),
            change(("bip85", "path"), "m/83696968'/39'/0'/12'/9'"), change(("bip85", "network"), "mainnet"),
            change(("bip85", "version"), 2), change(("bip85", "version"), True), change(("bip85", "extra"), 1),
            drop("bip85", "parent"), drop("bip85", "parameters"), change(("bip85", "application"), "nostr"),
            change(("bip85", "parent", "fingerprint"), "73C5DA0A"), change(("bip85", "parent", "fingerprint"), "73c5da"),
            change(("bip85", "parent", "input"), "xprv"), change(("bip85", "parent", "passphrase_used"), "no"),
            change(("bip85", "parent", "extra"), 1), change(("bip85",), []), change(("bip85",), None),
            change(("report_notices", "input"), ["solo una nota"]),
        )
        specific = {
            "bip39": (change(("bip85", "parameters", "words"), 18), change(("bip85", "parameters", "language"), "spanish"),
                      change(("bip85", "parameters", "words"), 15), change(("bip85", "parameters"), {}),
                      change(("passphrase_used",), True), change(("bip85", "application"), "xprv"),
                      change(("bip85", "application"), "hd-seed-wif")),
            "hd-seed-wif": (change(("bip85", "output", "hd_seed_wif"), "cNoEsElWif"), change(("bip85", "output", "extra"), 1),
                            drop("bip85", "output"), change(("bip85", "parameters", "entropy_bytes"), 16),
                            change(("bip85", "application"), "bip39")),
            "xprv": (change(("bip85", "parameters"), {"x": 1}), change(("bip85", "output"), {"hd_seed_wif": "x"}),
                     change(("bip85", "application"), "bip39")),
        }
        for application, words in APPLICATIONS:
            base = context(application, words)
            for index, mutation in enumerate(common + specific[application]):
                candidate = json.loads(json.dumps(base))
                mutation(candidate)
                with self.subTest(application=application, mutation=index), self.assertRaises(inspector.InspectionError):
                    verify(candidate)

    def test_04_optional_profiles_do_not_disturb_the_block(self):
        for application, words in APPLICATIONS[:2]:
            data = context(application, words, bitcoin_core_legacy=True, silent_payments=True)
            scope = verify(data)
            self.assertIn("Perfiles opcionales", scope)
            self.assertIn("Bloque BIP-85", scope)


class ParentTests(unittest.TestCase):
    def test_05_parent_rederivation_succeeds(self):
        for application, words in APPLICATIONS:
            for passphrase in ("", "TREZOR"):
                with self.subTest(application=application, passphrase=passphrase):
                    data = context(application, words, passphrase)
                    self.assertIsNone(inspector.verify_bip85_parent(data, ABANDON, passphrase))

    def test_06_wrong_parent_or_passphrase_is_rejected_without_echo(self):
        for application, words in APPLICATIONS:
            data = context(application, words, "TREZOR")
            for mnemonic, passphrase in ((ABANDON, ""), (ABANDON, "otra"), (OTHER_PARENT, "TREZOR"),
                                         (core.entropy_to_mnemonic(bytes([2]) * 32), "TREZOR")):
                with self.subTest(application=application, passphrase=passphrase), self.assertRaises(inspector.InspectionError) as caught:
                    inspector.verify_bip85_parent(data, mnemonic, passphrase)
                for secret in (mnemonic, passphrase):
                    if secret:
                        self.assertNotIn(secret, str(caught.exception))
        data = context("bip39", 12, "")
        with self.assertRaises(inspector.InspectionError):
            inspector.verify_bip85_parent(data, ABANDON, "no usada")
        with self.assertRaises(inspector.InspectionError) as caught:
            inspector.verify_bip85_parent(data, "abandon abandon abandon", "")
        self.assertIn("no es una mnemonic BIP39 válida", str(caught.exception))
        self.assertNotIn("abandon", str(caught.exception))

    def test_07_coherent_but_foreign_child_is_caught_by_the_parent_check(self):
        base = context("bip39", 12, "", 3)
        other = context("bip39", 12, "", 4)
        grafted = json.loads(json.dumps(other))
        grafted["bip85"] = base["bip85"]
        self.assertIn("Bloque BIP-85", verify(grafted))
        with self.assertRaises(inspector.InspectionError) as caught:
            inspector.verify_bip85_parent(grafted, ABANDON, "")
        self.assertIn("no coincide", str(caught.exception))
        self.assertIn("autenticó correctamente", str(caught.exception))
        self.assertIsNone(inspector.verify_bip85_parent(base, ABANDON, ""))

    def test_08_offer_without_interactive_flag_never_prompts(self):
        data = context("bip39", 12)
        with mock.patch.object(core, "timed_input") as ask, mock.patch.object(core, "read_hidden_secret") as hidden:
            with mock.patch.object(inspector, "report", core):
                text = inspector.offer_bip85_parent_check(data, options())
        self.assertIn("no lo contiene", text)
        ask.assert_not_called()
        hidden.assert_not_called()

    def test_09_offer_flow(self):
        data = context("hd-seed-wif", None, "TREZOR")
        interactive = options(ask_bip85_parent=True)

        def offer(answers, secrets):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), mock.patch.object(inspector, "report", core), \
                    mock.patch.object(core, "timed_input", side_effect=answers) as ask, \
                    mock.patch.object(core, "read_hidden_secret", side_effect=secrets) as hidden:
                try:
                    return inspector.offer_bip85_parent_check(data, interactive), ask, hidden, out.getvalue()
                except inspector.InspectionError as exc:
                    return exc, ask, hidden, out.getvalue()

        for answer in ("", "n", "no", "x"):
            text, ask, hidden, _ = offer([answer], [])
            self.assertEqual(text, " El padre no se comprobó.")
            hidden.assert_not_called()
        text, _, hidden, shown = offer(core.InputTimeoutError("plazo"), [])
        self.assertEqual(text, " El padre no se comprobó.")
        self.assertIn("Tiempo de confirmación agotado", shown)
        hidden.assert_not_called()
        for answer in ("s", "S", "sí", "si"):
            text, ask, hidden, _ = offer([answer], [ABANDON, "TREZOR"])
            self.assertIn("re-derivado desde el padre indicado", text)
            self.assertEqual(hidden.call_count, 2)
        text, _, hidden, _ = offer(["s"], [ABANDON, "mala"])
        self.assertIsInstance(text, inspector.InspectionError)

    def test_10_menu_option_one_offers_the_parent_check(self):
        data = context("bip39", 12)
        out = io.StringIO()
        opts = options()
        with contextlib.redirect_stdout(out), mock.patch.object(inspector, "report", core), \
                mock.patch.object(inspector, "read_plain", return_value=json.dumps(data)), \
                mock.patch.object(core, "timed_input", side_effect=["1", "n", "q"]):
            code = inspector.menu(pathlib.Path("reporte.json"), opts)
        self.assertEqual(code, 0)
        self.assertTrue(opts.ask_bip85_parent)
        shown = out.getvalue()
        self.assertIn("Bloque BIP-85 comprobado por coherencia", shown)
        self.assertIn("El padre no se comprobó.", shown)
        self.assertNotIn(data["mnemonic"], shown)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), mock.patch.object(inspector, "report", core), \
                mock.patch.object(inspector, "read_plain", return_value=json.dumps(data)), \
                mock.patch.object(core, "timed_input", side_effect=["1", "s", "q"]), \
                mock.patch.object(core, "read_hidden_secret", side_effect=[ABANDON, ""]):
            inspector.menu(pathlib.Path("reporte.json"), options())
        self.assertIn("re-derivado desde el padre indicado", out.getvalue())
        self.assertNotIn(ABANDON, out.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
