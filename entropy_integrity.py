"""Comprobacion de integridad y de runtime de los auxiliares de entropia.

No adquiere bytes ni genera palabras. Para cada proveedor habilitado verifica,
antes de lanzarlo, que sus auxiliares coincidan con los hashes registrados y que
su runtime responda; un proveedor que no pasa la comprobacion se deshabilita
(queda en None, es decir, no disponible) y la politica continua con los demas.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import hashlib

from entropy_policy import PROVIDER_ORDER


ROOT = pathlib.Path(__file__).resolve().parent

MANIFEST_NAME = "entropy_helpers.sha256"
CLASS_RECORD_NAME = "classes.sha256"
PROVIDER_CLASS = "JavaEntropyProvider.class"
PROBE_CLASS = "JavaEntropyProbe.class"
JAVA_SOURCE = "entropy_helpers/JavaEntropyProvider.java"

MIN_JAVA_MAJOR = 11
MAX_SOURCE_BYTES = 1048576
MAX_CLASS_BYTES = 1048576
MAX_RECORD_BYTES = 4096
PROBE_TIMEOUT = 10.0

PROVIDER_SOURCES = {
    "python_os": (
        "entropy_helpers/python_entropy_provider.py",
    ),
    "python_secrets": (
        "entropy_helpers/python_entropy_provider.py",
    ),
    "java_secure_random": (
        "entropy_helpers/JavaEntropyProvider.java",
    ),
    "javascript_webcrypto": (
        "entropy_helpers/webcrypto_provider.cjs",
    ),
}

MANIFEST_FILES = tuple(
    sorted(
        {
            relative
            for files in PROVIDER_SOURCES.values()
            for relative in files
        }
    )
)

_HASH_LINE = re.compile(
    r"^([0-9a-f]{64})  ([A-Za-z0-9_./-]+)$"
)

_JAVA_VERSION = re.compile(
    r'version "(\d+)(?:\.(\d+))?'
)

_NODE_VERSION = re.compile(
    r"^v\d+\.\d+\.\d+"
)


class IntegrityConfigError(ValueError):
    """El manifiesto falta o no es valido; la operacion debe detenerse."""


def _clean_environment():
    return {
        "PATH": os.defpath,
        "LANG": "C",
        "LC_ALL": "C",
    }


def file_sha256(path, limit):
    path = pathlib.Path(path)

    if path.is_symlink() or not path.is_file():
        raise OSError("No es un archivo regular.")

    digest = hashlib.sha256()
    size = 0

    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(65536)

            if not chunk:
                break

            size += len(chunk)

            if size > limit:
                raise OSError("Archivo demasiado grande.")

            digest.update(chunk)

    return digest.hexdigest()


def _read_small_text(path, limit):
    path = pathlib.Path(path)

    if path.is_symlink() or not path.is_file():
        raise OSError("No es un archivo regular.")

    with open(path, "rb") as handle:
        raw = handle.read(limit + 1)

    if len(raw) > limit:
        raise OSError("Archivo demasiado grande.")

    try:
        return raw.decode("ascii")
    except UnicodeDecodeError:
        raise OSError("Texto no ASCII.") from None


def parse_hash_file(text):
    entries = {}

    for line in text.splitlines():
        match = _HASH_LINE.match(line)

        if match is None:
            raise IntegrityConfigError(
                "Linea de hashes no admitida."
            )

        digest, name = match.groups()

        if name in entries:
            raise IntegrityConfigError(
                "Entrada duplicada en el archivo de hashes."
            )

        entries[name] = digest

    if not entries:
        raise IntegrityConfigError(
            "El archivo de hashes esta vacio."
        )

    return entries


def manifest_text(root=ROOT):
    root = pathlib.Path(root)

    return "".join(
        file_sha256(root / relative, MAX_SOURCE_BYTES)
        + "  "
        + relative
        + "\n"
        for relative in MANIFEST_FILES
    )


def update_manifest(root=ROOT):
    """Reescribe el manifiesto versionado con los hashes actuales."""

    root = pathlib.Path(root)
    text = manifest_text(root)
    destination = root / MANIFEST_NAME
    temporary = root / (MANIFEST_NAME + ".tmp")

    with open(temporary, "w", encoding="ascii", newline="\n") as handle:
        handle.write(text)

    os.replace(temporary, destination)

    return parse_hash_file(text)


def read_manifest(root=ROOT):
    root = pathlib.Path(root)

    try:
        entries = parse_hash_file(
            _read_small_text(
                root / MANIFEST_NAME,
                MAX_RECORD_BYTES,
            )
        )

    except OSError:
        raise IntegrityConfigError(
            "Falta o no se puede leer " + MANIFEST_NAME + "."
        ) from None

    missing = [
        relative
        for relative in MANIFEST_FILES
        if relative not in entries
    ]

    if missing:
        raise IntegrityConfigError(
            MANIFEST_NAME + " no lista: " + ", ".join(missing) + "."
        )

    return entries


def source_problem(provider_id, root, manifest):
    for relative in PROVIDER_SOURCES[provider_id]:
        try:
            actual = file_sha256(
                pathlib.Path(root) / relative,
                MAX_SOURCE_BYTES,
            )

        except OSError:
            return "no se pudo leer " + relative

        if actual != manifest[relative]:
            return (
                relative
                + " no coincide con "
                + MANIFEST_NAME
            )

    return None


def class_record_path(class_dir):
    return pathlib.Path(class_dir) / CLASS_RECORD_NAME


def class_problem(class_dir, expected_source=None):
    record = class_record_path(class_dir)

    if not (record.exists() or record.is_symlink()):
        return (
            "sin registro de hash de las clases Java; ejecute "
            "python3 entropy_integrity.py --registrar-clases"
        )

    try:
        entries = parse_hash_file(
            _read_small_text(record, MAX_RECORD_BYTES)
        )

    except (OSError, IntegrityConfigError):
        return (
            "registro de hash de las clases Java ilegible o invalido"
        )

    if PROVIDER_CLASS not in entries:
        return (
            "el registro de las clases no incluye "
            + PROVIDER_CLASS
        )

    try:
        actual = file_sha256(
            pathlib.Path(class_dir) / PROVIDER_CLASS,
            MAX_CLASS_BYTES,
        )

    except OSError:
        return "no se pudo leer " + PROVIDER_CLASS

    if actual != entries[PROVIDER_CLASS]:
        return (
            PROVIDER_CLASS
            + " no coincide con el registro de las clases"
        )

    recorded = entries.get(JAVA_SOURCE)

    if expected_source is not None and recorded is None:
        return (
            "el registro de las clases no incluye el hash de "
            + JAVA_SOURCE
            + "; revise las clases, borre "
            + CLASS_RECORD_NAME
            + " y ejecute python3 entropy_integrity.py --registrar-clases"
        )

    if (
        expected_source is not None
        and recorded != expected_source
    ):
        return (
            "las clases se compilaron de otra version de "
            + JAVA_SOURCE
            + "; recompile y registre de nuevo"
        )

    return None


def write_class_record(class_dir, sources=None):
    """Registra los hashes de las clases; no sobrescribe un registro.

    sources: hashes de las fuentes con que se compilaron (nombre -> sha256).
    """

    class_dir = pathlib.Path(class_dir)
    entries = {}

    for name in (PROBE_CLASS, PROVIDER_CLASS):
        path = class_dir / name

        if path.exists() or path.is_symlink():
            entries[name] = file_sha256(path, MAX_CLASS_BYTES)

    if PROVIDER_CLASS not in entries:
        raise OSError("Falta " + PROVIDER_CLASS + ".")

    entries.update(sources or {})

    text = "".join(
        entries[name] + "  " + name + "\n"
        for name in sorted(entries)
    )

    parse_hash_file(text)

    final = class_record_path(class_dir)

    # Se publica desde un temporal completo con un enlace duro: no sobrescribe un registro existente
    # (FileExistsError) y un fallo de escritura no deja un registro parcial.
    descriptor, temporary = tempfile.mkstemp(
        prefix=".classes-",
        suffix=".tmp",
        dir=str(class_dir),
    )

    try:
        with os.fdopen(descriptor, "w", encoding="ascii", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())

        os.chmod(temporary, 0o644)
        os.link(temporary, final)

    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass

    return entries


def _run_probe(command, runner):
    try:
        return runner(
            command,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=PROBE_TIMEOUT,
            env=_clean_environment(),
            cwd="/",
        )

    except (OSError, subprocess.SubprocessError):
        return None


def probe_java(java_executable, runner=subprocess.run):
    path = pathlib.Path(str(java_executable))

    if (
        not path.is_absolute()
        or not path.is_file()
        or not os.access(path, os.X_OK)
    ):
        return "el ejecutable de Java no existe o no es ejecutable"

    done = _run_probe([str(path), "-version"], runner)

    if done is None:
        return "Java no respondio a la consulta de version"

    if done.returncode != 0:
        return (
            "Java termino con el codigo "
            + str(done.returncode)
            + " en la consulta de version"
        )

    match = _JAVA_VERSION.search(
        (done.stderr or "") + "\n" + (done.stdout or "")
    )

    if match is None:
        return "no se pudo interpretar la version de Java"

    major = int(match.group(1))

    if major == 1 and match.group(2):
        major = int(match.group(2))

    if major < MIN_JAVA_MAJOR:
        return (
            "Java "
            + str(major)
            + " es anterior a Java "
            + str(MIN_JAVA_MAJOR)
            + " y no carga las clases compiladas"
        )

    return None


def probe_node(node_executable, runner=subprocess.run):
    path = pathlib.Path(str(node_executable))

    if (
        not path.is_absolute()
        or not path.is_file()
        or not os.access(path, os.X_OK)
    ):
        return "el ejecutable de Node no existe o no es ejecutable"

    done = _run_probe([str(path), "--version"], runner)

    if done is None:
        return "Node no respondio a la consulta de version"

    if (
        done.returncode != 0
        or _NODE_VERSION.match((done.stdout or "").strip()) is None
    ):
        return "Node no respondio correctamente a la consulta de version"

    return None


def check_commands(
    commands,
    *,
    root=ROOT,
    class_dir,
    java_executable,
    node_executable,
    runner=subprocess.run,
):
    """Devuelve (comandos, avisos); no modifica el diccionario recibido.

    Un proveedor que no pasa su comprobacion queda en None. Nunca habilita un
    proveedor que ya estaba deshabilitado. Si el manifiesto falta o es invalido
    lanza IntegrityConfigError (ValueError) y la operacion debe detenerse.
    """

    manifest = read_manifest(root)

    checked = dict(commands)
    notices = []

    for provider_id in PROVIDER_ORDER:
        if commands.get(provider_id) is None:
            continue

        reason = source_problem(provider_id, root, manifest)

        if reason is None and provider_id == "java_secure_random":
            reason = (
                class_problem(class_dir, manifest.get(JAVA_SOURCE))
                or probe_java(java_executable, runner)
            )

        if reason is None and provider_id == "javascript_webcrypto":
            reason = probe_node(node_executable, runner)

        if reason is not None:
            checked[provider_id] = None
            notices.append((provider_id, reason))

    return checked, notices


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Integridad de los auxiliares de entropia: "
            "verificar, registrar las clases Java o actualizar el manifiesto."
        ),
        allow_abbrev=False,
    )

    group = parser.add_mutually_exclusive_group()

    group.add_argument(
        "--verificar",
        action="store_true",
        help="comprobar cada proveedor (por defecto; solo lectura)",
    )

    group.add_argument(
        "--registrar-clases",
        action="store_true",
        help="registrar los hashes de las clases Java compiladas",
    )

    group.add_argument(
        "--actualizar-manifiesto",
        action="store_true",
        help="reescribir entropy_helpers.sha256 (tras cambiar un auxiliar)",
    )

    args = parser.parse_args(argv)
    sys.dont_write_bytecode = True

    if args.actualizar_manifiesto:
        entries = update_manifest(ROOT)

        for name in sorted(entries):
            print(entries[name] + "  " + name)

        print("Manifiesto actualizado: " + MANIFEST_NAME)
        return 0

    if args.registrar_clases:
        from entropy_java_config import CLASS_DIRECTORY

        try:
            entries = write_class_record(
                CLASS_DIRECTORY,
                sources={
                    JAVA_SOURCE: file_sha256(
                        ROOT / JAVA_SOURCE,
                        MAX_SOURCE_BYTES,
                    )
                },
            )

        except FileExistsError:
            print(
                "Ya existe un registro de hashes; no se sobrescribe. "
                "Revise las clases y borre el registro a mano si "
                "corresponde volver a registrarlas."
            )
            return 1

        except OSError as error:
            print("No se pudo registrar: " + str(error))
            return 1

        for name in sorted(entries):
            print(entries[name] + "  " + name)

        print("Registro creado: " + str(class_record_path(CLASS_DIRECTORY)))
        return 0

    import entropy_all_config

    try:
        commands, notices = (
            entropy_all_config.build_checked_provider_commands()
        )

    except (ValueError, OSError) as error:
        print("No se pudo verificar: " + str(error))
        return 1

    omitted = dict(notices)

    for provider_id in PROVIDER_ORDER:
        if provider_id in omitted:
            print("[OMITIDO] " + provider_id + ": " + omitted[provider_id])

        elif commands.get(provider_id) is None:
            print("[DESHABILITADO] " + provider_id)

        else:
            print("[OK] " + provider_id)

    return 0 if not notices else 3


if __name__ == "__main__":
    sys.exit(main())
