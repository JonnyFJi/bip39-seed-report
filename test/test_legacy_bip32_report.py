"""Legacy y claves extendidas: datos públicos/ficticios, nunca fondos reales.
Vectores 1 y 3 de BIP32, autor Pieter Wuille, documento BSD-2-Clause:
https://github.com/bitcoin/bips/blob/master/bip-0032.mediawiki
Solo se incluyen sus pares m y m/0'; no toda la suite BIP32.
"""
import argparse
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from Crypto.Hash import RIPEMD160

import bip39_seed_report as r
import inspeccionar_reporte_cifrado as inspector

VECTORS = [('000102030405060708090a0b0c0d0e0f', 'xpub661MyMwAqRbcFtXgS5sYJABqqG9YLmC4Q1Rdap9gSE8NqtwybGhePY2gZ29ESFjqJoCu1Rupje8YtGqsefD265TMg7usUDFdp6W1EGMcet8', 'xprv9s21ZrQH143K3QTDL4LXw2F7HEK3wJUD2nW2nRk4stbPy6cq3jPPqjiChkVvvNKmPGJxWUtg6LnF5kejMRNNU3TGtRBeJgk33yuGBxrMPHi', 'xpub68Gmy5EdvgibQVfPdqkBBCHxA5htiqg55crXYuXoQRKfDBFA1WEjWgP6LHhwBZeNK1VTsfTFUHCdrfp1bgwQ9xv5ski8PX9rL2dZXvgGDnw', 'xprv9uHRZZhk6KAJC1avXpDAp4MDc3sQKNxDiPvvkX8Br5ngLNv1TxvUxt4cV1rGL5hj6KCesnDYUhd7oWgT11eZG7XnxHrnYeSvkzY7d2bhkJ7'), ('4b381541583be4423346c643850da4b320e46a87ae3d2a4e6da11eba819cd4acba45d239319ac14f863b8d5ab5a0d0c64d2e8a1e7d1457df2e5a3c51c73235be', 'xpub661MyMwAqRbcEZVB4dScxMAdx6d4nFc9nvyvH3v4gJL378CSRZiYmhRoP7mBy6gSPSCYk6SzXPTf3ND1cZAceL7SfJ1Z3GC8vBgp2epUt13', 'xprv9s21ZrQH143K25QhxbucbDDuQ4naNntJRi4KUfWT7xo4EKsHt2QJDu7KXp1A3u7Bi1j8ph3EGsZ9Xvz9dGuVrtHHs7pXeTzjuxBrCmmhgC6', 'xpub68NZiKmJWnxxS6aaHmn81bvJeTESw724CRDs6HbuccFQN9Ku14VQrADWgqbhhTHBaohPX4CjNLf9fq9MYo6oDaPPLPxSb7gwQN3ih19Zm4Y', 'xprv9uPDJpEQgRQfDcW7BkF7eTya6RPxXeJCqCJGHuCJ4GiRVLzkTXBAJMu2qaMWPrS7AANYqdq6vcBcBUdJCVVFceUvJFjaPdGZ2y9WACViL4L')]
PHRASE = " ".join(["abandon"] * 11 + ["about"])


def payload(text):
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    number = 0
    for ch in text:
        number = number * 58 + alphabet.index(ch)
    raw = number.to_bytes((number.bit_length() + 7) // 8, "big")
    raw = b"\x00" * (len(text) - len(text.lstrip("1"))) + raw
    body, check = raw[:-4], raw[-4:]
    if hashlib.sha256(hashlib.sha256(body).digest()).digest()[:4] != check:
        raise ValueError("Checksum Base58Check incorrecto")
    return body


def context(network="testnet", passphrase=""):
    args = argparse.Namespace(words=None, entropy_bin="", entropy_hex="", mnemonic=PHRASE,
                              mnemonic_incomplete="", network=network, passphrase=passphrase,
                              audit_passphrase=False)
    return r.build_context(args)


class LegacyBip32Tests(unittest.TestCase):
    def verify(self, data):
        options = argparse.Namespace(format="json", network=data["network"], words=12, input_mode="mnemonic")
        with patch.object(inspector, "report", r):
            return inspector.verify_plain(json.dumps(data), options)

    def test_01_reference_vectors_root_and_hardened_account(self):
        for seed, root_pub, root_prv, account_pub, account_prv in VECTORS:
            with self.subTest(seed_length=len(seed)):
                block = r.build_bip32_extended_keys(bytes.fromhex(seed), "mainnet")
                self.assertEqual(block["root"]["extended_public_key"], root_pub)
                self.assertEqual(block["root"]["extended_private_key"], root_prv)
                self.assertEqual(block["legacy_account"]["extended_public_key"], account_pub)
                self.assertEqual(block["legacy_account"]["extended_private_key"], account_prv)

    def test_02_network_versions_depth_indexes_and_parent(self):
        seed = bytes.fromhex(VECTORS[0][0])
        for network, pub_ver, prv_ver in (
            ("mainnet", "0488b21e", "0488ade4"), ("testnet", "043587cf", "04358394"),
        ):
            block = r.build_bip32_extended_keys(seed, network)
            root_pub = payload(block["root"]["extended_public_key"])
            fingerprint = RIPEMD160.new(
                hashlib.sha256(root_pub[45:]).digest()
            ).digest()[:4]
            for name, depth, index, parent in (
                ("root", 0, 0, bytes(4)), ("legacy_account", 1, 0x80000000, fingerprint),
            ):
                for field, version in (("extended_public_key", pub_ver), ("extended_private_key", prv_ver)):
                    body = payload(block[name][field])
                    self.assertEqual(len(body), 78)
                    self.assertEqual(body[:4].hex(), version)
                    self.assertEqual(body[4], depth)
                    self.assertEqual(body[5:9], parent)
                    self.assertEqual(int.from_bytes(body[9:13], "big"), index)
                self.assertEqual(block[name]["network"], network)

    def test_03_extended_keys_round_trip(self):
        for network in ("mainnet", "testnet"):
            versions = r.bip32_network_parameters(network)["versions"]
            for node in r.build_bip32_extended_keys(bytes(range(32)), network).values():
                private = r.Bip32Slip10Secp256k1.FromExtendedKey(node["extended_private_key"], key_net_ver=versions)
                public = r.Bip32Slip10Secp256k1.FromExtendedKey(node["extended_public_key"], key_net_ver=versions)
                self.assertEqual(private.PrivateKey().ToExtended(), node["extended_private_key"])
                self.assertEqual(private.PublicKey().ToExtended(), node["extended_public_key"])
                self.assertEqual(public.PublicKey().ToExtended(), node["extended_public_key"])

    def test_04_existing_hex_fields_are_preserved(self):
        for network in ("mainnet", "testnet"):
            data = context(network)
            body = payload(data["bip32_extended_keys"]["root"]["extended_private_key"])
            self.assertEqual(body[45], 0)
            self.assertEqual(body[46:].hex(), data["bip32_master_key"])
            self.assertEqual(body[13:45].hex(), data["bip32_chain_code"])
            self.assertEqual(data["bip32_root_key"], data["bip32_master_key"] + data["bip32_chain_code"])

    def test_05_legacy_paths_and_p2pkh_encoding(self):
        for network, version in (("mainnet", 0), ("testnet", 111)):
            item = r.derive_addresses_bip32_legacy(bytes(range(32)), network)
            for chain, key in ((0, "addresses"), (1, "change_addresses")):
                self.assertEqual(len(item[key]), 10)
                for i, address in enumerate(item[key]):
                    self.assertEqual(address["path"], f"m/0'/{chain}/{i}")
                    self.assertEqual(address["index"], i)
                    public = bytes.fromhex(address["public_key_hex"])
                    expected_hash = RIPEMD160.new(
                        hashlib.sha256(public).digest()
                    ).digest()
                    self.assertEqual(payload(address["address"]), bytes([version]) + expected_hash)

    def test_06_legacy_wif_matches_private_derivation(self):
        seed = bytes(range(32))
        for network, version in (("mainnet", 128), ("testnet", 239)):
            item = r.derive_addresses_bip32_legacy(seed, network)
            root = r.bip32_root_node(seed, network)
            for chain, key in ((0, "addresses"), (1, "change_addresses")):
                for i, address in enumerate(item[key]):
                    node = root.DerivePath(f"m/0'/{chain}/{i}")
                    self.assertEqual(payload(address["private_key_wif"]),
                                     bytes([version]) + node.PrivateKey().Raw().ToBytes() + b"\x01")
                    self.assertEqual(address["public_key_hex"], node.PublicKey().RawCompressed().ToHex())

    def test_07_network_changes_encoding_not_legacy_key_material(self):
        seed = bytes(range(32))
        main = r.derive_addresses_bip32_legacy(seed, "mainnet")
        test = r.derive_addresses_bip32_legacy(seed, "testnet")
        for key in ("addresses", "change_addresses"):
            for a, b in zip(main[key], test[key]):
                self.assertEqual(a["public_key_hex"], b["public_key_hex"])
                self.assertEqual(a["path"], b["path"])
                self.assertNotEqual(a["address"], b["address"])
                self.assertNotEqual(a["private_key_wif"], b["private_key_wif"])

    def test_08_invalid_parameters_are_rejected(self):
        for count in (0, -1, True, 10.0, "10"):
            with self.assertRaises(ValueError):
                r.derive_addresses_bip32_legacy(bytes(range(32)), "testnet", count)
        for function in (r.bip32_network_parameters,):
            with self.assertRaises(ValueError):
                function("red-invalida")

    def test_09_context_has_one_hundred_addresses(self):
        for network in ("mainnet", "testnet"):
            data = context(network)
            self.assertEqual(set(data["derivations"]), {"BIP44", "BIP49", "BIP84", "BIP86", "BIP32_LEGACY"})
            self.assertEqual(sum(len(item[k]) for item in data["derivations"].values()
                                 for k in ("addresses", "change_addresses")), 100)
            self.verify(data)

    def test_10_inspector_rejects_wrong_extended_keys_and_metadata(self):
        data = context()
        for name, key, value in (
            ("root", "extended_public_key", "invalida"),
            ("root", "extended_private_key", data["bip32_extended_keys"]["legacy_account"]["extended_private_key"]),
            ("legacy_account", "network", "mainnet"),
            ("legacy_account", "path", "m/0"),
        ):
            candidate = json.loads(json.dumps(data))
            candidate["bip32_extended_keys"][name][key] = value
            with self.assertRaises(inspector.InspectionError):
                self.verify(candidate)
        candidate = context()
        candidate["bip32_master_key"] = "00" * 32
        with self.assertRaises(inspector.InspectionError):
            self.verify(candidate)

    def test_11_inspector_separates_old_schema_from_password_errors(self):
        for missing in ("legacy", "extended"):
            data = context()
            if missing == "legacy":
                del data["derivations"]["BIP32_LEGACY"]
            else:
                del data["bip32_extended_keys"]
            with self.assertRaises(inspector.InspectionError) as error:
                self.verify(data)
            self.assertIn("autenticó correctamente", str(error.exception))
            self.assertNotIn("No se pudo autenticar", str(error.exception))

    def test_12_compact_and_show_all_hide_new_extended_block(self):
        data = context()
        keys = data["bip32_extended_keys"]
        hidden = [keys["root"]["extended_public_key"], keys["root"]["extended_private_key"],
                  keys["legacy_account"]["extended_private_key"]]
        for kwargs in ({}, {"show_all": True}):
            text = r.format_report(data, **kwargs)
            for value in hidden:
                self.assertNotIn(value, text)
            legacy = data["derivations"]["BIP32_LEGACY"]
            self.assertIn(legacy["addresses"][0]["address"], text)
            for a in legacy["addresses"][1:] + legacy["change_addresses"]:
                self.assertNotIn(a["address"], text)

    def test_13_encrypted_exports_keep_legacy_and_extended_keys(self):
        data = context(passphrase="TREZOR")
        with tempfile.TemporaryDirectory(prefix="bip39-legacy-export-") as directory:
            for fmt in ("json", "txt"):
                path = r.export_seed_report(data, Path(directory) / ("prueba." + fmt), fmt,
                                            "clave-ficticia-larga")
                plain = r.decrypt_report_content(path.read_text(encoding="utf-8"), "clave-ficticia-larga")
                if fmt == "json":
                    self.assertEqual(json.loads(plain), data)
                    self.assertIn("seed no contrastada", self.verify(data))
                else:
                    for node in data["bip32_extended_keys"].values():
                        self.assertIn(node["extended_private_key"], plain)
                        self.assertIn(node["extended_public_key"], plain)
                    for item in data["derivations"].values():
                        for a in item["addresses"] + item["change_addresses"]:
                            self.assertIn(a["address"], plain)


CORE_SEED_16 = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
CORE_PROFILE = "BITCOIN_CORE_LEGACY"
CORE_VECTORS = {
    # Calculados con una referencia independiente en Python puro (BIP32, hash160,
    # Base58Check y Bech32), validada contra el vector 1 de BIP32 y el de BIP173.
    # (cadena, índice, ruta, clave pública, P2PKH, P2SH-P2WPKH, P2WPKH, WIF)
    "mainnet": (
        (0, 0, "m/0'/0'/0'", "0379d9002f78e24c5d7569ab6e0b851ac42ff776e1236f0ce0f35050a656960a74",
         "1Ba3vB7SfMobr6GTNKD1g6xvd2nhvMB78R", "3KF1QYhRhvKgSQ1ud6MBDB2ZohWUPQ9UJS",
         "bc1qw0ckkhd8m82tl56ur00s32z2eymzacvhs3g6x9",
         "L5k9dC9Dyn33pzBmH1GFMAFgVB61QjdF6JmFUm5HEizcRR8UohYW"),
        (0, 9, "m/0'/0'/9'", "0305d951b948eab39bcbc7636499fd6e12c5928c07db996b1141e4810945b23927",
         "1ZghAkh4qYYfyWHtVC9hf1yJQxaUsHn4m", "3AFFJdd9eHk6wp9NLzhZNUYp9PJ7p1h3eD",
         "bc1qqch8r3awty5f3f7e67jfqcskat8v9c6snklx7k",
         "L56s5SsSvg6rEZ3uPgM1MSMTfLDArnQRsW2XVndZ8hxZAQyceoJ5"),
        (1, 0, "m/0'/1'/0'", "038aa269d366e852f4d84e789481df7a0f13ec0024366bc900a0ed60b43a76348b",
         "17tRybJGzeZkDkrXfzTitoxrbv6JBUnhdz", "3ARgg9wcj28Uy9vCNDrgciZeDd3pb2zD5L",
         "bc1qfw9dzsc8dkadkmcsx9hh2vhhtfa7f6v4354flj",
         "KwJCLYvABKw5bLh3rp9ifeqhiDAtUwP341grfM63tDwUAuqPGAZK"),
        (1, 9, "m/0'/1'/9'", "02535a51b7ec460198ac3642014965eee9393de54caa0dda0a971633479e821a0f",
         "143dQghNUM9R88Sc4nPz2FHrpBv7wmxw9W", "3D9Twk1M1iUBkJzTANcN6gn76S4fhyMMQQ",
         "bc1qy9nenaalcqv38lzxlcrex9u82p0lxlvesrqlrl",
         "L42ks5ZzdX3go5i4Qjye7k1yTvc5RuFoEbkNpYSyBG9uibttPDx4"),
    ),
    "testnet": (
        (0, 0, "m/0'/0'/0'", "0379d9002f78e24c5d7569ab6e0b851ac42ff776e1236f0ce0f35050a656960a74",
         "mr61DECRUPErdCk55tBPW2BFV2PQqY1oNn", "2NAoDUHdTKNq2eBeTJDy3q81q23ieBgajDo",
         "tb1qw0ckkhd8m82tl56ur00s32z2eymzacvh6hnfak",
         "cW796795QqjJzRf2fR5NiUkk7QPR5BiwALuibBXnjqecgAFNCiq3"),
        (0, 9, "m/0'/0'/9'", "0305d951b948eab39bcbc7636499fd6e12c5928c07db996b1141e4810945b23927",
         "mg5dzDqfsryoT5yuc4AXXaEJAQZHQndST6", "2N1oTNNZBFkFT9bmv28KRzRY5MjWHcszwDP",
         "tb1qqch8r3awty5f3f7e67jfqcskat8v9c6sesy499",
         "cVTrYMsJMjo7PzXAn6A8ikrXHZWaXEW7wYAzcD64dpcZRA446tSC"),
        (1, 0, "m/0'/1'/0'", "038aa269d366e852f4d84e789481df7a0f13ec0024366bc900a0ed60b43a76348b",
         "mnQPGePFofzzzsL9PZS6ijBBTuh19mEsYQ", "2N1ytjtseLUdqAwYk3MUZEfYuRyFzMvGP9S",
         "tb1qfw9dzsc8dkadkmcsx9hh2vhhtfa7f6v4mjw6yp",
         "cMfBoTv1cPdLknAKFDxr2yLmLSUJ9PUj83qKmmYZPLbURevnxTQc"),
        (1, 9, "m/0'/1'/9'", "02535a51b7ec460198ac3642014965eee9393de54caa0dda0a971633479e821a0f",
         "miZahjnMHNafuEvDnMNMrAWBgBWpws7rSJ", "2N4hg1UwNdAyXx6czqWEEidmNJnGqQJWkx1",
         "tb1qy9nenaalcqv38lzxlcrex9u82p0lxlve69mvcv",
         "cUPkKzZr4ajwxXBKo9nmV4X369uV6MMVJdtqvxuUgNouyLusG4mA"),
    ),
}
CORE_HDSEED_WIF = {
    "mainnet": "KwDidQJHSE67VJ6MWRvbBKAxhD3F48DvqRT6JRqrjd7MHLBjGF7V",
    "testnet": "cMai6KJ8sHnNejZctqjiYdg2KSLeiaKcuTbZQrJNEjmMY5JQw6eP",
}
BECH32_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def hash160(data):
    return RIPEMD160.new(hashlib.sha256(data).digest()).digest()


def bech32_program(address, hrp):
    prefix, _, data = address.rpartition("1")
    if prefix != hrp:
        raise ValueError("HRP inesperado")
    values = [BECH32_CHARSET.index(ch) for ch in data]
    generator = (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)
    check = 1
    for value in [ord(ch) >> 5 for ch in hrp] + [0] + [ord(ch) & 31 for ch in hrp] + values:
        top = check >> 25
        check = (check & 0x1FFFFFF) << 5 ^ value
        for bit in range(5):
            check ^= generator[bit] if (top >> bit) & 1 else 0
    if check != 1 or values[0] != 0:
        raise ValueError("Checksum Bech32 o versión incorrectos")
    accumulator = bits = 0
    program = bytearray()
    for value in values[1:-6]:
        accumulator = (accumulator << 5) | value
        bits += 5
        while bits >= 8:
            bits -= 8
            program.append((accumulator >> bits) & 255)
    return bytes(program)


class BitcoinCoreLegacyTests(unittest.TestCase):
    def verify(self, data, **options):
        values = dict(format="json", network=data["network"], words=12, input_mode="mnemonic")
        values.update(options)
        with patch.object(inspector, "report", r):
            return inspector.verify_plain(json.dumps(data), argparse.Namespace(**values))

    def test_14_fixed_vectors_from_an_independent_reference(self):
        for network, rows in CORE_VECTORS.items():
            item = r.derive_addresses_bitcoin_core_legacy(CORE_SEED_16, network)
            for chain, index, path, public, p2pkh, p2sh, p2wpkh, wif in rows:
                with self.subTest(network=network, chain=chain, index=index):
                    key = "addresses" if chain == 0 else "change_addresses"
                    address = item[key][index]
                    self.assertEqual(address["path"], path)
                    self.assertEqual(address["public_key_hex"], public)
                    self.assertEqual(address["address"], p2pkh)
                    self.assertEqual(address["address_p2sh_p2wpkh"], p2sh)
                    self.assertEqual(address["address_p2wpkh"], p2wpkh)
                    self.assertEqual(address["private_key_wif"], wif)

    def test_15_paths_templates_and_shape(self):
        for network in ("mainnet", "testnet"):
            item = r.derive_addresses_bitcoin_core_legacy(bytes(range(32)), network)
            self.assertEqual(item["path_template"], "m/0'/0'/i'")
            self.assertEqual(item["change_path_template"], "m/0'/1'/i'")
            self.assertEqual(item["address_type"], "P2PKH")
            self.assertEqual(item["alternate_address_types"], ["P2SH-P2WPKH", "P2WPKH"])
            self.assertTrue(item["notes"])
            for chain, key in ((0, "addresses"), (1, "change_addresses")):
                self.assertEqual(len(item[key]), 10)
                for i, address in enumerate(item[key]):
                    self.assertEqual(address["index"], i)
                    self.assertEqual(address["path"], f"m/0'/{chain}'/{i}'")
            everything = [a["address"] for k in ("addresses", "change_addresses") for a in item[k]]
            self.assertEqual(len(set(everything)), 20)
            self.assertEqual(r.derive_addresses_bitcoin_core_legacy(bytes(range(32)), network, 3)["addresses"],
                             item["addresses"][:3])

    def test_16_encodings_match_independent_hashes(self):
        seed = bytes(range(32))
        for network, p2pkh, p2sh, hrp in (("mainnet", 0, 5, "bc"), ("testnet", 111, 196, "tb")):
            item = r.derive_addresses_bitcoin_core_legacy(seed, network)
            for key in ("addresses", "change_addresses"):
                for address in item[key]:
                    public = bytes.fromhex(address["public_key_hex"])
                    digest = hash160(public)
                    self.assertEqual(payload(address["address"]), bytes([p2pkh]) + digest)
                    self.assertEqual(payload(address["address_p2sh_p2wpkh"]),
                                     bytes([p2sh]) + hash160(b"\x00\x14" + digest))
                    self.assertEqual(bech32_program(address["address_p2wpkh"], hrp), digest)

    def test_17_hdseed_wif_only_for_a_valid_32_byte_seed(self):
        for network, version in (("mainnet", 128), ("testnet", 239)):
            seed = bytes(range(32))
            wif = r.bitcoin_core_hdseed_wif(seed, network)
            self.assertEqual(wif, CORE_HDSEED_WIF[network])
            self.assertEqual(payload(wif), bytes([version]) + seed + b"\x01")
            self.assertEqual(r.derive_addresses_bitcoin_core_legacy(seed, network)["hdseed_wif"], wif)
            for invalid in (CORE_SEED_16, bytes(range(64)), bytes(32), b"\xff" * 32):
                self.assertIsNone(r.bitcoin_core_hdseed_wif(invalid, network))
        with self.assertRaises(ValueError):
            r.bitcoin_core_hdseed_wif(bytes(range(32)), "red-invalida")

    def test_18_invalid_inputs_and_profile_selection(self):
        seed = bytes(range(32))
        for count in (0, -1, True, 10.0, "10"):
            with self.assertRaises(ValueError):
                r.derive_addresses_bitcoin_core_legacy(seed, "testnet", count)
        with self.assertRaises(ValueError):
            r.derive_addresses_bitcoin_core_legacy(seed, "red-invalida")
        with self.assertRaises(ValueError):
            r.derive_optional_profiles(seed, "testnet", ("PERFIL_INEXISTENTE",))
        self.assertEqual(r.derive_optional_profiles(seed, "testnet", ()), {})
        self.assertEqual(set(r.derive_optional_profiles(seed, "testnet", (CORE_PROFILE,))), {CORE_PROFILE})
        for value, expected in ((True, (CORE_PROFILE,)), (False, ()), (None, ()), ("1", ())):
            args = argparse.Namespace(bitcoin_core_legacy=value)
            self.assertEqual(r._requested_profiles(args), expected)
        self.assertEqual(r._requested_profiles(argparse.Namespace()), ())

    def test_19_context_adds_the_profile_without_changing_the_five_sections(self):
        for network in ("mainnet", "testnet"):
            args = argparse.Namespace(words=None, entropy_bin="", entropy_hex="", mnemonic=PHRASE,
                                      mnemonic_incomplete="", network=network, passphrase="",
                                      audit_passphrase=False, bitcoin_core_legacy=True)
            data = r.build_context(args)
            baseline = context(network)
            self.assertNotIn("optional_profiles", baseline)
            self.assertEqual(set(data["derivations"]),
                             {"BIP44", "BIP49", "BIP84", "BIP86", "BIP32_LEGACY"})
            self.assertEqual(data["derivations"], baseline["derivations"])
            self.assertEqual(data["bip32_extended_keys"], baseline["bip32_extended_keys"])
            profile = data["optional_profiles"][CORE_PROFILE]
            self.assertIsNone(profile["hdseed_wif"])
            self.assertEqual(len(profile["addresses"]) + len(profile["change_addresses"]), 20)
            self.assertIn("JSON", self.verify(data))

    def test_20_direct_mode_context_and_inspector(self):
        seed = bytes(range(32))
        data = r.build_bip32_direct_context(seed, "testnet", (CORE_PROFILE,))
        self.assertEqual(data["optional_profiles"][CORE_PROFILE]["hdseed_wif"], CORE_HDSEED_WIF["testnet"])
        scope = self.verify(data, words=None, input_mode="bip32_seed_hex")
        self.assertIn("BIP32 directo", scope)
        self.assertNotIn("optional_profiles", r.build_bip32_direct_context(seed, "testnet"))

    def test_21_views_keep_secrets_where_they_belong(self):
        seed = bytes(range(32))
        data = r.build_bip32_direct_context(seed, "mainnet", (CORE_PROFILE,))
        profile = data["optional_profiles"][CORE_PROFILE]
        first = profile["addresses"][0]
        compact = r.format_report(data)
        self.assertIn(first["address"], compact)
        self.assertIn(CORE_PROFILE, compact)
        for secret in (first["private_key_wif"], profile["hdseed_wif"], first["public_key_hex"]):
            self.assertNotIn(secret, compact)
        for other in profile["addresses"][1:] + profile["change_addresses"]:
            self.assertNotIn(other["address"], compact)
        hidden = "\n".join(r.optional_profile_report_lines(data, True, True))
        self.assertIn(first["address"], hidden)
        self.assertNotIn(first["private_key_wif"], hidden)
        revealed = "\n".join(r.optional_profile_report_lines(data, True, False))
        self.assertIn(first["private_key_wif"], revealed)
        self.assertNotIn(profile["hdseed_wif"], revealed)
        full = r.format_report(data, terminal_mode=False, hide_sensitive=False)
        for address in profile["addresses"] + profile["change_addresses"]:
            for key in ("address", "address_p2sh_p2wpkh", "address_p2wpkh", "private_key_wif"):
                self.assertIn(address[key], full)
        self.assertIn(profile["hdseed_wif"], full)
        self.assertEqual(r.optional_profile_summary_lines({}), [])
        self.assertEqual(r.optional_profile_report_lines({}, False, False), [])
        with tempfile.TemporaryDirectory(prefix="bip39-core-profile-") as directory:
            path = r.export_seed_report(data, Path(directory) / "prueba.txt", "txt", "clave-ficticia-larga")
            plain = r.decrypt_report_content(path.read_text(encoding="utf-8"), "clave-ficticia-larga")
        self.assertIn(profile["hdseed_wif"], plain)

    def test_22_cli_flag_is_listed_in_help(self):
        import sys
        output = io.StringIO()
        with patch.object(sys, "argv", ["bip39_seed_report.py", "--help"]), \
             contextlib.redirect_stdout(output):
            with self.assertRaises(SystemExit) as stopped:
                r.main()
        self.assertEqual(stopped.exception.code, 0)
        self.assertIn("--bitcoin-core-legacy", output.getvalue())


# Vectores publicados en bitcoin/bips: BIP49 (dominio publico), BIP84 (CC0-1.0) y BIP86
# (BSD-2-Clause). Solo direcciones, claves de cuenta y claves de prueba de la mnemonic publica
# "abandon ... about"; no se copia texto de las especificaciones.
BIP_MNEMONIC = PHRASE
BIP49_TESTNET = {
    "ypub": "upub5EFU65HtV5TeiSHmZZm7FUffBGy8UKeqp7vw43jYbvZPpoVsgU93oac7Wk3u6moKegAEWtGNF8DehrnHtv21XXEMYRUocHqguyjknFHYfgY",
    "wif": "cULrpoZGXiuC19Uhvykx7NugygA3k86b3hmdCeyvHYQZSxojGyXJ",
    "public_key": "03a1af804ac108a8a51782198c2d034b28bf90c8803f5a53f76276fa69a4eae77f",
    "address": "2Mww8dCYPUpKHofjgcXcBCEGmniw9CoaiD2",
}
BIP84_MAINNET = {
    "zpub": "zpub6rFR7y4Q2AijBEqTUquhVz398htDFrtymD9xYYfG1m4wAcvPhXNfE3EfH1r1ADqtfSdVCToUG868RvUUkgDKf31mGDtKsAYz2oz2AGutZYs",
    "wif": "KyZpNDKnfs94vbrwhJneDi77V6jF64PWPF8x5cdJb8ifgg2DUc9d",
    "public_key": "0330d54fd0dd420a6e5f8d3624f5f3482cae350f79d5f0753bf5beef9c2d91af3c",
    "address": "bc1qcr8te4kr609gcawutmrza0j4xv80jy8z306fyu",
}
BIP86_MAINNET = {
    "xpub": "xpub6BgBgsespWvERF3LHQu6CnqdvfEvtMcQjYrcRzx53QJjSxarj2afYWcLteoGVky7D3UKDP9QyrLprQ3VCECoY49yfdDEHGCtMMj92pReUsQ",
    "internal_key": "cc8a4bc64d897bddc5fbc2f670f7a8ba0b386779106cf1223c6fc5d7cd6fc115",
    "receive": (
        "bc1p5cyxnuxmeuwuvkwfem96lqzszd02n6xdcjrs20cac6yqjjwudpxqkedrcr",
        "bc1p4qhjn9zdvkux4e44uhx8tc55attvtyu358kutcqkudyccelu0was9fqzwh",
    ),
    "change": ("bc1p3qkhfews2uk44qtvauqyr2ttdsw7svhkl9nkm9s9c3x4ax5h60wqwruhk7",),
}
# Referencia independiente en Python puro (BIP32, hash160, Base58Check, Bech32/Bech32m, ajuste BIP341),
# validada contra los vectores publicados anteriores. BIP44 no publica vectores propios.
REFERENCE_MAINNET = {
    "BIP44": {"receive": ("1LqBGSKuX5yYUonjxT5qGfpUsXKYYWeabA", "1Ak8PffB2meyfYnbXZR9EGfLfFZVpzJvQP"),
              "change": ("1J3J6EvPrv8q6AC3VCjWV45Uf3nssNMRtH",)},
    "BIP49": {"receive": ("37VucYSaXLCAsxYyAPfbSi9eh4iEcbShgf",), "change": ()},
    "BIP84": {"receive": ("bc1qcr8te4kr609gcawutmrza0j4xv80jy8z306fyu",
                          "bc1qnjg0jd8228aq7egyzacy8cys3knf9xvrerkf9g"),
              "change": ("bc1q8c6fshw2dlwun7ekn9qwf37cu2rn755upcp6el",)},
}
# Semilla ficticia de 32 bytes 00..1f en testnet: claves de cuenta y direcciones 0 a 2 de recepcion
# y 0 de cambio, cruzadas con Bitcoin Core v32.1 (descriptores) y con el reporte de la herramienta.
DIRECT_TESTNET = {
    "BIP44": ("xpub", 'tpubDDUuZ3arf8dCyLXzw7nxXHrHnaCkFv592cwpA7GMisXha632J6UEmamSmHoe2sbbmwWE9tmGEmq5cURUKnjJcca23MdMpZxP6JF6T2v1wCs', ('mveLdutHE7fWMP9J4JmAWSeUzcvV5YMAvG', 'mnXSnPVpkfzjHFd7JQFKaSC5bZYsGz2PxX', 'mkZ4CyfFNR1PSaNy84ZHzV3dwTJVuSECfV', 'mfgNKSNq8375GLZ7uhBJPvzpZxKtL9HUb9')),
    "BIP49": ("ypub", 'upub5DmxAMZ1yibRLdSQ4JV6Pfn676kQNCcmwNV8uEy4jJTBkpdHwkXut8NCEXUCCiDQCFYtUtkfEmnmgGfYQrwy8JDMHcbh2h1mf76iYfp5CDw', ('2NFMzbqAvBsr5nLddg1gmZ2yqyAc5Q6BS3M', '2NCTGKqNEkgfCtkLXywcsQaHdjjUMVGSA8y', '2MwuXkKdqQ9ovwqpyMBNAxVCfNMXxLpcEa5', '2NDDbQGDPgbU1SrmQJHfCfuheDJ2pm4yN1G')),
    "BIP84": ("zpub", 'vpub5ZErf4eUByrrZLvVQscikBx8vGGoavBtuCKAYfRLpH2EP5GgHpMszPCXQBah4vhbbyjCW63GusgKgBmvbDqEsfzRHTNv93H1gT7wZx6cwsA', ('tb1q05fktjrqrr5ze7ntzukj0g0wrj5he0xmdk7a5j', 'tb1q6wpjspym9ylsz27k003v2wmegsuachtk7ksx5f', 'tb1qxgm56a9xkszedlmer5kvtksfx72y6vnl7e8jjz', 'tb1q93lra47zh7z03584th0tl2lm3m52n4hxx2kt9h')),
    "BIP86": ("xpub", 'tpubDDG8vJgmngBej3WYjjomDbJkb5kmpiFbQbGeb5m4pnKrT4pv7U7kzwmMfSCPaiJ8ZuJdxFTgPungFZ9gjkLU98ruqahEYmUu68WPizuo9s1', ('tb1p65uk8hxtucvfkjnj5z8ue0rwhn9tm4qky5s34dt89gakst2xd2ls5yup3q', 'tb1p3px9cmpd5uwphe0zt43x9w0y8zf43swjxprwqmqr6rhxdjycncfq96gd46', 'tb1pxkf5n7fnfsxp4qqtzlnyf23pz44dd23xjkz6hea0v2f5j56wquasuy599t', 'tb1pt7tzdagtg4hjxhvn8l3qczmw26w5s8sw45nr56gs6amgfrx57w6sx747v3')),
}


class OfficialDerivationVectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed = r.mnemonic_seed(BIP_MNEMONIC)
        cls.main = r.derive_report_sections(seed, "mainnet")
        cls.test = r.derive_report_sections(seed, "testnet")
        cls.direct = r.derive_report_sections(bytes(range(32)), "testnet")

    @staticmethod
    def addresses(section, key="addresses", count=None):
        values = [item["address"] for item in section[key]]
        return values if count is None else values[:count]

    def test_23_reference_addresses_for_bip44_bip49_and_bip84(self):
        for family, expected in REFERENCE_MAINNET.items():
            with self.subTest(family=family):
                section = self.main[family]
                self.assertEqual(tuple(self.addresses(section, count=len(expected["receive"]))),
                                 expected["receive"])
                self.assertEqual(tuple(self.addresses(section, "change_addresses", len(expected["change"]))),
                                 expected["change"])

    def test_24_bip49_published_testnet_vector(self):
        section = self.test["BIP49"]
        first = section["addresses"][0]
        self.assertEqual(section["ypub"], BIP49_TESTNET["ypub"])
        self.assertEqual(first["address"], BIP49_TESTNET["address"])
        self.assertEqual(first["private_key_wif"], BIP49_TESTNET["wif"])
        self.assertEqual(first["public_key_hex"], BIP49_TESTNET["public_key"])
        self.assertEqual(first["path"], "m/49'/1'/0'/0/0")

    def test_25_bip84_published_mainnet_vector(self):
        section = self.main["BIP84"]
        first = section["addresses"][0]
        self.assertEqual(section["zpub"], BIP84_MAINNET["zpub"])
        self.assertEqual(first["address"], BIP84_MAINNET["address"])
        self.assertEqual(first["private_key_wif"], BIP84_MAINNET["wif"])
        self.assertEqual(first["public_key_hex"], BIP84_MAINNET["public_key"])
        self.assertEqual(first["path"], "m/84'/0'/0'/0/0")

    def test_26_bip86_published_taproot_vectors(self):
        section = self.main["BIP86"]
        self.assertEqual(section["xpub"], BIP86_MAINNET["xpub"])
        self.assertEqual(tuple(self.addresses(section, count=2)), BIP86_MAINNET["receive"])
        self.assertEqual(tuple(self.addresses(section, "change_addresses", 1)), BIP86_MAINNET["change"])
        first = section["addresses"][0]
        self.assertEqual(first["path"], "m/86'/0'/0'/0/0")
        # La clave publica del reporte es la clave interna sin ajustar; la direccion codifica la ajustada.
        self.assertEqual(first["public_key_hex"][2:], BIP86_MAINNET["internal_key"])
        self.assertEqual(section["address_type"], "P2TR")
        for address in self.addresses(section):
            self.assertTrue(address.startswith("bc1p") and len(address) == 62)

    def test_27_direct_seed_testnet_vectors_crossed_with_core(self):
        for family, (key, extended, expected) in DIRECT_TESTNET.items():
            with self.subTest(family=family):
                section = self.direct[family]
                self.assertEqual(section[key], extended)
                self.assertEqual(tuple(self.addresses(section, count=3)), expected[:3])
                self.assertEqual(tuple(self.addresses(section, "change_addresses", 1)), expected[3:])

    def test_28_section_families_do_not_share_addresses(self):
        seen = {}
        for family in ("BIP44", "BIP49", "BIP84", "BIP86", "BIP32_LEGACY"):
            for key in ("addresses", "change_addresses"):
                for item in self.main[family][key]:
                    self.assertNotIn(item["address"], seen)
                    seen[item["address"]] = family
        self.assertEqual(len(seen), 100)

# Vectores de claves extendidas: SLIP-0132 (claves de cuenta de la mnemonic publica
# "abandon ... about"), BIP49 y BIP86 publicados, y una referencia independiente en Python
# puro para los demas valores. Solo claves de prueba publicas.
SLIP132_ABANDON = {
    "xprv44": 'xprv9xpXFhFpqdQK3TmytPBqXtGSwS3DLjojFhTGht8gwAAii8py5X6pxeBnQ6ehJiyJ6nDjWGJfZ95WxByFXVkDxHXrqu53WCRGypk2ttuqncb',
    "xpub44": 'xpub6BosfCnifzxcFwrSzQiqu2DBVTshkCXacvNsWGYJVVhhawA7d4R5WSWGFNbi8Aw6ZRc1brxMyWMzG3DSSSSoekkudhUd9yLb6qx39T9nMdj',
    "yprv49": 'yprvAHwhK6RbpuS3dgCYHM5jc2ZvEKd7Bi61u9FVhYMpgMSuZS613T1xxQeKTffhrHY79hZ5PsskBjcc6C2V7DrnsMsNaGDaWev3GLRQRgV7hxF',
    "ypub49": 'ypub6Ww3ibxVfGzLrAH1PNcjyAWenMTbbAosGNB6VvmSEgytSER9azLDWCxoJwW7Ke7icmizBMXrzBx9979FfaHxHcrArf3zbeJJJUZPf663zsP',
    "zprv84": 'zprvAdG4iTXWBoARxkkzNpNh8r6Qag3irQB8PzEMkAFeTRXxHpbF9z4QgEvBRmfvqWvGp42t42nvgGpNgYSJA9iefm1yYNZKEm7z6qUWCroSQnE',
    "zpub84": 'zpub6rFR7y4Q2AijBEqTUquhVz398htDFrtymD9xYYfG1m4wAcvPhXNfE3EfH1r1ADqtfSdVCToUG868RvUUkgDKf31mGDtKsAYz2oz2AGutZYs',
}
BIP86_ACCOUNT_XPUB = 'xpub6BgBgsespWvERF3LHQu6CnqdvfEvtMcQjYrcRzx53QJjSxarj2afYWcLteoGVky7D3UKDP9QyrLprQ3VCECoY49yfdDEHGCtMMj92pReUsQ'
BIP49_TESTNET_UPUB = 'upub5EFU65HtV5TeiSHmZZm7FUffBGy8UKeqp7vw43jYbvZPpoVsgU93oac7Wk3u6moKegAEWtGNF8DehrnHtv21XXEMYRUocHqguyjknFHYfgY'
BIP49_TESTNET_UPRV = 'uprv91G7gZkzehuMVxDJTYE6tLivdF8e4rvzSu1LFfKw3b2Qx1Aj8vpoFnHdfUZ3hmi9jsvPifmZ24RTN2KhwB8BfMLTVqaBReibyaFFcTP1s9n'
BIP49_TESTNET_WIF = "cULrpoZGXiuC19Uhvykx7NugygA3k86b3hmdCeyvHYQZSxojGyXJ"
BIP49_TESTNET_PUBLIC = "03a1af804ac108a8a51782198c2d034b28bf90c8803f5a53f76276fa69a4eae77f"
SEED32_TESTNET_TPUB84 = 'tpubDDH1ndozCcuGXjVaXnB4NHUWbKfMTYfxH3wuU1GFvCXtEZZqsMY6NxBdgdaebExgDAVicckGNJDU8wVfRUWWMaov5jX4zPaDorqe75QwjAC'
# Direcciones 0/0, 0/1 y 1/0 de cada formato para una misma clave de cuenta.
EXTENDED_ADDRESSES = {
    "x44": {
        'p2pkh': ('1LqBGSKuX5yYUonjxT5qGfpUsXKYYWeabA', '1Ak8PffB2meyfYnbXZR9EGfLfFZVpzJvQP', '1J3J6EvPrv8q6AC3VCjWV45Uf3nssNMRtH'),
        'p2sh-p2wpkh': ('3HkzTaFbEMWeJPLyNCNhPyGfZsVLDwdD3G', '3FYpNH4eWWmqqrvcbjWpvSJYybEaGmCwZi', '36NJG8MkpBmKgVtA6L6W84EJYgakGMFKrF'),
        'p2wpkh': ('bc1qmxrw6qdh5g3ztfcwm0et5l8mvws4eva24kmp8m', 'bc1qdtsnq885fjjj2agaza36cnl0ztg32wvxqg5x0c', 'bc1qht5nernlk6pyytfy0q935y492rhlg28jhggde9'),
        'p2tr': ('bc1plguuppjuw5uk2rpyjnnzvwsuvy5ctswns9fsvhrvn4qt04ns4nmscf9eqf', 'bc1p03dpkjmygsql7hzjdzjndkh25rfrnqmhc7skd9vl665ukydyv3hq79e4za', 'bc1p0ru6ym5zwtpvwhp2u8wqm4tjvaavler670wyhrly33fh08ph2qlqmvgjpk'),
    },
    "x86": {
        'p2pkh': ('1NsJS4DAHLcegD63trZurmkLm23TRAujXd', '14BsRPbmx8geebmp9RxyzHbvR3cYe6CY6T', '1MB494PTr8HLyDdVB265D4PV6tzAQVnGft'),
        'p2sh-p2wpkh': ('39oRj36VbCJdky8wsPCT5FMQNRUUekuoUr', '35W64X84EWyx2rnyRwH4nTFGszpRKyqDsy', '31iWotSmU4Z3icXcid7eqc1RR6R76wC2PN'),
        'p2wpkh': ('bc1qalwlmdxd2ggue4290ekzxl9tetg56neexr6amw', 'bc1qytm2qwnmv7lys5w6gpfxfzydwpwey5dy4zw9v6', 'bc1qm4y5h28kytu6uftd94vtcjppffk5sx0hgat2c5'),
        'p2tr': ('bc1p5cyxnuxmeuwuvkwfem96lqzszd02n6xdcjrs20cac6yqjjwudpxqkedrcr', 'bc1p4qhjn9zdvkux4e44uhx8tc55attvtyu358kutcqkudyccelu0was9fqzwh', 'bc1p3qkhfews2uk44qtvauqyr2ttdsw7svhkl9nkm9s9c3x4ax5h60wqwruhk7'),
    },
    "t84": {
        'p2pkh': ('mrvHzoQY91wNGGFNpjKbyert2wfmLN8AJe', 'mzoKzRxaqLYDabGoTg8Cxi7CMcoeZwajjy', 'mjaDGBe92YLnBh92CbS2r2njw89JCSMKJE'),
        'p2sh-p2wpkh': ('2NEh5SYPGFDUg3Fa1UhXH3BvaKUcPRHHYZF', '2N8r7ch4G5giDCkqkjyoxMdaieuZHe5kPBq', '2NE2xieeC4vMmi27G8QH6PgZUC5a2gz2nrK'),
        'p2wpkh': ('tb1q05fktjrqrr5ze7ntzukj0g0wrj5he0xmdk7a5j', 'tb1q6wpjspym9ylsz27k003v2wmegsuachtk7ksx5f', 'tb1q93lra47zh7z03584th0tl2lm3m52n4hxx2kt9h'),
        'p2tr': ('tb1p9p9lwx3tvy0vhm2ys0deg84v62gpjg943ugkaelr5pkl25j9cgys2t2nzt', 'tb1pzhweswft3lpxccmt4wlslq9lnv0y8xv5ze4kghm2dhrgsrgejw0sz08ec9', 'tb1ptys7cjkdp4f6j33fx0g7tmsf9tn9a2gefph9unujhgqcj8hcfhwqa20urq'),
    },
}
EXTENDED_LABELS = {"p2pkh": "P2PKH", "p2sh-p2wpkh": "P2WPKH-P2SH", "p2wpkh": "P2WPKH", "p2tr": "P2TR"}
NOT_ON_CURVE_X = 5
HARDENED = 0x80000000


def base58_encode(data):
    data = data + hashlib.sha256(hashlib.sha256(data).digest()).digest()[:4]
    number = int.from_bytes(data, "big")
    text = ""
    while number:
        number, rest = divmod(number, 58)
        text = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"[rest] + text
    return "1" * (len(data) - len(data.lstrip(b"\x00"))) + text


def with_version(text, version_hex):
    return base58_encode(bytes.fromhex(version_hex) + payload(text)[4:])


def synthetic_key(version_hex, key, depth=3, fingerprint=b"\x01\x02\x03\x04", index=HARDENED,
                  chain=bytes(range(32))):
    return base58_encode(bytes.fromhex(version_hex) + bytes([depth]) + fingerprint
                         + index.to_bytes(4, "big") + chain + key)


class ExtendedKeyImportTests(unittest.TestCase):
    def addresses(self, result, script, chain="addresses", count=None):
        section = result["sections"][EXTENDED_LABELS[script]]
        values = [item["address"] for item in section[chain]]
        return values if count is None else values[:count]

    def triple(self, result, script):
        return (tuple(self.addresses(result, script, count=2))
                + tuple(self.addresses(result, script, "change_addresses", 1)))

    def test_29_parser_reads_slip132_metadata_without_secrets(self):
        expected = {
            "xprv44": ("xprv", True, None), "xpub44": ("xpub", False, None),
            "yprv49": ("yprv", True, "p2sh-p2wpkh"), "ypub49": ("ypub", False, "p2sh-p2wpkh"),
            "zprv84": ("zprv", True, "p2wpkh"), "zpub84": ("zpub", False, "p2wpkh"),
        }
        for name, (prefix, private, script) in expected.items():
            with self.subTest(key=name):
                info = r.parse_extended_key(SLIP132_ABANDON[name], "mainnet")
                self.assertEqual((info["prefix"], info["is_private"], info["script"]),
                                 (prefix, private, script))
                self.assertEqual((info["network"], info["depth"], info["hardened"], info["is_master"]),
                                 ("mainnet", 3, True, False))
                self.assertEqual(info["child_number"], HARDENED)
                self.assertNotIn(SLIP132_ABANDON[name], repr(info))
        info = r.parse_extended_key(SLIP132_ABANDON["zprv84"])
        self.assertEqual(info["parent_fingerprint"], "7ef32bdb")
        self.assertEqual(r.parse_extended_key(" " + SLIP132_ABANDON["zpub84"] + "\n")["prefix"], "zpub")
        for network, version, prefix in (("testnet", "043587cf", "tpub"), ("testnet", "044a5262", "upub"),
                                         ("testnet", "045f1cf6", "vpub"), ("testnet", "04358394", "tprv")):
            body = payload(SLIP132_ABANDON["zprv84" if prefix == "tprv" else "zpub84"])
            info = r.parse_extended_key(base58_encode(bytes.fromhex(version) + body[4:]), network)
            self.assertEqual((info["prefix"], info["network"]), (prefix, network))

    def test_30_multisig_variants_are_rejected_with_a_clear_message(self):
        public_body = payload(SLIP132_ABANDON["zpub84"])
        private_body = payload(SLIP132_ABANDON["zprv84"])
        cases = (("0295b43f", "Ypub", public_body), ("02aa7ed3", "Zpub", public_body),
                 ("024289ef", "Upub", public_body), ("02575483", "Vpub", public_body),
                 ("0295b005", "Yprv", private_body), ("02aa7a99", "Zprv", private_body),
                 ("024285b5", "Uprv", private_body), ("02575048", "Vprv", private_body))
        for version, prefix, body in cases:
            with self.subTest(prefix=prefix):
                key = base58_encode(bytes.fromhex(version) + body[4:])
                for call in (lambda: r.parse_extended_key(key), lambda: r.derive_from_extended_key(key)):
                    with self.assertRaises(r.ExtendedKeyError) as error:
                        call()
                    self.assertIn("multifirma", str(error.exception))
                    self.assertIn(prefix, str(error.exception))
                    self.assertNotIn(key, str(error.exception))

    def test_31_malformed_keys_are_rejected_without_echoing_them(self):
        zpub, zprv = SLIP132_ABANDON["zpub84"], SLIP132_ABANDON["zprv84"]
        public_key, private_key = payload(zpub)[45:], payload(zprv)[45:]
        order = r.SECP256K1_ORDER.to_bytes(32, "big")
        changed = zpub[:-1] + ("2" if zpub[-1] != "2" else "3")
        cases = [
            ("", "vacía"), ("   ", "vacía"), (123, "texto"), ("x" * 200, "demasiado larga"),
            (zpub[:10] + "0" + zpub[11:], "Base58"), (changed, "checksum"),
            (base58_encode(payload(zpub)[:-1]), "Longitud"),
            (synthetic_key("019da462", public_key), "no reconocida"),
            (synthetic_key("04b24746", b"\x04" + bytes(32)), "comprimida"),
            (synthetic_key("04b2430c", b"\x00" + bytes(32)), "rango"),
            (synthetic_key("04b2430c", b"\x00" + order), "rango"),
            (synthetic_key("04b2430c", b"\x01" + bytes(32)), "0x00 inicial"),
            (synthetic_key("04b2430c", private_key, depth=0, index=0), "profundidad 0"),
            (synthetic_key("04b2430c", private_key, depth=0, fingerprint=bytes(4), index=5), "profundidad 0"),
        ]
        for key, fragment in cases:
            with self.subTest(fragment=fragment, key=str(key)[:12]):
                with self.assertRaises(r.ExtendedKeyError) as error:
                    r.parse_extended_key(key)
                self.assertIn(fragment, str(error.exception))
                if isinstance(key, str) and len(key) > 12:
                    self.assertNotIn(key.strip(), str(error.exception))
        with self.assertRaises(r.ExtendedKeyError) as error:
            r.parse_extended_key(zpub, "testnet")
        self.assertIn("pertenece a mainnet", str(error.exception))
        tpub = r.derive_from_extended_key(SEED32_TESTNET_TPUB84)["key_info"]
        self.assertEqual(tpub["network"], "testnet")
        with self.assertRaises(r.ExtendedKeyError) as error:
            r.parse_extended_key(SEED32_TESTNET_TPUB84, "mainnet")
        self.assertIn("pertenece a testnet", str(error.exception))
        with self.assertRaises(ValueError):
            r.parse_extended_key(zpub, "regtest")
        off_curve = synthetic_key("04b24746", b"\x02" + NOT_ON_CURVE_X.to_bytes(32, "big"))
        self.assertEqual(r.parse_extended_key(off_curve)["prefix"], "zpub")
        with self.assertRaises(r.ExtendedKeyError) as error:
            r.derive_from_extended_key(off_curve)
        self.assertIn("curva", str(error.exception))
        self.assertNotIn(off_curve, str(error.exception))

    def test_32_master_private_key_matches_the_seed_derivation(self):
        for network, seed in (("mainnet", r.mnemonic_seed(PHRASE)), ("testnet", bytes(range(32)))):
            with self.subTest(network=network):
                keys = r.build_bip32_extended_keys(seed, network)
                private = keys["root"]["extended_private_key"]
                result = r.derive_from_extended_key(private)
                self.assertEqual((result["mode"], result["network"]), ("master", network))
                self.assertEqual(result["sections"], r.derive_report_sections(seed, network))
                self.assertEqual(result["extended_public_key"], keys["root"]["extended_public_key"])
                self.assertNotIn(private, repr(result))
                self.assertNotIn("optional_profiles", result)
        slip = with_version(r.build_bip32_extended_keys(bytes(range(32)), "testnet")["root"]["extended_private_key"],
                            "045f18bc")
        self.assertEqual(r.parse_extended_key(slip)["prefix"], "vprv")
        slip_result = r.derive_from_extended_key(slip)
        self.assertEqual(slip_result["sections"], r.derive_report_sections(bytes(range(32)), "testnet"))
        self.assertTrue(any("vprv" in note for note in slip_result["notes"]))

    def test_33_master_key_with_the_optional_core_profile(self):
        short = r.build_bip32_extended_keys(CORE_SEED_16, "testnet")["root"]["extended_private_key"]
        result = r.derive_from_extended_key(short, profiles=(CORE_PROFILE,))
        self.assertEqual(result["optional_profiles"][CORE_PROFILE],
                         r.derive_addresses_bitcoin_core_legacy(CORE_SEED_16, "testnet"))
        seed = bytes(range(32))
        long = r.build_bip32_extended_keys(seed, "mainnet")["root"]["extended_private_key"]
        profile = r.derive_from_extended_key(long, "mainnet", 3, (CORE_PROFILE,))["optional_profiles"][CORE_PROFILE]
        expected = r.derive_addresses_bitcoin_core_legacy(seed, "mainnet", 3)
        self.assertIsNone(profile["hdseed_wif"])
        self.assertIsNotNone(expected["hdseed_wif"])
        expected["hdseed_wif"] = None
        self.assertEqual(profile, expected)
        account = SLIP132_ABANDON["zprv84"]
        with self.assertRaises(r.ExtendedKeyError):
            r.derive_from_extended_key(account, profiles=(CORE_PROFILE,))
        with self.assertRaises(ValueError):
            r.derive_from_extended_key(long, profiles=("PERFIL_INEXISTENTE",))

    def test_34_account_keys_follow_the_published_slip132_vectors(self):
        zpub = r.derive_from_extended_key(SLIP132_ABANDON["zpub84"])
        zprv = r.derive_from_extended_key(SLIP132_ABANDON["zprv84"])
        self.assertEqual((zpub["mode"], zprv["mode"]), ("public", "private"))
        for result in (zpub, zprv):
            self.assertEqual(list(result["sections"]), ["P2WPKH"])
            section = result["sections"]["P2WPKH"]
            self.assertEqual(section["type_certainty"], "declarado por la versión")
            self.assertEqual(section["addresses"][0]["address"], "bc1qcr8te4kr609gcawutmrza0j4xv80jy8z306fyu")
            self.assertEqual(section["change_addresses"][0]["address"],
                             "bc1q8c6fshw2dlwun7ekn9qwf37cu2rn755upcp6el")
            self.assertEqual(result["extended_public_key"], SLIP132_ABANDON["zpub84"])
            self.assertEqual(len(section["addresses"]), r.GAP_LIMIT)
            self.assertEqual(section["addresses"][1]["path"], "0/1")
        public_items = [i for c in ("addresses", "change_addresses") for i in zpub["sections"]["P2WPKH"][c]]
        self.assertTrue(all("private_key_wif" not in item for item in public_items))
        first = zprv["sections"]["P2WPKH"]["addresses"][0]
        self.assertEqual(first["private_key_wif"], "KyZpNDKnfs94vbrwhJneDi77V6jF64PWPF8x5cdJb8ifgg2DUc9d")
        self.assertEqual(first["public_key_hex"], "0330d54fd0dd420a6e5f8d3624f5f3482cae350f79d5f0753bf5beef9c2d91af3c")
        self.assertNotIn(SLIP132_ABANDON["zprv84"], repr(zprv))
        self.assertEqual([i["address"] for i in zpub["sections"]["P2WPKH"]["addresses"]],
                         [i["address"] for i in zprv["sections"]["P2WPKH"]["addresses"]])
        for public, private in (("ypub49", "yprv49"),):
            for name in (public, private):
                result = r.derive_from_extended_key(SLIP132_ABANDON[name])
                self.assertEqual(list(result["sections"]), ["P2WPKH-P2SH"])
                self.assertEqual(self.addresses(result, "p2sh-p2wpkh", count=1),
                                 ["37VucYSaXLCAsxYyAPfbSi9eh4iEcbShgf"])
                self.assertEqual(result["extended_public_key"], SLIP132_ABANDON["ypub49"])

    def test_35_unlabelled_xpub_shows_four_formats_including_taproot(self):
        for name, key in (("x44", SLIP132_ABANDON["xpub44"]), ("x86", BIP86_ACCOUNT_XPUB)):
            result = r.derive_from_extended_key(key)
            with self.subTest(key=name):
                self.assertEqual(list(result["sections"]), ["P2PKH", "P2WPKH-P2SH", "P2WPKH", "P2TR"])
                for script, expected in EXTENDED_ADDRESSES[name].items():
                    section = result["sections"][EXTENDED_LABELS[script]]
                    self.assertEqual(section["type_certainty"], "indeterminado")
                    self.assertEqual(self.triple(result, script), expected)
                self.assertTrue(any("no declara" in note for note in result["notes"]))
        private = r.derive_from_extended_key(SLIP132_ABANDON["xprv44"])
        self.assertEqual(self.triple(private, "p2pkh"), EXTENDED_ADDRESSES["x44"]["p2pkh"])
        for section in private["sections"].values():
            self.assertTrue(all("private_key_wif" in item for item in section["addresses"]))
        taproot = r.derive_from_extended_key(BIP86_ACCOUNT_XPUB)["sections"]["P2TR"]["addresses"][0]
        self.assertEqual(taproot["public_key_hex"][2:],
                         "cc8a4bc64d897bddc5fbc2f670f7a8ba0b386779106cf1223c6fc5d7cd6fc115")

    def test_36_testnet_keys_agree_with_the_bitcoin_core_cross_check(self):
        upub = r.derive_from_extended_key(BIP49_TESTNET_UPUB)
        uprv = r.derive_from_extended_key(BIP49_TESTNET_UPRV)
        for result in (upub, uprv):
            self.assertEqual((result["network"], list(result["sections"])), ("testnet", ["P2WPKH-P2SH"]))
            self.assertEqual(self.addresses(result, "p2sh-p2wpkh", count=1), ["2Mww8dCYPUpKHofjgcXcBCEGmniw9CoaiD2"])
            self.assertEqual(result["extended_public_key"], BIP49_TESTNET_UPUB)
        first = uprv["sections"]["P2WPKH-P2SH"]["addresses"][0]
        self.assertEqual((first["private_key_wif"], first["public_key_hex"]),
                         (BIP49_TESTNET_WIF, BIP49_TESTNET_PUBLIC))
        result = r.derive_from_extended_key(SEED32_TESTNET_TPUB84, "testnet")
        for script, expected in EXTENDED_ADDRESSES["t84"].items():
            self.assertEqual(self.triple(result, script), expected)

    def test_37_options_validation_and_secrecy(self):
        zpub, zprv = SLIP132_ABANDON["zpub84"], SLIP132_ABANDON["zprv84"]
        with self.assertRaises(r.ExtendedKeyError):
            r.derive_from_extended_key(zpub, "testnet")
        for count in (0, -1, True, 10.0, "10"):
            with self.assertRaises(ValueError):
                r.derive_from_extended_key(zpub, "mainnet", count)
        with self.assertRaises(ValueError):
            r.derive_from_extended_key(zpub, "regtest")
        small = r.derive_from_extended_key(zpub, None, 3)
        self.assertEqual(len(small["sections"]["P2WPKH"]["addresses"]), 3)
        self.assertEqual(small["sections"]["P2WPKH"]["addresses"],
                         r.derive_from_extended_key(" " + zpub + "\n", "mainnet", 3)["sections"]["P2WPKH"]["addresses"])
        self.assertTrue(any("Profundidad 3" in note for note in small["notes"]))
        self.assertTrue(any("Clave pública" in note for note in small["notes"]))
        with self.assertRaises(r.ExtendedKeyError):
            r.derive_from_extended_key(None)
        for key in (zprv, SLIP132_ABANDON["xprv44"]):
            self.assertNotIn(key, repr(r.derive_from_extended_key(key, None, 2)))
        public_master = with_version(r.build_bip32_extended_keys(bytes(range(32)), "mainnet")["root"]["extended_public_key"],
                                     "0488b21e")
        result = r.derive_from_extended_key(public_master, None, 2)
        self.assertEqual((result["mode"], result["key_info"]["depth"]), ("public", 0))
        self.assertEqual(len(result["sections"]), 4)


EXT_ZPRV = 'zprvAdG4iTXWBoARxkkzNpNh8r6Qag3irQB8PzEMkAFeTRXxHpbF9z4QgEvBRmfvqWvGp42t42nvgGpNgYSJA9iefm1yYNZKEm7z6qUWCroSQnE'
EXT_ZPUB = 'zpub6rFR7y4Q2AijBEqTUquhVz398htDFrtymD9xYYfG1m4wAcvPhXNfE3EfH1r1ADqtfSdVCToUG868RvUUkgDKf31mGDtKsAYz2oz2AGutZYs'
EXT_XPUB86 = 'xpub6BgBgsespWvERF3LHQu6CnqdvfEvtMcQjYrcRzx53QJjSxarj2afYWcLteoGVky7D3UKDP9QyrLprQ3VCECoY49yfdDEHGCtMMj92pReUsQ'


def interactive_args(**changes):
    values = dict(words=None, entropy_bin="", entropy_hex="", mnemonic="", mnemonic_incomplete="",
                  network=None, passphrase="", audit_passphrase=False, bitcoin_core_legacy=False)
    values.update(changes)
    return argparse.Namespace(**values)


class ExtendedKeyReportTests(unittest.TestCase):
    def choose_seven(self, key, **changes):
        args = interactive_args(**changes)
        output = io.StringIO()
        with patch.object(r, "timed_input", return_value="7") as menu, \
                patch.object(r, "read_hidden_secret", return_value=key) as hidden, \
                patch.object(r, "select_passphrase_source", side_effect=AssertionError("sin passphrase")), \
                contextlib.redirect_stdout(output):
            result = r.resolve_input(args, True)
        return args, result, menu, hidden, output.getvalue()

    def test_38_menu_option_seven_reads_the_key_and_skips_other_prompts(self):
        args, result, menu, hidden, text = self.choose_seven(" " + EXT_ZPRV + "\n")
        self.assertEqual(result, (EXT_ZPRV, None, None, "extended_key"))
        self.assertEqual(args.network, "mainnet")
        menu.assert_called_once_with("Opción [1-7]: ")
        self.assertIn("[7] Importar clave extendida", text)
        self.assertIn("Clave extendida", hidden.call_args.args[0])
        self.assertEqual(self.choose_seven(EXT_ZPRV, network="mainnet")[1][3], "extended_key")
        for key, network in ((EXT_ZPRV, "testnet"), ("xprv-invalida", None)):
            with self.assertRaises(r.ExtendedKeyError) as error:
                self.choose_seven(key, network=network)
            self.assertNotIn(key, str(error.exception))
        for changes in ({"passphrase": "x"}, {"audit_passphrase": True}):
            with self.assertRaises(ValueError):
                args = interactive_args(**changes)
                with patch.object(r, "timed_input", return_value="7"), \
                        patch.object(r, "read_hidden_secret") as hidden, \
                        contextlib.redirect_stdout(io.StringIO()):
                    r.resolve_input(args, True)
        hidden.assert_not_called()
        supplied = interactive_args()
        supplied._sensitive_cli_options = ("passphrase",)
        with patch.object(r, "timed_input", return_value="7"), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(ValueError):
                r.resolve_input(supplied, True)
        invalid = io.StringIO()
        with patch.object(r, "timed_input", side_effect=["9", "7"]), \
                patch.object(r, "read_hidden_secret", return_value=EXT_ZPUB), \
                patch.object(r, "select_passphrase_source", side_effect=AssertionError("sin passphrase")), \
                contextlib.redirect_stdout(invalid):
            r.resolve_input(interactive_args(), True)
        self.assertIn("entre 1 y 7", invalid.getvalue())

    def test_39_context_views_and_exports_for_a_private_account_key(self):
        data = r.build_extended_key_context(EXT_ZPRV, "mainnet")
        self.assertEqual((data["input_mode"], data["extended_key_mode"], data["extended_key_input"]),
                         ("extended_key", "private", EXT_ZPRV))
        self.assertEqual(list(data["derivations"]), ["P2WPKH"])
        self.assertNotIn("bip32_extended_keys", data)
        self.assertTrue(any("clave extendida" in note for note in data["report_notices"]["input"]))
        section = data["derivations"]["P2WPKH"]
        first = section["addresses"][0]
        for kwargs in ({}, {"show_all": True}):
            text = r.format_report(data, **kwargs)
            self.assertIn(first["address"], text)
            self.assertIn("oculta", text)
            for secret in (EXT_ZPRV, first["private_key_wif"], first["public_key_hex"]):
                self.assertNotIn(secret, text)
            for item in section["addresses"][1:] + section["change_addresses"]:
                self.assertNotIn(item["address"], text)
        full = r.format_report(data, terminal_mode=False, hide_sensitive=False)
        self.assertIn("ENTRADA DE CLAVE EXTENDIDA", full)
        self.assertIn("Input mode      : extended_key", full)
        self.assertIn(EXT_ZPRV, full)
        self.assertNotIn("CLAVES EXTENDIDAS BIP32 — REPORTE PRIVADO", full)
        for item in section["addresses"] + section["change_addresses"]:
            self.assertIn(item["private_key_wif"], full)
        help_text = r.format_export_help("reporte.json", data, "json", windows=False)
        self.assertIn("--input-mode extended_key", help_text)
        self.assertNotIn("--words", help_text)
        with tempfile.TemporaryDirectory(prefix="bip39-extended-export-") as directory:
            for fmt in ("json", "txt"):
                path = r.export_seed_report(data, Path(directory) / ("clave." + fmt), fmt, "clave-ficticia-larga")
                plain = r.decrypt_report_content(path.read_text(encoding="utf-8"), "clave-ficticia-larga")
                if fmt == "json":
                    self.assertEqual(json.loads(plain), data)
                else:
                    self.assertIn(EXT_ZPRV, plain)

    def test_40_master_key_through_build_context_with_the_optional_profile(self):
        seed = CORE_SEED_16
        root = r.build_bip32_extended_keys(seed, "testnet")["root"]
        args = interactive_args(network="testnet", bitcoin_core_legacy=True)
        with patch.object(r, "timed_input", return_value="7"), \
                patch.object(r, "read_hidden_secret", return_value=root["extended_private_key"]), \
                contextlib.redirect_stdout(io.StringIO()):
            data = r.build_context(args, interactive=True)
        self.assertEqual(data["extended_key_mode"], "master")
        self.assertEqual(data["derivations"], r.derive_report_sections(seed, "testnet"))
        self.assertEqual(data["optional_profiles"][CORE_PROFILE],
                         r.derive_addresses_bitcoin_core_legacy(seed, "testnet"))
        summary = r.format_report(data)
        self.assertIn(CORE_PROFILE, summary)
        self.assertIn("clave privada maestra", summary)
        for secret in (root["extended_private_key"], root["extended_public_key"]):
            self.assertNotIn(secret, summary)
        self.assertEqual(data["extended_public_key"], root["extended_public_key"])

    def test_41_public_key_report_has_no_secrets_and_rejects_profiles(self):
        data = r.build_extended_key_context(EXT_XPUB86)
        self.assertEqual(list(data["derivations"]), ["P2PKH", "P2WPKH-P2SH", "P2WPKH", "P2TR"])
        self.assertNotIn("private_key_wif", json.dumps(data))
        summary = r.format_report(data)
        self.assertIn("Clave extendida importada: pública", summary)
        self.assertEqual(summary.count("indeterminado"), 4)
        self.assertIn(EXT_XPUB86, summary)
        full = r.format_report(data, terminal_mode=False, hide_sensitive=False)
        self.assertNotIn("Private key WIF", full)
        with self.assertRaises(r.ExtendedKeyError):
            r.build_extended_key_context(EXT_XPUB86, None, (CORE_PROFILE,))



if __name__ == "__main__":
    unittest.main(verbosity=2)
