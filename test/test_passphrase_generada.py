#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Etapa 4A: passphrase generada en el modo interactivo.

Datos ficticios o públicos. No se escriben reportes ni se usa la red.
"""
import argparse
import contextlib
import io
import json
import unittest
from unittest.mock import patch

import bip39_seed_report as report

MNEMONIC = (
    "abandon abandon abandon abandon abandon abandon "
    "abandon abandon abandon abandon abandon about"
)
WORDS = report.BIP39_OFFICIAL_WORDLIST


def fuente(valores):
    iterador = iter(valores)

    def leer(cantidad):
        if cantidad != 2:
            raise AssertionError("La prueba espera lecturas de dos bytes.")
        return next(iterador).to_bytes(2, "big")

    return leer


def contador(inicio=0):
    estado = {"n": inicio}

    def leer(cantidad):
        if cantidad != 2:
            raise AssertionError("La prueba espera lecturas de dos bytes.")
        valor = estado["n"] % 2048
        estado["n"] += 1
        return valor.to_bytes(2, "big")

    return leer


def ejecutar(entradas, ocultas=(), aleatorio=None):
    """Ejecuta get_generated_passphrase con entradas simuladas."""
    salida = io.StringIO()
    with patch.object(report, "timed_input", side_effect=list(entradas)) as menu, \
         patch.object(report, "read_hidden_secret", side_effect=list(ocultas)) as oculto, \
         patch.object(report, "clear_sensitive_display", return_value=True) as limpieza, \
         contextlib.redirect_stdout(salida):
        try:
            resultado = report.get_generated_passphrase(
                read_random=aleatorio or contador(),
            )
            error = None
        except Exception as exc:  # se devuelve para comprobarlo en cada caso
            resultado = None
            error = exc
    return resultado, error, salida.getvalue(), menu, oculto, limpieza


class AleatorioTests(unittest.TestCase):
    def test_01_constantes_del_plan(self):
        self.assertEqual(report.PASSPHRASE_WORD_COUNTS, (6, 8, 10, 12))
        self.assertEqual(report.PASSPHRASE_CANDIDATE_COUNT, 5)
        self.assertEqual(len(WORDS), 2048)

    def test_02_2048_es_uniforme_sin_rechazo(self):
        for valor in range(2048):
            for ruido in (0, 0xF800, 0x0800):
                with self.subTest(valor=valor, ruido=ruido):
                    leer = fuente([valor | ruido])
                    self.assertEqual(
                        report._secure_random_below(2048, read_random=leer), valor,
                    )

    def test_03_rechazo_para_limites_que_no_son_potencia_de_dos(self):
        leer = fuente([7, 5, 6, 3])
        self.assertEqual(report._secure_random_below(5, read_random=leer), 3)
        leer = fuente([0xFFF8])
        self.assertEqual(report._secure_random_below(5, read_random=leer), 0)
        self.assertEqual(report._secure_random_below(1, read_random=fuente([0xFFFF])), 0)
        self.assertEqual(
            report._secure_random_below(1 << 16, read_random=fuente([0xABCD])), 0xABCD,
        )

    def test_04_limites_invalidos(self):
        for limite in (0, -1, (1 << 16) + 1, True, 5.0, "5", None):
            with self.subTest(limite=limite):
                with self.assertRaises(ValueError):
                    report._secure_random_below(limite, read_random=fuente([0]))

    def test_05_respuesta_de_fuente_invalida(self):
        for chunk in (b"\x00", b"\x00\x00\x00", bytearray(2), "ab", None):
            with self.subTest(chunk=chunk):
                with self.assertRaises(RuntimeError):
                    report._secure_random_below(5, read_random=lambda n, c=chunk: c)

    def test_06_os_urandom_real_cubre_todos_los_valores(self):
        vistos = {report._secure_random_below(5) for _ in range(2000)}
        self.assertEqual(vistos, {0, 1, 2, 3, 4})


class CandidatosTests(unittest.TestCase):
    def test_07_estructura_por_longitud(self):
        for cantidad in (6, 8, 10, 12):
            with self.subTest(cantidad=cantidad):
                texto = report.generate_passphrase_candidate(
                    cantidad, read_random=contador(),
                )
                palabras = texto.split(" ")
                self.assertEqual(len(palabras), cantidad)
                self.assertEqual(texto, " ".join(WORDS[:cantidad]))
                self.assertNotIn("  ", texto)
                self.assertNotIn("-", texto)
                self.assertEqual(texto, texto.strip())
                self.assertTrue(all(p in WORDS for p in palabras))
                self.assertTrue(texto.isascii() and texto == texto.lower())

    def test_08_longitudes_invalidas(self):
        for cantidad in (0, 5, 7, 9, 11, 13, 24, True, "8", 8.0, None):
            with self.subTest(cantidad=cantidad):
                with self.assertRaises(ValueError):
                    report.generate_passphrase_candidate(
                        cantidad, read_random=contador(),
                    )

    def test_09_cinco_candidatos_distintos(self):
        candidatos = report.generate_passphrase_candidates(8, read_random=contador())
        self.assertEqual(len(candidatos), 5)
        self.assertEqual(len(set(candidatos)), 5)
        self.assertEqual(candidatos[1].split(" ")[0], WORDS[8])

    def test_10_fuente_constante_no_produce_bucle(self):
        with self.assertRaises(RuntimeError):
            report.generate_passphrase_candidates(6, read_random=lambda n: b"\x00\x00")

    def test_11_cantidad_de_candidatos_invalida(self):
        for cantidad in (0, 11, True, "5", None):
            with self.subTest(cantidad=cantidad):
                with self.assertRaises(ValueError):
                    report.generate_passphrase_candidates(
                        6, cantidad, read_random=contador(),
                    )

    def test_12_os_urandom_real(self):
        for cantidad in (6, 8, 10, 12):
            candidatos = report.generate_passphrase_candidates(cantidad)
            self.assertEqual(len(set(candidatos)), 5)
            for texto in candidatos:
                palabras = texto.split(" ")
                self.assertEqual(len(palabras), cantidad)
                self.assertTrue(all(p in WORDS for p in palabras))

    def test_13_metadatos_sin_secretos(self):
        for cantidad in (6, 8, 10, 12):
            manual = report.passphrase_generation_metadata(cantidad, "manual")
            sorteo = report.passphrase_generation_metadata(cantidad, "sorteo")
            self.assertEqual(manual["entropy_bits"], cantidad * 11)
            self.assertEqual(manual["entropy_bits_minimum"], cantidad * 11 - 3)
            self.assertEqual(sorteo["entropy_bits_minimum"], cantidad * 11)
            self.assertIs(manual["stored_in_report"], False)
            self.assertEqual(manual["random_source"], "os.urandom")
            self.assertEqual(manual["candidates_shown"], 5)
            json.dumps(manual)
        for cantidad, seleccion in ((7, "manual"), (8, "otro"), (True, "manual")):
            with self.assertRaises(ValueError):
                report.passphrase_generation_metadata(cantidad, seleccion)


class FlujoInteractivoTests(unittest.TestCase):
    def test_14_eleccion_manual_y_comprobacion(self):
        esperado = report.generate_passphrase_candidates(8, read_random=contador())
        elegido = esperado[2]
        resultado, error, texto, menu, oculto, limpieza = ejecutar(
            ["2", "3", "c"], [elegido, elegido],
        )
        self.assertIsNone(error)
        passphrase, metadatos = resultado
        self.assertEqual(passphrase, elegido)
        self.assertEqual(metadatos["selection"], "manual")
        self.assertEqual(metadatos["word_count"], 8)
        self.assertEqual(metadatos["entropy_bits"], 88)
        self.assertEqual(texto.count(elegido), 2)
        self.assertEqual(oculto.call_count, 2)
        self.assertEqual(limpieza.call_count, 2)
        for llamada in limpieza.call_args_list:
            self.assertGreaterEqual(llamada.kwargs["lines"], 13)
        self.assertIn("perderás el acceso a los fondos", texto)
        self.assertIn("UNA SOLA VEZ", texto)

    def test_15_sorteo_entre_los_cinco(self):
        esperado = report.generate_passphrase_candidates(6, read_random=contador())
        valores = list(range(30)) + [4]
        resultado, error, texto, *_ = ejecutar(
            ["1", "a", "c"], [esperado[4], esperado[4]], aleatorio=fuente(valores),
        )
        self.assertIsNone(error)
        self.assertEqual(resultado[0], esperado[4])
        self.assertEqual(resultado[1]["selection"], "sorteo")
        self.assertEqual(resultado[1]["entropy_bits_minimum"], 66)
        self.assertIn("Candidato 5, elegido por sorteo.", texto)

    def test_16_generar_otros_cinco(self):
        segundo = report.generate_passphrase_candidates(6, read_random=contador(30))
        resultado, error, texto, _, _, limpieza = ejecutar(
            ["1", "n", "2", "c"], [segundo[1], segundo[1]],
        )
        self.assertIsNone(error)
        self.assertEqual(resultado[0], segundo[1])
        self.assertEqual(limpieza.call_count, 3)

    def test_17_discrepancia_y_reescritura(self):
        esperado = report.generate_passphrase_candidates(6, read_random=contador())
        elegido = esperado[0]
        con_doble_espacio = elegido.replace(" ", "  ", 1)
        resultado, error, texto, *_ = ejecutar(
            ["1", "1", "c", "r"],
            [con_doble_espacio, elegido, elegido, elegido],
        )
        self.assertIsNone(error)
        self.assertEqual(resultado[0], elegido)
        self.assertIn("no coincide", texto)
        self.assertEqual(texto.count(elegido), 2)

    def test_18_vista_adicional_limitada(self):
        esperado = report.generate_passphrase_candidates(6, read_random=contador())
        elegido = esperado[0]
        resultado, error, texto, *_ = ejecutar(
            ["1", "1", "c", "v", "c", "v", "c", "v", "q"],
            ["mal", "mal"] * 3,
        )
        self.assertIsNone(resultado)
        self.assertIsInstance(error, report.InputCancelledError)
        self.assertIn("VISTA ADICIONAL 1 DE 2", texto)
        self.assertIn("VISTA ADICIONAL 2 DE 2", texto)
        self.assertNotIn("VISTA ADICIONAL 3", texto)
        self.assertIn("Opción inválida", texto)
        self.assertEqual(texto.count(elegido), 4)

    def test_19_vista_adicional_permitida_una_vez(self):
        esperado = report.generate_passphrase_candidates(6, read_random=contador())
        elegido = esperado[0]
        resultado, error, texto, *_ = ejecutar(
            ["1", "1", "c", "v", "c"], ["mal", "mal", elegido, elegido],
        )
        self.assertIsNone(error)
        self.assertEqual(resultado[0], elegido)
        self.assertIn("VISTA ADICIONAL 1 DE 2", texto)

    def test_20_cancelaciones(self):
        casos = (
            (["q"], []),
            (["1", "q"], []),
            (["1", "1", "q"], []),
            (["1", "1", "c", "q"], ["x", "y"]),
        )
        for entradas, ocultas in casos:
            with self.subTest(entradas=entradas):
                resultado, error, _, _, oculto, _ = ejecutar(entradas, ocultas)
                self.assertIsNone(resultado)
                self.assertIsInstance(error, report.InputCancelledError)
                self.assertEqual(oculto.call_count, len(ocultas))

    def test_21_tiempo_agotado_se_propaga(self):
        resultado, error, *_ = ejecutar(
            ["1", report.InputTimeoutError("Tiempo agotado.")],
        )
        self.assertIsNone(resultado)
        self.assertIsInstance(error, report.InputTimeoutError)

    def test_22_opcion_invalida_se_repite(self):
        resultado, error, texto, *_ = ejecutar(["9", "q"])
        self.assertIsInstance(error, report.InputCancelledError)
        self.assertIn("Opción inválida", texto)

    def test_23_sin_tty_no_se_acepta_ninguna_entrada(self):
        with patch.object(report, "_require_tty", side_effect=RuntimeError("sin tty")), \
             contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(RuntimeError):
                report.get_generated_passphrase(read_random=contador())

    def test_24_la_vista_no_limpiable_avisa(self):
        salida = io.StringIO()
        with patch.object(report, "clear_sensitive_display", return_value=False), \
             contextlib.redirect_stdout(salida):
            report._hide_rows(3)
        self.assertIn("No fue posible limpiar", salida.getvalue())

    def test_25_filas_con_ajuste_de_linea(self):
        with patch.object(report.os, "get_terminal_size",
                          return_value=report.os.terminal_size((20, 24))):
            self.assertEqual(report._terminal_rows(["", "a" * 20, "a" * 21, "a" * 41]), 1 + 1 + 2 + 3)


class MenuDeOrigenTests(unittest.TestCase):
    def elegir(self, entradas, **parches):
        salida = io.StringIO()
        with patch.object(report, "timed_input", side_effect=list(entradas)), \
             contextlib.redirect_stdout(salida):
            if parches:
                with patch.multiple(report, **parches):
                    return report.select_passphrase_source(), salida.getvalue()
            return report.select_passphrase_source(), salida.getvalue()

    def test_26_ingresar_propia_conserva_el_flujo_actual(self):
        resultado, _ = self.elegir(["1"], get_secure_passphrase=lambda: "propia ficticia")
        self.assertEqual(resultado, ("propia ficticia", None))

    def test_27_generar(self):
        meta = {"version": 1}
        resultado, _ = self.elegir(["2"], get_generated_passphrase=lambda: ("a b c", meta))
        self.assertEqual(resultado, ("a b c", meta))

    def test_28_ninguna(self):
        resultado, texto = self.elegir(["x", "3"])
        self.assertEqual(resultado, ("", None))
        self.assertIn("Opción inválida", texto)
        self.assertIn("no es la contraseña del reporte", texto.lower())

    def test_29_get_secure_passphrase_no_cambia(self):
        with patch.object(report, "read_hidden_secret", side_effect=["a", "a"]) as lector, \
             contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(report.get_secure_passphrase(), "a")
        self.assertEqual(lector.call_count, 2)


class ContextoTests(unittest.TestCase):
    PASS = "zoo wrong zoo wrong zoo wrong zoo wrong"

    def argumentos(self, passphrase=""):
        return argparse.Namespace(
            words=None, entropy_bin="", entropy_hex="", mnemonic=MNEMONIC,
            mnemonic_incomplete="", passphrase=passphrase, network="testnet",
            audit_passphrase=True,
        )

    def contexto(self, retorno):
        args = self.argumentos()
        with patch.object(report, "select_passphrase_source", return_value=retorno) as menu, \
             contextlib.redirect_stdout(io.StringIO()):
            contexto = report.build_context(args, interactive=True)
        return contexto, menu

    def test_30_contexto_con_passphrase_generada(self):
        meta = report.passphrase_generation_metadata(8, "manual")
        contexto, menu = self.contexto((self.PASS, meta))
        menu.assert_called_once_with()
        self.assertIs(contexto["passphrase_used"], True)
        self.assertEqual(contexto["passphrase_generation"], meta)
        self.assertEqual(
            contexto["bip39_seed_hex"], report.mnemonic_seed(MNEMONIC, self.PASS).hex(),
        )
        auditoria = contexto["passphrase_audit"]
        self.assertTrue(auditoria["classification"].startswith("generada por el script"))
        self.assertIn("88 bits", auditoria["security_note"])
        avisos = " ".join(contexto["report_notices"]["input"])
        self.assertIn("no se almacena en el reporte", avisos)

    def test_31_la_passphrase_no_se_guarda_en_ningun_formato(self):
        meta = report.passphrase_generation_metadata(8, "sorteo")
        contexto, _ = self.contexto((self.PASS, meta))
        textos = [
            json.dumps(contexto, ensure_ascii=False),
            report.format_report(contexto, terminal_mode=False, hide_sensitive=False),
            report.format_report(contexto, terminal_mode=True, hide_sensitive=True),
            report.format_terminal_summary(contexto),
        ]
        for texto in textos:
            self.assertNotIn(self.PASS, texto)
            self.assertNotIn("zoo wrong", texto)
        privado = textos[1]
        self.assertIn("Passphrase origen", privado)
        self.assertIn("generada por el script", textos[3])

    def test_32_sin_generacion_no_aparecen_campos_nuevos(self):
        contexto, _ = self.contexto(("", None))
        self.assertNotIn("passphrase_generation", contexto)
        self.assertIs(contexto["passphrase_used"], False)
        privado = report.format_report(contexto, terminal_mode=False, hide_sensitive=False)
        self.assertNotIn("Passphrase origen", privado)
        resumen = report.format_terminal_summary(contexto)
        self.assertIn("Passphrase BIP39: no utilizada", resumen)

    def test_33_propia_ingresada_no_se_marca_como_generada(self):
        contexto, _ = self.contexto(("propia ficticia", None))
        self.assertIs(contexto["passphrase_used"], True)
        self.assertNotIn("passphrase_generation", contexto)
        self.assertEqual(
            contexto["passphrase_audit"]["classification"], "proporcionada por el usuario",
        )

    def test_34_passphrase_por_linea_de_comandos_omite_el_menu(self):
        args = self.argumentos("ficticia por cli")
        with patch.object(report, "select_passphrase_source") as menu, \
             contextlib.redirect_stdout(io.StringIO()):
            contexto = report.build_context(args, interactive=True)
        menu.assert_not_called()
        self.assertNotIn("passphrase_generation", contexto)


class LotesTests(unittest.TestCase):
    def test_35_perdida_de_entropia_por_lotes(self):
        esperado = {
            ("manual", 1): 3, ("manual", 2): 4, ("manual", 3): 4,
            ("sorteo", 1): 0, ("sorteo", 2): 1, ("sorteo", 3): 2,
        }
        for (seleccion, lotes), perdida in esperado.items():
            with self.subTest(seleccion=seleccion, lotes=lotes):
                self.assertEqual(report.passphrase_entropy_loss_bits(seleccion, lotes), perdida)
                meta = report.passphrase_generation_metadata(8, seleccion, lotes)
                self.assertEqual(meta["batches_shown"], lotes)
                self.assertEqual(meta["candidates_shown"], 5 * lotes)
                self.assertEqual(meta["entropy_bits_minimum"], 88 - perdida)
                self.assertIs(meta["stored_in_report"], False)
                json.dumps(meta)

    def test_36_lotes_invalidos(self):
        for lotes in (0, 4, -1, True, 2.0, "1", None):
            with self.subTest(lotes=lotes):
                with self.assertRaises(ValueError):
                    report.passphrase_generation_metadata(8, "manual", lotes)
                with self.assertRaises(ValueError):
                    report.passphrase_entropy_loss_bits("manual", lotes)
        with self.assertRaises(ValueError):
            report.passphrase_entropy_loss_bits("otro", 1)

    def test_37_el_flujo_registra_tres_lotes(self):
        tercero = report.generate_passphrase_candidates(6, read_random=contador(60))
        elegido = tercero[0]
        resultado, error, texto, _, _, limpieza = ejecutar(
            ["1", "n", "n", "1", "c"], [elegido, elegido],
        )
        self.assertIsNone(error)
        self.assertEqual(resultado[0], elegido)
        meta = resultado[1]
        self.assertEqual(meta["selection"], "manual")
        self.assertEqual(meta["batches_shown"], 3)
        self.assertEqual(meta["candidates_shown"], 15)
        self.assertEqual(meta["entropy_bits_minimum"], 66 - 4)
        self.assertIn("Lote 3 de 3", texto)
        self.assertEqual(limpieza.call_count, 4)

    def test_38_limite_de_lotes(self):
        resultado, error, texto, *_ = ejecutar(["1", "n", "n", "n", "q"])
        self.assertIsNone(resultado)
        self.assertIsInstance(error, report.InputCancelledError)
        self.assertIn("Opción inválida", texto)
        self.assertIn("límite de lotes alcanzado", texto)
        self.assertEqual(texto.count("Lote 3 de 3"), 1)
        self.assertNotIn("Lote 4", texto)

    def test_39_sorteo_tras_dos_lotes(self):
        segundo = report.generate_passphrase_candidates(6, read_random=contador(30))
        resultado, error, texto, *_ = ejecutar(
            ["1", "n", "a", "c"], [segundo[3], segundo[3]],
            aleatorio=fuente(list(range(60)) + [3]),
        )
        self.assertIsNone(error)
        self.assertEqual(resultado[0], segundo[3])
        self.assertEqual(resultado[1]["selection"], "sorteo")
        self.assertEqual(resultado[1]["batches_shown"], 2)
        self.assertEqual(resultado[1]["entropy_bits_minimum"], 66 - 1)
        self.assertIn("Candidato 4, elegido por sorteo.", texto)

    def test_40_el_aviso_menciona_los_lotes(self):
        meta = report.passphrase_generation_metadata(8, "manual", 2)
        avisos = report.build_report_notices(
            {"input_mode": "mnemonic", "passphrase_generation": meta},
        )
        texto = " ".join(avisos["input"])
        self.assertIn("no se almacena en el reporte", texto)
        self.assertIn("otros lotes", texto)
        self.assertNotIn("hasta unos 3 bits", texto)
        sin = report.build_report_notices({"input_mode": "mnemonic"})
        self.assertNotIn("passphrase fue generada", " ".join(sin["input"]))


class MenusConPlazoTests(unittest.TestCase):
    def argumentos(self, **cambios):
        valores = dict(words=None, entropy_bin="", entropy_hex="", mnemonic="",
                       mnemonic_incomplete="", network=None, passphrase="",
                       audit_passphrase=False)
        valores.update(cambios)
        return argparse.Namespace(**valores)

    def test_41_entrada_longitud_y_red_usan_plazo(self):
        args = self.argumentos()
        with patch("builtins.input", side_effect=AssertionError("input() sin plazo")), \
             patch.object(report, "timed_input", side_effect=["1", "2", "2", "3"]) as menu, \
             contextlib.redirect_stdout(io.StringIO()):
            report.resolve_input(args, interactive=True)
        avisos = [llamada.args[0] for llamada in menu.call_args_list]
        self.assertEqual(
            avisos,
            ["Opción [1-7]: ", "Opción [1-2]: ", "Opción [1-2]: ", "Opción [1-3]: "],
        )
        self.assertEqual(args.words, 24)
        self.assertEqual(args.network, "testnet")
        self.assertEqual(args.passphrase, "")
        self.assertIsNone(args._passphrase_generation)

    def test_42_el_tiempo_agotado_cancela_cada_menu(self):
        secuencias = (
            [report.InputTimeoutError("t")],
            ["1", report.InputTimeoutError("t")],
            ["1", "2", report.InputTimeoutError("t")],
        )
        for secuencia in secuencias:
            with self.subTest(pasos=len(secuencia)):
                args = self.argumentos()
                with patch.object(report, "timed_input", side_effect=list(secuencia)), \
                     contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(report.InputTimeoutError):
                        report.resolve_input(args, interactive=True)

    def test_43_ultima_palabra_usa_plazo(self):
        frase = " ".join(["abandon"] * 11)
        args = self.argumentos(network="testnet", mnemonic_incomplete=frase)
        recuperado = {"entropy": bytes(16), "checksum_valid": True}
        with patch.object(report, "find_last_word", return_value=["ability", "able"]), \
             patch.object(report, "mnemonic_to_entropy", return_value=recuperado), \
             patch("builtins.input", side_effect=AssertionError("input() sin plazo")), \
             contextlib.redirect_stdout(io.StringIO()):
            with patch.object(report, "timed_input", return_value="2") as menu:
                _, resultado, _, modo = report.resolve_input(args)
            self.assertEqual(resultado, frase + " able")
            self.assertEqual(modo, "mnemonic_incomplete")
            self.assertEqual(menu.call_args.args[0], "Selecciona una palabra [1-2]: ")
            with patch.object(report, "timed_input", side_effect=report.InputTimeoutError("t")):
                with self.assertRaises(report.InputTimeoutError):
                    report.resolve_input(args)
            with patch.object(report, "timed_input", side_effect=EOFError):
                with self.assertRaisesRegex(RuntimeError, "sin interacci"):
                    report.resolve_input(args)
            with patch.object(report, "timed_input", return_value="q"):
                with self.assertRaises(SystemExit) as parada:
                    report.resolve_input(args)
        self.assertEqual(parada.exception.code, 0)

    def test_44_la_vista_temporal_se_oculta_al_agotar_el_plazo(self):
        for efecto, avisa in (("", False), (report.InputTimeoutError("t"), True)):
            with self.subTest(avisa=avisa):
                salida = io.StringIO()
                with patch.object(report, "timed_input", side_effect=[efecto]) as espera, \
                     patch.object(report, "clear_sensitive_display", return_value=True) as limpieza, \
                     patch.object(report.os, "get_terminal_size",
                                  return_value=report.os.terminal_size((100, 40))), \
                     contextlib.redirect_stdout(salida):
                    report.show_sensitive_value_temporarily("DATO FICTICIO", "Laboratorio")
                espera.assert_called_once()
                # 7 filas del bloque y 1 del aviso con 100 columnas; antes se borraban 4 y quedaba texto sensible
                limpieza.assert_called_once_with(lines=8)
                self.assertEqual("Tiempo agotado" in salida.getvalue(), avisa)

    def test_45_el_encabezado_admite_vistas_adicionales(self):
        elegido = report.generate_passphrase_candidates(6, read_random=contador())[0]
        resultado, error, texto, *_ = ejecutar(["1", "1", "c"], [elegido, elegido])
        self.assertIsNone(error)
        self.assertEqual(resultado[0], elegido)
        self.assertIn("UNA SOLA VEZ (SALVO ERROR)", texto)
        self.assertIn("hasta dos vistas adicionales", texto)

    def test_46_solo_la_entrada_visible_usa_input_sin_plazo(self):
        import ast
        import pathlib

        arbol = ast.parse(pathlib.Path(report.__file__).read_text(encoding="utf-8"))
        usan_input = sorted(
            funcion.name for funcion in ast.walk(arbol)
            if isinstance(funcion, ast.FunctionDef)
            and any(
                isinstance(nodo, ast.Call)
                and isinstance(nodo.func, ast.Name)
                and nodo.func.id == "input"
                for nodo in ast.walk(funcion)
            )
        )
        self.assertEqual(usan_input, ["get_visible_input_with_acknowledgement"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
