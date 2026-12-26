"""Pruebas de la etapa 6A: pagos silenciosos BIP-352 (receptor offline).

Solo datos publicos o ficticios. Referencias:
- Bech32m: vectores publicados de BIP-350 (y de BIP-173 como rechazos).
- BIP-32: vector 1 publicado, que valida la referencia en Python puro de este archivo.
- BIP-352: test/vectors_bip352.json (copia fijada con test/vectors_bip352.json.sha256).
  Los vectores cubren la codificacion de la direccion, no la derivacion BIP-32; esta se
  contrasta con la referencia independiente (solo hashlib y hmac) de este archivo.
Las claves publicas se comprueban solo por formato: el codificador no valida puntos de la curva.
"""
import hashlib
import hmac
import json
import pathlib
import unittest

import bip39_seed_report as core

TEST_DIR = pathlib.Path(__file__).resolve().parent
VECTORS_PATH = TEST_DIR / "vectors_bip352.json"
VECTORS_SHA256_PATH = TEST_DIR / "vectors_bip352.json.sha256"

P = 2**256 - 2**32 - 977
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (
    0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
    0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
)
HARDENED = 0x80000000

BIP32_VECTOR_1_SEED = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
BIP32_VECTOR_1_MASTER = (
    "e8f32e723decf4051aefac8e2c93c9c5b214313817cdb01a1494b917c8436b35",
    "873dff81c02f525623fd1fe5167eac3a55a049de3d314bb42ee227ffed37d508",
)
BIP32_VECTOR_1_M0H = (
    "edb2e14f9ee77d26dd93b4ecede8d16ed408ce149b6cd80b0715a2d911a0afea",
    "47fdacbd0f1097043b78c63c20c34ef4ed9a111d980047ad16282c7ae6236141",
)
SEEDS = {
    "bip32-vector-1": BIP32_VECTOR_1_SEED,
    "seed-64-bytes": bytes(range(64)),
    "seed-32-bytes": bytes(range(32, 64)),
}
BECH32M_VALID = (
    "A1LQFN3A", "a1lqfn3a",
    "an83characterlonghumanreadablepartthatcontainsthetheexcludedcharactersbioandnumber11sg7hg6",
    "abcdef1l7aum6echk45nj3s0wdvt2fg8x9yrzpqzd3ryx",
    "split1checkupstagehandshakeupstreamerranterredcaperredlc445v",
    "?1v759aa",
)
BECH32_CLASSIC_VALID = (
    "A12UEL5L", "a12uel5l",
    "abcdef1qpzry9x8gf2tvdw0s3jn54khce6mua7lmqqqxw",
    "split1checkupstagehandshakeupstreamerranterredcaperred2y9e3w",
    "?1ezyfcl",
)
INVALID_TEXT = (
    "\x201nwldj5", "\x7f1axkwrx", "\x801eym55h", "pzry9x0s0muk", "1pzry9x0s0muk",
    "x1b4n0q5v", "li1dgmt3", "de1lg7wt\xff", "A12uEL5L", 5, None,
)


def _add(a, b):
    if a is None:
        return b
    if b is None:
        return a
    if a[0] == b[0]:
        if (a[1] + b[1]) % P == 0:
            return None
        slope = 3 * a[0] * a[0] * pow(2 * a[1], -1, P) % P
    else:
        slope = (b[1] - a[1]) * pow(b[0] - a[0], -1, P) % P
    x = (slope * slope - a[0] - b[0]) % P
    return x, (slope * (a[0] - x) - a[1]) % P


def _multiply(scalar, point=G):
    result = None
    while scalar:
        if scalar & 1:
            result = _add(result, point)
        point = _add(point, point)
        scalar >>= 1
    return result


def ref_public_key(private_key):
    x, y = _multiply(int.from_bytes(private_key, "big"))
    return bytes([2 + (y & 1)]) + x.to_bytes(32, "big")


def ref_master(seed):
    digest = hmac.new(b"Bitcoin seed", seed, hashlib.sha512).digest()
    return digest[:32], digest[32:]


def ref_child(private_key, chain_code, index, hardened):
    """CKDpriv de BIP-32 con hashlib y hmac; el hijo no endurecido usa la clave publica del padre."""
    if hardened:
        data = b"\x00" + private_key + (index | HARDENED).to_bytes(4, "big")
    else:
        data = ref_public_key(private_key) + index.to_bytes(4, "big")
    digest = hmac.new(chain_code, data, hashlib.sha512).digest()
    left = int.from_bytes(digest[:32], "big")
    child = (left + int.from_bytes(private_key, "big")) % N
    if left >= N or child == 0:
        raise ValueError("Indice no valido.")
    return child.to_bytes(32, "big"), digest[32:]


def ref_node(seed, steps):
    private_key, chain_code = ref_master(seed)
    for index, hardened in steps:
        private_key, chain_code = ref_child(private_key, chain_code, index, hardened)
    return private_key, chain_code


def ref_silent_payment_keys(seed, coin_type, account):
    """m/352'/coin'/account'/1'/0 (escaneo) y m/352'/coin'/account'/0'/0 (gasto): el ultimo 0 no es endurecido."""
    base = [(352, True), (coin_type, True), (account, True)]
    scan = ref_node(seed, base + [(1, True), (0, False)])[0]
    spend = ref_node(seed, base + [(0, True), (0, False)])[0]
    return scan, spend


def _walk(value):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from _walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk(item)


def _load_vectors():
    return json.loads(VECTORS_PATH.read_text(encoding="utf-8"))


class ReferenceTests(unittest.TestCase):
    def test_01_reference_matches_bip32_vector_1(self):
        private_key, chain_code = ref_master(BIP32_VECTOR_1_SEED)
        self.assertEqual((private_key.hex(), chain_code.hex()), BIP32_VECTOR_1_MASTER)
        self.assertEqual(ref_public_key(private_key).hex(),
                         "0339a36013301597daef41fbe593a02cc513d0b55527ec2df1050e2e8ff49c85c2")
        child_key, child_chain = ref_child(private_key, chain_code, 0, True)
        self.assertEqual((child_key.hex(), child_chain.hex()), BIP32_VECTOR_1_M0H)


class Bech32mTests(unittest.TestCase):
    def test_02_published_bech32m_strings_round_trip(self):
        for text in BECH32M_VALID:
            with self.subTest(text=text[:24]):
                hrp, data = core.bech32m_decode(text, 90)
                self.assertEqual(core.bech32m_encode(hrp, data, 90), text.lower())

    def test_03_classic_bech32_and_invalid_strings_are_rejected(self):
        for text in BECH32_CLASSIC_VALID + INVALID_TEXT:
            with self.subTest(text=repr(text)[:30]):
                with self.assertRaises(ValueError):
                    core.bech32m_decode(text)
        valid = "a1lqfn3a"
        for corrupted in (valid[:-1] + "q", valid[:4] + "p" + valid[5:], valid + "1", valid.upper()[:3] + valid[3:]):
            with self.subTest(corrupted=corrupted):
                with self.assertRaises(ValueError):
                    core.bech32m_decode(corrupted)

    def test_04_length_limit_and_hrp_validation(self):
        with self.assertRaises(ValueError):
            core.bech32m_encode("sp", [0] * 120, 90)
        long_text = core.bech32m_encode("sp", [0] * 120)
        self.assertEqual(core.bech32m_decode(long_text)[1], [0] * 120)
        with self.assertRaises(ValueError):
            core.bech32m_decode(long_text, 90)
        for args in (("", [0]), ("BC", [0]), ("b c", [0]), ("bc", [32]), ("bc", [-1]), ("bc", [True]), (5, [0])):
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    core.bech32m_encode(*args)

        # BIP-173 admite como maximo 83 caracteres de HRP, aunque el checksum sea correcto.
        data = [0, 1, 2]
        for length, valid in ((83, True), (84, False)):
            hrp = "a" * length
            mod = core._bech32_polymod(core._bech32_hrp_expand(hrp) + data + [0] * 6) ^ core.BECH32M_CONSTANT
            checksum = [(mod >> 5 * (5 - index)) & 31 for index in range(6)]
            text = hrp + "1" + "".join(core.BECH32_CHARSET[value] for value in data + checksum)
            with self.subTest(hrp_length=length):
                if valid:
                    self.assertEqual(core.bech32m_decode(text), (hrp, data))
                else:
                    with self.assertRaises(ValueError):
                        core.bech32m_decode(text)

    def test_05_convert_bits_is_strict(self):
        self.assertEqual(core._convert_bits(bytes.fromhex("ff"), 8, 5, True), [31, 28])
        self.assertEqual(bytes(core._convert_bits([31, 28], 5, 8, False)), b"\xff")
        for args in (([31, 29], 5, 8, False), ([256], 8, 5, True), ([1, 2, 3], 5, 8, False)):
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    core._convert_bits(*args)


class SilentPaymentAddressTests(unittest.TestCase):
    SCAN = bytes.fromhex("02" + "11" * 32)
    SPEND = bytes.fromhex("03" + "22" * 32)

    def test_06_lengths_prefixes_and_round_trip(self):
        main = core.silent_payment_address(self.SCAN, self.SPEND, "mainnet")
        test = core.silent_payment_address(self.SCAN, self.SPEND, "testnet")
        self.assertEqual((len(main), len(test)), (116, 117))
        self.assertTrue(main.startswith("sp1q"))
        self.assertTrue(test.startswith("tsp1q"))
        self.assertEqual(core.silent_payment_decode(main), ("mainnet", 0, self.SCAN, self.SPEND))
        self.assertEqual(core.silent_payment_decode(test), ("testnet", 0, self.SCAN, self.SPEND))
        self.assertEqual(core.silent_payment_decode(main.upper())[0], "mainnet")

    def test_07_invalid_inputs_are_rejected(self):
        for scan, spend in ((self.SCAN[:32], self.SPEND), (self.SCAN, b"\x04" + self.SPEND[1:]),
                            (bytearray(self.SCAN), self.SPEND), (self.SCAN, None)):
            with self.subTest(scan=repr(scan)[:12]):
                with self.assertRaises(ValueError):
                    core.silent_payment_address(scan, spend, "mainnet")
        for network in ("regtest", None, "MAINNET"):
            with self.assertRaises(ValueError):
                core.silent_payment_address(self.SCAN, self.SPEND, network)
        main = core.silent_payment_address(self.SCAN, self.SPEND, "mainnet")
        hrp, data = core.bech32m_decode(main)
        payload = core._convert_bits(self.SCAN + self.SPEND, 8, 5, True)
        bad = (
            core.bech32m_encode("bc", data),
            core.bech32m_encode(hrp, [1] + data[1:]),
            core.bech32m_encode(hrp, data[:-1]),
            core.bech32m_encode(hrp, [0] + payload + [0, 0]),
            core.bech32m_encode(hrp, [0] + core._convert_bits(b"\x04" + self.SCAN[1:] + self.SPEND, 8, 5, True)),
            main[:-1] + ("q" if main[-1] != "q" else "p"),
        )
        for text in bad:
            with self.subTest(text=text[:12]):
                with self.assertRaises(ValueError):
                    core.silent_payment_decode(text)


class DerivationTests(unittest.TestCase):
    def test_08_derivation_matches_independent_reference(self):
        for seed_name, seed in SEEDS.items():
            for network, coin_type in (("mainnet", 0), ("testnet", 1)):
                for account in (0, 1, 7):
                    with self.subTest(seed=seed_name, network=network, account=account):
                        result = core.derive_silent_payment_keys(seed, network, account)
                        scan, spend = ref_silent_payment_keys(seed, coin_type, account)
                        prefix = f"m/352'/{coin_type}'/{account}'"
                        self.assertEqual(result["scan_path"], f"{prefix}/1'/0")
                        self.assertEqual(result["spend_path"], f"{prefix}/0'/0")
                        self.assertEqual(result["scan_private_key_hex"], scan.hex())
                        self.assertEqual(result["spend_private_key_hex"], spend.hex())
                        self.assertEqual(result["scan_public_key_hex"], ref_public_key(scan).hex())
                        self.assertEqual(result["spend_public_key_hex"], ref_public_key(spend).hex())
                        self.assertEqual(result["address"], core.silent_payment_address(
                            ref_public_key(scan), ref_public_key(spend), network))
                        self.assertEqual(core.silent_payment_decode(result["address"])[0], network)
                        self.assertEqual((result["version"], result["network"], result["account"]),
                                         (0, network, account))

    def test_09_networks_and_accounts_give_different_material(self):
        seed = SEEDS["seed-64-bytes"]
        main = core.derive_silent_payment_keys(seed, "mainnet")
        test = core.derive_silent_payment_keys(seed, "testnet")
        second = core.derive_silent_payment_keys(seed, "mainnet", 1)
        self.assertEqual(main, core.derive_silent_payment_keys(seed, "mainnet", 0))
        for other in (test, second):
            self.assertNotEqual(main["address"], other["address"])
            self.assertNotEqual(main["scan_private_key_hex"], other["scan_private_key_hex"])
        self.assertNotEqual(main["scan_private_key_hex"], main["spend_private_key_hex"])

    def test_10_invalid_network_and_account_are_rejected(self):
        seed = SEEDS["seed-32-bytes"]
        for network in ("regtest", None, "Mainnet"):
            with self.assertRaises(ValueError):
                core.derive_silent_payment_keys(seed, network)
        for account in (-1, 2**31, True, 1.0, "0", None):
            with self.subTest(account=account):
                with self.assertRaises(ValueError):
                    core.derive_silent_payment_keys(seed, "mainnet", account)
        self.assertEqual(core.derive_silent_payment_keys(seed, "mainnet", 2**31 - 1)["account"], 2**31 - 1)

    def test_11_result_documents_scope_and_labels(self):
        result = core.derive_silent_payment_keys(SEEDS["seed-32-bytes"], "testnet")
        notes = " ".join(result["notes"])
        self.assertIn("no escanea", notes)
        self.assertIn("Sin etiquetas", notes)
        self.assertEqual(sorted(k for k in result if k.endswith("_private_key_hex")),
                         ["scan_private_key_hex", "spend_private_key_hex"])


class PublishedVectorTests(unittest.TestCase):
    def test_12_vectors_file_matches_its_recorded_hash(self):
        recorded = VECTORS_SHA256_PATH.read_text(encoding="utf-8").split()[0]
        self.assertEqual(hashlib.sha256(VECTORS_PATH.read_bytes()).hexdigest(), recorded)
        data = _load_vectors()
        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0)
        self.assertTrue(all("receiving" in case and "sending" in case for case in data))

    def test_13_published_recipients_encode_to_published_addresses(self):
        checked = 0
        for item in _walk(_load_vectors()):
            if {"address", "scan_pub_key", "spend_pub_key"} <= set(item):
                scan = bytes.fromhex(item["scan_pub_key"])
                spend = bytes.fromhex(item["spend_pub_key"])
                network = "testnet" if item["address"].startswith("tsp1") else "mainnet"
                with self.subTest(address=item["address"][:16]):
                    self.assertEqual(core.silent_payment_address(scan, spend, network), item["address"].lower())
                    self.assertEqual(core.silent_payment_decode(item["address"]), (network, 0, scan, spend))
                checked += 1
        self.assertGreater(checked, 0)

    def test_14_published_key_material_gives_published_address(self):
        checked = 0
        for case in _load_vectors():
            for recipient in case["receiving"]:
                material = recipient["given"]["key_material"]
                scan = ref_public_key(bytes.fromhex(material["scan_priv_key"]))
                spend = ref_public_key(bytes.fromhex(material["spend_priv_key"]))
                addresses = recipient["expected"]["addresses"]
                with self.subTest(comment=case.get("comment", "")[:40]):
                    self.assertIn(core.silent_payment_address(scan, spend, "mainnet"), addresses)
                checked += 1
        self.assertGreater(checked, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
