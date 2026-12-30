"""Integridad de los auxiliares de entropia con archivos y ejecutables ficticios.

No usan secretos, la red ni los runtimes reales: los ejecutables son programas
Python temporales.
"""

import contextlib
import io
import pathlib
import shlex
import subprocess
import sys
import tempfile
import unittest

from unittest.mock import Mock, patch

import entropy_cli_support as support
import entropy_integrity as integrity

from entropy_coordinator import (
    ProviderUnavailableError,
    acquire_contributions,
)

from entropy_policy import (
    PROVIDER_ORDER,
    GenerationMode,
    ProviderStatus,
)


OS, JAVA, JS, SECRETS = PROVIDER_ORDER

ROOT = pathlib.Path(__file__).resolve().parents[1]

JAVA_STDERR = 'openjdk version "11.0.33.1" 2026-11-17\n'
NODE_STDOUT = "v24.22.2\n"


def make_tool(path, body):
    # El lanzador usa un shebang corto (/bin/sh) y el interprete entre comillas: un shebang con
    # sys.executable falla si la ruta tiene espacios o supera el limite del kernel.
    path.parent.mkdir(parents=True, exist_ok=True)
    script = path.with_name(path.name + "_ficticio.py")
    script.write_text(body, encoding="utf-8")
    path.write_text(
        "#!/bin/sh\n"
        f"exec {shlex.quote(sys.executable)} {shlex.quote(str(script))} \"$@\"\n",
        encoding="utf-8",
    )
    path.chmod(0o755)


def java_body(version_line=JAVA_STDERR, code=0):
    return (
        "import sys\n"
        f"sys.stderr.write({version_line!r})\n"
        f"sys.exit({code})\n"
    )


def node_body(text=NODE_STDOUT, code=0):
    return (
        "import sys\n"
        f"sys.stdout.write({text!r})\n"
        f"sys.exit({code})\n"
    )


class Project:
    """Carpeta de proyecto ficticia con auxiliares, manifiesto, clases y runtimes."""

    def __init__(self, base):
        self.base = pathlib.Path(base)
        self.root = self.base / "proyecto"
        self.class_dir = self.root / "build" / "entropy_java"
        self.java = self.base / "jvm" / "bin" / "java"
        self.node = self.base / "node" / "bin" / "node"

        for relative in integrity.MANIFEST_FILES:
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"// ficticio {relative}\n", encoding="utf-8")

        integrity.update_manifest(self.root)

        self.class_dir.mkdir(parents=True)

        for name in (integrity.PROBE_CLASS, integrity.PROVIDER_CLASS):
            (self.class_dir / name).write_bytes(b"falso-" + name.encode())

        integrity.write_class_record(
            self.class_dir,
            sources={
                integrity.JAVA_SOURCE: integrity.file_sha256(
                    self.root / integrity.JAVA_SOURCE,
                    integrity.MAX_SOURCE_BYTES,
                )
            },
        )

        make_tool(self.java, java_body())
        make_tool(self.node, node_body())

    def commands(self):
        return {p: ("/ficticio/" + p, "--x") for p in PROVIDER_ORDER}

    def check(self, commands=None, **overrides):
        return integrity.check_commands(
            self.commands() if commands is None else commands,
            root=overrides.get("root", self.root),
            class_dir=overrides.get("class_dir", self.class_dir),
            java_executable=overrides.get("java", self.java),
            node_executable=overrides.get("node", self.node),
        )

    def rewrite(self, relative, text="// modificado\n"):
        (self.root / relative).write_text(text, encoding="utf-8")


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="con espacios ")
        self.addCleanup(self.tmp.cleanup)
        self.project = Project(self.tmp.name)

    def omitted(self, notices):
        return {provider for provider, _ in notices}

    def test_01_intact_project_keeps_all_four_providers(self):
        commands = self.project.commands()
        checked, notices = self.project.check(commands)

        self.assertEqual(notices, [])
        self.assertEqual(checked, commands)

    def test_02_modified_python_helper_disables_both_python_providers(self):
        self.project.rewrite("entropy_helpers/python_entropy_provider.py")

        checked, notices = self.project.check()

        self.assertEqual(self.omitted(notices), {OS, SECRETS})
        self.assertIsNone(checked[OS])
        self.assertIsNone(checked[SECRETS])
        self.assertIsNotNone(checked[JAVA])
        self.assertIsNotNone(checked[JS])

        for _, reason in notices:
            self.assertIn("python_entropy_provider.py", reason)

    def test_03_modified_webcrypto_helper_disables_only_javascript(self):
        self.project.rewrite("entropy_helpers/webcrypto_provider.cjs")

        checked, notices = self.project.check()

        self.assertEqual(self.omitted(notices), {JS})
        self.assertIsNone(checked[JS])

        for provider in (OS, JAVA, SECRETS):
            self.assertIsNotNone(checked[provider])

    def test_04_modified_java_source_disables_only_java(self):
        self.project.rewrite("entropy_helpers/JavaEntropyProvider.java")

        checked, notices = self.project.check()

        self.assertEqual(self.omitted(notices), {JAVA})
        self.assertIsNone(checked[JAVA])

    def test_05_modified_class_disables_only_java(self):
        (self.project.class_dir / integrity.PROVIDER_CLASS).write_bytes(b"otro")

        checked, notices = self.project.check()

        self.assertEqual(self.omitted(notices), {JAVA})
        self.assertIn("no coincide con el registro", notices[0][1])

    def test_06_missing_class_record_disables_java_and_explains_how(self):
        integrity.class_record_path(self.project.class_dir).unlink()

        checked, notices = self.project.check()

        self.assertEqual(self.omitted(notices), {JAVA})
        self.assertIn("--registrar-clases", notices[0][1])

    def test_07_invalid_class_record_disables_java(self):
        integrity.class_record_path(self.project.class_dir).write_text(
            "no es un registro\n", encoding="ascii",
        )

        checked, notices = self.project.check()

        self.assertEqual(self.omitted(notices), {JAVA})

    def test_08_old_or_unreadable_java_is_disabled(self):
        cases = (
            java_body('java version "1.8.0_392"\n'),
            java_body('openjdk version "9.0.4"\n'),
            java_body("sin version\n"),
            java_body(JAVA_STDERR, code=3),
        )

        for body in cases:
            with self.subTest(body=body):
                make_tool(self.project.java, body)
                checked, notices = self.project.check()
                self.assertEqual(self.omitted(notices), {JAVA})
                self.assertIsNone(checked[JAVA])

    def test_09_newer_java_is_accepted(self):
        for line in (
            'openjdk version "17.0.9" 2026-10-17\n',
            'openjdk version "21" 2026-09-16\n',
        ):
            with self.subTest(line=line):
                make_tool(self.project.java, java_body(line))
                checked, notices = self.project.check()
                self.assertEqual(notices, [])

    def test_10_missing_or_broken_runtimes_disable_their_provider(self):
        self.project.java.unlink()
        self.project.node.unlink()

        checked, notices = self.project.check()

        self.assertEqual(self.omitted(notices), {JAVA, JS})

        make_tool(self.project.node, node_body("no es una version\n"))
        make_tool(self.project.java, java_body())

        checked, notices = self.project.check()

        self.assertEqual(self.omitted(notices), {JS})

        make_tool(self.project.node, node_body(code=5))

        checked, notices = self.project.check()

        self.assertEqual(self.omitted(notices), {JS})

    def test_11_node_version_is_not_pinned_here(self):
        make_tool(self.project.node, node_body("v30.1.0\n"))

        checked, notices = self.project.check()

        self.assertEqual(notices, [])

    def test_12_missing_or_incomplete_manifest_is_a_configuration_error(self):
        manifest = self.project.root / integrity.MANIFEST_NAME

        text = manifest.read_text(encoding="ascii")
        manifest.write_text(
            "".join(text.splitlines(keepends=True)[1:]), encoding="ascii",
        )

        with self.assertRaises(integrity.IntegrityConfigError):
            self.project.check()

        manifest.unlink()

        with self.assertRaises(ValueError):
            self.project.check()

    def test_13_malformed_manifest_lines_are_rejected(self):
        manifest = self.project.root / integrity.MANIFEST_NAME
        good = manifest.read_text(encoding="ascii")
        first = good.splitlines()[0]

        for text in (
            "",
            "x\n",
            good + first + "\n",
            good.replace("  ", " ", 1),
            good.upper(),
        ):
            with self.subTest(text=text[:20]):
                manifest.write_text(text, encoding="ascii")

                with self.assertRaises(integrity.IntegrityConfigError):
                    self.project.check()

    def test_14_check_does_not_mutate_input_or_enable_disabled(self):
        commands = self.project.commands()
        commands[JS] = None
        snapshot = dict(commands)

        checked, notices = self.project.check(commands)

        self.assertEqual(commands, snapshot)
        self.assertIsNone(checked[JS])
        self.assertEqual(notices, [])

    def test_15_symlinked_helper_is_rejected(self):
        relative = "entropy_helpers/webcrypto_provider.cjs"
        path = self.project.root / relative
        original = path.read_bytes()
        other = self.project.root / "otro.cjs"
        other.write_bytes(original)
        path.unlink()

        try:
            path.symlink_to(other)
        except (OSError, NotImplementedError):
            self.skipTest("No se pudo crear un enlace simbolico.")

        checked, notices = self.project.check()

        self.assertEqual(self.omitted(notices), {JS})

    def test_16_class_record_is_written_once_and_never_overwritten(self):
        directory = pathlib.Path(self.tmp.name) / "otras_clases"
        directory.mkdir()
        (directory / integrity.PROVIDER_CLASS).write_bytes(b"falso")

        entries = integrity.write_class_record(directory)

        self.assertEqual(set(entries), {integrity.PROVIDER_CLASS})

        with self.assertRaises(FileExistsError):
            integrity.write_class_record(directory)

        empty = pathlib.Path(self.tmp.name) / "vacio"
        empty.mkdir()

        with self.assertRaises(OSError):
            integrity.write_class_record(empty)

        partial = pathlib.Path(self.tmp.name) / "parciales"
        partial.mkdir()
        (partial / integrity.PROVIDER_CLASS).write_bytes(b"falso")

        with patch("entropy_integrity.os.fsync", side_effect=OSError("simulado")):
            with self.assertRaises(OSError):
                integrity.write_class_record(partial)

        self.assertEqual([p.name for p in partial.iterdir()], [integrity.PROVIDER_CLASS])

    def test_17_manifest_roundtrip_is_sha256sum_compatible(self):
        text = (self.project.root / integrity.MANIFEST_NAME).read_text(encoding="ascii")

        for line in text.splitlines():
            digest, name = line.split("  ")
            self.assertEqual(len(digest), 64)
            self.assertIn(name, integrity.MANIFEST_FILES)

        self.assertEqual(integrity.parse_hash_file(text), integrity.read_manifest(self.project.root))

    def test_18_real_repository_manifest_matches_the_helpers(self):
        manifest = integrity.read_manifest(ROOT)

        for relative in integrity.MANIFEST_FILES:
            self.assertEqual(
                integrity.file_sha256(ROOT / relative, integrity.MAX_SOURCE_BYTES),
                manifest[relative],
                relative,
            )

    def test_19_every_provider_has_registered_sources(self):
        self.assertEqual(set(integrity.PROVIDER_SOURCES), set(PROVIDER_ORDER))

        for files in integrity.PROVIDER_SOURCES.values():
            for relative in files:
                self.assertIn(relative, integrity.MANIFEST_FILES)
                self.assertTrue((ROOT / relative).is_file(), relative)


class PolicyContractTests(unittest.TestCase):
    """Un proveedor deshabilitado se comporta como cualquier otro no disponible."""

    class Runner:
        def __init__(self, commands):
            self.commands = commands

        def acquire(self, provider_id, nbytes, *, timeout_seconds):
            if self.commands[provider_id] is None:
                raise ProviderUnavailableError("deshabilitado")

            return bytes([PROVIDER_ORDER.index(provider_id) + 1]) * nbytes

    def acquire(self, disabled):
        commands = {p: (None if p in disabled else ("x",)) for p in PROVIDER_ORDER}
        return acquire_contributions(self.Runner(commands), timeout_seconds=1.0)

    def test_20_one_disabled_provider_keeps_the_other_three(self):
        for provider in PROVIDER_ORDER:
            with self.subTest(provider=provider):
                result = self.acquire({provider})

                self.assertEqual(result.plan.mode, GenerationMode.REDUNDANT)
                self.assertEqual(result.plan.failed_provider_ids, (provider,))

    def test_21_python_pair_disabled_keeps_the_java_pair(self):
        result = self.acquire({OS, SECRETS})

        self.assertEqual(result.plan.mode, GenerationMode.REDUCED)
        self.assertEqual(set(result.contributions), {JAVA, JS})

    def test_22_java_pair_disabled_falls_back_to_os(self):
        result = self.acquire({JAVA, JS})

        self.assertEqual(result.plan.mode, GenerationMode.OS_BACKUP)

        statuses = {o.provider_id: o.status for o in result.outcomes}

        self.assertIs(statuses[JAVA], ProviderStatus.UNAVAILABLE)
        self.assertIs(statuses[JS], ProviderStatus.UNAVAILABLE)


class CliSupportTests(unittest.TestCase):
    def run_redundant(self, checked):
        runner_class = Mock(name="ProcessProviderRunner")
        generate = Mock(name="generate", return_value="RESULTADO")
        output = io.StringIO()

        with patch("entropy_all_config.build_checked_provider_commands", checked), \
             patch("entropy_process_runner.ProcessProviderRunner", runner_class), \
             patch("entropy_generation.generate_entropy_result", generate), \
             contextlib.redirect_stdout(output):
            result = support._run_redundant(12, 10.0)

        return result, runner_class, generate, output.getvalue()

    def test_23_uses_checked_commands_and_prints_one_notice_per_provider(self):
        commands = {p: ("x",) for p in PROVIDER_ORDER}
        commands[JS] = None

        result, runner_class, generate, text = self.run_redundant(
            Mock(return_value=(commands, [(JS, "motivo ficticio")]))
        )

        self.assertEqual(result, "RESULTADO")
        runner_class.assert_called_once_with(commands)
        self.assertEqual(generate.call_args.kwargs["timeout_seconds"], 10.0)
        self.assertEqual(
            text,
            "AVISO: javascript_webcrypto omitido antes de ejecutarse: motivo ficticio.\n",
        )

    def test_24_no_notices_print_nothing(self):
        commands = {p: ("x",) for p in PROVIDER_ORDER}

        _, _, _, text = self.run_redundant(Mock(return_value=(commands, [])))

        self.assertEqual(text, "")

    def test_25_invalid_manifest_stops_the_operation(self):
        failing = Mock(side_effect=integrity.IntegrityConfigError("manifiesto invalido"))

        with patch("entropy_all_config.build_checked_provider_commands", failing):
            with self.assertRaises(ValueError):
                support._run_redundant(12, 10.0)

    def test_26_explicit_current_never_checks_helpers(self):
        with patch("entropy_all_config.build_checked_provider_commands") as checked:
            entropy, info = support.generate_for_report(
                12,
                mode="current",
                timeout_seconds=10.0,
                current_generator=lambda words: bytes(16),
            )

        checked.assert_not_called()
        self.assertEqual(info["actual_mode"], "actual_explicito")


class CommandLineTests(unittest.TestCase):
    def test_27_update_manifest_and_help(self):
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)

            for relative in integrity.MANIFEST_FILES:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("a\n", encoding="utf-8")

            first = integrity.update_manifest(root)
            (root / integrity.MANIFEST_FILES[0]).write_text("b\n", encoding="utf-8")
            second = integrity.update_manifest(root)

            self.assertNotEqual(first, second)
            self.assertEqual(second, integrity.read_manifest(root))
            self.assertFalse((root / (integrity.MANIFEST_NAME + ".tmp")).exists())

        done = subprocess.run(
            [sys.executable, "-B", str(ROOT / "entropy_integrity.py"), "--help"],
            capture_output=True, text=True, timeout=30, stdin=subprocess.DEVNULL,
        )

        self.assertEqual(done.returncode, 0)

        for option in ("--verificar", "--registrar-clases", "--actualizar-manifiesto"):
            self.assertIn(option, done.stdout)


class RecordedSourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="con espacios ")
        self.addCleanup(self.tmp.cleanup)
        self.project = Project(self.tmp.name)
        self.source = integrity.read_manifest(self.project.root)[integrity.JAVA_SOURCE]
        self.record = integrity.class_record_path(self.project.class_dir)

    def register(self, source_hash):
        self.record.unlink()

        return integrity.write_class_record(
            self.project.class_dir,
            sources={integrity.JAVA_SOURCE: source_hash},
        )

    def test_28_record_keeps_the_source_hash(self):
        entries = self.register(self.source)
        text = self.record.read_text(encoding="ascii")

        self.assertEqual(entries[integrity.JAVA_SOURCE], self.source)
        self.assertIn(self.source + "  " + integrity.JAVA_SOURCE, text)
        self.assertEqual(integrity.parse_hash_file(text), entries)
        self.assertIsNone(integrity.class_problem(self.project.class_dir, self.source))

    def test_29_classes_compiled_from_another_source_disable_java(self):
        self.register("0" * 64)

        checked, notices = self.project.check()

        self.assertEqual({provider for provider, _ in notices}, {JAVA})
        self.assertIn("otra version", notices[0][1])
        self.assertIsNone(checked[JAVA])

        for provider in (OS, JS, SECRETS):
            self.assertIsNotNone(checked[provider])

    def test_30_record_without_source_entry_disables_java(self):
        self.record.unlink()
        integrity.write_class_record(self.project.class_dir)

        checked, notices = self.project.check()

        self.assertEqual({provider for provider, _ in notices}, {JAVA})
        self.assertIn("no incluye el hash", notices[0][1])
        self.assertIn("--registrar-clases", notices[0][1])
        self.assertIsNone(checked[JAVA])
        self.assertIn("no incluye el hash", integrity.class_problem(self.project.class_dir, self.source))
        self.assertIsNone(integrity.class_problem(self.project.class_dir))

    def test_31_matching_source_hash_is_accepted(self):
        self.register(self.source)

        checked, notices = self.project.check()

        self.assertEqual(notices, [])

    def test_32_invalid_source_entries_are_rejected_without_creating_a_record(self):
        self.record.unlink()

        for sources in (
            {"mal nombre": self.source},
            {integrity.JAVA_SOURCE: "xyz"},
        ):
            with self.subTest(sources=sources):
                with self.assertRaises(integrity.IntegrityConfigError):
                    integrity.write_class_record(self.project.class_dir, sources=sources)

                self.assertFalse(self.record.exists())


class CliHintTests(unittest.TestCase):
    def run_redundant(self, *, checked=None, generate=None):
        commands = {p: ("x",) for p in PROVIDER_ORDER}
        checked = Mock(return_value=(commands, [])) if checked is None else checked
        generate = Mock(return_value="RESULTADO") if generate is None else generate

        with patch("entropy_all_config.build_checked_provider_commands", checked), \
             patch("entropy_process_runner.ProcessProviderRunner", Mock()), \
             patch("entropy_generation.generate_entropy_result", generate), \
             contextlib.redirect_stdout(io.StringIO()):
            return support._run_redundant(12, 10.0)

    def assert_hint(self, error):
        self.assertIn("preparar_runtimes_entropy.py", str(error))
        self.assertIn("--entropy-mode current", str(error))

    def test_33_critical_error_keeps_type_provider_and_gains_the_hint(self):
        from entropy_coordinator import CoordinatorCriticalError

        original = CoordinatorCriticalError(
            "Operacion detenida: protocolo de proveedor invalido (python_os).",
            provider_id=OS,
        )

        with self.assertRaises(CoordinatorCriticalError) as caught:
            self.run_redundant(generate=Mock(side_effect=original))

        error = caught.exception

        self.assertIn("(python_os)", str(error))
        self.assertEqual(error.provider_id, OS)
        self.assert_hint(error)
        self.assertNotIn("preparar_runtimes_entropy.py", str(original))

    def test_34_insufficient_providers_error_gains_the_hint(self):
        from entropy_policy import EntropyPolicyError

        original = EntropyPolicyError("Proveedores insuficientes para los modos autorizados.")

        with self.assertRaises(EntropyPolicyError) as caught:
            self.run_redundant(generate=Mock(side_effect=original))

        self.assertIn("Proveedores insuficientes", str(caught.exception))
        self.assert_hint(caught.exception)

    def test_35_configuration_errors_keep_their_type_and_gain_the_hint(self):
        for original in (
            ValueError("Falta compilar JavaEntropyProvider.java."),
            integrity.IntegrityConfigError("Falta entropy_helpers.sha256."),
        ):
            with self.subTest(error=type(original).__name__):
                with self.assertRaises(type(original)) as caught:
                    self.run_redundant(checked=Mock(side_effect=original))

                self.assertIn(str(original), str(caught.exception))
                self.assert_hint(caught.exception)

    def test_36_other_errors_and_hinted_errors_are_not_changed(self):
        for original in (RuntimeError("combinador"), ValueError("palabras")):
            with self.subTest(error=type(original).__name__):
                with self.assertRaises(type(original)) as caught:
                    self.run_redundant(generate=Mock(side_effect=original))

                self.assertEqual(str(caught.exception), str(original))

        with self.assertRaises(RuntimeError) as caught:
            self.run_redundant(generate=Mock(side_effect=ImportError("interno")))

        self.assertIn("importacion durante la generacion", str(caught.exception))
        self.assertNotIn("Faltan modulos", str(caught.exception))

        once = support._hinted(RuntimeError("fallo"))

        self.assertIs(support._hinted(once), once)
        self.assertEqual(str(once).count("preparar_runtimes_entropy.py"), 1)


class JavaConfigTests(unittest.TestCase):
    def test_37_missing_or_empty_class_is_a_configuration_error(self):
        import entropy_java_config as java_config

        with tempfile.TemporaryDirectory() as directory:
            empty = pathlib.Path(directory) / "JavaEntropyProvider.class"
            empty.write_bytes(b"")
            missing = pathlib.Path(directory) / "otra.class"

            for path in (empty, missing):
                with self.subTest(path=path.name):
                    with patch.object(java_config, "CLASS_FILE", path):
                        with self.assertRaises(ValueError) as caught:
                            java_config.build_python_java_commands()

                    self.assertIn("Falta compilar", str(caught.exception))

            empty.write_bytes(b"falso")

            with patch.object(java_config, "CLASS_FILE", empty):
                commands = java_config.build_python_java_commands()

            self.assertEqual(commands["java_secure_random"][-1], "JavaEntropyProvider")


if __name__ == "__main__":
    unittest.main()
