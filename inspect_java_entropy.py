"""Inspeccion de Java sin generar aportaciones de entropy.

Uso:

    python3 inspect_java_entropy.py                  # java y javac del PATH
    python3 inspect_java_entropy.py --configurado    # el Java del proyecto (JAVA_EXECUTABLE)
    python3 inspect_java_entropy.py --java RUTA      # una ruta absoluta de java; javac junto a ella

El informe indica si el Java inspeccionado coincide con el configurado
(matches_configured_java).
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile


SOURCE_PATH = (
    pathlib.Path(__file__).resolve().parent
    / "entropy_helpers"
    / "JavaEntropyProbe.java"
)

METADATA_KEYS = frozenset(
    {
        "inspection_version",
        "java_version",
        "runtime_version",
        "java_vendor",
        "java_home",
        "vm_name",
        "strong_algorithms",
        "algorithm",
        "provider",
    }
)


def reject_duplicate_keys(pairs):
    result = {}

    for key, value in pairs:
        if key in result:
            raise ValueError(
                "Metadatos con claves duplicadas."
            )

        result[key] = value

    return result


def validate_metadata(value):
    if (
        type(value) is not dict
        or set(value) != METADATA_KEYS
    ):
        raise ValueError(
            "Estructura de metadatos no admitida."
        )

    if (
        type(value["inspection_version"]) is not int
        or value["inspection_version"] != 1
    ):
        raise ValueError(
            "Version de inspeccion no admitida."
        )

    for key in (
        METADATA_KEYS - {"inspection_version"}
    ):
        if (
            type(value[key]) is not str
            or not value[key].strip()
        ):
            raise ValueError(
                "Campo de metadatos invalido."
            )

    return dict(value)


def parse_metadata(text):
    return validate_metadata(
        json.loads(
            text,
            object_pairs_hook=reject_duplicate_keys,
        )
    )


def configured_java_path():
    """Ruta de Java configurada en el proyecto, o None si no se puede leer."""

    try:
        from entropy_java_config import JAVA_EXECUTABLE

    except ImportError:
        return None

    return str(JAVA_EXECUTABLE)


def configured_java():
    path = configured_java_path()

    if path is None:
        return None

    return str(pathlib.Path(path).resolve())


def explicit_java_paths(java):
    path = pathlib.Path(str(java))

    if not path.is_absolute():
        raise RuntimeError(
            "La ruta de Java debe ser absoluta."
        )

    javac = path.with_name("javac")

    for label, candidate in (
        ("java", path),
        ("javac", javac),
    ):
        if (
            not candidate.is_file()
            or not os.access(candidate, os.X_OK)
        ):
            raise RuntimeError(
                "No se encontro "
                + label
                + " ejecutable en la ruta indicada."
            )

    return str(path), str(javac)


def inspect_java(java=None):
    if java is None:
        java = shutil.which("java")
        javac = shutil.which("javac")

        if java is None or javac is None:
            raise RuntimeError(
                "Falta java o javac en PATH; "
                "no instalar automaticamente."
            )

    else:
        java, javac = explicit_java_paths(java)

    if not SOURCE_PATH.is_file():
        raise RuntimeError(
            "No se encontro JavaEntropyProbe.java."
        )

    java = str(
        pathlib.Path(java).resolve()
    )

    javac = str(
        pathlib.Path(javac).resolve()
    )

    environment = {
        "PATH": os.defpath,
        "LANG": "C",
        "LC_ALL": "C",
    }

    with tempfile.TemporaryDirectory(
        prefix="entropy-java-probe-"
    ) as directory:
        compiled = subprocess.run(
            [
                javac,
                "-encoding",
                "UTF-8",
                "-proc:none",
                "-g:none",
                "-d",
                directory,
                str(SOURCE_PATH),
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=environment,
            cwd="/",
            timeout=30.0,
            check=False,
        )

        if (
            compiled.returncode != 0
            or compiled.stdout
            or compiled.stderr
        ):
            raise RuntimeError(
                "Compilacion no limpia; "
                "no se activa Java."
            )

        described = subprocess.run(
            [
                java,
                "-cp",
                directory,
                "JavaEntropyProbe",
                "--describe",
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=environment,
            cwd="/",
            timeout=10.0,
            check=False,
        )

        if described.returncode == 11:
            raise RuntimeError(
                "getInstanceStrong no encontro "
                "un algoritmo disponible."
            )

        if (
            described.returncode != 0
            or described.stderr
            or len(described.stdout) > 16384
        ):
            raise RuntimeError(
                "Respuesta de inspeccion no admitida."
            )

        metadata = parse_metadata(
            described.stdout.decode("utf-8")
        )

    return {
        **metadata,
        "java_executable": java,
        "javac_executable": javac,
        "same_bin_directory": (
            pathlib.Path(java).parent
            == pathlib.Path(javac).parent
        ),
        "java_home_matches_executable": (
            pathlib.Path(
                metadata["java_home"]
            ).resolve()
            == pathlib.Path(java).parent.parent
        ),
        "configured_java_executable": configured_java(),
        "matches_configured_java": (
            configured_java() == java
        ),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=(
            "Inspecciona Java sin generar aportaciones "
            "de entropy."
        ),
        allow_abbrev=False,
    )

    group = parser.add_mutually_exclusive_group()

    group.add_argument(
        "--java",
        metavar="RUTA",
        help=(
            "ruta absoluta de java; javac debe estar "
            "en la misma carpeta"
        ),
    )

    group.add_argument(
        "--configurado",
        action="store_true",
        help=(
            "usar el Java configurado en el proyecto "
            "(JAVA_EXECUTABLE)"
        ),
    )

    args = parser.parse_args(argv)

    java = args.java

    if args.configurado:
        java = configured_java_path()

        if java is None:
            print(
                "Inspeccion no completada: no se pudo "
                "leer entropy_java_config.",
                file=sys.stderr,
            )

            return 1

    try:
        report = inspect_java(java)

    except (
        OSError,
        RuntimeError,
        ValueError,
        subprocess.TimeoutExpired,
        UnicodeError,
    ) as exc:
        print(
            "Inspeccion no completada: "
            + str(exc),
            file=sys.stderr,
        )

        return 1

    print(
        json.dumps(
            report,
            ensure_ascii=True,
            indent=2,
            sort_keys=True,
        )
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
    