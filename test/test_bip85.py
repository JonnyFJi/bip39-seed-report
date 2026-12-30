"""Etapa 8A: BIP-85 (derivacion de entropia desde una raiz BIP32), solo funciones, sin menu ni CLI.

Solo material publico y ficticio. Los vectores proceden del texto de BIP-85 (version 2.1.0, licencia BSD-2-Clause OR OPUBL-1.0,
https://github.com/bitcoin/bips/blob/master/bip-0085.mediawiki) y estan incluidos aqui como constantes. Ademas, una referencia
independiente en Python puro (solo hashlib y hmac, validada con esos vectores) contrasta la derivacion con bip-utils.
"""
import hashlib
import hmac
import pathlib
import sys
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bip39_seed_report as core  # noqa: E402

MASTER = ("xprv9s21ZrQH143K2LBWUUQRFXhucrQqBpKdRRxNVq2zBqsx8HVqFk2uYo8kmbaLLHRdqtQpUm98uKfu3vca1LqdGhUtyoFnCNkfmXRyPXLjbKb")
ENTROPY_VECTORS = (
    ("m/83696968'/0'/0'", "cca20ccb0e9a90feb0912870c3323b24874b0ca3d8018c4b96d0b97c0e82ded0",
     "efecfbccffea313214232d29e71563d941229afb4338c21f9517c41aaa0d16f00b83d2a09ef747e7a64e8e2bd5a14869e693da66ce94ac2da570ab7ee48618f7"),
    ("m/83696968'/0'/1'", "503776919131758bb7de7beb6c0ae24894f4ec042c26032890c29359216e21ba",
     "70c6e3e8ebee8dc4c0dbba66076819bb8c09672527c4277ca8729532ad711872218f826919f6b67218adde99018a6df9095ab2b58d803b5b93ec9802085a690e"),
)
MNEMONIC_VECTORS = (
    (12, "m/83696968'/39'/0'/12'/0'", "6250b68daf746d12a24d58b4787a714b",
     "girl mad pet galaxy egg matter matrix prison refuse sense ordinary nose"),
    (18, "m/83696968'/39'/0'/18'/0'", "938033ed8b12698449d4bbca3c853c66b293ea1b1ce9d9dc",
     "near account window bike charge season chef number sketch tomorrow excuse sniff circle vital hockey outdoor supply token"),
    (24, "m/83696968'/39'/0'/24'/0'", "ae131e2312cdc61331542efe0d1077bac5ea803adf24b313a4f0e48e9c51f37f",
     "puppy ocean match cereal symbol another shed magic wrap hammer bulb intact gadget divorce twin tonight reason outdoor "
     "destroy simple truth cigar social volcano"),
)
WIF_VECTOR = ("m/83696968'/2'/0'", "7040bb53104f27367f317558e78a994ada7296c6fde36a364e5baf206e502bb1",
              "Kzyv4uF39d4Jrw2W7UryTHwZr1zQVNk4dAFyqE6BuMrMh1Za7uhp")
XPRV_VECTOR = ("m/83696968'/32'/0'", "ead0b33988a616cf6a497f1c169d9e92562604e38305ccd3fc96f2252c177682",
               "xprv9s21ZrQH143K2srSbCSg4m4kLvPMzcWydgmKEnMmoZUurYuBuYG46c6P71UGXMzmriLzCCBvKQWBUv3vPB3m1SATMhp3uEjXHJ42jFg7myX")
ABANDON = " ".join(["abandon"] * 11 + ["about"])
ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def b58encode(payload):
    data = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    number, text = int.from_bytes(data, "big"), ""
    while number:
        number, remainder = divmod(number, 58)
        text = ALPHABET[remainder] + text
    return "1" * (len(data) - len(data.lstrip(b"\x00"))) + text


def b58decode(text):
    number = 0
    for char in text:
        number = number * 58 + ALPHABET.index(char)
    raw = b"\x00" * (len(text) - len(text.lstrip("1"))) + number.to_bytes((number.bit_length() + 7) // 8, "big")
    body, check = raw[:-4], raw[-4:]
    assert hashlib.sha256(hashlib.sha256(body).digest()).digest()[:4] == check
    return body


class Reference:
    """BIP32 solo con derivacion endurecida de claves privadas y BIP-85, en Python puro."""

    def __init__(self, chain_code, key):
        self.chain_code, self.key = chain_code, key

    @classmethod
    def from_xprv(cls, text):
        body = b58decode(text)
        return cls(body[13:45], int.from_bytes(body[46:], "big"))

    @classmethod
    def from_seed(cls, seed):
        digest = hmac.new(b"Bitcoin seed", seed, hashlib.sha512).digest()
        return cls(digest[32:], int.from_bytes(digest[:32], "big"))

    def derive(self, path):
        chain_code, key = self.chain_code, self.key
        for part in path.split("/")[1:]:
            assert part.endswith("'")
            data = b"\x00" + key.to_bytes(32, "big") + (int(part[:-1]) + 0x80000000).to_bytes(4, "big")
            digest = hmac.new(chain_code, data, hashlib.sha512).digest()
            key, chain_code = (int.from_bytes(digest[:32], "big") + key) % ORDER, digest[32:]
        return key.to_bytes(32, "big")

    def entropy(self, path):
        return hmac.new(b"bip-entropy-from-k", self.derive(path), hashlib.sha512).digest()


def real_root(text=MASTER):
    return core.Bip32Slip10Secp256k1.FromExtendedKey(text)


class VectorTests(unittest.TestCase):
    def test_01_reference_reproduces_the_published_vectors(self):
        reference = Reference.from_xprv(MASTER)
        for path, key, entropy in ENTROPY_VECTORS:
            self.assertEqual(reference.derive(path).hex(), key)
            self.assertEqual(reference.entropy(path).hex(), entropy)
        self.assertEqual(len(ENTROPY_VECTORS[0][2]), 128)

    def test_02_core_entropy_matches_the_published_vectors(self):
        root = real_root()
        for path, key, entropy in ENTROPY_VECTORS:
            derived_key, derived_entropy = core.bip85_entropy(root, path)
            self.assertEqual((derived_key.hex(), derived_entropy.hex()), (key, entropy))

    def test_03_bip39_mnemonics_match_the_published_vectors(self):
        root = real_root()
        for words, path, entropy, mnemonic in MNEMONIC_VECTORS:
            result = core.bip85_mnemonic(root, words)
            self.assertEqual(result["path"], path)
            self.assertEqual(result["entropy_hex"], entropy)
            self.assertEqual(result["mnemonic"], mnemonic)
            self.assertEqual((result["words"], result["index"], result["language"]), (words, 0, "english"))
            self.assertEqual(core.validate_mnemonic_text(result["mnemonic"]), mnemonic)

    def test_04_hd_seed_wif_matches_the_published_vector(self):
        path, entropy, wif = WIF_VECTOR
        result = core.bip85_hd_seed_wif(real_root(), "mainnet")
        self.assertEqual((result["path"], result["entropy_hex"], result["wif"]), (path, entropy, wif))
        testnet = core.bip85_hd_seed_wif(real_root(), "testnet")
        self.assertEqual(testnet["entropy_hex"], entropy)
        self.assertEqual(b58decode(testnet["wif"]), b"\xef" + bytes.fromhex(entropy) + b"\x01")
        self.assertTrue(testnet["wif"].startswith("c"))

    def test_05_xprv_matches_the_published_vector(self):
        path, key, xprv = XPRV_VECTOR
        result = core.bip85_xprv(real_root(), "mainnet")
        self.assertEqual((result["path"], result["private_key_hex"], result["xprv"]), (path, key, xprv))
        body = b58decode(result["xprv"])
        self.assertEqual(body[:4].hex(), "0488ade4")
        self.assertEqual(body[4:13], bytes(9))
        self.assertEqual(body[13:45].hex(), result["chain_code_hex"])
        self.assertEqual(body[45:46], b"\x00")
        self.assertEqual(body[46:].hex(), key)

    def test_06_testnet_xprv_uses_the_tprv_version(self):
        result = core.bip85_xprv(real_root(), "testnet")
        self.assertTrue(result["xprv"].startswith("tprv"))
        self.assertEqual(b58decode(result["xprv"])[:4].hex(), "04358394")
        self.assertEqual(result["private_key_hex"], XPRV_VECTOR[1])


class CrossCheckTests(unittest.TestCase):
    def test_07_core_matches_the_reference_for_seeds_networks_and_indexes(self):
        for passphrase in ("", "TREZOR"):
            seed = core.mnemonic_seed(ABANDON, passphrase)
            reference = Reference.from_seed(seed)
            for network in ("mainnet", "testnet"):
                root = core.bip32_root_node(seed, network)
                for index in (0, 1, 7, 2 ** 31 - 1):
                    for words, size in ((12, 16), (18, 24), (24, 32)):
                        path = f"m/83696968'/39'/0'/{words}'/{index}'"
                        result = core.bip85_mnemonic(root, words, index)
                        self.assertEqual(result["entropy_hex"], reference.entropy(path)[:size].hex())
                        self.assertEqual(result["path"], path)
                    entropy = reference.entropy(f"m/83696968'/2'/{index}'")
                    version = b"\x80" if network == "mainnet" else b"\xef"
                    self.assertEqual(core.bip85_hd_seed_wif(root, network, index)["wif"], b58encode(version + entropy[:32] + b"\x01"))
                    entropy = reference.entropy(f"m/83696968'/32'/{index}'")
                    version = bytes.fromhex("0488ade4" if network == "mainnet" else "04358394")
                    expected = b58encode(version + bytes(9) + entropy[:32] + b"\x00" + entropy[32:])
                    self.assertEqual(core.bip85_xprv(root, network, index)["xprv"], expected)

    def test_08_children_are_deterministic_and_independent(self):
        root = real_root()
        first = core.bip85_mnemonic(root, 12, 0)
        self.assertEqual(core.bip85_mnemonic(root, 12, 0), first)
        self.assertNotEqual(core.bip85_mnemonic(root, 12, 1)["mnemonic"], first["mnemonic"])
        self.assertNotEqual(core.bip85_mnemonic(root, 18, 0)["entropy_hex"][:32], first["entropy_hex"])
        wif, xprv = core.bip85_hd_seed_wif(root, "mainnet", 0), core.bip85_xprv(root, "mainnet", 0)
        self.assertNotEqual(wif["entropy_hex"], xprv["private_key_hex"])
        self.assertNotIn(MASTER, repr((first, wif, xprv)))


class ValidationTests(unittest.TestCase):
    def test_09_path_builder_and_index_limits(self):
        self.assertEqual(core.bip85_path(39, (0, 12), 0), "m/83696968'/39'/0'/12'/0'")
        self.assertEqual(core.bip85_path(2, (), 2 ** 31 - 1), "m/83696968'/2'/2147483647'")
        for bad in (-1, 2 ** 31, True, False, "0", 1.0, None):
            with self.subTest(index=bad), self.assertRaises(ValueError):
                core.bip85_path(2, (), bad)
            with self.subTest(index=bad, nivel="parametro"), self.assertRaises(ValueError):
                core.bip85_path(39, (bad, 12), 0)
        with self.assertRaises(ValueError):
            core.bip85_path(True, (), 0)

    def test_10_invalid_arguments_are_rejected(self):
        root = real_root()
        for words in (11, 15, 21, 0, True, "12", None):
            with self.subTest(words=words), self.assertRaises(ValueError):
                core.bip85_mnemonic(root, words)
        for bad in (-1, 2 ** 31, True):
            with self.subTest(index=bad):
                for call in (lambda: core.bip85_mnemonic(root, 12, bad), lambda: core.bip85_hd_seed_wif(root, "mainnet", bad),
                             lambda: core.bip85_xprv(root, "mainnet", bad)):
                    with self.assertRaises(ValueError):
                        call()
        for network in ("regtest", "", None):
            with self.subTest(network=network):
                with self.assertRaises(ValueError):
                    core.bip85_hd_seed_wif(root, network)
                with self.assertRaises(ValueError):
                    core.bip85_xprv(root, network)
        for bad_root in (None, "xprv", object(), b"\x00" * 32):
            with self.subTest(root=type(bad_root).__name__), self.assertRaises(ValueError):
                core.bip85_entropy(bad_root, "m/83696968'/0'/0'")

    def test_11_invalid_secret_exponent_fails_hard(self):
        root = real_root()
        order = ORDER.to_bytes(32, "big")
        for entropy in (bytes(64), order + bytes(32), b"\xff" * 64):
            with self.subTest(entropy=entropy[:4].hex()), mock.patch.object(core, "bip85_entropy", return_value=(bytes(32), entropy)):
                with self.assertRaises(ValueError) as caught:
                    core.bip85_hd_seed_wif(root, "mainnet")
                self.assertIn("otro indice", str(caught.exception))
        for entropy in (bytes(32) + bytes(32), bytes(32) + order, bytes(32) + b"\xff" * 32):
            with self.subTest(entropy=entropy[32:36].hex()), mock.patch.object(core, "bip85_entropy", return_value=(bytes(32), entropy)):
                with self.assertRaises(ValueError):
                    core.bip85_xprv(root, "mainnet")
        valid = bytes(31) + b"\x01"
        with mock.patch.object(core, "bip85_entropy", return_value=(bytes(32), valid + valid)):
            self.assertEqual(core.bip85_hd_seed_wif(root, "mainnet")["entropy_hex"], valid.hex())

    def test_12_functions_have_no_side_effects_on_the_root(self):
        root = mock.Mock()
        root.DerivePath.return_value.PrivateKey.return_value.Raw.return_value.ToBytes.return_value = bytes(31) + b"\x07"
        key, entropy = core.bip85_entropy(root, "m/83696968'/0'/0'")
        root.DerivePath.assert_called_once_with("m/83696968'/0'/0'")
        self.assertEqual(key, bytes(31) + b"\x07")
        self.assertEqual(entropy, hmac.new(b"bip-entropy-from-k", key, hashlib.sha512).digest())


if __name__ == "__main__":
    unittest.main(verbosity=2)
