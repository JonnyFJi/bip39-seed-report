#!/usr/bin/env python3
"""
Offline BIP39 Seed Report

PROGRAMA SOLO CON FINES EDUCATIVOS Y DE PRUEBA.

Esta herramienta genera, valida y reporta material BIP39/BIP32 offline.
No es una wallet: no consulta la red, no muestra saldos, no firma
transacciones y no transmite transacciones.

Uso seguro recomendado:
- Ejecutar solo offline.
- Usar un entorno confiable.
- Proporcionar entropy correcta y verificable.
- Preferir una máquina limpia y no comprometida.
- El proyecto no está auditado para producción.

Entrada compatible:
- -w / --words
- --entropy-bin
- --entropy-hex
- --mnemonic
- --mnemonic-incomplete

Opciones:
- -p / --passphrase
- -i / --interactive
- --audit-passphrase
- --run-tests
- --vectors-file
- -n / --network
- -f / --format
- -o / --output
- --show-all

Dependencias:
    python3 -m pip install mnemonic bip-utils cryptography
"""

from __future__ import annotations

import argparse
import base64
import getpass
import warnings
import hashlib
import hmac
import json
import os
import pathlib
import shlex
import sys
import tempfile
import unicodedata

import time
from typing import Callable, Collection, TypeVar

from collections import Counter
import math

from mnemonic import Mnemonic
from bip_utils import (
    Bip39SeedGenerator,
    Bip32Slip10Secp256k1,
    Bip32KeyNetVersions,
    P2PKHAddrEncoder,
    P2SHAddrEncoder,
    P2WPKHAddrEncoder,
    P2TRAddrEncoder,
    WifEncoder,
    Bip44,
    Bip44Coins,
    Bip44Changes,
    Bip49,
    Bip49Coins,
    Bip84,
    Bip84Coins,
    Bip86,
    Bip86Coins,
)

# Integrado desde sensitive_terminal_input.py; ver historial de cambios.
"""Utilidades genéricas para entradas sensibles en una terminal.

No contiene lógica de wallet, BIP39, claves ni derivación criptográfica.
Proporciona:
- Entrada sin eco mediante getpass.
- Menús temporizados con cancelación segura.
- Revisión temporal opcional de valores.
- Confirmación doble de secretos.
- Entrada visible opcional tras advertencia explícita.

Limitación: la limpieza ANSI solo intenta ocultar la vista actual. No borra
scrollback, registros de terminal, capturas, memoria, swap ni un sistema
comprometido.
"""

import getpass
import os
import sys
import time
from typing import Callable, Collection, TypeVar


DEFAULT_DECISION_TIMEOUT_SECONDS = 360
MAX_INVALID_MENU_ANSWERS = 20
MAX_TIMED_LINE_BYTES = 4096
T = TypeVar("T")


class InputTimeoutError(RuntimeError):
    """La persona usuaria no tomó una decisión antes del límite."""


class InputCancelledError(RuntimeError):
    """La persona usuaria canceló explícitamente la operación."""


def _require_tty() -> None:
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise RuntimeError(
            "Esta operación requiere una terminal interactiva (TTY)."
        )

def read_hidden_secret(prompt: str) -> str:
    """Lee un secreto sin aceptar el fallback de getpass con eco."""
    _require_tty()

    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)

        try:
            return getpass.getpass(prompt)
        except getpass.GetPassWarning as exc:
            raise RuntimeError(
                "No se pudo garantizar una entrada sin eco. "
                "Operación cancelada: utiliza una terminal local compatible."
            ) from exc

def _normalize_choice(value: str) -> str:
    return value.strip().lower()

def _read_line_with_timeout_unix(prompt: str, timeout_seconds: int) -> str:
    import selectors

    sys.stdout.write(prompt)
    sys.stdout.flush()

    deadline = time.monotonic() + timeout_seconds
    descriptor = sys.stdin.fileno()
    data = bytearray()

    with selectors.DefaultSelector() as selector:
        selector.register(descriptor, selectors.EVENT_READ)

        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not selector.select(remaining):
                raise InputTimeoutError(
                    f"Tiempo agotado: no hubo respuesta en {timeout_seconds} segundos."
                )

            try:
                chunk = os.read(descriptor, 1)
            except BlockingIOError:
                continue

            if not chunk:
                if data:
                    break
                raise EOFError("Entrada estándar finalizada.")
            if chunk == b"\n":
                break

            data.extend(chunk)
            if len(data) > MAX_TIMED_LINE_BYTES:
                raise ValueError("La respuesta supera el límite admitido.")

    return data.decode(sys.stdin.encoding or "utf-8", sys.stdin.errors or "strict")


def _read_line_with_timeout_windows(prompt: str, timeout_seconds: int) -> str:
    import msvcrt

    sys.stdout.write(prompt)
    sys.stdout.flush()

    deadline = time.monotonic() + timeout_seconds
    chars: list[str] = []

    while time.monotonic() < deadline:
        if not msvcrt.kbhit():
            time.sleep(0.05)
            continue

        char = msvcrt.getwch()
        if char in ("\r", "\n"):
            sys.stdout.write("\n")
            sys.stdout.flush()
            return "".join(chars)
        if char == "\x03":
            raise KeyboardInterrupt
        if char == "\x1a":
            raise EOFError("Entrada estándar finalizada.")
        if char == "\b":
            if chars:
                chars.pop()
                sys.stdout.write("\b \b")
                sys.stdout.flush()
            continue
        if char in ("\x00", "\xe0"):
            msvcrt.getwch()
            continue
        chars.append(char)
        sys.stdout.write(char)
        sys.stdout.flush()

    raise InputTimeoutError(
        f"Tiempo agotado: no hubo respuesta en {timeout_seconds} segundos."
    )


def timed_input(prompt: str, timeout_seconds: int = DEFAULT_DECISION_TIMEOUT_SECONDS) -> str:
    """Lee una línea visible con límite de tiempo en una TTY local.

    En Unix usa selectors sobre stdin. En Windows usa msvcrt para la consola.
    La función se usa solo para decisiones cortas de menú, no para secretos.
    """
    _require_tty()
    if timeout_seconds <= 0:
        raise ValueError("El timeout debe ser mayor que cero.")

    if os.name == "nt":
        return _read_line_with_timeout_windows(prompt, timeout_seconds)
    return _read_line_with_timeout_unix(prompt, timeout_seconds)


def timed_menu_choice(
    prompt: str,
    choices: Collection[str],
    timeout_seconds: int = DEFAULT_DECISION_TIMEOUT_SECONDS,
) -> str:
    """Solicita una opción visible y devuelve una opción normalizada válida."""
    normalized_choices = {_normalize_choice(choice) for choice in choices}
    if not normalized_choices:
        raise ValueError("Debe proporcionarse al menos una opción válida.")

    invalid_answers = 0
    while True:
        value = _normalize_choice(timed_input(prompt, timeout_seconds))
        if value in normalized_choices:
            return value
        invalid_answers += 1
        if invalid_answers >= MAX_INVALID_MENU_ANSWERS:
            raise InputCancelledError("Demasiadas opciones inválidas seguidas; operación cancelada.")
        print(
            "❌ Opción inválida. Opciones válidas: "
            + ", ".join(sorted(normalized_choices)).upper()
        )


def clear_sensitive_display(lines: int = 1) -> bool:
    """Intenta ocultar líneas recientes de la vista actual mediante ANSI.

    Devuelve True si se emitieron secuencias ANSI. No garantiza eliminación de
    scrollback o de cualquier registro externo.
    """
    if lines < 1 or not sys.stdout.isatty():
        return False

    try:
        for _ in range(lines):
            sys.stdout.write("\x1b[1A\r\x1b[2K")
        sys.stdout.flush()
        return True
    except OSError:
        return False


def show_sensitive_value_temporarily(value: str, label: str) -> bool:
    """Muestra un valor solo tras decisión explícita y luego intenta ocultarlo.

    Cuenta las filas reales de pantalla (ancho de columna, caracteres anchos y plazo
    agotado) para borrar exactamente lo mostrado. Si la ventana es demasiado baja para
    poder ocultar el valor después, no lo muestra y devuelve False. No borra el
    scrollback, las grabaciones ni ningún registro externo.
    """
    block = [
        "",
        "⚠️  ADVERTENCIA: se mostrará información sensible en esta terminal.",
        "   Puede quedar en scrollback, grabaciones o capturas de pantalla.",
        "",
        f"{label}:",
        value,
        "",
    ]
    prompt = "Presiona Enter para intentar ocultar la vista temporal..."
    if _terminal_rows(block + [prompt]) + 2 >= _terminal_size()[1]:
        print(
            "⚠️  La ventana es demasiado baja para ocultar el valor después. "
            "Agrándala e inténtalo de nuevo."
        )
        return False
    rows = _print_block(block) + _terminal_rows([prompt])
    timed_out = False
    try:
        timed_input(prompt)
    except InputTimeoutError:
        timed_out = True
        sys.stdout.write("\n")
        sys.stdout.flush()
    cleared = clear_sensitive_display(lines=rows)
    if timed_out:
        print("Tiempo agotado: se oculta la vista temporal.")
    if not cleared:
        print(
            "⚠️  No fue posible limpiar visualmente esta consola. "
            "Limpia el scrollback manualmente si procede."
        )
    return True


_EDITING = {"enabled": False}


class EditorUnsupported(Exception):
    """El editor de línea no se puede usar aquí; no se mostró ningún valor."""


def _line_layout(chars, columns):
    """Posición (fila, columna) de cada carácter y del cursor tras el último, y si el último llena la fila."""
    row = column = 0
    positions, full = [], False
    for char in chars:
        width = _display_width(char)
        if width and column + width > columns:
            row, column = row + 1, 0
        positions.append((row, column))
        column += width
        full = False
        if column >= columns:
            row, column, full = row + 1, 0, True
    positions.append((row, column))
    return positions, full


class LineEditor:
    """Editor de una línea: estado (texto y cursor) y secuencias ANSI para dibujarlo y borrarlo."""

    def __init__(self, prompt, text, columns, max_rows):
        self.prompt, self.text = prompt, list(text)
        self.columns, self.max_rows = columns, max_rows
        self.cursor = len(self.text)
        self.cursor_row = 0

    def _layout(self):
        return _line_layout(list(self.prompt) + self.text, self.columns)

    def rows(self):
        return self._layout()[0][-1][0] + 1

    def apply(self, key):
        """Aplica una tecla. Devuelve 'enter', 'cancel' o None."""
        text = self.text
        if key in ("ENTER", "CANCEL"):
            return key.lower()
        if key == "LEFT":
            self.cursor = max(0, self.cursor - 1)
        elif key == "RIGHT":
            self.cursor = min(len(text), self.cursor + 1)
        elif key == "HOME":
            self.cursor = 0
        elif key == "END":
            self.cursor = len(text)
        elif key == "BACKSPACE" and self.cursor:
            del text[self.cursor - 1]
            self.cursor -= 1
        elif key == "DELETE" and self.cursor < len(text):
            del text[self.cursor]
        elif key == "KILL_EOL":
            del text[self.cursor:]
        elif key == "KILL_BOL":
            del text[:self.cursor]
            self.cursor = 0
        elif key == "KILL_WORD":
            start = self.cursor
            while start and text[start - 1] == " ":
                start -= 1
            while start and text[start - 1] != " ":
                start -= 1
            del text[start:self.cursor]
            self.cursor = start
        elif len(key) == 1 and unicodedata.category(key)[0] != "C":
            text.insert(self.cursor, key)
            if self.rows() > self.max_rows:
                del text[self.cursor]
            else:
                self.cursor += 1
        return None

    def frame(self):
        """Secuencia que redibuja todo el bloque y deja el cursor en su sitio."""
        positions, full = self._layout()
        target_row, target_column = positions[len(self.prompt) + self.cursor]
        end_row = positions[-1][0]
        out = []
        if self.cursor_row:
            out.append(f"\x1b[{self.cursor_row}A")
        out.append("\r\x1b[J" + self.prompt + "".join(self.text))
        if full:
            out.append(" \r")
        if end_row > target_row:
            out.append(f"\x1b[{end_row - target_row}A")
        out.append(f"\x1b[{target_column + 1}G")
        self.cursor_row = target_row
        return "".join(out)

    def erase(self):
        """Secuencia que borra el bloque entero y deja el cursor donde empezaba."""
        out = (f"\x1b[{self.cursor_row}A" if self.cursor_row else "") + "\r\x1b[J"
        self.cursor_row = 0
        return out


_EDITOR_CONTROL_KEYS = {
    "\r": "ENTER", "\n": "ENTER", "\x7f": "BACKSPACE", "\x08": "BACKSPACE", "\x01": "HOME", "\x05": "END",
    "\x02": "LEFT", "\x06": "RIGHT", "\x0b": "KILL_EOL", "\x15": "KILL_BOL", "\x17": "KILL_WORD",
    "\x04": "DELETE", "\x03": "CANCEL",
}
_EDITOR_FINAL_KEYS = {"C": "RIGHT", "D": "LEFT", "H": "HOME", "F": "END"}
_EDITOR_TILDE_KEYS = {"1": "HOME", "7": "HOME", "4": "END", "8": "END", "3": "DELETE"}


def _parse_editor_keys(buffer):
    """Convierte bytes ya decodificados en teclas. Devuelve (teclas, resto sin completar)."""
    tokens, index = [], 0
    while index < len(buffer):
        char = buffer[index]
        if char != "\x1b":
            tokens.append(_EDITOR_CONTROL_KEYS.get(char, char))
            index += 1
            continue
        rest = buffer[index:]
        if rest.startswith("\x1b[200~"):
            end = rest.find("\x1b[201~")
            if end < 0:
                break
            lines = rest[6:end].replace("\r", "\n").split("\n")
            tokens.extend(" ".join(line for line in lines if line))
            index += end + 6
        elif rest.startswith("\x1b["):
            stop = 2
            while stop < len(rest) and rest[stop] in "0123456789;?":
                stop += 1
            if stop >= len(rest):
                break
            parameters, final = rest[2:stop], rest[stop]
            key = (_EDITOR_TILDE_KEYS.get(parameters.split(";")[0]) if final == "~"
                   else _EDITOR_FINAL_KEYS.get(final))
            if key:
                tokens.append(key)
            index += stop + 1
        elif rest.startswith("\x1bO"):
            if len(rest) < 3:
                break
            key = _EDITOR_FINAL_KEYS.get(rest[2])
            if key:
                tokens.append(key)
            index += 3
        elif len(rest) == 1:
            break
        else:
            index += 2
    return tokens, buffer[index:]


class _EditorKeys:
    """Lectura de teclas sin eco en Linux (termios, modo cbreak, pegado entre marcadores)."""

    def __init__(self, fd=None):
        self.fd = fd
        self.buffer = ""

    def __enter__(self):
        import codecs
        import termios
        import tty

        if self.fd is None:
            self.fd = sys.stdin.fileno()
        self._termios = termios
        self._saved = termios.tcgetattr(self.fd)
        tty.setcbreak(self.fd)
        self._decoder = codecs.getincrementaldecoder("utf-8")("replace")
        self.buffer = ""
        sys.stdout.write("\x1b[?2004h")
        sys.stdout.flush()
        return self

    def __exit__(self, *exc_info):
        sys.stdout.write("\x1b[?2004l")
        sys.stdout.flush()
        self._termios.tcsetattr(self.fd, self._termios.TCSADRAIN, self._saved)
        self.buffer = ""
        return False

    def read(self, deadline):
        """Espera teclas hasta el plazo (instante de time.monotonic). Una tecla Esc sola cancela."""
        import select

        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise InputTimeoutError("Tiempo agotado durante la edición.")
            ready, _, _ = select.select([self.fd], [], [], 0.05 if self.buffer else min(remaining, 0.5))
            if ready:
                data = os.read(self.fd, 4096)
                if not data:
                    raise InputCancelledError("La entrada se cerró durante la edición.")
                self.buffer += self._decoder.decode(data)
            elif self.buffer == "\x1b":
                self.buffer = ""
                return ["CANCEL"]
            tokens, self.buffer = _parse_editor_keys(self.buffer)
            if tokens:
                return tokens


def _editing_available():
    """La edición en la misma terminal solo se ofrece en Linux, con terminal real y no 'dumb'."""
    return (
        sys.platform.startswith("linux")
        and sys.stdin.isatty()
        and sys.stdout.isatty()
        and os.environ.get("TERM", "dumb") != "dumb"
    )


def _editing_active():
    """Edición habilitada por la sesión interactiva y disponible en esta terminal."""
    return bool(_EDITING["enabled"] and _editing_available())


def _entry_help_lines():
    """Ayuda previa al prompt oculto; vacía si la edición no está activa."""
    if not _editing_active():
        return []
    return [
        "Cómo introducir el valor:",
        "  · Pégalo o escríbelo: no se verá en pantalla.",
        "  · Pulsa Enter sin escribir nada para abrir el menú y usa V",
        "    para escribirlo viendo el texto, con flechas para corregir.",
        "  · Tras escribirlo, el menú te deja revisarlo y editarlo con V.",
    ]


def _make_editor_keys():
    if not _editing_available():
        raise EditorUnsupported("La edición en la terminal solo está disponible en Linux con una terminal real.")
    return _EditorKeys()


def edit_line_in_place(prompt, initial, timeout_seconds=DEFAULT_DECISION_TIMEOUT_SECONDS,
                       *, keys=None, write=None, reserved_rows=0):
    """Edita `initial` en una línea de la terminal y borra todo al terminar.

    Devuelve el texto aceptado con Enter, o None si se cancela (Esc o Ctrl+C). Lanza EditorUnsupported, sin
    haber mostrado nada, si no se puede, e InputTimeoutError, tras borrar el bloque, si vence el plazo.
    """
    columns, rows = _terminal_size()
    editor = LineEditor(prompt, initial, columns, max(rows - 3 - reserved_rows, 1))
    if editor.rows() > editor.max_rows:
        raise EditorUnsupported("La ventana es demasiado baja para editar el valor.")
    keys = keys if keys is not None else _make_editor_keys()
    write = write or (lambda text: (sys.stdout.write(text), sys.stdout.flush()))
    deadline = time.monotonic() + timeout_seconds
    result = None
    with keys:
        write(editor.frame())
        try:
            while True:
                outcome = None
                for key in keys.read(deadline):
                    outcome = editor.apply(key)
                    if outcome:
                        break
                if outcome == "enter":
                    result = "".join(editor.text)
                    break
                if outcome == "cancel":
                    break
                write(editor.frame())
        except KeyboardInterrupt:
            result = None
        finally:
            write(editor.erase())
    return result


def edit_sensitive_value_temporarily(value: str, label: str, timeout_seconds: int = DEFAULT_DECISION_TIMEOUT_SECONDS):
    """Muestra el valor en una línea editable, con aviso, y lo oculta al terminar.

    Devuelve el texto aceptado, o None si se cancela o vence el plazo. Lanza EditorUnsupported, sin mostrar
    nada, si la terminal o la altura de la ventana no lo permiten. No borra el scrollback ni capturas.
    """
    block = [
        "",
        "⚠️  ADVERTENCIA: se mostrará información sensible en esta terminal.",
        "   Puede quedar en scrollback, grabaciones o capturas de pantalla.",
        "",
        f"{label}: edítalo con las flechas; Enter acepta y Esc cancela.",
    ]
    prompt = "Valor> "
    if not _editing_available():
        raise EditorUnsupported("La edición en la terminal no está disponible.")
    columns, rows = _terminal_size()
    reserved = _terminal_rows(block)
    if LineEditor(prompt, value, columns, 0).rows() > max(rows - 3 - reserved, 1):
        raise EditorUnsupported("La ventana es demasiado baja para editar el valor.")
    printed = _print_block(block)
    timed_out = False
    try:
        edited = edit_line_in_place(prompt, value, timeout_seconds, reserved_rows=reserved)
    except InputTimeoutError:
        edited, timed_out = None, True
    finally:
        _hide_rows(printed)
    if timed_out:
        print("Tiempo agotado: se oculta la vista temporal.")
    return edited


def _review_choice(
    display: str,
    description: str,
    can_confirm: bool,
    timeout_seconds: int,
    allow_visible_review: bool,
    edit_text=None,
):
    """Menú V/C/R/Q (sin C si la entrada no es válida).

    Devuelve ("c", None) o ("r", None); ("e", texto) si la persona editó el valor en la misma terminal
    (solo con edición habilitada y disponible); "q" cancela.
    """
    editable = bool(allow_visible_review and edit_text is not None and _editing_active())
    view = "Ver y editar" if editable else "Ver temporalmente"
    if can_confirm:
        menu = f"[V] {view}  [C] Confirmar y continuar  [R] Reingresar  [Q] Cancelar"
        prompt, options = "Opción [V/C/R/Q]: ", {"v", "c", "r", "q"}
    else:
        menu = f"[V] {view}  [R] Reingresar  [Q] Cancelar"
        prompt, options = "Opción [V/R/Q]: ", {"v", "r", "q"}
    while True:
        print(menu)
        print(f"Tienes {timeout_seconds} segundos para seleccionar una opción.")
        choice = timed_menu_choice(prompt, options, timeout_seconds)
        if choice == "q":
            raise InputCancelledError("Operación cancelada por el usuario.")
        if choice == "r" or (choice == "c" and can_confirm):
            return choice, None
        if not allow_visible_review:
            print("❌ La revisión visible no está habilitada para esta entrada.")
        elif editable:
            try:
                edited = edit_sensitive_value_temporarily(edit_text, description, timeout_seconds)
            except EditorUnsupported:
                show_sensitive_value_temporarily(display, description)
            else:
                if edited is not None and edited != edit_text:
                    return "e", edited
        else:
            show_sensitive_value_temporarily(display, description)


def get_reviewable_secure_input(
    prompt: str,
    validator: Callable[[str], T],
    description: str,
    timeout_seconds: int = DEFAULT_DECISION_TIMEOUT_SECONDS,
    allow_visible_review: bool = True,
    review_invalid: bool = False,
) -> T:
    """Obtiene un valor sin eco y permite Ver, Confirmar, Reingresar o Cancelar.

    El validador recibe el texto introducido y devuelve el valor normalizado o
    procesado. Debe lanzar ValueError si la entrada no es válida. Con
    review_invalid=True, una entrada inválida también ofrece Ver, Reingresar o
    Cancelar; sin él, se vuelve a pedir directamente. Ver no vuelve a pedir el valor.
    """
    help_lines = _entry_help_lines()
    if help_lines:
        print("\n".join(help_lines) + "\n")
    while True:
        raw_value = read_hidden_secret(prompt)
        while True:
            validated = None
            error = None
            try:
                validated = validator(raw_value)
            except ValueError as exc:
                error = str(exc)
            if error is not None:
                if help_lines and review_invalid and raw_value.strip() == "":
                    print("No escribiste nada. Elige V para escribir el valor viendo el texto,")
                    print("R para volver a intentarlo a ciegas o Q para cancelar.")
                else:
                    print(f"❌ Entrada inválida: {error}")
                if not review_invalid:
                    raw_value = ""
                    break
            else:
                print(f"\nEntrada recibida y validada: {description}.")
            choice, edited = _review_choice(
                raw_value, description, error is None, timeout_seconds, allow_visible_review, edit_text=raw_value
            )
            if choice == "e":
                raw_value = edited
                continue
            raw_value = ""
            if choice == "c":
                return validated
            break


def get_confirmed_secret(
    prompt: str,
    confirmation_prompt: str,
    normalizer: Callable[[str], str] | None = None,
) -> str:
    """Solicita un secreto dos veces sin eco y exige coincidencia.

    Si se suministra normalizer, la comparación se efectúa sobre el resultado
    normalizado y se devuelve esa forma normalizada.
    """
    normalize = normalizer or (lambda value: value)
    while True:
        first = read_hidden_secret(prompt)
        second = read_hidden_secret(confirmation_prompt)
        normalized_first = normalize(first)
        normalized_second = normalize(second)

        if normalized_first == normalized_second:
            first = ""
            second = ""
            return normalized_first

        first = ""
        second = ""
        print("❌ Los valores no coinciden. Intenta nuevamente.")


def get_visible_input_with_acknowledgement(
    prompt: str,
    validator: Callable[[str], T],
    description: str,
    timeout_seconds: int = DEFAULT_DECISION_TIMEOUT_SECONDS,
) -> T:
    """Obtiene una entrada visible únicamente tras advertencia y confirmación.

    Se usa para texto largo que la persona necesite editar visualmente. No se
    aplica a contraseñas ni a otros secretos que deban permanecer ocultos.
    """
    print("\n⚠️  MODO DE EDICIÓN VISIBLE")
    print("El contenido se verá mientras escribes o pegas.")
    print("Puede quedar en scrollback, grabaciones o capturas de pantalla.")
    print("Úsalo solo en una terminal local confiable.")
    print(f"Tienes {timeout_seconds} segundos para decidir.")

    choice = timed_menu_choice(
        "[C] Entiendo y continuar  [Q] Cancelar: ",
        {"c", "q"},
        timeout_seconds,
    )
    if choice == "q":
        raise InputCancelledError("Operación cancelada por el usuario.")

    while True:
        raw_value = input(prompt)
        try:
            validated = validator(raw_value)
        except ValueError as exc:
            raw_value = ""
            print(f"❌ Entrada inválida: {exc}")
            continue

        print(f"\nEntrada recibida y validada: {description}.")
        print("[C] Confirmar y continuar  [R] Reingresar  [Q] Cancelar")
        print(f"Tienes {timeout_seconds} segundos para seleccionar una opción.")
        choice = timed_menu_choice(
            "Opción [C/R/Q]: ",
            {"c", "r", "q"},
            timeout_seconds,
        )
        if choice == "c":
            raw_value = ""
            clear_sensitive_display(lines=1)
            return validated
        if choice == "r":
            raw_value = ""
            continue
        raw_value = ""
        raise InputCancelledError("Operación cancelada por el usuario.")

try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.exceptions import InvalidTag
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False
    print("⚠️  ADVERTENCIA: La librería 'cryptography' no está instalada.")
    print("    Instala con: pip3 install cryptography")
    print("    El script continuará pero NO podrá encriptar archivos.\n")

# ============================================================================
# WORDLIST BIP39 OFICIAL EMBEBIDA
# Fuente: https://github.com/bitcoin/bips/blob/master/bip-0039/english.txt
# Hash SHA256: 187db04a869dd9bc7be80d21a86497d692c0db6abd3aa8cb6be5d618ff757fae
# ============================================================================

BIP39_OFFICIAL_WORDLIST = [
    "abandon", "ability", "able", "about", "above", "absent", "absorb", "abstract", "absurd", "abuse",
    "access", "accident", "account", "accuse", "achieve", "acid", "acoustic", "acquire", "across", "act",
    "action", "actor", "actress", "actual", "adapt", "add", "addict", "address", "adjust", "admit",
    "adult", "advance", "advice", "aerobic", "affair", "afford", "afraid", "again", "age", "agent",
    "agree", "ahead", "aim", "air", "airport", "aisle", "alarm", "album", "alcohol", "alert",
    "alien", "all", "alley", "allow", "almost", "alone", "alpha", "already", "also", "alter",
    "always", "amateur", "amazing", "among", "amount", "amused", "analyst", "anchor", "ancient", "anger",
    "angle", "angry", "animal", "ankle", "announce", "annual", "another", "answer", "antenna", "antique",
    "anxiety", "any", "apart", "apology", "appear", "apple", "approve", "april", "arch", "arctic",
    "area", "arena", "argue", "arm", "armed", "armor", "army", "around", "arrange", "arrest",
    "arrive", "arrow", "art", "artefact", "artist", "artwork", "ask", "aspect", "assault", "asset",
    "assist", "assume", "asthma", "athlete", "atom", "attack", "attend", "attitude", "attract", "auction",
    "audit", "august", "aunt", "author", "auto", "autumn", "average", "avocado", "avoid", "awake",
    "aware", "away", "awesome", "awful", "awkward", "axis", "baby", "bachelor", "bacon", "badge",
    "bag", "balance", "balcony", "ball", "bamboo", "banana", "banner", "bar", "barely", "bargain",
    "barrel", "base", "basic", "basket", "battle", "beach", "bean", "beauty", "because", "become",
    "beef", "before", "begin", "behave", "behind", "believe", "below", "belt", "bench", "benefit",
    "best", "betray", "better", "between", "beyond", "bicycle", "bid", "bike", "bind", "biology",
    "bird", "birth", "bitter", "black", "blade", "blame", "blanket", "blast", "bleak", "bless",
    "blind", "blood", "blossom", "blouse", "blue", "blur", "blush", "board", "boat", "body",
    "boil", "bomb", "bone", "bonus", "book", "boost", "border", "boring", "borrow", "boss",
    "bottom", "bounce", "box", "boy", "bracket", "brain", "brand", "brass", "brave", "bread",
    "breeze", "brick", "bridge", "brief", "bright", "bring", "brisk", "broccoli", "broken", "bronze",
    "broom", "brother", "brown", "brush", "bubble", "buddy", "budget", "buffalo", "build", "bulb",
    "bulk", "bullet", "bundle", "bunker", "burden", "burger", "burst", "bus", "business", "busy",
    "butter", "buyer", "buzz", "cabbage", "cabin", "cable", "cactus", "cage", "cake", "call",
    "calm", "camera", "camp", "can", "canal", "cancel", "candy", "cannon", "canoe", "canvas",
    "canyon", "capable", "capital", "captain", "car", "carbon", "card", "cargo", "carpet", "carry",
    "cart", "case", "cash", "casino", "castle", "casual", "cat", "catalog", "catch", "category",
    "cattle", "caught", "cause", "caution", "cave", "ceiling", "celery", "cement", "census", "century",
    "cereal", "certain", "chair", "chalk", "champion", "change", "chaos", "chapter", "charge", "chase",
    "chat", "cheap", "check", "cheese", "chef", "cherry", "chest", "chicken", "chief", "child",
    "chimney", "choice", "choose", "chronic", "chuckle", "chunk", "churn", "cigar", "cinnamon", "circle",
    "citizen", "city", "civil", "claim", "clap", "clarify", "claw", "clay", "clean", "clerk",
    "clever", "click", "client", "cliff", "climb", "clinic", "clip", "clock", "clog", "close",
    "cloth", "cloud", "clown", "club", "clump", "cluster", "clutch", "coach", "coast", "coconut",
    "code", "coffee", "coil", "coin", "collect", "color", "column", "combine", "come", "comfort",
    "comic", "common", "company", "concert", "conduct", "confirm", "congress", "connect", "consider", "control",
    "convince", "cook", "cool", "copper", "copy", "coral", "core", "corn", "correct", "cost",
    "cotton", "couch", "country", "couple", "course", "cousin", "cover", "coyote", "crack", "cradle",
    "craft", "cram", "crane", "crash", "crater", "crawl", "crazy", "cream", "credit", "creek",
    "crew", "cricket", "crime", "crisp", "critic", "crop", "cross", "crouch", "crowd", "crucial",
    "cruel", "cruise", "crumble", "crunch", "crush", "cry", "crystal", "cube", "culture", "cup",
    "cupboard", "curious", "current", "curtain", "curve", "cushion", "custom", "cute", "cycle", "dad",
    "damage", "damp", "dance", "danger", "daring", "dash", "daughter", "dawn", "day", "deal",
    "debate", "debris", "decade", "december", "decide", "decline", "decorate", "decrease", "deer", "defense",
    "define", "defy", "degree", "delay", "deliver", "demand", "demise", "denial", "dentist", "deny",
    "depart", "depend", "deposit", "depth", "deputy", "derive", "describe", "desert", "design", "desk",
    "despair", "destroy", "detail", "detect", "develop", "device", "devote", "diagram", "dial", "diamond",
    "diary", "dice", "diesel", "diet", "differ", "digital", "dignity", "dilemma", "dinner", "dinosaur",
    "direct", "dirt", "disagree", "discover", "disease", "dish", "dismiss", "disorder", "display", "distance",
    "divert", "divide", "divorce", "dizzy", "doctor", "document", "dog", "doll", "dolphin", "domain",
    "donate", "donkey", "donor", "door", "dose", "double", "dove", "draft", "dragon", "drama",
    "drastic", "draw", "dream", "dress", "drift", "drill", "drink", "drip", "drive", "drop",
    "drum", "dry", "duck", "dumb", "dune", "during", "dust", "dutch", "duty", "dwarf",
    "dynamic", "eager", "eagle", "early", "earn", "earth", "easily", "east", "easy", "echo",
    "ecology", "economy", "edge", "edit", "educate", "effort", "egg", "eight", "either", "elbow",
    "elder", "electric", "elegant", "element", "elephant", "elevator", "elite", "else", "embark", "embody",
    "embrace", "emerge", "emotion", "employ", "empower", "empty", "enable", "enact", "end", "endless",
    "endorse", "enemy", "energy", "enforce", "engage", "engine", "enhance", "enjoy", "enlist", "enough",
    "enrich", "enroll", "ensure", "enter", "entire", "entry", "envelope", "episode", "equal", "equip",
    "era", "erase", "erode", "erosion", "error", "erupt", "escape", "essay", "essence", "estate",
    "eternal", "ethics", "evidence", "evil", "evoke", "evolve", "exact", "example", "excess", "exchange",
    "excite", "exclude", "excuse", "execute", "exercise", "exhaust", "exhibit", "exile", "exist", "exit",
    "exotic", "expand", "expect", "expire", "explain", "expose", "express", "extend", "extra", "eye",
    "eyebrow", "fabric", "face", "faculty", "fade", "faint", "faith", "fall", "false", "fame",
    "family", "famous", "fan", "fancy", "fantasy", "farm", "fashion", "fat", "fatal", "father",
    "fatigue", "fault", "favorite", "feature", "february", "federal", "fee", "feed", "feel", "female",
    "fence", "festival", "fetch", "fever", "few", "fiber", "fiction", "field", "figure", "file",
    "film", "filter", "final", "find", "fine", "finger", "finish", "fire", "firm", "first",
    "fiscal", "fish", "fit", "fitness", "fix", "flag", "flame", "flash", "flat", "flavor",
    "flee", "flight", "flip", "float", "flock", "floor", "flower", "fluid", "flush", "fly",
    "foam", "focus", "fog", "foil", "fold", "follow", "food", "foot", "force", "forest",
    "forget", "fork", "fortune", "forum", "forward", "fossil", "foster", "found", "fox", "fragile",
    "frame", "frequent", "fresh", "friend", "fringe", "frog", "front", "frost", "frown", "frozen",
    "fruit", "fuel", "fun", "funny", "furnace", "fury", "future", "gadget", "gain", "galaxy",
    "gallery", "game", "gap", "garage", "garbage", "garden", "garlic", "garment", "gas", "gasp",
    "gate", "gather", "gauge", "gaze", "general", "genius", "genre", "gentle", "genuine", "gesture",
    "ghost", "giant", "gift", "giggle", "ginger", "giraffe", "girl", "give", "glad", "glance",
    "glare", "glass", "glide", "glimpse", "globe", "gloom", "glory", "glove", "glow", "glue",
    "goat", "goddess", "gold", "good", "goose", "gorilla", "gospel", "gossip", "govern", "gown",
    "grab", "grace", "grain", "grant", "grape", "grass", "gravity", "great", "green", "grid",
    "grief", "grit", "grocery", "group", "grow", "grunt", "guard", "guess", "guide", "guilt",
    "guitar", "gun", "gym", "habit", "hair", "half", "hammer", "hamster", "hand", "happy",
    "harbor", "hard", "harsh", "harvest", "hat", "have", "hawk", "hazard", "head", "health",
    "heart", "heavy", "hedgehog", "height", "hello", "helmet", "help", "hen", "hero", "hidden",
    "high", "hill", "hint", "hip", "hire", "history", "hobby", "hockey", "hold", "hole",
    "holiday", "hollow", "home", "honey", "hood", "hope", "horn", "horror", "horse", "hospital",
    "host", "hotel", "hour", "hover", "hub", "huge", "human", "humble", "humor", "hundred",
    "hungry", "hunt", "hurdle", "hurry", "hurt", "husband", "hybrid", "ice", "icon", "idea",
    "identify", "idle", "ignore", "ill", "illegal", "illness", "image", "imitate", "immense", "immune",
    "impact", "impose", "improve", "impulse", "inch", "include", "income", "increase", "index", "indicate",
    "indoor", "industry", "infant", "inflict", "inform", "inhale", "inherit", "initial", "inject", "injury",
    "inmate", "inner", "innocent", "input", "inquiry", "insane", "insect", "inside", "inspire", "install",
    "intact", "interest", "into", "invest", "invite", "involve", "iron", "island", "isolate", "issue",
    "item", "ivory", "jacket", "jaguar", "jar", "jazz", "jealous", "jeans", "jelly", "jewel",
    "job", "join", "joke", "journey", "joy", "judge", "juice", "jump", "jungle", "junior",
    "junk", "just", "kangaroo", "keen", "keep", "ketchup", "key", "kick", "kid", "kidney",
    "kind", "kingdom", "kiss", "kit", "kitchen", "kite", "kitten", "kiwi", "knee", "knife",
    "knock", "know", "lab", "label", "labor", "ladder", "lady", "lake", "lamp", "language",
    "laptop", "large", "later", "latin", "laugh", "laundry", "lava", "law", "lawn", "lawsuit",
    "layer", "lazy", "leader", "leaf", "learn", "leave", "lecture", "left", "leg", "legal",
    "legend", "leisure", "lemon", "lend", "length", "lens", "leopard", "lesson", "letter", "level",
    "liar", "liberty", "library", "license", "life", "lift", "light", "like", "limb", "limit",
    "link", "lion", "liquid", "list", "little", "live", "lizard", "load", "loan", "lobster",
    "local", "lock", "logic", "lonely", "long", "loop", "lottery", "loud", "lounge", "love",
    "loyal", "lucky", "luggage", "lumber", "lunar", "lunch", "luxury", "lyrics", "machine", "mad",
    "magic", "magnet", "maid", "mail", "main", "major", "make", "mammal", "man", "manage",
    "mandate", "mango", "mansion", "manual", "maple", "marble", "march", "margin", "marine", "market",
    "marriage", "mask", "mass", "master", "match", "material", "math", "matrix", "matter", "maximum",
    "maze", "meadow", "mean", "measure", "meat", "mechanic", "medal", "media", "melody", "melt",
    "member", "memory", "mention", "menu", "mercy", "merge", "merit", "merry", "mesh", "message",
    "metal", "method", "middle", "midnight", "milk", "million", "mimic", "mind", "minimum", "minor",
    "minute", "miracle", "mirror", "misery", "miss", "mistake", "mix", "mixed", "mixture", "mobile",
    "model", "modify", "mom", "moment", "monitor", "monkey", "monster", "month", "moon", "moral",
    "more", "morning", "mosquito", "mother", "motion", "motor", "mountain", "mouse", "move", "movie",
    "much", "muffin", "mule", "multiply", "muscle", "museum", "mushroom", "music", "must", "mutual",
    "myself", "mystery", "myth", "naive", "name", "napkin", "narrow", "nasty", "nation", "nature",
    "near", "neck", "need", "negative", "neglect", "neither", "nephew", "nerve", "nest", "net",
    "network", "neutral", "never", "news", "next", "nice", "night", "noble", "noise", "nominee",
    "noodle", "normal", "north", "nose", "notable", "note", "nothing", "notice", "novel", "now",
    "nuclear", "number", "nurse", "nut", "oak", "obey", "object", "oblige", "obscure", "observe",
    "obtain", "obvious", "occur", "ocean", "october", "odor", "off", "offer", "office", "often",
    "oil", "okay", "old", "olive", "olympic", "omit", "once", "one", "onion", "online",
    "only", "open", "opera", "opinion", "oppose", "option", "orange", "orbit", "orchard", "order",
    "ordinary", "organ", "orient", "original", "orphan", "ostrich", "other", "outdoor", "outer", "output",
    "outside", "oval", "oven", "over", "own", "owner", "oxygen", "oyster", "ozone", "pact",
    "paddle", "page", "pair", "palace", "palm", "panda", "panel", "panic", "panther", "paper",
    "parade", "parent", "park", "parrot", "party", "pass", "patch", "path", "patient", "patrol",
    "pattern", "pause", "pave", "payment", "peace", "peanut", "pear", "peasant", "pelican", "pen",
    "penalty", "pencil", "people", "pepper", "perfect", "permit", "person", "pet", "phone", "photo",
    "phrase", "physical", "piano", "picnic", "picture", "piece", "pig", "pigeon", "pill", "pilot",
    "pink", "pioneer", "pipe", "pistol", "pitch", "pizza", "place", "planet", "plastic", "plate",
    "play", "please", "pledge", "pluck", "plug", "plunge", "poem", "poet", "point", "polar",
    "pole", "police", "pond", "pony", "pool", "popular", "portion", "position", "possible", "post",
    "potato", "pottery", "poverty", "powder", "power", "practice", "praise", "predict", "prefer", "prepare",
    "present", "pretty", "prevent", "price", "pride", "primary", "print", "priority", "prison", "private",
    "prize", "problem", "process", "produce", "profit", "program", "project", "promote", "proof", "property",
    "prosper", "protect", "proud", "provide", "public", "pudding", "pull", "pulp", "pulse", "pumpkin",
    "punch", "pupil", "puppy", "purchase", "purity", "purpose", "purse", "push", "put", "puzzle",
    "pyramid", "quality", "quantum", "quarter", "question", "quick", "quit", "quiz", "quote", "rabbit",
    "raccoon", "race", "rack", "radar", "radio", "rail", "rain", "raise", "rally", "ramp",
    "ranch", "random", "range", "rapid", "rare", "rate", "rather", "raven", "raw", "razor",
    "ready", "real", "reason", "rebel", "rebuild", "recall", "receive", "recipe", "record", "recycle",
    "reduce", "reflect", "reform", "refuse", "region", "regret", "regular", "reject", "relax", "release",
    "relief", "rely", "remain", "remember", "remind", "remove", "render", "renew", "rent", "reopen",
    "repair", "repeat", "replace", "report", "require", "rescue", "resemble", "resist", "resource", "response",
    "result", "retire", "retreat", "return", "reunion", "reveal", "review", "reward", "rhythm", "rib",
    "ribbon", "rice", "rich", "ride", "ridge", "rifle", "right", "rigid", "ring", "riot",
    "ripple", "risk", "ritual", "rival", "river", "road", "roast", "robot", "robust", "rocket",
    "romance", "roof", "rookie", "room", "rose", "rotate", "rough", "round", "route", "royal",
    "rubber", "rude", "rug", "rule", "run", "runway", "rural", "sad", "saddle", "sadness",
    "safe", "sail", "salad", "salmon", "salon", "salt", "salute", "same", "sample", "sand",
    "satisfy", "satoshi", "sauce", "sausage", "save", "say", "scale", "scan", "scare", "scatter",
    "scene", "scheme", "school", "science", "scissors", "scorpion", "scout", "scrap", "screen", "script",
    "scrub", "sea", "search", "season", "seat", "second", "secret", "section", "security", "seed",
    "seek", "segment", "select", "sell", "seminar", "senior", "sense", "sentence", "series", "service",
    "session", "settle", "setup", "seven", "shadow", "shaft", "shallow", "share", "shed", "shell",
    "sheriff", "shield", "shift", "shine", "ship", "shiver", "shock", "shoe", "shoot", "shop",
    "short", "shoulder", "shove", "shrimp", "shrug", "shuffle", "shy", "sibling", "sick", "side",
    "siege", "sight", "sign", "silent", "silk", "silly", "silver", "similar", "simple", "since",
    "sing", "siren", "sister", "situate", "six", "size", "skate", "sketch", "ski", "skill",
    "skin", "skirt", "skull", "slab", "slam", "sleep", "slender", "slice", "slide", "slight",
    "slim", "slogan", "slot", "slow", "slush", "small", "smart", "smile", "smoke", "smooth",
    "snack", "snake", "snap", "sniff", "snow", "soap", "soccer", "social", "sock", "soda",
    "soft", "solar", "soldier", "solid", "solution", "solve", "someone", "song", "soon", "sorry",
    "sort", "soul", "sound", "soup", "source", "south", "space", "spare", "spatial", "spawn",
    "speak", "special", "speed", "spell", "spend", "sphere", "spice", "spider", "spike", "spin",
    "spirit", "split", "spoil", "sponsor", "spoon", "sport", "spot", "spray", "spread", "spring",
    "spy", "square", "squeeze", "squirrel", "stable", "stadium", "staff", "stage", "stairs", "stamp",
    "stand", "start", "state", "stay", "steak", "steel", "stem", "step", "stereo", "stick",
    "still", "sting", "stock", "stomach", "stone", "stool", "story", "stove", "strategy", "street",
    "strike", "strong", "struggle", "student", "stuff", "stumble", "style", "subject", "submit", "subway",
    "success", "such", "sudden", "suffer", "sugar", "suggest", "suit", "summer", "sun", "sunny",
    "sunset", "super", "supply", "supreme", "sure", "surface", "surge", "surprise", "surround", "survey",
    "suspect", "sustain", "swallow", "swamp", "swap", "swarm", "swear", "sweet", "swift", "swim",
    "swing", "switch", "sword", "symbol", "symptom", "syrup", "system", "table", "tackle", "tag",
    "tail", "talent", "talk", "tank", "tape", "target", "task", "taste", "tattoo", "taxi",
    "teach", "team", "tell", "ten", "tenant", "tennis", "tent", "term", "test", "text",
    "thank", "that", "theme", "then", "theory", "there", "they", "thing", "this", "thought",
    "three", "thrive", "throw", "thumb", "thunder", "ticket", "tide", "tiger", "tilt", "timber",
    "time", "tiny", "tip", "tired", "tissue", "title", "toast", "tobacco", "today", "toddler",
    "toe", "together", "toilet", "token", "tomato", "tomorrow", "tone", "tongue", "tonight", "tool",
    "tooth", "top", "topic", "topple", "torch", "tornado", "tortoise", "toss", "total", "tourist",
    "toward", "tower", "town", "toy", "track", "trade", "traffic", "tragic", "train", "transfer",
    "trap", "trash", "travel", "tray", "treat", "tree", "trend", "trial", "tribe", "trick",
    "trigger", "trim", "trip", "trophy", "trouble", "truck", "true", "truly", "trumpet", "trust",
    "truth", "try", "tube", "tuition", "tumble", "tuna", "tunnel", "turkey", "turn", "turtle",
    "twelve", "twenty", "twice", "twin", "twist", "two", "type", "typical", "ugly", "umbrella",
    "unable", "unaware", "uncle", "uncover", "under", "undo", "unfair", "unfold", "unhappy", "uniform",
    "unique", "unit", "universe", "unknown", "unlock", "until", "unusual", "unveil", "update", "upgrade",
    "uphold", "upon", "upper", "upset", "urban", "urge", "usage", "use", "used", "useful",
    "useless", "usual", "utility", "vacant", "vacuum", "vague", "valid", "valley", "valve", "van",
    "vanish", "vapor", "various", "vast", "vault", "vehicle", "velvet", "vendor", "venture", "venue",
    "verb", "verify", "version", "very", "vessel", "veteran", "viable", "vibrant", "vicious", "victory",
    "video", "view", "village", "vintage", "violin", "virtual", "virus", "visa", "visit", "visual",
    "vital", "vivid", "vocal", "voice", "void", "volcano", "volume", "vote", "voyage", "wage",
    "wagon", "wait", "walk", "wall", "walnut", "want", "warfare", "warm", "warrior", "wash",
    "wasp", "waste", "water", "wave", "way", "wealth", "weapon", "wear", "weasel", "weather",
    "web", "wedding", "weekend", "weird", "welcome", "west", "wet", "whale", "what", "wheat",
    "wheel", "when", "where", "whip", "whisper", "wide", "width", "wife", "wild", "will",
    "win", "window", "wine", "wing", "wink", "winner", "winter", "wire", "wisdom", "wise",
    "wish", "witness", "wolf", "woman", "wonder", "wood", "wool", "word", "work", "world",
    "worry", "worth", "wrap", "wreck", "wrestle", "wrist", "write", "wrong", "yard", "year",
    "yellow", "you", "young", "youth", "zebra", "zero", "zone", "zoo"
]

BIP39_OFFICIAL_SHA256 = "187db04a869dd9bc7be80d21a86497d692c0db6abd3aa8cb6be5d618ff757fae"


def verify_against_bip39_official(verbose=True):
    """Comprueba la lista embebida y la lista efectiva de mnemonic, offline."""
    if len(BIP39_OFFICIAL_WORDLIST) != 2048:
        print("ERROR: la wordlist embebida no contiene 2048 palabras.")
        return False

    official_hash = hashlib.sha256(
        "\n".join(BIP39_OFFICIAL_WORDLIST).encode("utf-8")
    ).hexdigest()

    if official_hash != BIP39_OFFICIAL_SHA256:
        print("ERROR: el hash de la wordlist embebida no coincide.")
        return False

    effective_wordlist = list(Mnemonic("english").wordlist)

    if effective_wordlist != list(BIP39_OFFICIAL_WORDLIST):
        print(
            "ERROR: la wordlist usada por mnemonic no coincide "
            "con la lista embebida esperada."
        )
        return False

    if verbose:
        print(
            "Wordlist BIP39 embebida: hash local verificado (2048 palabras)."
        )
        print(
            "Wordlist efectiva de mnemonic: contenido y orden verificados."
        )
    return True


VALID_ENTROPY_BITS = {128, 160, 192, 224, 256}
VALID_WORD_COUNTS = {12, 15, 18, 21, 24}
DEFAULT_VECTORS_FILE = str(
    pathlib.Path(__file__).resolve().parent / "test" / "vectors.json"
)
GAP_LIMIT = 10

DEFAULT_OUTPUT_PATH = "output/bip39_seed_report.json"

ENCRYPTED_REPORT_FORMAT = "bip39-seed-report-encrypted"
ENCRYPTED_REPORT_VERSION = 1
ENCRYPTED_REPORT_CIPHER = "AES-256-GCM"
ENCRYPTED_REPORT_KDF = "scrypt"

SCRYPT_N = 2**18
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32
SCRYPT_SALT_BYTES = 16
AES_GCM_NONCE_BYTES = 12
SCRYPT_MAXMEM = 512 * 1024 * 1024

def normalize_text(text):
    return unicodedata.normalize("NFKD", text)


def bytes_to_binary(data):
    return "".join(f"{byte:08b}" for byte in data)


def validate_entropy_length(bit_len):
    if bit_len not in VALID_ENTROPY_BITS:
        raise ValueError("La entropía debe ser 128, 160, 192, 224 o 256 bits.")


def entropy_checksum_bits(entropy):
    checksum_len = (len(entropy) * 8) // 32
    digest_bits = bytes_to_binary(hashlib.sha256(entropy).digest())
    return digest_bits[:checksum_len]


def binary_to_bytes(binary_str):
    clean = binary_str.strip().replace(" ", "")
    if not clean:
        raise ValueError("La entropía binaria está vacía.")
    if any(ch not in "01" for ch in clean):
        raise ValueError("La entropía binaria solo puede contener 0 y 1.")
    validate_entropy_length(len(clean))
    return int(clean, 2).to_bytes(len(clean) // 8, "big")


def hex_to_bytes(hex_str):
    clean = hex_str.strip().replace(" ", "").lower()
    if not clean:
        raise ValueError("La entropía hexadecimal está vacía.")
    if clean.startswith("0x"):
        clean = clean[2:]
    if len(clean) % 2 != 0:
        raise ValueError("La entropía hexadecimal debe tener longitud par.")
    entropy = bytes.fromhex(clean)
    validate_entropy_length(len(entropy) * 8)
    return entropy


def generate_entropy(words):
    if words not in VALID_WORD_COUNTS:
        raise ValueError("BIP39 solo admite 12, 15, 18, 21 o 24 palabras.")
    return os.urandom({12: 16, 15: 20, 18: 24, 21: 28, 24: 32}[words])

def parse_entropy_timeout(value):
    try:
        timeout = float(value)

    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError(
            "El timeout debe ser numerico."
        ) from None

    if (
        not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise argparse.ArgumentTypeError(
            "El timeout debe ser positivo y finito."
        )

    return timeout


def generate_automatic_entropy(args):
    try:
        from entropy_cli_support import (
            generate_for_report,
        )
    except ImportError:
        raise RuntimeError(
            "Faltan modulos de la generacion de entropy; "
            "operacion detenida."
        ) from None

    entropy, metadata = generate_for_report(
        args.words,
        mode=getattr(
            args,
            "entropy_mode",
            "current",
        ),
        timeout_seconds=getattr(
            args,
            "entropy_timeout",
            10.0,
        ),
        current_generator=generate_entropy,
    )

    args._entropy_generation_metadata = metadata

    return entropy


def entropy_generation_lines(data):
    info = data.get("entropy_generation")

    if not info:
        return []

    from entropy_cli_support import (
        format_generation_metadata,
    )

    return format_generation_metadata(info)


def entropy_to_mnemonic(entropy):
    return Mnemonic("english").to_mnemonic(entropy)


def validate_mnemonic_text(mnemonic):
    # Canonicaliza espacios, tabuladores y saltos de línea: mnemonic.check() separa por un
    # único espacio y rechazaría una mnemonic correcta con separadores irregulares.
    phrase = " ".join(normalize_text(mnemonic).split())
    words = phrase.split()
    if len(words) not in VALID_WORD_COUNTS:
        raise ValueError("La mnemonic debe tener 12, 15, 18, 21 o 24 palabras.")
    mnemo = Mnemonic("english")
    if not mnemo.check(phrase):
        raise ValueError("La mnemonic no es válida o su checksum no coincide.")
    return phrase


def mnemonic_to_entropy(mnemonic):
    phrase = validate_mnemonic_text(mnemonic)
    mnemo = Mnemonic("english")
    words = phrase.split()
    indexes = [mnemo.wordlist.index(word) for word in words]
    bits = "".join(f"{idx:011b}" for idx in indexes)
    entropy_bits = {12: 128, 15: 160, 18: 192, 21: 224, 24: 256}[len(words)]
    checksum_bits = entropy_bits // 32
    entropy_bin = bits[:entropy_bits]
    embedded_checksum = bits[entropy_bits:entropy_bits + checksum_bits]
    entropy = int(entropy_bin, 2).to_bytes(entropy_bits // 8, "big")
    expected_checksum = entropy_checksum_bits(entropy)
    return {
        "entropy": entropy,
        "entropy_bin": entropy_bin,
        "entropy_hex": entropy.hex(),
        "embedded_checksum": embedded_checksum,
        "expected_checksum": expected_checksum,
        "checksum_valid": embedded_checksum == expected_checksum,
    }


def mnemonic_seed(mnemonic, passphrase=""):
    return Bip39SeedGenerator(normalize_text(mnemonic)).Generate(normalize_text(passphrase))


def bip32_master_key(seed):
    I = hmac.new(key=b"Bitcoin seed", msg=seed, digestmod=hashlib.sha512).digest()
    return I[:32].hex(), I[32:].hex()


def bip32_network_parameters(network):
    if network == "mainnet":
        return {
            "versions": Bip32KeyNetVersions(bytes.fromhex("0488b21e"), bytes.fromhex("0488ade4")),
            "p2pkh": b"\x00",
            "wif": b"\x80",
        }
    if network == "testnet":
        return {
            "versions": Bip32KeyNetVersions(bytes.fromhex("043587cf"), bytes.fromhex("04358394")),
            "p2pkh": b"\x6f",
            "wif": b"\xef",
        }
    raise ValueError("La red debe ser mainnet o testnet.")


def bip32_root_node(seed, network):
    parameters = bip32_network_parameters(network)
    return Bip32Slip10Secp256k1.FromSeed(seed, key_net_ver=parameters["versions"])


def build_bip32_extended_keys(seed, network):
    root = bip32_root_node(seed, network)
    account = root.DerivePath("m/0'")
    return {
        name: {
            "path": path,
            "network": network,
            "extended_private_key": node.PrivateKey().ToExtended(),
            "extended_public_key": node.PublicKey().ToExtended(),
        }
        for name, path, node in (
            ("root", "m", root),
            ("legacy_account", "m/0'", account),
        )
    }



_RIPEMD160_R1 = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15,
                 7, 4, 13, 1, 10, 6, 15, 3, 12, 0, 9, 5, 2, 14, 11, 8,
                 3, 10, 14, 4, 9, 15, 8, 1, 2, 7, 0, 6, 13, 11, 5, 12,
                 1, 9, 11, 10, 0, 8, 12, 4, 13, 3, 7, 15, 14, 5, 6, 2,
                 4, 0, 5, 9, 7, 12, 2, 10, 14, 1, 3, 8, 11, 6, 15, 13)
_RIPEMD160_R2 = (5, 14, 7, 0, 9, 2, 11, 4, 13, 6, 15, 8, 1, 10, 3, 12,
                 6, 11, 3, 7, 0, 13, 5, 10, 14, 15, 8, 12, 4, 9, 1, 2,
                 15, 5, 1, 3, 7, 14, 6, 9, 11, 8, 12, 2, 10, 0, 4, 13,
                 8, 6, 4, 1, 3, 11, 15, 0, 5, 12, 2, 13, 9, 7, 10, 14,
                 12, 15, 10, 4, 1, 5, 8, 7, 6, 2, 13, 14, 0, 3, 9, 11)
_RIPEMD160_S1 = (11, 14, 15, 12, 5, 8, 7, 9, 11, 13, 14, 15, 6, 7, 9, 8,
                 7, 6, 8, 13, 11, 9, 7, 15, 7, 12, 15, 9, 11, 7, 13, 12,
                 11, 13, 6, 7, 14, 9, 13, 15, 14, 8, 13, 6, 5, 12, 7, 5,
                 11, 12, 14, 15, 14, 15, 9, 8, 9, 14, 5, 6, 8, 6, 5, 12,
                 9, 15, 5, 11, 6, 8, 13, 12, 5, 12, 13, 14, 11, 8, 5, 6)
_RIPEMD160_S2 = (8, 9, 9, 11, 13, 15, 15, 5, 7, 7, 8, 11, 14, 14, 12, 6,
                 9, 13, 15, 7, 12, 8, 9, 11, 7, 7, 12, 7, 6, 15, 13, 11,
                 9, 7, 15, 11, 8, 6, 6, 14, 12, 13, 5, 14, 13, 13, 7, 5,
                 15, 5, 8, 11, 14, 14, 6, 14, 6, 9, 12, 9, 12, 5, 15, 8,
                 8, 5, 12, 9, 12, 5, 14, 6, 8, 13, 6, 5, 15, 13, 11, 11)
_RIPEMD160_K1 = (0x00000000, 0x5A827999, 0x6ED9EBA1, 0x8F1BBCDC, 0xA953FD4E)
_RIPEMD160_K2 = (0x50A28BE6, 0x5C4DD124, 0x6D703EF3, 0x7A6D76E9, 0x00000000)


def _ripemd160_pure(data):
    """RIPEMD-160 en Python puro, para equipos cuya OpenSSL no ofrece ese algoritmo."""
    def rol(value, amount):
        return ((value << amount) | (value >> (32 - amount))) & 0xFFFFFFFF

    def mix(round_index, x, y, z):
        if round_index == 0:
            return x ^ y ^ z
        if round_index == 1:
            return (x & y) | (~x & 0xFFFFFFFF & z)
        if round_index == 2:
            return (x | (~y & 0xFFFFFFFF)) ^ z
        if round_index == 3:
            return (x & z) | (y & (~z & 0xFFFFFFFF))
        return x ^ (y | (~z & 0xFFFFFFFF))

    message = bytes(data) + b"\x80"
    message += b"\x00" * ((56 - len(message)) % 64) + (len(data) * 8).to_bytes(8, "little")
    state = [0x67452301, 0xEFCDAB89, 0x98BADCFE, 0x10325476, 0xC3D2E1F0]
    for offset in range(0, len(message), 64):
        words = [int.from_bytes(message[offset + 4 * i:offset + 4 * i + 4], "little") for i in range(16)]
        a1, b1, c1, d1, e1 = state
        a2, b2, c2, d2, e2 = state
        for step in range(80):
            group = step // 16
            t = (a1 + mix(group, b1, c1, d1) + words[_RIPEMD160_R1[step]] + _RIPEMD160_K1[group]) & 0xFFFFFFFF
            t = (rol(t, _RIPEMD160_S1[step]) + e1) & 0xFFFFFFFF
            a1, e1, d1, c1, b1 = e1, d1, rol(c1, 10), b1, t
            t = (a2 + mix(4 - group, b2, c2, d2) + words[_RIPEMD160_R2[step]] + _RIPEMD160_K2[group]) & 0xFFFFFFFF
            t = (rol(t, _RIPEMD160_S2[step]) + e2) & 0xFFFFFFFF
            a2, e2, d2, c2, b2 = e2, d2, rol(c2, 10), b2, t
        t = (state[1] + c1 + d2) & 0xFFFFFFFF
        state[1] = (state[2] + d1 + e2) & 0xFFFFFFFF
        state[2] = (state[3] + e1 + a2) & 0xFFFFFFFF
        state[3] = (state[4] + a1 + b2) & 0xFFFFFFFF
        state[4] = (state[0] + b1 + c2) & 0xFFFFFFFF
        state[0] = t
    return b"".join(value.to_bytes(4, "little") for value in state)


def _hash160(data):
    digest = hashlib.sha256(data).digest()
    try:
        return hashlib.new("ripemd160", digest).digest()
    except (ValueError, TypeError):
        return _ripemd160_pure(digest)


def key_fingerprint(public_key):
    """Huella BIP32 (4 bytes en hexadecimal) de una clave publica comprimida de 33 bytes."""
    if type(public_key) is not bytes or len(public_key) != 33 or public_key[0] not in (2, 3):
        raise ValueError("Se esperaba una clave publica comprimida de 33 bytes.")
    return _hash160(public_key)[:4].hex()


def _is_hd_path(path):
    parts = path.split("/")
    if parts[0] != "m" or len(parts) < 2:
        return False
    for part in parts[1:]:
        body = part[:-1] if part.endswith("'") else part
        if not body.isascii() or not body.isdigit():
            return False
    return True


def derive_fingerprints(root, derivations):
    """Huella maestra y huellas de cuenta de las secciones del reporte (informacion publica, pero correlacionable)."""
    master = key_fingerprint(root.PublicKey().RawCompressed().ToBytes())
    accounts = {}
    for name, item in derivations.items():
        template = item.get("path_template") if type(item) is dict else None
        if type(template) is not str or not template.endswith("/0/i"):
            continue
        path = template[:-4]
        if not _is_hd_path(path):
            continue
        account = root.DerivePath(path[2:])
        accounts[name] = {
            "path": path,
            "origin": "[" + master + "/" + path[2:] + "]",
            "fingerprint": key_fingerprint(account.PublicKey().RawCompressed().ToBytes()),
        }
    return {"master": master, "accounts": accounts}


def extended_key_fingerprints(key_text, network, result):
    """Huellas de una clave extendida importada: solo si es una clave privada maestra (profundidad 0)."""
    if result.get("mode") != "master":
        return None
    info = parse_extended_key(key_text, network)
    return derive_fingerprints(_extended_key_node(key_text, info), result["sections"])


def _insert_after_key(data, after, key, value):
    """Copia de data con key justo despues de after; el orden de las claves es el orden del JSON del reporte."""
    if after not in data or key in data:
        raise ValueError("Clave de referencia ausente o clave ya presente.")
    result = {}
    for name, current in data.items():
        result[name] = current
        if name == after:
            result[key] = value
    return result


def fingerprint_summary_suffix(data):
    fingerprints = data.get("fingerprints")
    return " · Huella maestra: " + fingerprints["master"] if fingerprints else ""


def fingerprint_report_lines(data):
    fingerprints = data.get("fingerprints")
    if not fingerprints:
        return []
    lines = [f"Master fingerprint: {fingerprints['master']}"]
    lines.extend(
        f"Account origin    : {name} {item['origin']} huella {item['fingerprint']}"
        for name, item in fingerprints["accounts"].items()
    )
    return lines


def derive_addresses_bip32_legacy(seed, network, gap_limit=GAP_LIMIT):
    if type(gap_limit) is not int or gap_limit <= 0:
        raise ValueError("La cantidad de direcciones debe ser un entero positivo.")
    parameters = bip32_network_parameters(network)
    account = bip32_root_node(seed, network).DerivePath("m/0'")
    chains = {}
    for chain in (0, 1):
        chain_node = account.DerivePath(str(chain))
        addresses = []
        for index in range(gap_limit):
            node = chain_node.DerivePath(str(index))
            addresses.append({
                "index": index,
                "path": f"m/0'/{chain}/{index}",
                "address": P2PKHAddrEncoder.EncodeKey(
                    node.PublicKey().RawCompressed().ToBytes(), net_ver=parameters["p2pkh"]),
                "private_key_wif": WifEncoder.Encode(
                    node.PrivateKey().Raw().ToBytes(), net_ver=parameters["wif"]),
                "public_key_hex": node.PublicKey().RawCompressed().ToHex(),
            })
        chains[chain] = addresses
    return {
        "path_template": "m/0'/0/i",
        "change_path_template": "m/0'/1/i",
        "xpub": account.PublicKey().ToExtended(),
        "addresses": chains[0],
        "change_addresses": chains[1],
        "address_type": "P2PKH",
    }


BITCOIN_CORE_LEGACY_PROFILE = "BITCOIN_CORE_LEGACY"
SILENT_PAYMENTS_PROFILE = "SILENT_PAYMENTS"
OPTIONAL_PROFILES = (BITCOIN_CORE_LEGACY_PROFILE, SILENT_PAYMENTS_PROFILE)
SECP256K1_ORDER = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
BITCOIN_CORE_ENCODING = {
    "mainnet": {"p2sh": b"\x05", "hrp": "bc"},
    "testnet": {"p2sh": b"\xc4", "hrp": "tb"},
}


def bitcoin_core_hdseed_wif(seed, network):
    """WIF que Bitcoin Core espera en sethdseed; solo existe con una seed de 32 bytes."""
    parameters = bip32_network_parameters(network)
    if len(seed) != 32:
        return None
    value = int.from_bytes(seed, "big")
    if not 0 < value < SECP256K1_ORDER:
        return None
    return WifEncoder.Encode(bytes(seed), net_ver=parameters["wif"])


def derive_addresses_bitcoin_core_legacy(seed, network, gap_limit=GAP_LIMIT):
    """Keypath fijo de las billeteras HD no descriptor de Bitcoin Core: m/0'/0'/k' y m/0'/1'/k'."""
    if type(gap_limit) is not int or gap_limit <= 0:
        raise ValueError("La cantidad de direcciones debe ser un entero positivo.")
    parameters = bip32_network_parameters(network)
    encoding = BITCOIN_CORE_ENCODING[network]
    account = bip32_root_node(seed, network).DerivePath("m/0'")
    chains = {}
    for chain in (0, 1):
        chain_node = account.DerivePath(f"{chain}'")
        addresses = []
        for index in range(gap_limit):
            node = chain_node.DerivePath(f"{index}'")
            public = node.PublicKey().RawCompressed().ToBytes()
            addresses.append({
                "index": index,
                "path": f"m/0'/{chain}'/{index}'",
                "address": P2PKHAddrEncoder.EncodeKey(public, net_ver=parameters["p2pkh"]),
                "address_p2sh_p2wpkh": P2SHAddrEncoder.EncodeKey(public, net_ver=encoding["p2sh"]),
                "address_p2wpkh": P2WPKHAddrEncoder.EncodeKey(public, hrp=encoding["hrp"]),
                "private_key_wif": WifEncoder.Encode(
                    node.PrivateKey().Raw().ToBytes(), net_ver=parameters["wif"]),
                "public_key_hex": node.PublicKey().RawCompressed().ToHex(),
            })
        chains[chain] = addresses
    return {
        "description": "Billetera HD no descriptor de Bitcoin Core (perfil opcional)",
        "path_template": "m/0'/0'/i'",
        "change_path_template": "m/0'/1'/i'",
        "address_type": "P2PKH",
        "alternate_address_types": ["P2SH-P2WPKH", "P2WPKH"],
        "addresses": chains[0],
        "change_addresses": chains[1],
        "hdseed_wif": bitcoin_core_hdseed_wif(seed, network),
        "notes": [
            "Keypath fijo de Bitcoin Core para billeteras no descriptor: todos los niveles endurecidos.",
            "Core deriva este árbol de una semilla de 32 bytes (clave hdseed); con una seed BIP39 de 64 bytes el árbol no coincide con el de una billetera creada por Core.",
            "Las tres codificaciones comparten la misma clave; el tipo que muestra Core depende de su opción de tipo de dirección.",
            "El inspector vuelve a derivar este perfil y lo compara con el reporte (opción 1); no es una verificación independiente.",
        ],
    }


def derive_optional_profiles(seed, network, profiles):
    unknown = [profile for profile in profiles if profile not in OPTIONAL_PROFILES]
    if unknown:
        raise ValueError("Perfil opcional no admitido.")
    result = {}
    for profile in profiles:
        if profile == BITCOIN_CORE_LEGACY_PROFILE:
            result[profile] = derive_addresses_bitcoin_core_legacy(seed, network, GAP_LIMIT)
        elif profile == SILENT_PAYMENTS_PROFILE:
            result[profile] = derive_silent_payment_profile(bip32_root_node(seed, network), network)
        else:
            raise RuntimeError(f"Error interno: perfil opcional sin implementacion: {profile!r}")
    return result


def _requested_profiles(args):
    profiles = ()
    if getattr(args, "bitcoin_core_legacy", False) is True:
        profiles += (BITCOIN_CORE_LEGACY_PROFILE,)
    if getattr(args, "silent_payments", False) is True:
        profiles += (SILENT_PAYMENTS_PROFILE,)
    return profiles


def optional_profile_summary_lines(data):
    lines = []
    for name, item in data.get("optional_profiles", {}).items():
        if name == SILENT_PAYMENTS_PROFILE:
            lines.extend(_silent_payment_profile_summary_lines(name, item))
            continue
        lines.extend([
            "",
            f"[{name} · {item['address_type']}] (perfil opcional)",
            f"  Ruta:      {item['path_template']}",
            f"  Dirección: {item['addresses'][0]['address']}",
        ])
    return lines


def optional_profile_report_lines(data, terminal_mode, hide_sensitive):
    lines = []
    for name, item in data.get("optional_profiles", {}).items():
        if name == SILENT_PAYMENTS_PROFILE:
            lines.extend(_silent_payment_profile_report_lines(name, item, terminal_mode, hide_sensitive))
            lines.append("----------------------------------------")
            continue
        lines.extend([
            f"[{name}] ({item['address_type']}) — perfil opcional",
            f"Path template    : {item['path_template']}",
        ])
        if terminal_mode:
            first = item["addresses"][0]
            lines.append(f"Address (0)      : {first['address']}")
            if hide_sensitive:
                lines.append("Private key WIF   : [OCULTO - ver archivo desencriptado]")
                lines.append("Public key hex    : [OCULTO - ver archivo desencriptado]")
            else:
                lines.append(f"Private key WIF   : {first['private_key_wif']}")
                lines.append(f"Public key hex    : {first['public_key_hex']}")
        else:
            lines.append(f"GAP — Direcciones derivadas por cadena: {data.get('gap_limit', GAP_LIMIT)}")
            for label, addresses_key, template_key in (
                ("Recepción", "addresses", "path_template"),
                ("Cambio", "change_addresses", "change_path_template"),
            ):
                lines.extend([f"Cadena           : {label}", f"Ruta de cadena   : {item[template_key]}"])
                for addr_info in item[addresses_key]:
                    lines.extend([
                        f"Index            : {addr_info['index']}",
                        f"Path             : {addr_info['path']}",
                        f"Address          : {addr_info['address']}",
                        f"Address P2SH-P2WPKH : {addr_info['address_p2sh_p2wpkh']}",
                        f"Address P2WPKH   : {addr_info['address_p2wpkh']}",
                        f"Private key WIF   : {addr_info['private_key_wif']}",
                        f"Public key hex    : {addr_info['public_key_hex']}",
                    ])
            if item.get("hdseed_wif"):
                lines.append(f"Core sethdseed WIF : {item['hdseed_wif']}")
            lines.extend("Nota             : " + note for note in item["notes"])
        lines.append("----------------------------------------")
    return lines


# ---------------------------------------------------------------------------
# Pagos silenciosos (BIP-352), etapa 6A: receptor offline. Solo funciones, sin menu,
# CLI, reporte ni inspector (llegan en la 6B). Deriva las claves de gasto y de
# escaneo desde la raiz BIP32 y codifica la direccion de version 0 sin etiquetas.
# No escanea transacciones, no gasta pagos y no consulta la red.
# ---------------------------------------------------------------------------
SILENT_PAYMENT_PURPOSE = 352
SILENT_PAYMENT_VERSION = 0
SILENT_PAYMENT_HRP = {"mainnet": "sp", "testnet": "tsp"}
SILENT_PAYMENT_MAX_ADDRESS_CHARS = 1023
SILENT_PAYMENT_ACCOUNT_LIMIT = 0x80000000
BECH32_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
BECH32M_CONSTANT = 0x2BC830A3


def _bech32_polymod(values):
    generator = (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)
    check = 1
    for value in values:
        top = check >> 25
        check = (check & 0x1FFFFFF) << 5 ^ value
        for bit in range(5):
            if (top >> bit) & 1:
                check ^= generator[bit]
    return check


def _bech32_hrp_expand(hrp):
    return [ord(ch) >> 5 for ch in hrp] + [0] + [ord(ch) & 31 for ch in hrp]


def _convert_bits(data, from_bits, to_bits, pad):
    """Reagrupa bits (BIP-173); rechaza valores fuera de rango y relleno no nulo."""
    accumulator = bits = 0
    result = []
    maximum = (1 << to_bits) - 1
    for value in data:
        if type(value) is not int or not 0 <= value < (1 << from_bits):
            raise ValueError("Valor fuera de rango.")
        accumulator = ((accumulator << from_bits) | value) & 0xFFFFFFF
        bits += from_bits
        while bits >= to_bits:
            bits -= to_bits
            result.append((accumulator >> bits) & maximum)
    if pad:
        if bits:
            result.append((accumulator << (to_bits - bits)) & maximum)
    elif bits >= from_bits or (accumulator << (to_bits - bits)) & maximum:
        raise ValueError("Relleno no valido.")
    return result


def bech32m_encode(hrp, data, max_length=SILENT_PAYMENT_MAX_ADDRESS_CHARS):
    """Codifica Bech32m (BIP-350). El limite de 90 caracteres no aplica a BIP-352."""
    if (type(hrp) is not str or not 1 <= len(hrp) <= 83
            or any(not 33 <= ord(ch) <= 126 for ch in hrp) or hrp != hrp.lower()):
        raise ValueError("HRP no admitido.")
    if any(type(value) is not int or not 0 <= value < 32 for value in data):
        raise ValueError("Valores de 5 bits no admitidos.")
    mod = _bech32_polymod(_bech32_hrp_expand(hrp) + list(data) + [0] * 6) ^ BECH32M_CONSTANT
    checksum = [(mod >> 5 * (5 - index)) & 31 for index in range(6)]
    text = hrp + "1" + "".join(BECH32_CHARSET[value] for value in list(data) + checksum)
    if len(text) > max_length:
        raise ValueError("Cadena demasiado larga.")
    return text


def bech32m_decode(text, max_length=SILENT_PAYMENT_MAX_ADDRESS_CHARS):
    """Devuelve (hrp, datos de 5 bits). Rechaza Bech32 clasico y cualquier checksum erroneo."""
    if type(text) is not str or len(text) > max_length:
        raise ValueError("Cadena no admitida.")
    if any(not 33 <= ord(ch) <= 126 for ch in text):
        raise ValueError("Caracter fuera de rango.")
    if text != text.lower() and text != text.upper():
        raise ValueError("Mayusculas y minusculas mezcladas.")
    text = text.lower()
    position = text.rfind("1")
    if position < 1 or position + 7 > len(text):
        raise ValueError("Separador o checksum ausentes.")
    hrp = text[:position]
    if len(hrp) > 83:
        raise ValueError("HRP demasiado largo.")
    try:
        data = [BECH32_CHARSET.index(ch) for ch in text[position + 1:]]
    except ValueError:
        raise ValueError("Caracter de datos no admitido.") from None
    if _bech32_polymod(_bech32_hrp_expand(hrp) + data) != BECH32M_CONSTANT:
        raise ValueError("Checksum Bech32m incorrecto.")
    return hrp, data[:-6]


def _silent_payment_public_key(value, label):
    if type(value) is not bytes or len(value) != 33 or value[0] not in (2, 3):
        raise ValueError(f"{label}: se esperaba una clave publica comprimida de 33 bytes.")
    return value


def silent_payment_address(scan_public_key, spend_public_key, network):
    """Direccion BIP-352 version 0 sin etiqueta: Bech32m de q + (B_scan || B_spend)."""
    if network not in SILENT_PAYMENT_HRP:
        raise ValueError("La red debe ser mainnet o testnet.")
    payload = (_silent_payment_public_key(scan_public_key, "Clave de escaneo")
               + _silent_payment_public_key(spend_public_key, "Clave de gasto"))
    data = [SILENT_PAYMENT_VERSION] + _convert_bits(payload, 8, 5, True)
    return bech32m_encode(SILENT_PAYMENT_HRP[network], data)


def silent_payment_decode(address):
    """Devuelve (red, version, clave de escaneo, clave de gasto); solo version 0."""
    hrp, data = bech32m_decode(address)
    networks = {value: key for key, value in SILENT_PAYMENT_HRP.items()}
    if hrp not in networks or not data or data[0] != SILENT_PAYMENT_VERSION:
        raise ValueError("Direccion de pagos silenciosos no admitida.")
    payload = bytes(_convert_bits(data[1:], 5, 8, False))
    if len(payload) != 66:
        raise ValueError("La carga util debe tener 66 bytes.")
    scan = _silent_payment_public_key(payload[:33], "Clave de escaneo")
    spend = _silent_payment_public_key(payload[33:], "Clave de gasto")
    return networks[hrp], SILENT_PAYMENT_VERSION, scan, spend


SILENT_PAYMENT_SCAN_HRP = {"mainnet": "spscan", "testnet": "tspscan"}


def silent_payment_scan_key(scan_private_key, spend_public_key, network):
    """Clave de escaneo exportable (spscan/tspscan): version 0, clave privada de escaneo y clave publica de gasto."""
    if network not in SILENT_PAYMENT_SCAN_HRP:
        raise ValueError("La red debe ser mainnet o testnet.")
    if type(scan_private_key) is not bytes or len(scan_private_key) != 32:
        raise ValueError("La clave privada de escaneo debe tener 32 bytes.")
    payload = scan_private_key + _silent_payment_public_key(spend_public_key, "Clave de gasto")
    data = [SILENT_PAYMENT_VERSION] + _convert_bits(payload, 8, 5, True)
    return bech32m_encode(SILENT_PAYMENT_SCAN_HRP[network], data)


def derive_silent_payment_keys(seed, network, account=0):
    """Claves de escaneo y gasto de BIP-352 desde una seed BIP32 (envoltorio de la version con raiz)."""
    return derive_silent_payment_keys_from_root(bip32_root_node(seed, network), network, account)


BIP85_PURPOSE = 83696968
BIP85_INDEX_LIMIT = 2 ** 31
BIP85_HMAC_KEY = b"bip-entropy-from-k"
BIP85_APPLICATION_WIF = 2
BIP85_APPLICATION_MNEMONIC = 39
BIP85_APPLICATION_XPRV = 32
BIP85_MNEMONIC_ENTROPY_BYTES = {12: 16, 18: 24, 24: 32}
BIP85_XPRV_VERSIONS = {"mainnet": bytes.fromhex("0488ade4"), "testnet": bytes.fromhex("04358394")}


def bip85_path(application, parameters, index):
    """Ruta endurecida de BIP-85: m/83696968'/aplicacion'/parametros'/indice'."""
    numbers = (application, *parameters, index)
    for number in numbers:
        if type(number) is not int or not 0 <= number < BIP85_INDEX_LIMIT:
            raise ValueError("Cada nivel de la ruta BIP-85 debe ser un entero entre 0 y 2147483647.")
    return f"m/{BIP85_PURPOSE}'/" + "/".join(f"{number}'" for number in numbers)


def bip85_entropy(root, path):
    """Clave derivada (32 bytes) y entropia de 64 bytes de una ruta BIP-85 desde un nodo raiz BIP32."""
    if not hasattr(root, "DerivePath"):
        raise ValueError("Se esperaba un nodo raiz BIP32.")
    key = root.DerivePath(path).PrivateKey().Raw().ToBytes()
    return key, hmac.new(BIP85_HMAC_KEY, key, hashlib.sha512).digest()


def _bip85_secret(candidate):
    """32 bytes validos como exponente secreto de secp256k1; si no, el indice no sirve."""
    if not 0 < int.from_bytes(candidate, "big") < SECP256K1_ORDER:
        raise ValueError("BIP-85 produjo una clave invalida para este indice; usa otro indice.")
    return candidate


def bip85_mnemonic(root, words, index=0):
    """Mnemonic BIP39 inglesa hija (aplicacion 39'; 12, 18 o 24 palabras) de una raiz BIP32."""
    if type(words) is not int or words not in BIP85_MNEMONIC_ENTROPY_BYTES:
        raise ValueError("BIP-85 admite 12, 18 o 24 palabras.")
    path = bip85_path(BIP85_APPLICATION_MNEMONIC, (0, words), index)
    _, entropy = bip85_entropy(root, path)
    child = entropy[:BIP85_MNEMONIC_ENTROPY_BYTES[words]]
    return {
        "application": "bip39", "path": path, "index": index, "language": "english", "words": words,
        "entropy_hex": child.hex(), "mnemonic": entropy_to_mnemonic(child),
    }


def bip85_hd_seed_wif(root, network, index=0):
    """WIF comprimido hijo (aplicacion 2'): los 256 bits mas significativos como exponente secreto."""
    parameters = bip32_network_parameters(network)
    path = bip85_path(BIP85_APPLICATION_WIF, (), index)
    _, entropy = bip85_entropy(root, path)
    secret = _bip85_secret(entropy[:32])
    return {
        "application": "hd-seed-wif", "path": path, "index": index, "network": network,
        "entropy_hex": secret.hex(), "wif": WifEncoder.Encode(secret, net_ver=parameters["wif"]),
    }


def bip85_xprv(root, network, index=0):
    """xprv (tprv en testnet) hija (aplicacion 32'): codigo de cadena en los primeros 32 bytes y clave en los siguientes."""
    if network not in BIP85_XPRV_VERSIONS:
        raise ValueError("La red debe ser mainnet o testnet.")
    path = bip85_path(BIP85_APPLICATION_XPRV, (), index)
    _, entropy = bip85_entropy(root, path)
    chain_code, secret = entropy[:32], _bip85_secret(entropy[32:64])
    payload = BIP85_XPRV_VERSIONS[network] + bytes(9) + chain_code + b"\x00" + secret
    return {
        "application": "xprv", "path": path, "index": index, "network": network,
        "chain_code_hex": chain_code.hex(), "private_key_hex": secret.hex(),
        "xprv": _base58check_encode(payload),
    }


BIP85_MODE = "bip85"
BIP85_CLI_APPLICATIONS = ("bip39", "hd-seed-wif", "xprv")
BIP85_APPLICATION_LABELS = {
    "bip39": "mnemonic BIP39 hija",
    "hd-seed-wif": "seed HD hija en WIF",
    "xprv": "clave extendida privada hija",
}
BIP85_REPORT_NOTES = (
    "Clave hija BIP-85: se derivó de una mnemonic padre que no se guarda en el reporte. El hijo no sustituye un respaldo del padre.",
    "Para regenerar el hijo hacen falta la mnemonic padre, su passphrase (si se usó), la aplicación, sus parámetros y el índice; el reporte registra todo salvo el padre.",
    "Repetir aplicación e índice regenera el mismo secreto; comprometer al padre compromete a todos sus hijos.",
)


def _bip85_index_text(text):
    text = text.strip() if isinstance(text, str) else ""
    if not text or len(text) > 10 or not text.isascii() or not text.isdigit() or int(text) >= BIP85_INDEX_LIMIT:
        return None
    return int(text)


def parse_bip85_index(text):
    value = _bip85_index_text(text)
    if value is None:
        raise argparse.ArgumentTypeError("El índice BIP-85 debe ser un entero entre 0 y 2147483647.")
    return value


BIP85_XPRV_SILENT_PAYMENTS = (
    "--bip85 xprv no admite --silent-payments: el perfil de pagos silenciosos requiere "
    "una mnemonic o una seed BIP32."
)


def validate_bip85_arguments(args):
    """Coherencia de --bip85, --bip85-words y --bip85-index con el resto de las opciones."""
    application = getattr(args, "bip85", None)
    words, index = getattr(args, "bip85_words", None), getattr(args, "bip85_index", None)
    if application is None:
        if words is not None or index is not None:
            raise ValueError("--bip85-words y --bip85-index requieren --bip85.")
        return
    if application not in BIP85_CLI_APPLICATIONS:
        raise ValueError("Aplicación BIP-85 no admitida.")
    if words is not None and application != "bip39":
        raise ValueError("--bip85-words solo aplica a --bip85 bip39.")
    others = [
        label for label, present in (
            ("-w/--words", getattr(args, "words", None) is not None),
            ("--entropy-bin", bool(getattr(args, "entropy_bin", ""))),
            ("--entropy-hex", bool(getattr(args, "entropy_hex", ""))),
            ("--mnemonic-incomplete", bool(getattr(args, "mnemonic_incomplete", ""))),
        ) if present
    ]
    if others:
        raise ValueError("--bip85 deriva de una mnemonic existente y no se combina con " + ", ".join(others) + ".")
    if getattr(args, "audit_passphrase", False):
        raise ValueError("--bip85 no admite --audit-passphrase.")
    if getattr(args, "bip85", None) == "xprv" and getattr(args, "silent_payments", False):
        raise ValueError(BIP85_XPRV_SILENT_PAYMENTS)


def _bip85_menu_parameters():
    print("\n" + "-" * 60)
    print("CLAVE HIJA BIP-85")
    print("-" * 60)
    print("Deriva una clave hija de una mnemonic existente (el padre). El padre no se guarda en el reporte.")
    print("Para regenerar el hijo hacen falta el padre, la aplicación, sus parámetros y el índice.")
    print("  [1] Mnemonic BIP39 hija (12, 18 o 24 palabras)")
    print("  [2] Seed HD en WIF (para sethdseed de Bitcoin Core)")
    print("  [3] Clave extendida privada hija (xprv, o tprv en testnet)")
    application, words = None, None
    while application is None:
        choice = timed_input("Aplicación [1-3]: ").strip()
        if choice in ("1", "2", "3"):
            application = BIP85_CLI_APPLICATIONS[int(choice) - 1]
        else:
            print("❌ Opción inválida. Ingresa un número entre 1 y 3.")
    if application == "bip39":
        print("\nPalabras de la mnemonic hija:")
        print("  [1] 12 palabras")
        print("  [2] 18 palabras")
        print("  [3] 24 palabras")
        while words is None:
            choice = timed_input("Opción [1-3]: ").strip()
            if choice in ("1", "2", "3"):
                words = (12, 18, 24)[int(choice) - 1]
            else:
                print("❌ Opción inválida. Ingresa un número entre 1 y 3.")
    index = None
    while index is None:
        answer = timed_input("Índice BIP-85 [0-2147483647, Enter = 0]: ").strip()
        index = 0 if answer == "" else _bip85_index_text(answer)
        if index is None:
            print("❌ Índice inválido. Ingresa un entero entre 0 y 2147483647.")
    return application, words, index


def collect_bip85_selection(args, review):
    """Aplicación, parámetros, índice y mnemonic padre; la passphrase del padre se pide después de la red."""
    application = getattr(args, "bip85", None)
    if application is None:
        application, words, index = _bip85_menu_parameters()
    else:
        words = getattr(args, "bip85_words", None)
        words = (12 if words is None else words) if application == "bip39" else None
        index = getattr(args, "bip85_index", None)
        index = 0 if index is None else index
    if application == "xprv" and getattr(args, "silent_payments", False) is True:
        raise ValueError(BIP85_XPRV_SILENT_PAYMENTS)
    if getattr(args, "mnemonic", ""):
        parent = args.mnemonic
    elif getattr(args, "interactive", False) or review:
        parent = get_reviewable_mnemonic() if review else get_secure_mnemonic()
    else:
        raise ValueError(
            "--bip85 requiere la mnemonic del padre: usa -i o, solo para pruebas con datos ficticios, "
            "--mnemonic con --allow-insecure-cli-secrets."
        )
    return {
        "application": application, "words": words, "index": index,
        "parent_mnemonic": validate_mnemonic_text(parent), "parent_passphrase": "",
    }


def _bip85_parent_passphrase(args, review):
    if args.passphrase:
        return args.passphrase
    print("\nPassphrase de la mnemonic PADRE (opcional). El hijo se genera sin passphrase propia.")
    return get_secure_passphrase(review=True) if review else get_secure_passphrase()


def build_bip85_context(args, selection):
    """Contexto de reporte de una clave hija BIP-85. El padre (mnemonic y passphrase) no se guarda."""
    network = args.network
    application, index = selection["application"], selection["index"]
    seed = mnemonic_seed(selection["parent_mnemonic"], selection["parent_passphrase"])
    root = bip32_root_node(seed, network)
    parent = {
        "fingerprint": key_fingerprint(root.PublicKey().RawCompressed().ToBytes()),
        "input": "mnemonic",
        "passphrase_used": bool(selection["parent_passphrase"]),
    }
    profiles = _requested_profiles(args)
    output = None
    if application == "bip39":
        child = bip85_mnemonic(root, selection["words"], index)
        child_args = argparse.Namespace(**vars(args))
        child_args.words, child_args.entropy_bin, child_args.entropy_hex = None, "", ""
        child_args.mnemonic, child_args.mnemonic_incomplete, child_args.passphrase = child["mnemonic"], "", ""
        child_args.bip85, child_args.audit_passphrase = None, False
        child_args._entropy_generation_metadata = None
        child_args._passphrase_generation = None
        data = build_context(child_args, interactive=False)
        parameters = {"language": child["language"], "words": child["words"]}
    elif application == "hd-seed-wif":
        child = bip85_hd_seed_wif(root, network, index)
        data = build_bip32_direct_context(bytes.fromhex(child["entropy_hex"]), network, profiles)
        parameters = {"entropy_bytes": 32}
        output = {"hd_seed_wif": child["wif"]}
    elif application == "xprv":
        child = bip85_xprv(root, network, index)
        data = build_extended_key_context(child["xprv"], network, profiles)
        parameters = {}
    else:
        raise ValueError("Aplicación BIP-85 no admitida.")
    block = {
        "version": 1, "application": application, "index": index, "path": child["path"],
        "network": network, "parameters": parameters, "parent": parent,
    }
    if output is not None:
        block["output"] = output
    data = _insert_after_key(data, "fingerprints" if "fingerprints" in data else "input_mode", "bip85", block)
    data["report_notices"] = build_report_notices(data)
    return data


def bip85_summary_lines(data):
    block = data.get("bip85")
    if not block:
        return []
    return [
        "",
        "[BIP-85 · clave hija]",
        f"  Aplicación:       {BIP85_APPLICATION_LABELS.get(block['application'], block['application'])}",
        f"  Ruta:             {block['path']}",
        f"  Índice:           {block['index']}",
        f"  Huella del padre: {block['parent']['fingerprint']}",
        "  El padre no se guarda; el valor hijo queda oculto y se consulta en el reporte cifrado.",
    ]


def bip85_report_lines(data, hide_sensitive):
    block = data.get("bip85")
    if not block:
        return []
    lines = [
        "----------------------------------------",
        "CLAVE HIJA BIP-85",
        "----------------------------------------",
        f"Application      : {block['application']}",
        f"Path             : {block['path']}",
        f"Index            : {block['index']}",
        f"Parameters       : {json.dumps(block['parameters'], sort_keys=True)}",
        f"Parent fingerprint: {block['parent']['fingerprint']}",
        f"Parent passphrase: {'used' if block['parent']['passphrase_used'] else 'not used'}",
        "El padre (mnemonic y passphrase) no se guarda en el reporte.",
    ]
    if "output" in block:
        lines.append("HD seed WIF      : " + ("oculta" if hide_sensitive else block["output"]["hd_seed_wif"]))
    return lines


def derive_silent_payment_keys_from_root(root, network, account=0):
    """Claves de escaneo y gasto de BIP-352 (rutas endurecidas) y su direccion sin etiqueta."""
    if not hasattr(root, "DerivePath"):
        raise ValueError("Se esperaba un nodo raiz BIP32.")
    if type(account) is not int or not 0 <= account < SILENT_PAYMENT_ACCOUNT_LIMIT:
        raise ValueError("La cuenta debe ser un entero entre 0 y 2147483647.")
    coin_type = select_network(network)["coin_type"]
    prefix = f"m/{SILENT_PAYMENT_PURPOSE}'/{coin_type}/{account}'"
    scan_path = f"{prefix}/1'/0"
    spend_path = f"{prefix}/0'/0"
    scan = root.DerivePath(scan_path)
    spend = root.DerivePath(spend_path)
    scan_public = scan.PublicKey().RawCompressed().ToBytes()
    spend_public = spend.PublicKey().RawCompressed().ToBytes()
    return {
        "description": "Receptor de pagos silenciosos BIP-352 sin etiquetas (solo derivacion offline)",
        "version": SILENT_PAYMENT_VERSION,
        "network": network,
        "account": account,
        "scan_path": scan_path,
        "spend_path": spend_path,
        "scan_private_key_hex": scan.PrivateKey().Raw().ToBytes().hex(),
        "scan_public_key_hex": scan_public.hex(),
        "spend_private_key_hex": spend.PrivateKey().Raw().ToBytes().hex(),
        "spend_public_key_hex": spend_public.hex(),
        "address": silent_payment_address(scan_public, spend_public, network),
        "notes": [
            "Deriva material receptor offline: no escanea transacciones ni gasta pagos silenciosos.",
            "La clave privada de escaneo permite detectar los pagos recibidos; la de gasto permite gastarlos.",
            "Sin etiquetas: B_m es la clave de gasto sin modificar.",
        ],
    }


def derive_silent_payment_profile(root, network):
    """Perfil opcional SILENT_PAYMENTS: receptor BIP-352 sin etiquetas, cuenta 0, desde una raiz BIP32."""
    keys = derive_silent_payment_keys_from_root(root, network, 0)
    return {
        "description": "Receptor de pagos silenciosos BIP-352 sin etiquetas (perfil opcional)",
        "address_type": "SILENT_PAYMENT_V0",
        "path_template": keys["scan_path"] + " (escaneo) · " + keys["spend_path"] + " (gasto)",
        "account": keys["account"],
        "scan_path": keys["scan_path"],
        "spend_path": keys["spend_path"],
        "address": keys["address"],
        "scan_private_key_hex": keys["scan_private_key_hex"],
        "scan_public_key_hex": keys["scan_public_key_hex"],
        "spend_private_key_hex": keys["spend_private_key_hex"],
        "spend_public_key_hex": keys["spend_public_key_hex"],
        "scan_key_export": silent_payment_scan_key(
            bytes.fromhex(keys["scan_private_key_hex"]), bytes.fromhex(keys["spend_public_key_hex"]), network),
        "notes": list(keys["notes"]) + [
            "Perfil de la cuenta 0; no hay etiquetas ni búsqueda de otras cuentas.",
            "La clave de escaneo exportable (spscan/tspscan) contiene la clave privada de escaneo y la clave pública "
            "de gasto: permite detectar los pagos recibidos, no gastarlos.",
            "El inspector vuelve a derivar este perfil y lo compara con el reporte (opción 1); no es una verificación independiente.",
        ],
    }


def _silent_payment_profile_summary_lines(name, item):
    return [
        "",
        f"[{name} · {item['address_type']}] (perfil opcional)",
        f"  Escaneo:   {item['scan_path']}",
        f"  Gasto:     {item['spend_path']}",
        f"  Dirección: {item['address']}",
    ]


def _silent_payment_profile_report_lines(name, item, terminal_mode, hide_sensitive):
    lines = [
        f"[{name}] ({item['address_type']}) — perfil opcional",
        f"Ruta de escaneo   : {item['scan_path']}",
        f"Ruta de gasto     : {item['spend_path']}",
        f"Address           : {item['address']}",
    ]
    if terminal_mode and hide_sensitive:
        lines.append("Claves de escaneo y gasto: [OCULTO - ver archivo desencriptado]")
    else:
        lines.extend([
            f"Scan private key  : {item['scan_private_key_hex']}",
            f"Scan public key   : {item['scan_public_key_hex']}",
            f"Spend private key : {item['spend_private_key_hex']}",
            f"Spend public key  : {item['spend_public_key_hex']}",
        ])
        if "scan_key_export" in item:
            lines.append(f"Scan key (spscan) : {item['scan_key_export']}")
    if not terminal_mode:
        lines.extend("Nota             : " + note for note in item["notes"])
    return lines


def select_network(network):
    if network == "mainnet":
        return {
            "bip44": Bip44Coins.BITCOIN,
            "bip49": Bip49Coins.BITCOIN,
            "bip84": Bip84Coins.BITCOIN,
            "bip86": Bip86Coins.BITCOIN,
            "coin_type": "0'",
        }
    if network == "testnet":
        return {
            "bip44": Bip44Coins.BITCOIN_TESTNET,
            "bip49": Bip49Coins.BITCOIN_TESTNET,
            "bip84": Bip84Coins.BITCOIN_TESTNET,
            "bip86": Bip86Coins.BITCOIN_TESTNET,
            "coin_type": "1'",
        }
    raise ValueError("La red debe ser mainnet o testnet.")


def derive_addresses_bip44(seed, coin, coin_type, gap_limit=GAP_LIMIT):
    root = Bip44.FromSeed(seed, coin)
    account = root.Purpose().Coin().Account(0)
    chains = {}
    for change_index, change_type in (
        (0, Bip44Changes.CHAIN_EXT),
        (1, Bip44Changes.CHAIN_INT),
    ):
        change = account.Change(change_type)
        addresses = []
        for i in range(gap_limit):
            addr = change.AddressIndex(i)
            addresses.append({
                "index": i,
                "path": f"m/44'/{coin_type}/0'/{change_index}/{i}",
                "address": addr.PublicKey().ToAddress(),
                "private_key_wif": addr.PrivateKey().ToWif(),
                "public_key_hex": addr.PublicKey().RawCompressed().ToHex(),
            })
        chains[change_index] = addresses
    return {
        "path_template": f"m/44'/{coin_type}/0'/0/i",
        "change_path_template": f"m/44'/{coin_type}/0'/1/i",
        "xpub": account.PublicKey().ToExtended(),
        "addresses": chains[0],
        "change_addresses": chains[1],
        "address_type": "P2PKH",
    }


def derive_addresses_bip49(seed, coin, coin_type, gap_limit=GAP_LIMIT):
    root = Bip49.FromSeed(seed, coin)
    account = root.Purpose().Coin().Account(0)
    chains = {}
    for change_index, change_type in (
        (0, Bip44Changes.CHAIN_EXT),
        (1, Bip44Changes.CHAIN_INT),
    ):
        change = account.Change(change_type)
        addresses = []
        for i in range(gap_limit):
            addr = change.AddressIndex(i)
            addresses.append({
                "index": i,
                "path": f"m/49'/{coin_type}/0'/{change_index}/{i}",
                "address": addr.PublicKey().ToAddress(),
                "private_key_wif": addr.PrivateKey().ToWif(),
                "public_key_hex": addr.PublicKey().RawCompressed().ToHex(),
            })
        chains[change_index] = addresses
    return {
        "path_template": f"m/49'/{coin_type}/0'/0/i",
        "change_path_template": f"m/49'/{coin_type}/0'/1/i",
        "ypub": account.PublicKey().ToExtended(),
        "addresses": chains[0],
        "change_addresses": chains[1],
        "address_type": "P2WPKH-P2SH",
    }


def derive_addresses_bip84(seed, coin, coin_type, gap_limit=GAP_LIMIT):
    root = Bip84.FromSeed(seed, coin)
    account = root.Purpose().Coin().Account(0)
    chains = {}
    for change_index, change_type in (
        (0, Bip44Changes.CHAIN_EXT),
        (1, Bip44Changes.CHAIN_INT),
    ):
        change = account.Change(change_type)
        addresses = []
        for i in range(gap_limit):
            addr = change.AddressIndex(i)
            addresses.append({
                "index": i,
                "path": f"m/84'/{coin_type}/0'/{change_index}/{i}",
                "address": addr.PublicKey().ToAddress(),
                "private_key_wif": addr.PrivateKey().ToWif(),
                "public_key_hex": addr.PublicKey().RawCompressed().ToHex(),
            })
        chains[change_index] = addresses
    return {
        "path_template": f"m/84'/{coin_type}/0'/0/i",
        "change_path_template": f"m/84'/{coin_type}/0'/1/i",
        "zpub": account.PublicKey().ToExtended(),
        "addresses": chains[0],
        "change_addresses": chains[1],
        "address_type": "P2WPKH",
    }


def derive_addresses_bip86(seed, coin, coin_type, gap_limit=GAP_LIMIT):
    root = Bip86.FromSeed(seed, coin)
    account = root.Purpose().Coin().Account(0)
    chains = {}
    for change_index, change_type in (
        (0, Bip44Changes.CHAIN_EXT),
        (1, Bip44Changes.CHAIN_INT),
    ):
        change = account.Change(change_type)
        addresses = []
        for i in range(gap_limit):
            addr = change.AddressIndex(i)
            addresses.append({
                "index": i,
                "path": f"m/86'/{coin_type}/0'/{change_index}/{i}",
                "address": addr.PublicKey().ToAddress(),
                "private_key_wif": addr.PrivateKey().ToWif(),
                "public_key_hex": addr.PublicKey().RawCompressed().ToHex(),
            })
        chains[change_index] = addresses
    return {
        "path_template": f"m/86'/{coin_type}/0'/0/i",
        "change_path_template": f"m/86'/{coin_type}/0'/1/i",
        "xpub": account.PublicKey().ToExtended(),
        "addresses": chains[0],
        "change_addresses": chains[1],
        "address_type": "P2TR",
    }


# Limites de la politica local; no cambian el formato version 1.
MAX_ENCRYPTED_REPORT_BYTES = 16 * 1024 * 1024
MAX_REPORT_PLAINTEXT_BYTES = 8 * 1024 * 1024
AES_GCM_TAG_BYTES = 16


def _check_encrypted_text_size(value: str) -> None:
    if not isinstance(value, str):
        raise TypeError("El contenido cifrado debe ser texto.")
    if len(value) > MAX_ENCRYPTED_REPORT_BYTES:
        raise ValueError("El contenedor cifrado excede el limite admitido.")
    try:
        size = len(value.encode("utf-8"))
    except UnicodeEncodeError:
        raise ValueError("El contenedor no es texto UTF-8 valido.") from None
    if size > MAX_ENCRYPTED_REPORT_BYTES:
        raise ValueError("El contenedor cifrado excede el limite admitido.")


def _reject_duplicate_json_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("El contenedor contiene claves JSON duplicadas.")
        result[key] = value
    return result


def _reject_json_constant(value):
    raise ValueError("El contenedor contiene constantes JSON no admitidas.")


def _require_exact_keys(value, expected, label):
    if type(value) is not dict or set(value) != set(expected):
        raise ValueError("Estructura no admitida en " + label + ".")


def _decode_report_b64(value, label, minimum, maximum):
    if type(value) is not str:
        raise ValueError("El campo " + label + " debe ser texto base64.")
    max_chars = 4 * ((maximum + 2) // 3)
    if len(value) > max_chars:
        raise ValueError("El campo " + label + " excede el limite admitido.")
    try:
        decoded = base64.b64decode(value, validate=True)
    except (ValueError, TypeError):
        raise ValueError("Base64 invalido en " + label + ".") from None
    if not minimum <= len(decoded) <= maximum:
        raise ValueError("Longitud no admitida en " + label + ".")
    return decoded


def _canonical_encryption_aad(
    report_format: str,
    version: int,
    cipher_name: str,
    kdf_name: str,
    n: int,
    r: int,
    p: int,
    dklen: int,
) -> bytes:
    metadata = {
        "cipher": cipher_name,
        "format": report_format,
        "kdf": {
            "dklen": dklen,
            "n": n,
            "name": kdf_name,
            "p": p,
            "r": r,
        },
        "version": version,
    }
    return json.dumps(
        metadata,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")


def _derive_scrypt_key(
    password: str,
    salt: bytes,
    n: int,
    r: int,
    p: int,
    dklen: int,
) -> bytes:
    if not isinstance(password, str) or not password:
        raise ValueError("La contraseña de cifrado no puede estar vacía.")

    if len(salt) != SCRYPT_SALT_BYTES:
        raise ValueError("El salt del archivo cifrado es inválido.")

    try:
        return hashlib.scrypt(
            unicodedata.normalize("NFKD", password).encode("utf-8"),
            salt=salt,
            n=n,
            r=r,
            p=p,
            dklen=dklen,
            maxmem=SCRYPT_MAXMEM,
        )
    except ValueError as exc:
        raise RuntimeError(
            "No fue posible ejecutar scrypt con los parámetros del archivo."
        ) from exc


def _encrypt_report_content(content: str, password: str) -> str:
    if not CRYPTO_AVAILABLE:
        raise RuntimeError(
            "La librería cryptography es requerida para cifrar archivos."
        )

    if not isinstance(content, str):
        raise TypeError("El contenido del reporte debe ser texto.")
    if len(content) > MAX_REPORT_PLAINTEXT_BYTES:
        raise ValueError("El reporte excede el limite admitido.")
    try:
        plaintext_bytes = content.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("El reporte no es texto UTF-8 valido.") from None
    if len(plaintext_bytes) > MAX_REPORT_PLAINTEXT_BYTES:
        raise ValueError("El reporte excede el limite admitido.")

    salt = os.urandom(SCRYPT_SALT_BYTES)
    nonce = os.urandom(AES_GCM_NONCE_BYTES)
    aad = _canonical_encryption_aad(
        ENCRYPTED_REPORT_FORMAT,
        ENCRYPTED_REPORT_VERSION,
        ENCRYPTED_REPORT_CIPHER,
        ENCRYPTED_REPORT_KDF,
        SCRYPT_N,
        SCRYPT_R,
        SCRYPT_P,
        SCRYPT_DKLEN,
    )
    key = _derive_scrypt_key(
        password,
        salt,
        SCRYPT_N,
        SCRYPT_R,
        SCRYPT_P,
        SCRYPT_DKLEN,
    )
    ciphertext = AESGCM(key).encrypt(
        nonce,
        plaintext_bytes,
        aad,
    )

    container = {
        "cipher": {
            "name": ENCRYPTED_REPORT_CIPHER,
            "nonce_b64": base64.b64encode(nonce).decode("ascii"),
        },
        "ciphertext_b64": base64.b64encode(ciphertext).decode("ascii"),
        "format": ENCRYPTED_REPORT_FORMAT,
        "kdf": {
            "dklen": SCRYPT_DKLEN,
            "n": SCRYPT_N,
            "name": ENCRYPTED_REPORT_KDF,
            "p": SCRYPT_P,
            "r": SCRYPT_R,
            "salt_b64": base64.b64encode(salt).decode("ascii"),
        },
        "version": ENCRYPTED_REPORT_VERSION,
    }
    return json.dumps(
        container,
        ensure_ascii=True,
        indent=2,
        sort_keys=True,
    ) + "\n"


def _decrypt_versioned_report(encrypted_content: str, password: str) -> str:
    _check_encrypted_text_size(encrypted_content)
    try:
        container = json.loads(
            encrypted_content,
            object_pairs_hook=_reject_duplicate_json_keys,
            parse_constant=_reject_json_constant,
        )
    except (json.JSONDecodeError, RecursionError):
        raise ValueError("El archivo cifrado no contiene JSON admitido.") from None

    _require_exact_keys(
        container, {"format", "version", "cipher", "kdf", "ciphertext_b64"},
        "el contenedor",
    )
    if container["format"] != ENCRYPTED_REPORT_FORMAT:
        raise ValueError("Formato de contenedor cifrado no reconocido.")
    version = container["version"]
    if type(version) is not int or version != ENCRYPTED_REPORT_VERSION:
        raise ValueError("Version de contenedor no soportada.")

    cipher_data = container["cipher"]
    kdf_data = container["kdf"]
    _require_exact_keys(cipher_data, {"name", "nonce_b64"}, "cipher")
    _require_exact_keys(
        kdf_data, {"name", "n", "r", "p", "dklen", "salt_b64"}, "kdf",
    )
    if cipher_data["name"] != ENCRYPTED_REPORT_CIPHER:
        raise ValueError("Algoritmo de cifrado no soportado.")
    if kdf_data["name"] != ENCRYPTED_REPORT_KDF:
        raise ValueError("KDF no soportada.")
    parameters = tuple(kdf_data[key] for key in ("n", "r", "p", "dklen"))
    if any(type(value) is not int for value in parameters):
        raise ValueError("Los parametros scrypt deben ser enteros.")
    if parameters != (SCRYPT_N, SCRYPT_R, SCRYPT_P, SCRYPT_DKLEN):
        raise ValueError("Perfil scrypt no admitido para este formato de reporte.")
    n, r, p, dklen = parameters

    salt = _decode_report_b64(
        kdf_data["salt_b64"], "salt", SCRYPT_SALT_BYTES, SCRYPT_SALT_BYTES,
    )
    nonce = _decode_report_b64(
        cipher_data["nonce_b64"], "nonce", AES_GCM_NONCE_BYTES, AES_GCM_NONCE_BYTES,
    )
    ciphertext = _decode_report_b64(
        container["ciphertext_b64"], "ciphertext", AES_GCM_TAG_BYTES,
        MAX_REPORT_PLAINTEXT_BYTES + AES_GCM_TAG_BYTES,
    )
    aad = _canonical_encryption_aad(
        ENCRYPTED_REPORT_FORMAT, version, cipher_data["name"],
        kdf_data["name"], n, r, p, dklen,
    )
    key = _derive_scrypt_key(password, salt, n, r, p, dklen)
    try:
        plaintext = AESGCM(key).decrypt(nonce, ciphertext, aad)
    except InvalidTag:
        raise ValueError(
            "No se pudo descifrar el reporte. La contrasena es incorrecta "
            "o el archivo fue alterado."
        ) from None
    try:
        return plaintext.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("El contenido descifrado no es UTF-8 valido.") from None


def _decrypt_legacy_report(
    encrypted_content: str,
    password: str,
) -> str:
    print(
        "ADVERTENCIA: este archivo usa el formato histórico con SHA-256 "
        "directo de contraseña, sin una KDF resistente. Descífralo solo "
        "para migrarlo y vuelve a exportarlo en el formato actual."
    )

    _check_encrypted_text_size(encrypted_content)
    if not encrypted_content.startswith("ENCRYPTED:"):
        raise ValueError("Cabecera historica invalida.")
    encrypted_data = _decode_report_b64(
        encrypted_content[len("ENCRYPTED:"):], "contenedor historico",
        AES_GCM_NONCE_BYTES + AES_GCM_TAG_BYTES,
        AES_GCM_NONCE_BYTES + AES_GCM_TAG_BYTES + MAX_REPORT_PLAINTEXT_BYTES,
    )

    nonce = encrypted_data[:AES_GCM_NONCE_BYTES]
    ciphertext = encrypted_data[AES_GCM_NONCE_BYTES:]
    legacy_key = hashlib.sha256(password.encode("utf-8")).digest()

    try:
        plaintext = AESGCM(legacy_key).decrypt(
            nonce,
            ciphertext,
            None,
        )
    except InvalidTag as exc:
        raise ValueError(
            "No se pudo descifrar el archivo histórico. La contraseña "
            "es incorrecta o el archivo fue alterado."
        ) from exc

    try:
        return plaintext.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(
            "El contenido histórico descifrado no es UTF-8 válido."
        ) from exc


def decrypt_report_content(encrypted_content: str, password: str) -> str:
    if not CRYPTO_AVAILABLE:
        raise RuntimeError(
            "La librería cryptography es requerida para descifrar archivos."
        )

    _check_encrypted_text_size(encrypted_content)

    if encrypted_content.startswith("ENCRYPTED:"):
        return _decrypt_legacy_report(encrypted_content, password)

    return _decrypt_versioned_report(encrypted_content, password)


MAX_REPORT_PATH_ATTEMPTS = 10000
_DESTINATION_IS_DIRECTORY = (
    "La ruta de salida es una carpeta existente; indica un nombre de archivo."
)


def _report_destination(path) -> pathlib.Path:
    """Resuelve el padre, pero no sigue un enlace en el nombre final."""
    requested = pathlib.Path(path).expanduser()
    return requested.parent.resolve() / requested.name


def _report_candidates(destination):
    yield destination
    for counter in range(1, MAX_REPORT_PATH_ATTEMPTS):
        yield destination.parent / (
            f"{destination.stem}_{counter:03d}{destination.suffix}"
        )


def _write_report_payload(path, payload: str, *, sequential: bool) -> pathlib.Path:
    """Publica un temporal completo sin reemplazar destinos existentes.

    Requiere enlaces duros y un directorio de confianza. No garantiza
    durabilidad del directorio ni defensa contra cambios hostiles del padre.
    """
    if not isinstance(payload, str):
        raise TypeError("El contenido a escribir debe ser texto.")
    destination = _report_destination(path)
    if destination.is_dir():
        raise IsADirectoryError(_DESTINATION_IS_DIRECTORY)
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(
        prefix=".bip39-report-", suffix=".tmp", dir=str(destination.parent),
    )
    published = False
    try:
        handle = os.fdopen(fd, "w", encoding="utf-8", newline="\n")
        fd = None  # El descriptor pertenece ahora a handle.
        with handle:
            if os.name == "posix":
                os.fchmod(handle.fileno(), 0o600)
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())

        candidates = _report_candidates(destination) if sequential else (destination,)
        for candidate in candidates:
            try:
                os.link(temp_name, candidate)
            except FileExistsError:
                if not sequential:
                    raise
                continue
            published = True
            return candidate
        raise FileExistsError(
            "No se encontro un nombre libre dentro del limite de intentos."
        )
    finally:
        if fd is not None:
            os.close(fd)
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        except OSError:
            state = "publicado" if published else "no publicado"
            print(
                "ADVERTENCIA: reporte " + state
                + "; no se pudo eliminar su temporal. Revisar la carpeta de salida.",
                file=sys.stderr,
            )


def check_report_destination(path):
    """Comprueba, antes de pedir secretos, que el destino admite la publicación.

    Crea y elimina un temporal con un enlace duro en la carpeta de salida o, si
    todavía no existe, en su ancestro existente más cercano. No crea carpetas,
    no toca el destino y no deja archivos. Reduce el riesgo de fallar al final
    del flujo; no cubre disco lleno, cuotas ni cambios posteriores.
    """
    destination = _report_destination(path)
    if destination.is_dir():
        raise IsADirectoryError(_DESTINATION_IS_DIRECTORY)
    probe_dir = destination.parent
    while not probe_dir.is_dir():
        if probe_dir.parent == probe_dir:
            raise OSError("No existe una carpeta de salida utilizable.")
        probe_dir = probe_dir.parent
    fd, temp_name = tempfile.mkstemp(
        prefix=".bip39-probe-", suffix=".tmp", dir=str(probe_dir),
    )
    link_name = temp_name + ".link"
    try:
        os.close(fd)
        os.link(temp_name, link_name)
    finally:
        for name in (link_name, temp_name):
            try:
                os.unlink(name)
            except FileNotFoundError:
                pass
            except OSError:
                print(
                    "ADVERTENCIA: no se pudo eliminar un archivo de comprobación; "
                    "revisar la carpeta de salida.",
                    file=sys.stderr,
                )
    return destination


def write_secure_file(
    path: str,
    content: str,
    encrypt: bool = True,
    password: str | None = None,
) -> None:
    """Escribe solo en el destino exacto; si existe, falla sin reemplazarlo."""
    if encrypt:
        if not password:
            raise ValueError("Se requiere una contrasena para cifrar el reporte.")
        payload = _encrypt_report_content(content, password)
    else:
        payload = content
    _write_report_payload(path, payload, sequential=False)


def decrypt_file_content(encrypted_content, password):
    """Alias de compatibilidad; delega al descifrador actual."""
    return decrypt_report_content(encrypted_content, password)


def generate_sequential_path(base_path):
    """Propone un nombre libre; no lo reserva. No usar como garantia concurrente."""
    destination = _report_destination(base_path)
    destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    for candidate in _report_candidates(destination):
        if not os.path.lexists(candidate):
            return candidate
    raise FileExistsError("No se encontro un nombre libre dentro del limite de intentos.")


def audit_passphrase(passphrase):
    normalized = normalize_text(passphrase)
    utf8_bytes = normalized.encode("utf-8")
    return {
        "present": len(normalized) > 0,
        "characters": len(normalized),
        "utf8_bytes": len(utf8_bytes),
        "unique_characters": len(set(normalized)),
        "has_lowercase": any(c.islower() for c in normalized),
        "has_uppercase": any(c.isupper() for c in normalized),
        "has_digits": any(c.isdigit() for c in normalized),
        "has_symbols": any(not c.isalnum() and not c.isspace() for c in normalized),
        "has_spaces": any(c.isspace() for c in normalized),
        "classification": "vacía" if len(normalized) == 0 else "proporcionada por el usuario",
        "security_note": "No añade incertidumbre adicional." if len(normalized) == 0 else "No es posible calcular su entropía real sin conocer el proceso aleatorio utilizado para elegirla.",
    }


def attempt_clear_history():
    try:
        import readline
        readline.clear_history()
    except Exception:
        pass


def get_secure_input(prompt, allow_empty=False):
    while True:
        value = read_hidden_secret(prompt)
        if value or allow_empty:
            return value
        print("⚠️  Este campo no puede estar vacío. Intenta nuevamente.")


def find_last_word(incomplete_phrase):
    mnemo = Mnemonic("english")
    wordlist = mnemo.wordlist
    words = incomplete_phrase.split()
    base_phrase = " ".join(words)
    if len(words) == 11:
        entropy_bits = 128
    elif len(words) == 23:
        entropy_bits = 256
    else:
        raise ValueError("Solo se pueden calcular mnemonics de 11→12 o 23→24 palabras.")
    checksum_bits = entropy_bits // 32
    valid_candidates = []
    print(f"Buscando palabras para completar mnemonic de {len(words)} palabras...")
    print(f"Checksum: {checksum_bits} bits; {2**checksum_bits} valores posibles.")
    print("Ese número no es la cantidad de palabras candidatas.")
    for candidate_word in wordlist:
        if mnemo.check(base_phrase + " " + candidate_word):
            valid_candidates.append(candidate_word)
    return valid_candidates


def get_secure_mnemonic():
    print("\n📝 Ingresa la mnemonic (las palabras se ocultarán mientras escribes):")
    print("   Escribe todas las palabras separadas por espacios.")
    print("   Presiona Enter cuando termines.\n")
    return get_secure_input("Mnemonic: ").strip()


def get_secure_entropy_hex():
    print("\n🔢 Ingresa la entropía hexadecimal (oculto):")
    print("   Debe ser 32, 40, 48, 56 o 64 caracteres hexadecimales.")
    print("   Presiona Enter cuando termines.\n")
    return get_secure_input("Entropy hex: ").strip()


def get_secure_entropy_bin():
    print("\n🔢 Ingresa la entropía binaria (oculto):")
    print("   Debe ser 128, 160, 192, 224 o 256 bits (solo 0 y 1).")
    print("   Presiona Enter cuando termines.\n")
    return get_secure_input("Entropy bin: ").strip()


def get_secure_passphrase(review=False):
    print("\nPassphrase BIP39 opcional; no es la contraseña del reporte.")
    print("Deja ambos campos vacíos para no utilizarla.\n")

    while True:
        passphrase = get_confirmed_secret(
            prompt="Passphrase: ",
            confirmation_prompt="Confirmar passphrase: ",
            normalizer=normalize_text,
        )
        if not review or not passphrase:
            return passphrase
        print("\nPassphrase recibida: las dos escrituras coinciden.")
        while True:
            display = f"«{passphrase}»  ({len(passphrase)} caracteres tras la normalización NFKD)"
            choice, edited = _review_choice(
                display, "passphrase BIP39", True, DEFAULT_DECISION_TIMEOUT_SECONDS, True, edit_text=passphrase
            )
            if choice != "e":
                break
            passphrase = normalize_text(edited)
            if not passphrase:
                print("La passphrase quedó vacía: no se utilizará ninguna.")
                return ""
            print(f"Passphrase editada: {len(passphrase)} caracteres tras la normalización NFKD.")
        passphrase_to_return = passphrase
        passphrase = ""
        if choice == "c":
            return passphrase_to_return


def _review_enabled(interactive):
    """La revisión V/C/R/Q solo se ofrece en una sesión interactiva con terminal real."""
    return bool(interactive) and sys.stdin.isatty() and sys.stdout.isatty()


def validate_mnemonic_entry(text):
    return validate_mnemonic_text(text)


def validate_incomplete_mnemonic_entry(text):
    words = " ".join(normalize_text(text).split()).split()
    if len(words) not in (11, 23):
        raise ValueError("La mnemonic incompleta debe tener 11 o 23 palabras.")
    wordlist = set(BIP39_OFFICIAL_WORDLIST)
    for position, word in enumerate(words, start=1):
        if word not in wordlist:
            raise ValueError(f"La palabra {position} no pertenece a la lista BIP39 en inglés.")
    return " ".join(words)


def validate_entropy_hex_entry(text):
    hex_to_bytes(text)
    return text.strip()


def validate_entropy_bin_entry(text):
    binary_to_bytes(text)
    return text.strip()


def validate_bip32_seed_entry(text):
    return parse_bip32_seed_hex(text)


def make_extended_key_validator(expected_network):
    def validate(text):
        key = text.strip()
        return key, parse_extended_key(key, expected_network)

    return validate


def get_reviewable_mnemonic(incomplete=False):
    if incomplete:
        print("\n📝 Ingresa la mnemonic incompleta (las palabras se ocultarán mientras escribes):")
        print("   Escribe 11 o 23 palabras separadas por espacios.")
        validator, description = validate_incomplete_mnemonic_entry, "mnemonic incompleta"
    else:
        print("\n📝 Ingresa la mnemonic (las palabras se ocultarán mientras escribes):")
        print("   Escribe todas las palabras separadas por espacios.")
        validator, description = validate_mnemonic_entry, "mnemonic"
    print("   Presiona Enter cuando termines.\n")
    return get_reviewable_secure_input(
        "Mnemonic: ", validator, description, review_invalid=True
    )


def get_reviewable_entropy_hex():
    print("\n🔢 Ingresa la entropía hexadecimal (oculto):")
    print("   Debe ser 32, 40, 48, 56 o 64 caracteres hexadecimales.")
    print("   Presiona Enter cuando termines.\n")
    return get_reviewable_secure_input(
        "Entropy hex: ", validate_entropy_hex_entry, "entropía hexadecimal", review_invalid=True
    )


def get_reviewable_entropy_bin():
    print("\n🔢 Ingresa la entropía binaria (oculto):")
    print("   Debe ser 128, 160, 192, 224 o 256 bits (solo 0 y 1).")
    print("   Presiona Enter cuando termines.\n")
    return get_reviewable_secure_input(
        "Entropy bin: ", validate_entropy_bin_entry, "entropía binaria", review_invalid=True
    )


def get_reviewable_bip32_seed():
    return get_reviewable_secure_input(
        "Seed BIP32 hexadecimal: ",
        validate_bip32_seed_entry,
        "seed BIP32 hexadecimal",
        review_invalid=True,
    )


def get_reviewable_extended_key(expected_network):
    return get_reviewable_secure_input(
        "Clave extendida (xprv, xpub o variante SLIP-132): ",
        make_extended_key_validator(expected_network),
        "clave extendida",
        review_invalid=True,
    )


PASSPHRASE_WORD_COUNTS = (6, 8, 10, 12)
PASSPHRASE_CANDIDATE_COUNT = 5
PASSPHRASE_MAX_EXTRA_REVIEWS = 2
PASSPHRASE_SELECTIONS = ("manual", "sorteo")
PASSPHRASE_MAX_BATCHES = 3


def _secure_random_below(limit, *, read_random=os.urandom):
    """Entero uniforme en [0, limit) por muestreo con rechazo de 16 bits."""
    if type(limit) is not int or not 1 <= limit <= 1 << 16:
        raise ValueError("Límite aleatorio no admitido.")
    mask = (1 << (limit - 1).bit_length()) - 1
    while True:
        chunk = read_random(2)
        if type(chunk) is not bytes or len(chunk) != 2:
            raise RuntimeError("La fuente aleatoria devolvió una respuesta no admitida.")
        value = int.from_bytes(chunk, "big") & mask
        if value < limit:
            return value


def generate_passphrase_candidate(word_count, *, read_random=os.urandom):
    """Palabras BIP39 en inglés, sorteadas con reemplazo; 11 bits por palabra."""
    if type(word_count) is not int or word_count not in PASSPHRASE_WORD_COUNTS:
        raise ValueError("Cantidad de palabras de passphrase no admitida.")
    size = len(BIP39_OFFICIAL_WORDLIST)
    if size != 2048:
        raise RuntimeError("La wordlist embebida no contiene 2048 palabras.")
    return " ".join(
        BIP39_OFFICIAL_WORDLIST[_secure_random_below(size, read_random=read_random)]
        for _ in range(word_count)
    )


def generate_passphrase_candidates(
    word_count,
    count=PASSPHRASE_CANDIDATE_COUNT,
    *,
    read_random=os.urandom,
):
    if type(count) is not int or not 1 <= count <= 10:
        raise ValueError("Cantidad de candidatos no admitida.")
    candidates = []
    for _ in range(count * 20):
        candidate = generate_passphrase_candidate(word_count, read_random=read_random)
        if candidate not in candidates:
            candidates.append(candidate)
            if len(candidates) == count:
                return tuple(candidates)
    raise RuntimeError("No se obtuvieron candidatos distintos; fuente aleatoria no admitida.")


def passphrase_entropy_loss_bits(selection, batches):
    """Cota superior, en bits, de la pérdida por elegir entre lo que se vio.

    Manual: se eligió entre 5 * lotes candidatos. Sorteo: solo se decidió
    cuántos lotes pedir, y el sorteo dentro del último es uniforme.
    """
    if selection not in PASSPHRASE_SELECTIONS:
        raise ValueError("Tipo de selección no admitido.")
    if type(batches) is not int or not 1 <= batches <= PASSPHRASE_MAX_BATCHES:
        raise ValueError("Cantidad de lotes no admitida.")
    seen = PASSPHRASE_CANDIDATE_COUNT * batches if selection == "manual" else batches
    return (seen - 1).bit_length()


def passphrase_generation_metadata(word_count, selection, batches=1):
    """Metadatos no secretos; nunca incluyen la passphrase ni sus palabras."""
    if type(word_count) is not int or word_count not in PASSPHRASE_WORD_COUNTS:
        raise ValueError("Cantidad de palabras de passphrase no admitida.")
    loss = passphrase_entropy_loss_bits(selection, batches)
    bits = word_count * 11
    return {
        "version": 2,
        "method": "bip39-english-wordlist-uniform",
        "word_count": word_count,
        "entropy_bits": bits,
        "entropy_bits_minimum": bits - loss,
        "selection": selection,
        "batches_shown": batches,
        "candidates_shown": PASSPHRASE_CANDIDATE_COUNT * batches,
        "random_source": "os.urandom",
        "wordlist_size": 2048,
        "separator": "space",
        "stored_in_report": False,
    }


def _display_width(text):
    """Columnas que ocupa un texto: 2 para caracteres anchos y emoji, 0 para combinantes."""
    total = 0
    chars = list(text)
    for index, char in enumerate(chars):
        if char in "\u200b\u200d\ufe0e\ufe0f" or unicodedata.category(char) in ("Cf", "Mn", "Me"):
            continue
        width = 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1
        if index + 1 < len(chars) and chars[index + 1] == "\ufe0f":
            width = 2
        total += width
    return total


def _terminal_size():
    """(columnas, filas) de la terminal; 80x24 si no se pueden consultar."""
    try:
        size = os.get_terminal_size()
        columns = max(int(size.columns), 20)
        height = getattr(size, "lines", 24)
        return columns, max(height if type(height) is int else 24, 5)
    except (OSError, ValueError, TypeError):
        return 80, 24


def _terminal_rows(lines):
    columns = _terminal_size()[0]
    return sum(
        max(1, -(-_display_width(part) // columns))
        for line in lines
        for part in str(line).split("\n")
    )


def _print_block(lines):
    for line in lines:
        print(line)
    return _terminal_rows(lines)


def _hide_rows(rows):
    if rows < 1 or not clear_sensitive_display(lines=rows):
        print(
            "⚠️  No fue posible limpiar visualmente esta consola. "
            "Limpia el scrollback manualmente si procede."
        )


def _timed_choice_with_rows(prompt, choices):
    """Menú temporizado que cuenta las filas usadas para poder ocultarlas."""
    valid = {_normalize_choice(choice) for choice in choices}
    rows = 0
    while True:
        raw = timed_input(prompt, DEFAULT_DECISION_TIMEOUT_SECONDS)
        rows += _terminal_rows([prompt + raw])
        value = _normalize_choice(raw)
        if value in valid:
            return value, rows
        message = "❌ Opción inválida. Opciones válidas: " + ", ".join(sorted(valid)).upper()
        print(message)
        rows += _terminal_rows([message])


def _same_secret(first, second):
    return hmac.compare_digest(
        normalize_text(first).encode("utf-8"),
        normalize_text(second).encode("utf-8"),
    )


def get_generated_passphrase(*, read_random=os.urandom):
    """Genera una passphrase, la muestra una vez y exige reescribirla dos veces."""
    print("\n" + "-" * 60)
    print("GENERAR PASSPHRASE BIP39")
    print("-" * 60)
    print("Palabras de la lista BIP39 en inglés, separadas por espacios.")
    print("Cada palabra aporta 11 bits. Se mostrarán cinco candidatos.")
    for number, count in enumerate(PASSPHRASE_WORD_COUNTS, start=1):
        print(f"  [{number}] {count} palabras ({count * 11} bits)")
    print("  [Q] Cancelar")
    choice, _ = _timed_choice_with_rows("Opción [1-4/Q]: ", {"1", "2", "3", "4", "q"})
    if choice == "q":
        raise InputCancelledError("Operación cancelada por el usuario.")
    word_count = PASSPHRASE_WORD_COUNTS[int(choice) - 1]

    batches = 0
    while True:
        candidates = generate_passphrase_candidates(word_count, read_random=read_random)
        batches += 1
        more = batches < PASSPHRASE_MAX_BATCHES
        block = [
            "",
            "⚠️  Los cinco candidatos son secretos. Solo uno se usará; el resto se descarta.",
            "   Se muestran en esta terminal y luego se intenta ocultarlos.",
            f"   Lote {batches} de {PASSPHRASE_MAX_BATCHES}: cada lote adicional reduce la entropía estimada.",
            "",
        ]
        block.extend(f"  [{n}] {text}" for n, text in enumerate(candidates, start=1))
        block.extend([
            "",
            "  [1-5] Elegir ese candidato    [A] Sorteo al azar entre los cinco",
            "  [N] Generar otros cinco       [Q] Cancelar"
            if more
            else "  [Q] Cancelar (límite de lotes alcanzado)",
        ])
        rows = _print_block(block)
        valid = {"1", "2", "3", "4", "5", "a", "q"} | ({"n"} if more else set())
        choice, extra = _timed_choice_with_rows(
            "Opción [1-5/A/N/Q]: " if more else "Opción [1-5/A/Q]: ", valid,
        )
        _hide_rows(rows + extra)
        block = []
        if choice == "q":
            raise InputCancelledError("Operación cancelada por el usuario.")
        if choice == "n":
            continue
        if choice == "a":
            index = _secure_random_below(len(candidates), read_random=read_random)
            selection = "sorteo"
        else:
            index = int(choice) - 1
            selection = "manual"
        passphrase = normalize_text(candidates[index])
        candidates = ()
        break

    origin = (
        f"Candidato {index + 1}, elegido por sorteo."
        if selection == "sorteo"
        else f"Candidato {index + 1}, elegido manualmente."
    )
    reviews = 0
    show = True
    while True:
        if show:
            heading = (
                "PASSPHRASE ELEGIDA: UNA SOLA VEZ (SALVO ERROR)"
                if reviews == 0
                else f"PASSPHRASE ELEGIDA: VISTA ADICIONAL {reviews} DE {PASSPHRASE_MAX_EXTRA_REVIEWS}"
            )
            block = [
                "",
                "=" * 60,
                heading,
                "=" * 60,
                "",
                f"  {passphrase}",
                "",
                origin,
                "⚠️  ANÓTALA AHORA, completa y en orden, en un medio offline.",
                "   Si no la anotas o la pierdes, perderás el acceso a los fondos:",
                "   el script no la guarda y nadie puede recuperarla.",
                "   Cuenta como parte de la seed: un espacio o una letra distintos",
                "   producen otra seed. No es la contraseña del reporte.",
                "   Si la comprobación falla, se permiten hasta dos vistas adicionales.",
                "",
            ]
            rows = _print_block(block)
            choice, extra = _timed_choice_with_rows(
                "[C] Ya la anoté: ocultar y comprobar   [Q] Cancelar: ", {"c", "q"},
            )
            _hide_rows(rows + extra)
            block = []
            if choice == "q":
                passphrase = ""
                raise InputCancelledError("Operación cancelada por el usuario.")
            show = False

        print("\nComprobación: escribe la passphrase completa, tal como la anotaste, dos veces (sin eco).")
        first = read_hidden_secret("Passphrase (1/2): ")
        second = read_hidden_secret("Passphrase (2/2): ")
        matches = _same_secret(first, passphrase) and _same_secret(second, passphrase)
        first = ""
        second = ""
        if matches:
            print("✅ Comprobación correcta: lo escrito coincide con la passphrase generada.")
            return passphrase, passphrase_generation_metadata(word_count, selection, batches)

        print("❌ Lo escrito no coincide con la passphrase generada.")
        options = {"r", "q"}
        menu = "[R] Reescribir   [Q] Cancelar"
        if reviews < PASSPHRASE_MAX_EXTRA_REVIEWS:
            options.add("v")
            menu = (
                f"[R] Reescribir   [V] Ver otra vez ({PASSPHRASE_MAX_EXTRA_REVIEWS - reviews} restantes)"
                "   [Q] Cancelar"
            )
        print(menu)
        choice, _ = _timed_choice_with_rows("Opción: ", options)
        if choice == "q":
            passphrase = ""
            raise InputCancelledError("Operación cancelada por el usuario.")
        if choice == "v":
            reviews += 1
            show = True


def select_passphrase_source(review=False):
    """Menú interactivo; devuelve (passphrase normalizada, metadatos o None)."""
    print("\n" + "-" * 60)
    print("PASSPHRASE BIP39")
    print("-" * 60)
    print("No es la contraseña del reporte: forma parte de la seed y sin ella")
    print("no se recuperan los fondos.")
    print("  [1] Ingresar una passphrase propia (oculta; se pide dos veces)")
    print("  [2] Generar una passphrase aleatoria de palabras BIP39")
    print("  [3] No usar passphrase")
    choice, _ = _timed_choice_with_rows("Opción [1-3]: ", {"1", "2", "3"})
    if choice == "1":
        return (get_secure_passphrase(review=True) if review else get_secure_passphrase()), None
    if choice == "2":
        return get_generated_passphrase()
    return "", None


def analizar_indicadores_mnemonic(mnemonic):
    """
    Valida formato BIP39 e informa indicadores superficiales de patrón.

    Esta función no estima entropy criptográfica, no certifica
    imprevisibilidad y no puede determinar cómo se generó históricamente
    la mnemonic.
    """
    mnemo = Mnemonic("english")
    phrase = " ".join(normalize_text(mnemonic).split())
    words = phrase.split()
    word_count = len(words)

    if word_count not in VALID_WORD_COUNTS:
        return {
            "valid": False,
            "error": "Número de palabras inválido",
        }

    if not mnemo.check(phrase):
        return {
            "valid": False,
            "error": "Checksum BIP39 inválido",
        }

    indexes = [mnemo.wordlist.index(word) for word in words]
    unique_words = len(set(words))
    repeated_total = word_count - unique_words
    repeated_word_count = sum(
        1 for count in Counter(words).values() if count > 1
    )
    consecutive_indexes = sum(
        1
        for index in range(1, len(indexes))
        if indexes[index] == indexes[index - 1] + 1
    )
    consecutive_repetitions = sum(
        1
        for index in range(1, len(words))
        if words[index] == words[index - 1]
    )

    indicators = []

    if repeated_total:
        indicators.append(
            "Se observaron palabras repetidas; esto puede ocurrir "
            "en una mnemonic aleatoria válida."
        )

    if consecutive_indexes:
        indicators.append(
            "Se observaron índices consecutivos en la wordlist; "
            "esto por sí solo no determina la calidad de la entropy."
        )

    if not indicators:
        indicators.append(
            "No se detectaron repeticiones ni secuencias consecutivas "
            "simples."
        )

    return {
        "valid": True,
        "word_count": word_count,
        "unique_words": unique_words,
        "repeated_total": repeated_total,
        "repeated_word_count": repeated_word_count,
        "consecutive_indexes": consecutive_indexes,
        "consecutive_repetitions": consecutive_repetitions,
        "indicators": indicators,
        "limitation": (
            "Estos indicadores son superficiales. No estiman ni "
            "certifican entropy criptográfica, imprevisibilidad ni la "
            "calidad histórica de la fuente que generó la mnemonic."
        ),
    }


SILENT_PAYMENTS_PROMPT = "¿Añadir el perfil de pagos silenciosos? [s/N]: "


def ask_silent_payments_profile():
    """Pregunta, con plazo, si se añade el perfil opcional SILENT_PAYMENTS. Por defecto, no."""
    print("\nPerfil opcional de pagos silenciosos (BIP-352):")
    print("  Añade una dirección de receptor (sp1 o tsp1) de la cuenta 0, sin etiquetas.")
    print("  Las claves de escaneo y gasto solo se guardan en el reporte cifrado.")
    while True:
        answer = timed_input(SILENT_PAYMENTS_PROMPT).strip().lower()
        if answer in ("", "n", "no"):
            return False
        if answer in ("s", "si", "sí"):
            return True
        print("❌ Opción inválida. Ingresa s o n.")


def resolve_input(args, interactive=False):
    args._entropy_generation_metadata = None
    args._passphrase_generation = None
    direct_seed = None
    direct_key = None

    if interactive:
        review = getattr(args, "review_entries", False) is True
        _EDITING["enabled"] = review and getattr(args, "edit_entries", False) is True
        has_words = args.words is not None
        has_entropy_bin = bool(args.entropy_bin)
        has_entropy_hex = bool(args.entropy_hex)
        has_mnemonic = bool(args.mnemonic)
        has_mnemonic_incomplete = bool(args.mnemonic_incomplete)

        input_count = sum([has_words, has_entropy_bin, has_entropy_hex, has_mnemonic, has_mnemonic_incomplete])
        bip85_selection = None
        if getattr(args, "bip85", None) is not None:
            bip85_selection = collect_bip85_selection(args, review)

        if input_count == 0 and bip85_selection is None:
            print("\n" + "-" * 60)
            print("ENTRADA")
            print("-" * 60)
            print("  [1] Generar mnemonic aleatoria")
            print("  [2] Importar entropy hexadecimal")
            print("  [3] Importar entropy binaria")
            print("  [4] Importar mnemonic existente")
            print("  [5] Completar última palabra: 11 → 12 o 23 → 24")
            print("  [6] Importar seed BIP32 hexadecimal (sin mnemonic)")
            print("  [7] Importar clave extendida (xprv, xpub y variantes SLIP-132)")
            print("  [8] Derivar una clave hija BIP-85 de una mnemonic existente")
            print()

            while True:
                choice = timed_input("Opción [1-8]: ").strip()
                if choice == '1':
                    print("\nLongitud:")
                    print("  [1] 12 palabras")
                    print("  [2] 24 palabras")
                    print()
                    while True:
                        length_choice = timed_input("Opción [1-2]: ").strip()
                        if length_choice == '1':
                            args.words = 12
                            break
                        elif length_choice == '2':
                            args.words = 24
                            break
                        else:
                            print("❌ Opción inválida. Ingresa 1 o 2.")
                    break
                elif choice == '2':
                    args.entropy_hex = get_reviewable_entropy_hex() if review else get_secure_entropy_hex()
                    break
                elif choice == '3':
                    args.entropy_bin = get_reviewable_entropy_bin() if review else get_secure_entropy_bin()
                    break
                elif choice == '4':
                    args.mnemonic = get_reviewable_mnemonic() if review else get_secure_mnemonic()
                    break
                elif choice == '5':
                    args.mnemonic_incomplete = (
                        get_reviewable_mnemonic(incomplete=True) if review else get_secure_mnemonic()
                    )
                    break
                elif choice == "6":
                    supplied = getattr(args, "_sensitive_cli_options", ())
                    if (
                        args.passphrase
                        or "passphrase" in supplied
                        or getattr(args, "audit_passphrase", False)
                    ):
                        raise ValueError(
                            "La entrada BIP32 directa no admite opciones de passphrase BIP39."
                        )
                    if review:
                        direct_seed = get_reviewable_bip32_seed()
                    else:
                        direct_seed = parse_bip32_seed_hex(
                            read_hidden_secret("Seed BIP32 hexadecimal: ")
                        )
                    break
                elif choice == "7":
                    supplied = getattr(args, "_sensitive_cli_options", ())
                    if (
                        args.passphrase
                        or "passphrase" in supplied
                        or getattr(args, "audit_passphrase", False)
                    ):
                        raise ValueError(
                            "La entrada de clave extendida no admite opciones de passphrase BIP39."
                        )
                    if review:
                        direct_key, detected = get_reviewable_extended_key(args.network)
                    else:
                        direct_key = read_hidden_secret(
                            "Clave extendida (xprv, xpub o variante SLIP-132): "
                        ).strip()
                        detected = parse_extended_key(direct_key, args.network)
                    if args.network is None:
                        args.network = detected["network"]
                    break
                elif choice == "8":
                    bip85_selection = collect_bip85_selection(args, review)
                    break
                else:
                    print("❌ Opción inválida. Ingresa un número entre 1 y 8.")

        if args.network is None:
            print("\nRed:")
            print("  [1] Mainnet")
            print("  [2] Testnet")

            while True:
                network_choice = timed_input("Opción [1-2]: ").strip()

                if network_choice == "1":
                    args.network = "mainnet"
                    break
                elif network_choice == "2":
                    args.network = "testnet"
                    break
                else:
                    print("Opción inválida. Ingresa 1 o 2.")

        # La CLI siempre define la bandera (False por omisión); un Namespace sin ella no activa la pregunta.
        if (
            direct_key is None
            and getattr(args, "silent_payments", None) is False
            and not (bip85_selection is not None and bip85_selection["application"] == "xprv")
        ):
            args.silent_payments = ask_silent_payments_profile()

        if direct_seed is not None:
            return direct_seed, None, None, BIP32_DIRECT_MODE

        if direct_key is not None:
            return direct_key, None, None, EXTENDED_KEY_MODE

        if bip85_selection is not None:
            bip85_selection["parent_passphrase"] = _bip85_parent_passphrase(args, review)
            return bip85_selection, None, None, BIP85_MODE

        if not args.passphrase:
            if review:
                args.passphrase, args._passphrase_generation = select_passphrase_source(review=True)
            else:
                args.passphrase, args._passphrase_generation = select_passphrase_source()

    if args.network is None:
        args.network = "mainnet"


    if getattr(args, "bip85", None) is not None:
        selection = collect_bip85_selection(args, False)
        selection["parent_passphrase"] = args.passphrase
        return selection, None, None, BIP85_MODE

    if sum(1 for x in [args.words, args.entropy_bin, args.entropy_hex, args.mnemonic, args.mnemonic_incomplete] if x) != 1:
        raise ValueError("Debes proporcionar exactamente una entrada entre -w/--words, --entropy-bin, --entropy-hex, --mnemonic o --mnemonic-incomplete.")

    if args.entropy_bin:
        entropy = binary_to_bytes(args.entropy_bin)
        mnemonic = entropy_to_mnemonic(entropy)
        recovered = {
            "entropy": entropy,
            "entropy_bin": bytes_to_binary(entropy),
            "entropy_hex": entropy.hex(),
            "checksum_valid": True,
        }
        return entropy, mnemonic, recovered, "entropy_bin"

    if args.entropy_hex:
        entropy = hex_to_bytes(args.entropy_hex)
        mnemonic = entropy_to_mnemonic(entropy)
        recovered = {
            "entropy": entropy,
            "entropy_bin": bytes_to_binary(entropy),
            "entropy_hex": entropy.hex(),
            "checksum_valid": True,
        }
        return entropy, mnemonic, recovered, "entropy_hex"

    if args.mnemonic:
        mnemonic = validate_mnemonic_text(args.mnemonic)
        recovered = mnemonic_to_entropy(mnemonic)
        return recovered["entropy"], mnemonic, recovered, "mnemonic"

    if args.mnemonic_incomplete:
        incomplete_phrase = " ".join(normalize_text(args.mnemonic_incomplete).split())
        candidates = find_last_word(incomplete_phrase)

        if not candidates:
            raise ValueError("No se encontró ninguna palabra válida. Verifica que las palabras sean correctas.")

        print(f"\n✅ Se encontraron {len(candidates)} palabra(s) posible(s):\n")
        for i, word in enumerate(candidates, start=1):
            print(f"  [{i:2d}] {word}")
        print()

        if len(candidates) == 1:
            mnemonic = incomplete_phrase + " " + candidates[0]
            print("✅ Única palabra encontrada. Continuando...\n")
        else:
            print(f"⚠️  Hay {len(candidates)} palabras posibles.\n")
            print("INSTRUCCIONES:")
            print(
                "1. Compara cada candidato con una fuente de recuperación "
                "o un verificador independiente de confianza"
            )
            print("2. Ingresa el número de la palabra correcta (1 al {max_idx})".format(max_idx=len(candidates)))
            print("3. O ingresa 'q' para cancelar\n")

            while True:
                try:
                    user_input = timed_input("Selecciona una palabra [1-{max_idx}]: ".format(max_idx=len(candidates))).strip()
                    if user_input.lower() == 'q':
                        print("\n❌ Operación cancelada por el usuario.")
                        sys.exit(0)
                    try:
                        selection = int(user_input)
                        if 1 <= selection <= len(candidates):
                            selected_word = candidates[selection - 1]
                            mnemonic = incomplete_phrase + " " + selected_word
                            print(f"\n✅ Palabra seleccionada: {selected_word}")
                            print(
                                "ADVERTENCIA: confirma la palabra elegida mediante una fuente "
                                "independiente antes de tratar el resultado como recuperación válida."
                            )
                            break
                        else:
                            print(f"❌ Número inválido. Ingresa un número entre 1 y {len(candidates)}.")
                    except ValueError:
                        print("❌ Entrada inválida. Ingresa un número o 'q' para cancelar.")                
                except EOFError as exc:
                    raise RuntimeError(
                        "No se puede seleccionar una palabra candidata sin interacción. "
                        "Ejecuta el proceso en una TTY y selecciona explícitamente un "
                        "candidato, o cancela la operación."
                    ) from exc

        recovered = mnemonic_to_entropy(mnemonic)
        return recovered["entropy"], mnemonic, recovered, "mnemonic_incomplete"

    entropy = generate_automatic_entropy(args)
    mnemonic = entropy_to_mnemonic(entropy)

    recovered = {
        "entropy": entropy,
        "entropy_bin": bytes_to_binary(entropy),
        "entropy_hex": entropy.hex(),
        "checksum_valid": True,
    }
    return entropy, mnemonic, recovered, "words"

def derive_report_sections(seed, network_name):
    if network_name not in ("mainnet", "testnet"):
        raise RuntimeError(
            f"Error interno: red no resuelta antes de derivar: {network_name!r}"
        )

    network = select_network(network_name)

    return {
        "BIP44": derive_addresses_bip44(seed, network["bip44"], network["coin_type"], GAP_LIMIT),
        "BIP49": derive_addresses_bip49(seed, network["bip49"], network["coin_type"], GAP_LIMIT),
        "BIP84": derive_addresses_bip84(seed, network["bip84"], network["coin_type"], GAP_LIMIT),
        "BIP86": derive_addresses_bip86(seed, network["bip86"], network["coin_type"], GAP_LIMIT),
        "BIP32_LEGACY": derive_addresses_bip32_legacy(seed, network_name, GAP_LIMIT),
    }

# ---------------------------------------------------------------------------
# Claves extendidas importadas (etapa 5B-1): validacion, clasificacion y derivacion.
# Funciones sin entrada ni salida de usuario: el menu, el reporte y el inspector
# llegan en la etapa 5B-2. Los mensajes de error nunca incluyen la clave.
# ---------------------------------------------------------------------------
class ExtendedKeyError(ValueError):
    """Clave extendida no valida o no admitida; el mensaje es apto para mostrarse."""


BASE58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
EXTENDED_KEY_MAX_CHARS = 120
EXTENDED_KEY_BYTES = 78
HARDENED_OFFSET = 0x80000000

# SLIP-0132: (version publica, version privada, prefijo publico, prefijo privado,
# red, tipo de direccion, multifirma).
EXTENDED_KEY_FAMILIES = (
    ("0488b21e", "0488ade4", "xpub", "xprv", "mainnet", None, False),
    ("049d7cb2", "049d7878", "ypub", "yprv", "mainnet", "p2sh-p2wpkh", False),
    ("04b24746", "04b2430c", "zpub", "zprv", "mainnet", "p2wpkh", False),
    ("0295b43f", "0295b005", "Ypub", "Yprv", "mainnet", "p2sh-p2wsh", True),
    ("02aa7ed3", "02aa7a99", "Zpub", "Zprv", "mainnet", "p2wsh", True),
    ("043587cf", "04358394", "tpub", "tprv", "testnet", None, False),
    ("044a5262", "044a4e28", "upub", "uprv", "testnet", "p2sh-p2wpkh", False),
    ("045f1cf6", "045f18bc", "vpub", "vprv", "testnet", "p2wpkh", False),
    ("024289ef", "024285b5", "Upub", "Uprv", "testnet", "p2sh-p2wsh", True),
    ("02575483", "02575048", "Vpub", "Vprv", "testnet", "p2wsh", True),
)
_EXTENDED_KEY_VERSIONS = {}
for _pub, _prv, _pub_prefix, _prv_prefix, _net, _script, _multisig in EXTENDED_KEY_FAMILIES:
    for _version, _prefix, _private in ((_pub, _pub_prefix, False), (_prv, _prv_prefix, True)):
        _EXTENDED_KEY_VERSIONS[bytes.fromhex(_version)] = {
            "prefix": _prefix, "private": _private, "network": _net, "script": _script,
            "multisig": _multisig, "public_version": _pub, "private_version": _prv,
        }
del _pub, _prv, _pub_prefix, _prv_prefix, _net, _script, _multisig, _version, _prefix, _private
EXTENDED_ADDRESS_FORMATS = ("p2pkh", "p2sh-p2wpkh", "p2wpkh", "p2tr")
EXTENDED_FORMAT_LABELS = {
    "p2pkh": "P2PKH", "p2sh-p2wpkh": "P2WPKH-P2SH", "p2wpkh": "P2WPKH", "p2tr": "P2TR",
}
# Familias de una clave maestra: proposito -> (seccion, campo de la clave publica,
# tipo de direccion, version publica mainnet, version publica testnet).
EXTENDED_MASTER_FAMILIES = (
    (44, "BIP44", "xpub", "p2pkh", "0488b21e", "043587cf"),
    (49, "BIP49", "ypub", "p2sh-p2wpkh", "049d7cb2", "044a5262"),
    (84, "BIP84", "zpub", "p2wpkh", "04b24746", "045f1cf6"),
    (86, "BIP86", "xpub", "p2tr", "0488b21e", "043587cf"),
)


def _base58check_decode(text):
    if not isinstance(text, str):
        raise ExtendedKeyError("La clave extendida debe ser texto.")
    text = text.strip()
    if not text:
        raise ExtendedKeyError("La clave extendida está vacía.")
    if len(text) > EXTENDED_KEY_MAX_CHARS:
        raise ExtendedKeyError("La clave extendida es demasiado larga.")
    number = 0
    for char in text:
        digit = BASE58_ALPHABET.find(char)
        if digit < 0:
            raise ExtendedKeyError("La clave extendida contiene caracteres que no son Base58.")
        number = number * 58 + digit
    zeros = len(text) - len(text.lstrip("1"))
    raw = b"\x00" * zeros + number.to_bytes((number.bit_length() + 7) // 8, "big")
    if len(raw) <= 4:
        raise ExtendedKeyError("La clave extendida es demasiado corta.")
    body, check = raw[:-4], raw[-4:]
    if hashlib.sha256(hashlib.sha256(body).digest()).digest()[:4] != check:
        raise ExtendedKeyError("El checksum Base58Check de la clave extendida no coincide.")
    return body


def _base58check_encode(payload):
    data = payload + hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    number = int.from_bytes(data, "big")
    digits = ""
    while number:
        number, remainder = divmod(number, 58)
        digits = BASE58_ALPHABET[remainder] + digits
    return "1" * (len(data) - len(data.lstrip(b"\x00"))) + digits


def _extended_with_version(text, version_hex):
    body = _base58check_decode(text)
    return _base58check_encode(bytes.fromhex(version_hex) + body[4:])


def parse_extended_key(text, expected_network=None):
    """Valida la serializacion de una clave extendida y devuelve sus metadatos publicos."""
    if expected_network not in (None, "mainnet", "testnet"):
        raise ValueError("La red debe ser mainnet o testnet.")
    body = _base58check_decode(text)
    if len(body) != EXTENDED_KEY_BYTES:
        raise ExtendedKeyError(
            "Longitud incorrecta: una clave extendida BIP32 serializada ocupa 78 bytes."
        )
    entry = _EXTENDED_KEY_VERSIONS.get(body[:4])
    if entry is None:
        raise ExtendedKeyError(
            "Versión de clave extendida no reconocida (0x" + body[:4].hex() + "). "
            "Se admiten las versiones de Bitcoin registradas en SLIP-0132 para clave única."
        )
    if entry["multisig"]:
        raise ExtendedKeyError(
            "La clave usa el prefijo de multifirma " + entry["prefix"] + ": este programa solo "
            "deriva direcciones de clave única y no admite las variantes Ypub/Zpub/Upub/Vpub "
            "ni sus equivalentes privadas."
        )
    if expected_network is not None and entry["network"] != expected_network:
        raise ExtendedKeyError(
            "La clave " + entry["prefix"] + " pertenece a " + entry["network"]
            + ", pero se solicitó " + expected_network + "."
        )
    depth = body[4]
    fingerprint = body[5:9]
    child_number = int.from_bytes(body[9:13], "big")
    key = body[45:]
    if entry["private"]:
        if key[0] != 0:
            raise ExtendedKeyError("Clave privada mal formada: falta el byte 0x00 inicial.")
        value = int.from_bytes(key[1:], "big")
        if not 0 < value < SECP256K1_ORDER:
            raise ExtendedKeyError("La clave privada está fuera del rango válido de secp256k1.")
    elif key[0] not in (2, 3):
        raise ExtendedKeyError("La clave pública debe estar comprimida (prefijo 02 o 03).")
    if depth == 0 and (fingerprint != bytes(4) or child_number != 0):
        raise ExtendedKeyError(
            "Una clave de profundidad 0 debe tener huella del padre y número de hijo iguales a cero."
        )
    return {
        "prefix": entry["prefix"],
        "network": entry["network"],
        "is_private": entry["private"],
        "script": entry["script"],
        "depth": depth,
        "parent_fingerprint": fingerprint.hex(),
        "child_number": child_number,
        "hardened": child_number >= HARDENED_OFFSET,
        "version": body[:4].hex(),
        "public_version": entry["public_version"],
        "private_version": entry["private_version"],
        "is_master": depth == 0 and entry["private"],
    }


def _extended_key_node(text, info):
    versions = Bip32KeyNetVersions(
        bytes.fromhex(info["public_version"]), bytes.fromhex(info["private_version"])
    )
    try:
        node = Bip32Slip10Secp256k1.FromExtendedKey(text.strip(), key_net_ver=versions)
    except Exception:
        raise ExtendedKeyError(
            "La clave extendida no es válida: no corresponde a un punto de la curva secp256k1."
        ) from None
    if node.IsPublicOnly() == info["is_private"]:
        raise ExtendedKeyError("La clave extendida no coincide con su versión declarada.")
    return node


def _encode_extended_address(public, script, network):
    parameters = bip32_network_parameters(network)
    encoding = BITCOIN_CORE_ENCODING[network]
    if script == "p2pkh":
        return P2PKHAddrEncoder.EncodeKey(public, net_ver=parameters["p2pkh"])
    if script == "p2sh-p2wpkh":
        return P2SHAddrEncoder.EncodeKey(public, net_ver=encoding["p2sh"])
    if script == "p2wpkh":
        return P2WPKHAddrEncoder.EncodeKey(public, hrp=encoding["hrp"])
    if script == "p2tr":
        return P2TRAddrEncoder.EncodeKey(public, hrp=encoding["hrp"])
    raise ValueError("Tipo de dirección no admitido.")


def _wif_for_node(node, network):
    return WifEncoder.Encode(
        node.PrivateKey().Raw().ToBytes(), net_ver=bip32_network_parameters(network)["wif"]
    )


def _master_family_section(root, purpose, field, script, version, network, gap_limit):
    coin = 0 if network == "mainnet" else 1
    account = root.DerivePath(f"{purpose}'/{coin}'/0'")
    chains = {}
    for chain in (0, 1):
        chain_node = account.DerivePath(str(chain))
        items = []
        for index in range(gap_limit):
            node = chain_node.DerivePath(str(index))
            public = node.PublicKey().RawCompressed().ToBytes()
            items.append({
                "index": index,
                "path": f"m/{purpose}'/{coin}'/0'/{chain}/{index}",
                "address": _encode_extended_address(public, script, network),
                "private_key_wif": _wif_for_node(node, network),
                "public_key_hex": node.PublicKey().RawCompressed().ToHex(),
            })
        chains[chain] = items
    return {
        "path_template": f"m/{purpose}'/{coin}'/0'/0/i",
        "change_path_template": f"m/{purpose}'/{coin}'/0'/1/i",
        field: _extended_with_version(account.PublicKey().ToExtended(), version),
        "addresses": chains[0],
        "change_addresses": chains[1],
        "address_type": EXTENDED_FORMAT_LABELS[script],
    }


def _master_legacy_section(root, network, gap_limit):
    parameters = bip32_network_parameters(network)
    account = root.DerivePath("0'")
    chains = {}
    for chain in (0, 1):
        chain_node = account.DerivePath(str(chain))
        items = []
        for index in range(gap_limit):
            node = chain_node.DerivePath(str(index))
            items.append({
                "index": index,
                "path": f"m/0'/{chain}/{index}",
                "address": P2PKHAddrEncoder.EncodeKey(
                    node.PublicKey().RawCompressed().ToBytes(), net_ver=parameters["p2pkh"]),
                "private_key_wif": _wif_for_node(node, network),
                "public_key_hex": node.PublicKey().RawCompressed().ToHex(),
            })
        chains[chain] = items
    standard = "0488b21e" if network == "mainnet" else "043587cf"
    return {
        "path_template": "m/0'/0/i",
        "change_path_template": "m/0'/1/i",
        "xpub": _extended_with_version(account.PublicKey().ToExtended(), standard),
        "addresses": chains[0],
        "change_addresses": chains[1],
        "address_type": "P2PKH",
    }


def _master_core_legacy_profile(root, network, gap_limit):
    parameters = bip32_network_parameters(network)
    encoding = BITCOIN_CORE_ENCODING[network]
    account = root.DerivePath("0'")
    chains = {}
    for chain in (0, 1):
        chain_node = account.DerivePath(f"{chain}'")
        items = []
        for index in range(gap_limit):
            node = chain_node.DerivePath(f"{index}'")
            public = node.PublicKey().RawCompressed().ToBytes()
            items.append({
                "index": index,
                "path": f"m/0'/{chain}'/{index}'",
                "address": P2PKHAddrEncoder.EncodeKey(public, net_ver=parameters["p2pkh"]),
                "address_p2sh_p2wpkh": P2SHAddrEncoder.EncodeKey(public, net_ver=encoding["p2sh"]),
                "address_p2wpkh": P2WPKHAddrEncoder.EncodeKey(public, hrp=encoding["hrp"]),
                "private_key_wif": _wif_for_node(node, network),
                "public_key_hex": node.PublicKey().RawCompressed().ToHex(),
            })
        chains[chain] = items
    return {
        "description": "Billetera HD no descriptor de Bitcoin Core (perfil opcional)",
        "path_template": "m/0'/0'/i'",
        "change_path_template": "m/0'/1'/i'",
        "address_type": "P2PKH",
        "alternate_address_types": ["P2SH-P2WPKH", "P2WPKH"],
        "addresses": chains[0],
        "change_addresses": chains[1],
        "hdseed_wif": None,
        "notes": [
            "Keypath fijo de Bitcoin Core para billeteras no descriptor: todos los niveles endurecidos.",
            "Core deriva este árbol de una semilla de 32 bytes (clave hdseed); con una seed BIP39 de 64 bytes el árbol no coincide con el de una billetera creada por Core.",
            "Las tres codificaciones comparten la misma clave; el tipo que muestra Core depende de su opción de tipo de dirección.",
            "El inspector vuelve a derivar este perfil y lo compara con el reporte (opción 1); no es una verificación independiente.",
        ],
    }


def _master_optional_profiles(root, network, gap_limit, profiles):
    """Perfiles opcionales de una raiz importada; un perfil registrado sin rama falla de forma explicita."""
    result = {}
    for profile in profiles:
        if profile == BITCOIN_CORE_LEGACY_PROFILE:
            result[profile] = _master_core_legacy_profile(root, network, gap_limit)
        else:
            raise RuntimeError(f"Error interno: perfil opcional sin implementacion: {profile!r}")
    return result


def _relative_sections(node, info, network, gap_limit):
    private = info["is_private"]
    declared = info["script"]
    formats = (declared,) if declared else EXTENDED_ADDRESS_FORMATS
    chains = {}
    for chain in (0, 1):
        chain_node = node.DerivePath(str(chain))
        children = []
        for index in range(gap_limit):
            child = chain_node.DerivePath(str(index))
            children.append((index, child, child.PublicKey().RawCompressed().ToBytes()))
        chains[chain] = children
    extended_public = node.PublicKey().ToExtended()
    sections = {}
    for script in formats:
        section = {
            "path_template": "0/i",
            "change_path_template": "1/i",
            "extended_public_key": extended_public,
            "address_type": EXTENDED_FORMAT_LABELS[script],
            "type_certainty": "declarado por la versión" if declared else "indeterminado",
        }
        for chain, name in ((0, "addresses"), (1, "change_addresses")):
            items = []
            for index, child, public in chains[chain]:
                item = {
                    "index": index,
                    "path": f"{chain}/{index}",
                    "address": _encode_extended_address(public, script, network),
                }
                if private:
                    item["private_key_wif"] = _wif_for_node(child, network)
                item["public_key_hex"] = public.hex()
                items.append(item)
            section[name] = items
        sections[EXTENDED_FORMAT_LABELS[script]] = section
    return sections


def derive_from_extended_key(text, network=None, gap_limit=GAP_LIMIT, profiles=()):
    """Deriva direcciones desde una clave extendida importada.

    Clave privada de profundidad 0: las cinco secciones del reporte (y los perfiles
    opcionales). Cualquier otra clave: cadenas 0/i y 1/i relativas a la clave, en el
    tipo declarado por su prefijo o, si el prefijo no lo declara, en los cuatro tipos.
    """
    if type(gap_limit) is not int or gap_limit <= 0:
        raise ValueError("La cantidad de direcciones debe ser un entero positivo.")
    if network not in (None, "mainnet", "testnet"):
        raise ValueError("La red debe ser mainnet o testnet.")
    unknown = [profile for profile in profiles if profile not in OPTIONAL_PROFILES]
    if unknown:
        raise ValueError("Perfil opcional no admitido.")
    if SILENT_PAYMENTS_PROFILE in profiles:
        raise ExtendedKeyError(
            "El perfil SILENT_PAYMENTS requiere una mnemonic o una seed BIP32; "
            "no se admite con una clave extendida importada."
        )
    info = parse_extended_key(text, network)
    network = info["network"]
    node = _extended_key_node(text, info)
    if profiles and not info["is_master"]:
        raise ExtendedKeyError("Los perfiles opcionales requieren una clave privada maestra.")
    result = {"network": network, "key_info": info}
    notes = []
    if info["is_master"]:
        result["mode"] = "master"
        result["extended_public_key"] = _extended_with_version(
            node.PublicKey().ToExtended(), "0488b21e" if network == "mainnet" else "043587cf"
        )
        sections = {}
        for purpose, label, field, script, main_version, test_version in EXTENDED_MASTER_FAMILIES:
            version = main_version if network == "mainnet" else test_version
            sections[label] = _master_family_section(
                node, purpose, field, script, version, network, gap_limit
            )
        sections["BIP32_LEGACY"] = _master_legacy_section(node, network, gap_limit)
        result["sections"] = sections
        if profiles:
            result["optional_profiles"] = _master_optional_profiles(node, network, gap_limit, profiles)
        notes.append("Clave maestra: se derivan las cinco secciones del reporte desde la raíz importada.")
        if info["script"]:
            notes.append(
                "El prefijo " + info["prefix"] + " indica un tipo de dirección, pero una clave de "
                "profundidad 0 genera todas las secciones."
            )
        notes.append("No hay seed: el WIF para sethdseed de Bitcoin Core no puede calcularse.")
    else:
        result["mode"] = "private" if info["is_private"] else "public"
        result["extended_public_key"] = node.PublicKey().ToExtended()
        result["sections"] = _relative_sections(node, info, network, gap_limit)
        if info["script"] is None:
            notes.append(
                "El prefijo " + info["prefix"] + " no declara el tipo de dirección: se muestran "
                "cuatro formatos para la misma clave y solo uno corresponde a la billetera original."
            )
        else:
            notes.append(
                "El prefijo " + info["prefix"] + " declara el tipo " + EXTENDED_FORMAT_LABELS[info["script"]]
                + "; no se muestran otros formatos."
            )
        notes.append(
            f"Profundidad {info['depth']}: se derivan 0/i y 1/i como si fuera una clave de cuenta; "
            "las rutas son relativas a la clave importada."
        )
        if not info["is_private"]:
            notes.append(
                "Clave pública: no hay claves privadas ni WIF, y no se pueden derivar hijos endurecidos."
            )
    result["notes"] = notes
    return result


BIP32_DIRECT_MODE = "bip32_seed_hex"


def parse_bip32_seed_hex(value):
    if not isinstance(value, str):
        raise ValueError("La seed BIP32 debe ser texto hexadecimal.")

    value = value.strip()
    if (
        not 32 <= len(value) <= 128
        or len(value) % 2
        or any(ch not in "0123456789abcdefABCDEF" for ch in value)
    ):
        raise ValueError("La seed BIP32 debe contener de 16 a 64 bytes en hexadecimal.")
    return bytes.fromhex(value)

def build_bip32_direct_context(seed, network, profiles=()):
    master, chain = bip32_master_key(seed)
    data = {
        "coin_type_label": "Bitcoin",
        "network": network,
        "input_mode": BIP32_DIRECT_MODE,
        "bip32_seed_hex": seed.hex(),
        "bip32_root_key": master + chain,
        "bip32_master_key": master,
        "bip32_chain_code": chain,
        "bip32_extended_keys": build_bip32_extended_keys(seed, network),
        "derivations": derive_report_sections(seed, network),
        "gap_limit": GAP_LIMIT,
    }
    data = _insert_after_key(
        data, "input_mode", "fingerprints", derive_fingerprints(bip32_root_node(seed, network), data["derivations"]))
    if profiles:
        data["optional_profiles"] = derive_optional_profiles(seed, network, profiles)
    data["report_notices"] = build_report_notices(data)
    return data

EXTENDED_KEY_MODE = "extended_key"

# Registro unico de modos de entrada: el inspector y las pruebas de coherencia lo contrastan.
MNEMONIC_INPUT_MODES = ("words", "entropy_hex", "entropy_bin", "mnemonic", "mnemonic_incomplete")
INPUT_MODES = MNEMONIC_INPUT_MODES + (BIP32_DIRECT_MODE, EXTENDED_KEY_MODE)
INPUT_MODE_LABELS = {
    "words": "generación aleatoria",
    "entropy_hex": "importación de entropy hexadecimal",
    "entropy_bin": "importación de entropy binaria",
    "mnemonic": "importación de mnemonic",
    "mnemonic_incomplete": "reconstrucción de mnemonic",
}


def build_extended_key_context(key_text, network=None, profiles=()):
    result = derive_from_extended_key(key_text, network, GAP_LIMIT, profiles)
    data = {
        "coin_type_label": "Bitcoin",
        "network": result["network"],
        "input_mode": EXTENDED_KEY_MODE,
        "extended_key_input": key_text.strip(),
        "extended_key_info": result["key_info"],
        "extended_key_mode": result["mode"],
        "extended_key_notes": result["notes"],
        "extended_public_key": result["extended_public_key"],
        "derivations": result["sections"],
        "gap_limit": GAP_LIMIT,
    }
    if "optional_profiles" in result:
        data["optional_profiles"] = result["optional_profiles"]
    fingerprints = extended_key_fingerprints(key_text, result["network"], result)
    if fingerprints is not None:
        data = _insert_after_key(data, "input_mode", "fingerprints", fingerprints)
    data["report_notices"] = build_report_notices(data)
    return data


def build_context(args, interactive=False):
    entropy, mnemonic, recovered, input_mode = resolve_input(args, interactive)
    if input_mode == BIP32_DIRECT_MODE:
        return build_bip32_direct_context(entropy, args.network, _requested_profiles(args))
    if input_mode == EXTENDED_KEY_MODE:
        return build_extended_key_context(entropy, args.network, _requested_profiles(args))
    if input_mode == BIP85_MODE:
        return build_bip85_context(args, entropy)
    seed = mnemonic_seed(mnemonic, args.passphrase)

    bip32_master, bip32_chain_code = bip32_master_key(seed)
    bip32_root_key = bip32_master + bip32_chain_code

    derivations = derive_report_sections(seed, args.network)

    context = {
        "coin_type_label": "Bitcoin",
        "network": args.network,
        "input_mode": input_mode,
        "entropy_bits": len(entropy) * 8,
        "entropy_bin": recovered["entropy_bin"],
        "entropy_hex": recovered["entropy_hex"],
        "entropy_checksum": entropy_checksum_bits(entropy),
        "checksum_valid": recovered["checksum_valid"],
        "mnemonic": mnemonic,
        "mnemonic_valid": True,
        "passphrase_used": bool(args.passphrase),
        "bip39_seed_hex": seed.hex(),
        "bip32_root_key": bip32_root_key,
        "bip32_master_key": bip32_master,
        "bip32_chain_code": bip32_chain_code,
        "bip32_extended_keys": build_bip32_extended_keys(seed, args.network),
        "derivations": derivations,
        "gap_limit": GAP_LIMIT,
    }
    context = _insert_after_key(
        context, "input_mode", "fingerprints", derive_fingerprints(bip32_root_node(seed, args.network), derivations))
    profiles = _requested_profiles(args)
    if profiles:
        context["optional_profiles"] = derive_optional_profiles(seed, args.network, profiles)

    metadata = getattr(
        args,
        "_entropy_generation_metadata",
        None,
    )

    if (
        input_mode == "words"
        and metadata is not None
    ):
        context["entropy_generation"] = metadata

    indicadores = analizar_indicadores_mnemonic(mnemonic)
    context["indicadores_mnemonic"] = indicadores

    generation = getattr(args, "_passphrase_generation", None)
    generated = generation is not None and context["passphrase_used"]
    if generated:
        context["passphrase_generation"] = generation

    if args.audit_passphrase:
        audit = audit_passphrase(args.passphrase)
        if generated:
            audit["classification"] = "generada por el script (palabras BIP39)"
            audit["security_note"] = (
                "Generada con os.urandom: "
                f"{generation['entropy_bits']} bits estimados "
                f"(mínimo {generation['entropy_bits_minimum']} según la selección "
                f"{generation['selection']} y {generation.get('batches_shown', 1)} lote(s))."
            )
        context["passphrase_audit"] = audit

    context["report_notices"] = build_report_notices(context)
    return context

def build_report_notices(data):
    input_mode = data.get("input_mode")
    input_notices = [
        "El formato y checksum BIP39 no certifican por sí solos la imprevisibilidad de una entrada.",
        "No se puede certificar que el usuario haya copiado correctamente la mnemonic o la passphrase.",
    ]
    if input_mode == BIP32_DIRECT_MODE:
        input_notices = [
            "Entrada directa BIP32: no se utilizó mnemonic ni passphrase BIP39.",
            "No se certifica el origen ni la imprevisibilidad de la seed importada.",
        ]
    if input_mode == EXTENDED_KEY_MODE:
        input_notices = [
            "Entrada de clave extendida: no se utilizó mnemonic ni seed; las derivaciones parten de la clave importada.",
            "No se certifica el origen de la clave importada ni que el tipo de dirección mostrado corresponda a la billetera original.",
        ]
    if input_mode == "words":
        info = data.get("entropy_generation")

        if info:
            from entropy_cli_support import (
                generation_notices,
            )

            input_notices.extend(
                generation_notices(info)
            )

        else:
            input_notices.append(
                "La generación utiliza os.urandom "
                "y depende del sistema operativo."
            )
    elif input_mode in {"entropy_hex", "entropy_bin", "mnemonic", "mnemonic_incomplete"}:
        input_notices.append("El origen y la imprevisibilidad del material importado no quedan certificados.")
    if input_mode == "mnemonic_incomplete":
        input_notices.append("El checksum no identifica la palabra original; contrastar la selección con una fuente independiente.")
    if data.get("passphrase_generation"):
        input_notices.extend([
            "La passphrase fue generada por el script con os.urandom y no se almacena en el reporte; sin ella no se puede reconstruir la seed.",
            "La estimación de entropía de la passphrase supone palabras BIP39 uniformes; elegir entre candidatos o pedir otros lotes puede reducirla, y el reporte registra el mínimo estimado.",
        ])
    if data.get("bip85"):
        input_notices.extend(BIP85_REPORT_NOTES)
    return {
        "version": 1,
        "general": [
            "Herramienta educativa y experimental; no auditada para custodia o producción.",
            "No consulta la red Bitcoin ni construye, firma o transmite transacciones.",
            "La ejecución offline no certifica la seguridad del entorno.",
            "El reporte contiene material privado y debe tratarse como secreto.",
            "Las claves extendidas privadas de m y m/0' permiten derivar sus descendientes; no compartirlas.",
            "El cifrado no compensa una contraseña predecible; conservar la contraseña de exportación.",
            "El programa intenta limpiar el historial del proceso Python; no garantiza borrar el shell, scrollback, memoria o copias.",
            "Usar exclusivamente material ficticio en pruebas.",
            "GAP representa la cantidad de direcciones derivadas por cadena (recepción y cambio), desde el índice 0; no realiza descubrimiento de actividad, consultas de saldos ni búsqueda de direcciones usadas.",
            "La terminal muestra solo la primera dirección de cada familia; el reporte privado conserva todas las generadas.",
        ],
        "input": input_notices,
        "privacy": [
            "Las direcciones y claves públicas extendidas pueden facilitar correlación.",
            "Revelar secretos en terminal puede dejarlos en scrollback, capturas o grabaciones.",
        ],
    }


def format_terminal_summary(data):
    modes = INPUT_MODE_LABELS
    if data["input_mode"] == BIP32_DIRECT_MODE:
        lines = [
            "=" * 60,
            "RESUMEN",
            "=" * 60,
            "Entrada: seed BIP32 hexadecimal directa",
            f"Red: {data['network']} · Moneda: {data['coin_type_label']}{fingerprint_summary_suffix(data)}",
            "Seed BIP32: oculta",
            "",
            "Vista de terminal: primera dirección de cada ruta, índice 0",
        ]
        for name, item in data["derivations"].items():
            lines.extend([
                "",
                f"[{name} · {item['address_type']}]",
                f"  Ruta:      {item['path_template']}",
            ])
            for key in ("xpub", "ypub", "zpub"):
                if key in item:
                    lines.append(f"  Extendida: {item[key]}")
            lines.append(f"  Dirección: {item['addresses'][0]['address']}")
        lines.extend(optional_profile_summary_lines(data))
        lines.extend(bip85_summary_lines(data))
        return "\n".join(lines)
    if data["input_mode"] == EXTENDED_KEY_MODE:
        info = data["extended_key_info"]
        kinds = {
            "master": "clave privada maestra",
            "private": "clave privada",
            "public": "clave pública",
        }
        lines = [
            "=" * 60,
            "RESUMEN",
            "=" * 60,
            "Entrada: clave extendida importada",
            f"Red: {data['network']} · Moneda: {data['coin_type_label']}{fingerprint_summary_suffix(data)}",
            f"Clave: {info['prefix']} · {kinds[data['extended_key_mode']]} · profundidad {info['depth']}",
            "Clave extendida importada: oculta" if info["is_private"] else "Clave extendida importada: pública",
        ]
        if data["extended_key_mode"] != "master":
            lines.append(f"Clave pública extendida: {data['extended_public_key']}")
        lines.append("")
        lines.extend("Nota: " + note for note in data["extended_key_notes"])
        lines.extend(["", "Vista de terminal: primera dirección de cada formato, índice 0"])
        for name, item in data["derivations"].items():
            lines.extend([
                "",
                f"[{name} · {item['address_type']}]",
                f"  Ruta:      {item['path_template']}",
            ])
            if "type_certainty" in item:
                lines.append(f"  Tipo:      {item['type_certainty']}")
            for key in ("xpub", "ypub", "zpub"):
                if key in item:
                    lines.append(f"  Extendida: {item[key]}")
            lines.append(f"  Dirección: {item['addresses'][0]['address']}")
        lines.extend(optional_profile_summary_lines(data))
        lines.extend(bip85_summary_lines(data))
        return "\n".join(lines)
    valid = bool(data["mnemonic_valid"] and data["checksum_valid"])
    valid = valid and data.get("indicadores_mnemonic", {}).get("valid", True)
    status = "válido" if valid else "NO válido"
    count = len(data["mnemonic"].split())
    phrase_status = "utilizada" if data["passphrase_used"] else "no utilizada"
    if data.get("passphrase_generation"):
        phrase_status = "utilizada (generada por el script; no se guarda en el reporte)"
    lines = [
        "\n" + "=" * 60,
        "RESUMEN",
        "=" * 60,
        "Entrada: " + modes.get(data["input_mode"], data["input_mode"]),
        f"Red: {data['network']} · Moneda: {data['coin_type_label']}{fingerprint_summary_suffix(data)}",
        f"BIP39: {status} · {count} palabras",
        "Mnemonic: oculta",
        f"Passphrase BIP39: {phrase_status}",
    ]
    lines.extend(
        entropy_generation_lines(data)
    )
    if "passphrase_audit" in data:
        lines.append("Auditoría de passphrase: incluida en el reporte")
    lines.extend(["", "Vista de terminal: primera dirección de cada ruta, índice 0"])
    for name, item in data["derivations"].items():
        lines.extend(["", f"[{name} · {item.get('address_type', '')}]",
                      f"  Ruta:      {item['path_template']}"])
        for key in ("xpub", "ypub", "zpub"):
            if key in item:
                lines.append(f"  Extendida: {item[key]}")
        lines.append(f"  Dirección: {item['addresses'][0]['address']}")
    lines.extend(optional_profile_summary_lines(data))
    lines.extend(bip85_summary_lines(data))
    return "\n".join(lines)


def _quote_terminal_command(arguments, windows=False):
    if windows:
        return "& " + " ".join("'" + str(arg).replace("'", "''") + "'" for arg in arguments)
    return shlex.join([str(arg) for arg in arguments])


def format_export_help(final_path, data, output_format, *, windows=None):
    if windows is None:
        windows = os.name == "nt"
    inspector = pathlib.Path(__file__).resolve().parent / "inspeccionar_reporte_cifrado.py"
    path = str(pathlib.Path(final_path).expanduser().resolve())
    command = [
        sys.executable, str(inspector), path,
        "--format", output_format,
        "--network", data["network"],
        "--input-mode", data["input_mode"],
    ]
    if data["input_mode"] not in (BIP32_DIRECT_MODE, EXTENDED_KEY_MODE):
        pos = command.index("--network")
        command[pos:pos] = ["--words", str(len(data["mnemonic"].split()))]
    return "\n".join([
        "\n" + "-" * 60,
        "✓ Reporte cifrado guardado",
        f"  Archivo: {final_path}",
        f"  Contenido interno: {output_format.upper()}",
        "  Datos privados y advertencias: incluidos en el reporte",
        "",
        "Conserva la contraseña de exportación: se necesita para descifrarlo.",
        "",
        "REVISAR EL REPORTE",
        "Un único comando abre el menú de inspección:",
        _quote_terminal_command(command, windows),
        "",
        "[1] Verificar sin mostrar · [2] Ventana temporal · [3] Revelar aquí",
        "[4] Visor gráfico de solo lectura",
        "[5] Abrir en editor externo — ADVERTENCIA: crea una copia temporal sin cifrar",
        "[Q] Salir",
        "La contraseña se solicita al elegir una operación; no se incluye en el comando.",
        "Solo la opción 1 realiza las comprobaciones de coherencia del inspector.",
        "Inspector disponible en Linux.",
        "Opción 2: GNOME Terminal · Opción 4: Tk · Opción 5: xdg-open y aplicación de texto.",
    ])

def format_report(data, terminal_mode=True, hide_sensitive=True, show_all=False):

    if terminal_mode and data["input_mode"] in (BIP32_DIRECT_MODE, EXTENDED_KEY_MODE):
        return format_terminal_summary(data)

    if terminal_mode and hide_sensitive and not show_all:
        return format_terminal_summary(data)

    if show_all:
        hide_sensitive = False

    lines = [
        "\nOffline BIP39 Seed Report",
        "NO ES UNA WALLET: no consulta red, no firma ni transmite transacciones.",
        "El proyecto no está auditado para producción.",
        "========================================",
        f"Coin type       : {data['coin_type_label']}",
        f"Input mode      : {data['input_mode']}",
        f"Network         : {data['network']}",
    ]
    lines.extend(fingerprint_report_lines(data))
    lines.extend(bip85_report_lines(data, hide_sensitive))

    if data["input_mode"] == BIP32_DIRECT_MODE:
        lines.extend([
            "----------------------------------------",
            "ENTRADA DIRECTA BIP32",
            "----------------------------------------",
            "BIP39: no aplica",
            f"BIP32 seed hex   : {data['bip32_seed_hex']}",
            f"BIP32 root key   : {data['bip32_root_key']}",
        ])
    elif data["input_mode"] == EXTENDED_KEY_MODE:
        info = data["extended_key_info"]
        lines.extend([
            "----------------------------------------",
            "ENTRADA DE CLAVE EXTENDIDA",
            "----------------------------------------",
            "BIP39: no aplica",
            f"Extended key mode  : {data['extended_key_mode']}",
            f"Extended key prefix: {info['prefix']} · profundidad {info['depth']}",
            f"Extended key input : {data['extended_key_input']}",
            f"Extended public key: {data['extended_public_key']}",
        ])
        lines.extend("Nota               : " + note for note in data["extended_key_notes"])
    else:
        lines.extend(
            entropy_generation_lines(data)
        )

        if not hide_sensitive or not terminal_mode:
            lines.extend([
                f"Entropy bits    : {data['entropy_bits']}",
                f"Entropy binary  : {data['entropy_bin']}",
                f"Entropy hex     : {data['entropy_hex']}",
                f"Checksum BIP39  : {data['entropy_checksum']}",
                f"Checksum valid  : {data['checksum_valid']}",
            ])
        else:
            lines.extend([
                "Entropy bits    : [OCULTO - ver archivo desencriptado]",
                "Entropy binary  : [OCULTO - ver archivo desencriptado]",
                "Entropy hex     : [OCULTO - ver archivo desencriptado]",
                "Checksum BIP39  : [OCULTO - ver archivo desencriptado]",
                "Checksum valid  : [OCULTO - ver archivo desencriptado]",
            ])

        if "indicadores_mnemonic" in data:
            ind = data["indicadores_mnemonic"]

            lines.extend([
                "----------------------------------------",
                "VALIDACIÓN BIP39 E INDICADORES DE PATRÓN",
                "----------------------------------------",
            ])

            if not ind["valid"]:
                lines.append(
                    f"Validación BIP39: inválida ({ind['error']})"
                )
            else:
                lines.extend([
                    "Validación BIP39: válida",
                    f"Palabras: {ind['word_count']}",
                    (
                        f"Palabras únicas: "
                        f"{ind['unique_words']}/{ind['word_count']}"
                    ),
                    f"Repeticiones totales: {ind['repeated_total']}",
                    (
                        "Palabras con repeticiones: "
                        f"{ind['repeated_word_count']}"
                    ),
                    (
                        "Índices consecutivos observados: "
                        f"{ind['consecutive_indexes']}"
                    ),
                    (
                        "Repeticiones consecutivas: "
                        f"{ind['consecutive_repetitions']}"
                    ),
                   "Indicadores:",
                ])

                for message in ind["indicators"]:
                    lines.append(f"- {message}")

                lines.extend([
                    "Límite:",
                    ind["limitation"],
                ])

                if data.get("input_mode") == "mnemonic":
                    lines.extend([
                        "Origen de entropy: desconocido.",
                        (
                            "La validación BIP39 confirma formato y checksum, "
                            "pero no puede certificar que la mnemonic importada "
                            "fuera generada con una fuente aleatoria segura."
                        ),
                    ])

        if "passphrase_audit" in data:
            pa = data["passphrase_audit"]
            lines.extend([
                "----------------------------------------",
                "AUDITORÍA DE PASSPHRASE",
                "----------------------------------------",
                f"Estado                 : {'presente' if pa['present'] else 'vacía'}",
                f"Caracteres             : {pa['characters']}",
                f"Bytes UTF-8            : {pa['utf8_bytes']}",
                f"Caracteres distintos   : {pa['unique_characters']}",
                f"Minúsculas             : {pa['has_lowercase']}",
                f"Mayúsculas             : {pa['has_uppercase']}",
                f"Dígitos                : {pa['has_digits']}",
                f"Símbolos               : {pa['has_symbols']}",
                f"Espacios               : {pa['has_spaces']}",
                f"Clasificación          : {pa['classification']}",
                f"Nota                   : {pa['security_note']}",
            ])

        lines.extend([
            "----------------------------------------",
            "Mnemonic",
            "----------------------------------------",
        ])

        if not hide_sensitive or not terminal_mode:
            lines.append(data["mnemonic"])
        else:
            word_count = len(data["mnemonic"].split())
            lines.append(f"[{word_count} palabras - OCULTO - ver archivo desencriptado]")

        lines.extend([
            f"\nMnemonic valid   : {data['mnemonic_valid']}",
            f"Passphrase used  : {data['passphrase_used']}",
        ])

        generation = data.get("passphrase_generation")
        if generation:
            lines.extend([
                "Passphrase origen: generada por el script (no se guarda en este reporte)",
                (
                    f"Passphrase palabras: {generation['word_count']} · bits estimados: "
                    f"{generation['entropy_bits']} (mínimo {generation['entropy_bits_minimum']})"
                ),
                f"Passphrase selección: {generation['selection']}",
                f"Passphrase lotes vistos: {generation.get('batches_shown', 1)}",
                "Passphrase fuente: os.urandom con la lista BIP39 en inglés",
            ])

        if not hide_sensitive or not terminal_mode:
            lines.extend([
                f"BIP39 seed hex   : {data['bip39_seed_hex']}",
                f"BIP32 root key   : {data['bip32_root_key']}",
            ])
        else:
            lines.extend([
                "BIP39 seed hex   : [OCULTO - ver archivo desencriptado]",
                "BIP32 root key   : [OCULTO - ver archivo desencriptado]",
            ])

    lines.append("----------------------------------------")

    if not terminal_mode and "bip32_extended_keys" in data:
        lines.extend(["", "CLAVES EXTENDIDAS BIP32 — REPORTE PRIVADO"])
        for label, key in (("Raíz", "root"), ("Cuenta legacy endurecida", "legacy_account")):
            node = data["bip32_extended_keys"][key]
            lines.extend([
                f"Nodo             : {label}",
                f"Ruta del nodo    : {node['path']}",
                f"Red del nodo     : {node['network']}",
                f"Clave extendida privada : {node['extended_private_key']}",
                f"Clave extendida pública : {node['extended_public_key']}",
            ])

    gap = data.get("gap_limit", GAP_LIMIT)

    for name, item in data["derivations"].items():
        address_type = item.get("address_type", "")
        display_name = f"[{name}] ({address_type})" if address_type else f"[{name}]"
        
        lines.extend([
            display_name,
            f"Path template    : {item['path_template']}",
        ])
        if not terminal_mode:
            lines.append(f"GAP — Direcciones derivadas por cadena: {gap}")

        if "type_certainty" in item:
            lines.append(f"Tipo de dirección   : {item['type_certainty']}")
        if "extended_public_key" in item:
            lines.append(f"Extended public key : {item['extended_public_key']}")
        if "xpub" in item:
            lines.append(f"Extended public key : {item['xpub']}")
        if "ypub" in item:
            lines.append(f"Extended public key : {item['ypub']}")
        if "zpub" in item:
            lines.append(f"Extended public key : {item['zpub']}")

        if terminal_mode:
            first = item["addresses"][0]
            if not hide_sensitive or not terminal_mode:
                lines.extend([
                    f"Address (0)      : {first['address']}",
                    f"Private key WIF   : {first['private_key_wif']}",
                    f"Public key hex    : {first['public_key_hex']}",
                ])
            else:
                lines.append(f"Address (0)      : {first['address']}")
                lines.append("Private key WIF   : [OCULTO - ver archivo desencriptado]")
                lines.append("Public key hex    : [OCULTO - ver archivo desencriptado]")
        else:
            for label, addresses_key, template_key in (
                ("Recepción", "addresses", "path_template"),
                ("Cambio", "change_addresses", "change_path_template"),
            ):
                lines.extend([
                    f"Cadena           : {label}",
                    f"Ruta de cadena   : {item[template_key]}",
                ])
                for addr_info in item[addresses_key]:
                    lines.extend([
                        f"Index            : {addr_info['index']}",
                        f"Path             : {addr_info['path']}",
                        f"Address          : {addr_info['address']}",
                    ])
                    if "private_key_wif" in addr_info:
                        lines.append(f"Private key WIF   : {addr_info['private_key_wif']}")
                    lines.append(f"Public key hex    : {addr_info['public_key_hex']}")

        lines.append("----------------------------------------")

    lines.extend(optional_profile_report_lines(data, terminal_mode, hide_sensitive))

    if not terminal_mode:
        lines.extend([
            "ADVERTENCIA, este script:",
            "no puede certificar que una entropía manual ingresada por el usuario sea imprevisible.",
            "no puede certificar que el entorno operativo donde se ejecuta el script no esté comprometido.",
            "no puede certificar que un usuario no haya copiado mal la passphrase o la mnemonic.",
            "\nLa ejecución offline, un entorno confiable y una fuente de "
            "entropía adecuada son condiciones necesarias, no una garantía "
            "de seguridad.",
            "el script intenta limpiar el historial del proceso Python actual.",
            "\n- Use el script con prudencia.",
        ])

        notices = data.get("report_notices") or build_report_notices(data)
        lines.extend(["", "AVISOS DEL REPORTE"])
        for group in ("general", "input", "privacy"):
            lines.append(group + ":")
            lines.extend("- " + message for message in notices[group])

    return "\n".join(lines)


def print_report(data, show_all=False):
    print(format_report(data, terminal_mode=True, hide_sensitive=not show_all, show_all=show_all))


def export_seed_report(data, output_path, output_format, password):
    if output_format == "json":
        content = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    else:
        content = format_report(data, terminal_mode=False, hide_sensitive=False) + "\n"

    payload = _encrypt_report_content(content, password)
    return _write_report_payload(output_path, payload, sequential=True)


def load_vectors(vectors_path):
    with open(vectors_path, "r", encoding="utf-8") as f:
        return json.load(f)


def run_bip39_test_vectors(vectors_path):
    """Ejecuta una suite inglesa no vacía; no verifica el cuarto campo BIP32."""
    try:
        vectors = load_vectors(vectors_path)
    except OSError:
        raise ValueError("No se pudo abrir o leer el archivo de vectores.") from None
    except UnicodeError:
        raise ValueError("El archivo de vectores no es UTF-8 válido.") from None
    except json.JSONDecodeError:
        raise ValueError("El archivo de vectores no contiene JSON válido.") from None

    if isinstance(vectors, dict):
        if "english" not in vectors:
            raise ValueError("La suite debe contener el bloque 'english'.")
        vectors = vectors["english"]

    if not isinstance(vectors, list) or not vectors:
        raise ValueError("La suite debe ser una lista no vacía de vectores.")

    hex_digits = set("0123456789abcdefABCDEF")
    prepared = []
    for i, vector in enumerate(vectors, start=1):
        if not isinstance(vector, list) or len(vector) not in (3, 4):
            raise ValueError(f"Vector {i}: se esperan 3 o 4 campos.")
        if any(not isinstance(field, str) or not field.strip() for field in vector):
            raise ValueError(f"Vector {i}: los campos deben ser textos no vacíos.")

        entropy_hex, expected_mnemonic, expected_seed = vector[:3]
        if (
            len(entropy_hex) * 4 not in VALID_ENTROPY_BITS
            or any(char not in hex_digits for char in entropy_hex)
        ):
            raise ValueError(f"Vector {i}: entropy hexadecimal no válida para BIP39.")
        if (
            len(expected_seed) != 128
            or any(char not in hex_digits for char in expected_seed)
        ):
            raise ValueError(f"Vector {i}: la seed debe contener 64 bytes hexadecimales.")

        prepared.append((
            bytes.fromhex(entropy_hex),
            expected_mnemonic,
            bytes.fromhex(expected_seed),
        ))

    executed = 0
    for i, (entropy, expected_mnemonic, expected_seed) in enumerate(prepared, start=1):
        mnemonic = entropy_to_mnemonic(entropy)
        if mnemonic != expected_mnemonic:
            raise AssertionError(f"Vector {i}: mnemonic no coincide.")
        if mnemonic_seed(mnemonic, "TREZOR") != expected_seed:
            raise AssertionError(f"Vector {i}: seed no coincide.")
        if mnemonic_to_entropy(mnemonic)["entropy"] != entropy:
            raise AssertionError(f"Vector {i}: entropía no coincide en round-trip.")
        executed += 1

    print(f"Test vectors BIP39: OK ({executed} casos)")


class SensitiveCLIAction(argparse.Action):
    """Registra opciones sensibles suministradas explícitamente."""

    def __call__(
        self,
        parser,
        namespace,
        values,
        option_string=None,
    ):
        supplied = set(
            getattr(namespace, "_sensitive_cli_options", ())
        )
        supplied.add(self.dest)

        setattr(
            namespace,
            "_sensitive_cli_options",
            supplied,
        )
        setattr(namespace, self.dest, values)


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Offline BIP39 Seed Report: generación, validación y reporte "
            "de material BIP39/BIP32 sin conexión."
        ),
        allow_abbrev=False,
    )
    parser.add_argument("-w", "--words", type=int, choices=[12, 15, 18, 21, 24], default=None,
                        help="Genera una mnemonic nueva con el número de palabras indicado.")
    parser.add_argument(
        "--entropy-mode",
        choices=[
            "redundant",
            "current",
        ],
        default="redundant",
        help=(
            "Modo de generacion automatica "
            "(preferido: redundant, experimental). "
            "No modifica entropy ni mnemonics importadas."
        ),
    )

    parser.add_argument(
        "--entropy-timeout",
        type=parse_entropy_timeout,
        default=10.0,
        metavar="SEGUNDOS",
        help=(
            "Tiempo de espera por proveedor del "
            "modo redundante "
            "(predeterminado: 10)."
        ),
    )
    parser.add_argument(
        "--entropy-bin",
        default="",
        action=SensitiveCLIAction,
        help=(
            "Entropy binaria de prueba. Requiere "
            "--allow-insecure-cli-secrets."
        ),
    )
    parser.add_argument(
        "--entropy-hex",
        default="",
        action=SensitiveCLIAction,
        help=(
            "Entropy hexadecimal de prueba. Requiere "
            "--allow-insecure-cli-secrets."
        ),
    )
    parser.add_argument(
        "--mnemonic",
        default="",
        action=SensitiveCLIAction,
        help=(
            "Mnemonic de prueba por argumentos. Requiere "
            "--allow-insecure-cli-secrets."
        ),
    )
    parser.add_argument(
        "--mnemonic-incomplete",
        default="",
        action=SensitiveCLIAction,
        help=(
            "Mnemonic incompleta de prueba por argumentos. Requiere "
            "--allow-insecure-cli-secrets."
        ),
    )
    parser.add_argument(
        "-p",
        "--passphrase",
        default="",
        action=SensitiveCLIAction,
        help=(
            "Passphrase de prueba por argumentos. Requiere "
            "--allow-insecure-cli-secrets."
        ),
    )
    parser.add_argument(
        "--allow-insecure-cli-secrets",
        action="store_true",
        help=(
            "Permite opciones sensibles por argumentos exclusivamente "
            "para pruebas controladas con datos ficticios. "
            "No evita exposición en historial, procesos o registros."
        ),
    )
    parser.add_argument(
        "-i",
        "--interactive",
        action="store_true",
        help=(
            "Modo interactivo: solicita secretos sin eco en una TTY. "
            "No protege un sistema comprometido ni secretos ya pasados por CLI."
        ),
    )
    parser.add_argument("--audit-passphrase", action="store_true",
                        help="Muestra una auditoría descriptiva de la passphrase.")
    parser.add_argument("--run-tests", action="store_true",
                        help="Ejecuta los test vectors BIP39 oficiales y termina.")
    parser.add_argument("--vectors-file", default=DEFAULT_VECTORS_FILE,
                        help="Archivo JSON de test vectors BIP39.")
    parser.add_argument("-n", "--network", choices=["mainnet", "testnet"], default=None,
                        help="Red Bitcoin: mainnet o testnet. Sin -n, se usa mainnet.")
    parser.add_argument("-f", "--format", choices=["txt", "json"], default="json")
    parser.add_argument(
        "-o",
        "--output",
        default=DEFAULT_OUTPUT_PATH,
        help=(
            "Ruta del reporte cifrado "
            "(predeterminado: output/bip39_seed_report.json)."
        ),
    )
    parser.add_argument(
        "--bitcoin-core-legacy",
        action="store_true",
        help=(
            "Añade al reporte el perfil opcional de billetera HD no descriptor de "
            "Bitcoin Core (m/0'/0'/k' y m/0'/1'/k'); no sustituye las cinco secciones."
        ),
    )
    parser.add_argument(
        "--silent-payments",
        action="store_true",
        help=(
            "Añade al reporte el perfil opcional de pagos silenciosos BIP-352 (receptor sin etiquetas, cuenta 0): "
            "dirección en la vista compacta y claves de escaneo y gasto solo en el reporte cifrado. "
            "Requiere mnemonic o seed BIP32; no se admite con una clave extendida. "
            "En el modo interactivo se pregunta si no se indica."
        ),
    )
    parser.add_argument(
        "--bip85",
        choices=BIP85_CLI_APPLICATIONS,
        default=None,
        help=(
            "Deriva una clave hija BIP-85 de una mnemonic existente (el padre, que no se guarda): mnemonic BIP39, "
            "seed HD en WIF o xprv. El padre se pide sin eco en el modo interactivo; para pruebas con datos ficticios, "
            "--mnemonic con --allow-insecure-cli-secrets. La passphrase del padre es opcional."
        ),
    )
    parser.add_argument(
        "--bip85-words",
        type=int,
        choices=sorted(BIP85_MNEMONIC_ENTROPY_BYTES),
        default=None,
        help="Palabras de la mnemonic hija (12, 18 o 24; predeterminado 12). Solo con --bip85 bip39.",
    )
    parser.add_argument(
        "--bip85-index",
        type=parse_bip85_index,
        default=None,
        metavar="INDICE",
        help="Índice BIP-85 de 0 a 2147483647 (predeterminado 0). Requiere --bip85.",
    )
    parser.add_argument("--show-all", action="store_true",
                        help=("Revela secretos y detalles de la vista de terminal del recorrido BIP39; mantiene la primera "
                              "dirección por familia. Con seed BIP32 directa o clave extendida la vista "
                              "sigue compacta."))
    args = parser.parse_args()
    try:
        validate_bip85_arguments(args)
    except ValueError as exc:
        parser.error(str(exc))
    args.review_entries = _review_enabled(args.interactive)
    args.edit_entries = args.review_entries and _editing_available()

    supplied_secret_options = set(
        getattr(args, "_sensitive_cli_options", ())
    )

    option_labels = {
        "entropy_bin": "--entropy-bin",
        "entropy_hex": "--entropy-hex",
        "mnemonic": "--mnemonic",
        "mnemonic_incomplete": "--mnemonic-incomplete",
        "passphrase": "--passphrase",
    }

    supplied_labels = ", ".join(
        option_labels[name]
        for name in sorted(supplied_secret_options)
    )

    if args.run_tests and supplied_secret_options:
        parser.error(
            "--run-tests no admite opciones sensibles por argumentos. "
            "Ejecuta los vectores por separado."
        )

    if (
        supplied_secret_options
        and not args.allow_insecure_cli_secrets
    ):
        parser.error(
            "Opciones sensibles por CLI bloqueadas: "
            + supplied_labels
            + ". Introduce los valores mediante el modo interactivo. "
            "Para pruebas con datos ficticios, utiliza "
            "--allow-insecure-cli-secrets."
    )

    if args.run_tests:
        try:
            run_bip39_test_vectors(args.vectors_file)
        except (ValueError, AssertionError) as exc:
            print(f"Error en los vectores BIP39: {exc}", file=sys.stderr)
            sys.exit(1)
        return

    if supplied_secret_options:
        print(
            "ADVERTENCIA: se autorizó el uso de opciones sensibles "
            "por argumentos para pruebas: "
            + supplied_labels
            + ". Los valores pueden quedar en historial, procesos "
            "o registros. Usar -i no elimina esa exposición."
        )


    if not CRYPTO_AVAILABLE:
        print("\n❌ ERROR: La librería 'cryptography' es requerida pero no está instalada.")
        print("    Instala con: pip3 install cryptography")
        print("    El script NO puede continuar sin encriptación.\n")
        sys.exit(1)

    try:
        check_report_destination(args.output)
    except OSError as exc:
        detail = exc.strerror or str(exc) or type(exc).__name__
        print("\n❌ La carpeta de salida no permite publicar el reporte: " + detail)
        print("   Destino solicitado: " + repr(str(args.output)))
        print("   Se requiere escribir en la carpeta y un sistema de archivos con enlaces duros.")
        print(
            "   No se solicitó ninguna contraseña ni se generó material. "
            "Elige otra carpeta con -o/--output."
        )
        sys.exit(1)

    print("\n" + "=" * 60)
    print("BIP39 SEED REPORT — LABORATORIO OFFLINE")
    print("=" * 60)
    print("Proyecto educativo. No es una wallet. Utilizalo con prudencia.")
    print(
        "\nLa vista compacta no muestra todos los datos generados.\n"
        "Inspecciona el reporte cifrado para consultar la mnemonic, claves\n"
        "privadas y demás información omitida en pantalla. Al finalizar se\n"
        "mostrará el comando de inspección; necesitas la contraseña de exportación."
    )
    print("\nVERIFICACIÓN BIP39")
    ok_official = verify_against_bip39_official(verbose=False)
    
    if not ok_official:
        print(
            "\nOperación cancelada: falló la verificación "
            "local de la wordlist BIP39."
        )
        sys.exit(1)

    print("  Lista embebida: 2048 palabras · hash local correcto")
    print("\nEXPORTACIÓN CIFRADA")
    print("  Cifrado: AES-256-GCM · KDF: scrypt\n")
    if args.show_all:
        print(
            "ATENCIÓN: --show-all revelará secretos en esta terminal en el recorrido BIP39; "
            "con seed BIP32 directa o clave extendida la vista sigue compacta.\n"
        )

    try:
        encrypt_password = get_secure_input(
            "Contraseña para cifrar el reporte: "
        )
        confirm_password = get_secure_input(
            "Confirmar contraseña: "
        )

        if encrypt_password != confirm_password:
            print("\nLas contraseñas no coinciden. Operación cancelada.")
            sys.exit(1)

        if len(encrypt_password) < 8:
            print("\nADVERTENCIA: la contraseña tiene menos de 8 caracteres.")
            print(
                "La longitud por sí sola no certifica su fuerza. "
                "Utiliza una contraseña de cifrado imprevisible."
            )

            decision = timed_menu_choice(
                "¿Continuar de todos modos? [y/N]: ",
                choices={"y", "n", ""},
            )

            if decision != "y":
                print("\nOperación cancelada.")
                sys.exit(1)

    except InputTimeoutError as exc:
        print(f"\n{exc}")
        print("Operación cancelada antes de generar el reporte.")
        sys.exit(1)
    except (EOFError, KeyboardInterrupt):
        print("\nOperación cancelada durante la entrada de contraseña.")
        sys.exit(1)
    except ValueError:
        print("\nError de entrada: la respuesta no es válida.")
        print("Operación cancelada antes de generar el reporte.")
        sys.exit(1)
    except RuntimeError as exc:
        print(f"\nError de entrada: {exc}")
        print("Operación cancelada antes de generar el reporte.")
        sys.exit(1)

    print()


    try:
        data = build_context(args, interactive=args.interactive)
    except InputTimeoutError as exc:
        print(f"\n{exc}")
        print("Operación cancelada; no se exportó ningún resultado.")
        sys.exit(1)
    except InputCancelledError as exc:
        print(f"\nOperación cancelada: {exc}")
        sys.exit(1)
    except (EOFError, KeyboardInterrupt):
        print("\nOperación cancelada por el usuario.")
        sys.exit(1)
    except (ValueError, RuntimeError) as exc:
        print(f"\nError: {exc}")
        print("No se exportó ningún resultado.")
        sys.exit(1)

    print_report(data, show_all=args.show_all)

    attempt_clear_history()

    try:
        final_path = export_seed_report(
            data,
            args.output,
            args.format,
            password=encrypt_password,
        )
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"\nNo se pudo completar la exportación: {exc}")
        print("No se confirmó la creación del reporte cifrado.")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nExportación interrumpida.")
        print("No se confirmó la creación del reporte cifrado.")
        sys.exit(1)


    print(format_export_help(final_path, data, args.format))

if __name__ == "__main__":
    main()
