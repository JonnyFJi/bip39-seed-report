"""Pruebas de preparar_runtimes_entropy.py con ejecutables simulados.

No usan secretos ni la red. Los ejecutables son programas Python temporales.
"""

import io
import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import preparar_runtimes_entropy as prep  # noqa: E402

JAVA_BODY = (
    "import sys\n"
    "sys.stderr.write('openjdk version \"11.0.0\"\\n')\n"
)
NODE_BODY = "print('v24.0.0')\n"
JAVAC_BODY = (
    "import json, pathlib, sys\n"
    "args = sys.argv[1:]\n"
    "if args == ['-version']:\n"
    "    print('javac 11.0.0')\n"
    "    raise SystemExit(0)\n"
    "pathlib.Path(__file__).with_name('javac_calls.json').write_text(json.dumps(args))\n"
    "if %(fail)s:\n"
    "    sys.stderr.write('error: fallo simulado\\n')\n"
    "    raise SystemExit(1)\n"
    "target = pathlib.Path(args[args.index('-d') + 1])\n"
    "for name in ('JavaEntropyProbe', 'JavaEntropyProvider'):\n"
    "    (target / (name + '.class')).write_bytes(b'falso-' + name.encode())\n"
)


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


def snapshot(directory):
    return sorted(p.relative_to(directory).as_posix() for p in Path(directory).rglob("*"))


class Environment:
    def __init__(self, base, *, with_java=True, with_javac=True, with_node=True,
                 with_classes=False, with_sources=True, javac_fails=False):
        self.base = Path(base)
        self.root = self.base / "proyecto"
        if with_sources:
            for rel in prep.REQUIRED_FILES:
                target = self.root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("// ficticio\n", encoding="utf-8")
        else:
            self.root.mkdir(parents=True)
        jvm = self.base / "jvm" / "bin"
        if with_java:
            make_tool(jvm / "java", JAVA_BODY)
        if with_javac:
            make_tool(jvm / "javac", JAVAC_BODY % {"fail": "True" if javac_fails else "False"})
        node = self.base / "node" / "bin" / "node"
        if with_node:
            make_tool(node, NODE_BODY)
        self.config = prep.RuntimeConfig(
            root=self.root, java=jvm / "java", node=node,
            class_dir=self.root / "build" / "entropy_java",
            webcrypto=self.root / "entropy_helpers" / "webcrypto_provider.cjs",
        )
        if with_classes:
            self.config.class_dir.mkdir(parents=True)
            for name in prep.CLASS_NAMES:
                (self.config.class_dir / name).write_bytes(b"falso")

    @property
    def javac_log(self):
        return self.base / "jvm" / "bin" / "javac_calls.json"

    def commands(self):
        return {"proveedor": (str(self.config.java), "-x")}


def execute(env, **kwargs):
    out = io.StringIO()
    code = prep.run(env.config, out=out, build_commands=env.commands, **kwargs)
    return code, out.getvalue()


class ReadOnlyCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="con espacios ")
        self.addCleanup(self.tmp.cleanup)

    def test_01_ready_environment_reports_ready(self):
        env = Environment(self.tmp.name, with_classes=True)
        code, text = execute(env)
        self.assertEqual(code, prep.EXIT_READY)
        self.assertIn("LISTO", text)
        self.assertNotIn("FALTA", text)
        self.assertIn("openjdk version", text)

    def test_02_missing_classes_explain_guide_and_exact_command(self):
        env = Environment(self.tmp.name)
        before = snapshot(env.root)
        code, text = execute(env)
        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("PREPARACIÓN INCOMPLETA", text)
        self.assertIn(prep.GUIDE, text)
        self.assertIn(prep.GUIDE_SECTION, text)
        self.assertIn("-encoding UTF-8 --release 11 -proc:none -d build/entropy_java", text)
        self.assertIn("entropy_helpers/JavaEntropyProbe.java", text)
        self.assertIn("entropy_helpers/JavaEntropyProvider.java", text)
        self.assertIn("--compilar", text)
        self.assertIn("no demuestra por sí solo", text)
        self.assertEqual(snapshot(env.root), before)

    def test_03_read_only_mode_never_compiles(self):
        env = Environment(self.tmp.name)
        execute(env)
        self.assertFalse(env.javac_log.exists())
        self.assertFalse(env.config.class_dir.exists())

    def test_04_missing_javac_does_not_offer_assistant(self):
        env = Environment(self.tmp.name, with_javac=False)
        code, text = execute(env)
        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("[FALTA] R3", text)
        self.assertNotIn("Asistente opcional", text)
        self.assertIn("javac funcional", text)

    def test_05_missing_java_and_node_are_reported(self):
        env = Environment(self.tmp.name, with_java=False, with_node=False, with_classes=True)
        code, text = execute(env)
        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("[FALTA] R2", text)
        self.assertIn("[FALTA] R4", text)
        self.assertIn("no cree enlaces ni sustituya", text)

    def test_06_missing_sources_are_listed(self):
        env = Environment(self.tmp.name, with_sources=False, with_classes=True)
        code, text = execute(env)
        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("[FALTA] R1", text)
        self.assertIn("webcrypto_provider.cjs", text)

    def test_07_empty_class_file_counts_as_missing(self):
        env = Environment(self.tmp.name, with_classes=True)
        (env.config.class_dir / "JavaEntropyProvider.class").write_bytes(b"")
        code, text = execute(env)
        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("[FALTA] R5", text)

    def test_08_failing_version_query_is_missing(self):
        env = Environment(self.tmp.name, with_classes=True)
        make_tool(env.config.node, "import sys\nsys.exit(3)\n")
        code, text = execute(env)
        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("[FALTA] R4", text)

    def test_09_effective_commands_are_validated(self):
        env = Environment(self.tmp.name, with_classes=True)
        out = io.StringIO()
        broken = lambda: {"proveedor": ("relativo", "-x")}
        code = prep.run(env.config, out=out, build_commands=broken)
        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("[FALTA] R6", out.getvalue())

    def test_10_commands_not_evaluated_when_previous_checks_fail(self):
        env = Environment(self.tmp.name)
        code, text = execute(env)
        self.assertIn("[OMITIDO] R6", text)


class CompileAssistantTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="con espacios ")
        self.addCleanup(self.tmp.cleanup)

    def test_11_compiles_with_documented_arguments_and_verifies(self):
        env = Environment(self.tmp.name)
        code, text = execute(env, compilar=True)
        self.assertEqual(code, prep.EXIT_READY)
        self.assertIn("LISTO", text)
        for name in prep.CLASS_NAMES:
            self.assertTrue((env.config.class_dir / name).is_file())
        args = json.loads(env.javac_log.read_text())
        self.assertEqual(args[:6], ["-encoding", "UTF-8", "--release", "11", "-proc:none", "-d"])
        self.assertEqual(args[7:], list(prep.JAVA_SOURCES))
        self.assertIn("Hashes locales", text)

    def test_12_leaves_no_temporary_directories(self):
        env = Environment(self.tmp.name)
        execute(env, compilar=True)
        self.assertEqual(sorted(p.name for p in env.config.class_dir.parent.iterdir()),
                         ["entropy_java"])

    def test_13_refuses_incomplete_existing_directory_without_touching_it(self):
        env = Environment(self.tmp.name)
        env.config.class_dir.mkdir(parents=True)
        (env.config.class_dir / "otro.txt").write_text("conservar")
        before = snapshot(env.root)
        code, text = execute(env, compilar=True)
        self.assertEqual(code, prep.EXIT_ERROR)
        self.assertIn("ya existe pero está incompleto", text)
        self.assertEqual(snapshot(env.root), before)
        self.assertFalse(env.javac_log.exists())

    def test_14_existing_complete_classes_are_not_recompiled(self):
        env = Environment(self.tmp.name, with_classes=True)
        code, text = execute(env, compilar=True)
        self.assertEqual(code, prep.EXIT_READY)
        self.assertIn("no se recompila", text)
        self.assertFalse(env.javac_log.exists())
        self.assertEqual((env.config.class_dir / "JavaEntropyProvider.class").read_bytes(), b"falso")

    def test_15_failed_compilation_publishes_nothing(self):
        env = Environment(self.tmp.name, javac_fails=True)
        code, text = execute(env, compilar=True)
        self.assertEqual(code, prep.EXIT_ERROR)
        self.assertIn("La compilación falló", text)
        self.assertIn("fallo simulado", text)
        self.assertFalse(env.config.class_dir.exists())
        build = env.config.class_dir.parent
        self.assertEqual(list(build.iterdir()) if build.exists() else [], [])

    def test_16_missing_javac_refuses_without_creating_directories(self):
        env = Environment(self.tmp.name, with_javac=False)
        before = snapshot(env.root)
        code, text = execute(env, compilar=True)
        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("javac no encontrado", text)
        self.assertEqual(snapshot(env.root), before)

    def test_17_missing_source_refuses(self):
        env = Environment(self.tmp.name)
        (env.root / prep.JAVA_SOURCES[0]).unlink()
        code, text = execute(env, compilar=True)
        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("falta la fuente", text)
        self.assertFalse(env.javac_log.exists())

    def test_18_compiler_timeout_cleans_temporary_directory(self):
        env = Environment(self.tmp.name)

        def timing_out(*args, **kwargs):
            raise subprocess.TimeoutExpired(args[0], 1)

        out = io.StringIO()
        code = prep.run(env.config, compilar=True, out=out, runner=timing_out,
                        build_commands=env.commands)
        self.assertEqual(code, prep.EXIT_ERROR)
        self.assertFalse(env.config.class_dir.exists())
        self.assertEqual(list(env.config.class_dir.parent.iterdir()), [])


class ProjectConfigurationTests(unittest.TestCase):
    def test_19_reads_real_project_configuration(self):
        config, build_commands = prep.config_from_project(ROOT)
        self.assertTrue(config.java.is_absolute())
        self.assertTrue(config.node.is_absolute())
        self.assertEqual(config.javac.name, "javac")
        self.assertEqual(config.class_dir, ROOT / "build" / "entropy_java")
        self.assertEqual(config.webcrypto, ROOT / "entropy_helpers" / "webcrypto_provider.cjs")
        self.assertTrue(callable(build_commands))

    def test_20_documented_sources_and_helpers_exist_in_repository(self):
        for rel in prep.REQUIRED_FILES:
            self.assertTrue((ROOT / rel).is_file(), rel)

    def test_21_help_mentions_assistant_and_exits_zero(self):
        done = subprocess.run([sys.executable, "-B", str(ROOT / "preparar_runtimes_entropy.py"), "--help"],
                              capture_output=True, text=True, timeout=30)
        self.assertEqual(done.returncode, 0)
        self.assertIn("--compilar", done.stdout)

    def test_22_guide_documents_the_same_compile_flags(self):
        guide = (ROOT / prep.GUIDE).read_text(encoding="utf-8")
        for fragment in ("-encoding UTF-8", "--release 11", "-proc:none", "-d build/entropy_java",
                         "JavaEntropyProbe.java", "JavaEntropyProvider.java"):
            self.assertIn(fragment, guide)


ENV_DUMP = (
    "import json, os, pathlib\n"
    "pathlib.Path(__file__).with_name('%(name)s').write_text(json.dumps(sorted(os.environ)))\n"
)
HOSTILE_VARIABLES = (
    "JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "JDK_JAVA_OPTIONS", "JDK_JAVAC_OPTIONS",
    "NODE_OPTIONS", "CLASSPATH",
)


class CleanEnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="con espacios ")
        self.addCleanup(self.tmp.cleanup)

    def hostile(self):
        return patch.dict(os.environ, {name: "-Dficticio" for name in HOSTILE_VARIABLES})

    def seen(self, tool, name):
        return json.loads((Path(tool).parent / name).read_text(encoding="utf-8"))

    def test_23_version_queries_do_not_inherit_runtime_options(self):
        env = Environment(self.tmp.name, with_classes=True)
        make_tool(env.config.java, ENV_DUMP % {"name": "java_env.json"} + JAVA_BODY)
        make_tool(env.config.node, ENV_DUMP % {"name": "node_env.json"} + NODE_BODY)
        with self.hostile():
            code, text = execute(env)
        self.assertEqual(code, prep.EXIT_READY)
        self.assertNotIn("Picked up", text)
        for tool, name in ((env.config.java, "java_env.json"), (env.config.node, "node_env.json")):
            names = self.seen(tool, name)
            self.assertIn("PATH", names)
            for hostile in HOSTILE_VARIABLES:
                self.assertNotIn(hostile, names)

    def test_24_compilation_does_not_inherit_compiler_options(self):
        env = Environment(self.tmp.name)
        dump = (
            "import json as _j, os as _o, pathlib as _p, sys as _s\n"
            "if '-d' in _s.argv:\n"
            "    _p.Path(__file__).with_name('javac_env.json').write_text(_j.dumps(sorted(_o.environ)))\n"
        )
        make_tool(env.config.javac, dump + JAVAC_BODY % {"fail": "False"})
        with self.hostile():
            code, text = execute(env, compilar=True)
        self.assertEqual(code, prep.EXIT_READY)
        names = self.seen(env.config.javac, "javac_env.json")
        self.assertIn("PATH", names)
        for hostile in HOSTILE_VARIABLES:
            self.assertNotIn(hostile, names)

    def test_25_clean_environment_is_minimal_and_fresh(self):
        first = prep.clean_environment()
        self.assertEqual(set(first), {"PATH", "LANG", "LC_ALL"})
        first["PATH"] = "modificado"
        self.assertNotEqual(prep.clean_environment()["PATH"], "modificado")


class IntegrityIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="con espacios ")
        self.addCleanup(self.tmp.cleanup)

    def run_with(self, env, integrity):
        out = io.StringIO()
        code = prep.run(env.config, out=out, build_commands=env.commands, integrity=integrity)
        return code, out.getvalue()

    def test_26_compilation_registers_class_and_source_hashes(self):
        import entropy_integrity as integrity

        env = Environment(self.tmp.name)
        code, text = execute(env, compilar=True)
        self.assertEqual(code, prep.EXIT_READY)

        record = env.config.class_dir / integrity.CLASS_RECORD_NAME
        entries = integrity.parse_hash_file(record.read_text(encoding="ascii"))

        for name in prep.CLASS_NAMES:
            self.assertEqual(entries[name], prep.sha256(env.config.class_dir / name))

        source = prep.sha256(env.root / integrity.JAVA_SOURCE)
        self.assertEqual(entries[integrity.JAVA_SOURCE], source)
        self.assertIsNone(integrity.class_problem(env.config.class_dir, source))
        self.assertIn("Registro de hashes de las clases", text)

    def test_27_failed_registration_publishes_nothing(self):
        env = Environment(self.tmp.name)

        with patch("entropy_integrity.write_class_record", side_effect=OSError("simulado")):
            code, text = execute(env, compilar=True)

        self.assertEqual(code, prep.EXIT_ERROR)
        self.assertIn("No se pudo registrar los hashes", text)
        self.assertFalse(env.config.class_dir.exists())
        self.assertEqual(list(env.config.class_dir.parent.iterdir()), [])

    def test_28_integrity_ok_is_reported_as_ready(self):
        env = Environment(self.tmp.name, with_classes=True)
        code, text = self.run_with(env, lambda: [])

        self.assertEqual(code, prep.EXIT_READY)
        self.assertIn("[OK] R7", text)
        self.assertIn("LISTO", text)

    def test_29_omitted_providers_are_reported_as_incomplete(self):
        env = Environment(self.tmp.name, with_classes=True)
        code, text = self.run_with(env, lambda: [("java_secure_random", "sin registro de prueba")])

        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("[FALTA] R7", text)
        self.assertIn("java_secure_random: sin registro de prueba", text)
        self.assertIn("--registrar-clases", text)
        self.assertNotIn("LISTO", text)

    def test_30_integrity_configuration_error_is_reported(self):
        env = Environment(self.tmp.name, with_classes=True)

        def failing():
            raise ValueError("manifiesto de prueba invalido")

        code, text = self.run_with(env, failing)

        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("[FALTA] R7", text)
        self.assertIn("manifiesto de prueba invalido", text)

    def test_31_integrity_is_not_evaluated_when_previous_checks_fail(self):
        env = Environment(self.tmp.name)
        called = []

        code, text = self.run_with(env, lambda: called.append(1) or [])

        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("[OMITIDO] R7", text)
        self.assertEqual(called, [])

    def test_32_without_integrity_the_report_is_unchanged(self):
        env = Environment(self.tmp.name, with_classes=True)
        code, text = execute(env)

        self.assertEqual(code, prep.EXIT_READY)
        self.assertNotIn("R7", text)

    def test_33_project_integrity_callable_is_available(self):
        self.assertTrue(callable(prep.integrity_from_project(ROOT)))


class ReportMessageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="con espacios ")
        self.addCleanup(self.tmp.cleanup)

    def run_with(self, env, integrity):
        out = io.StringIO()
        code = prep.run(env.config, out=out, build_commands=env.commands, integrity=integrity)
        return code, out.getvalue()

    def test_34_only_integrity_pending_uses_the_milder_message(self):
        env = Environment(self.tmp.name, with_classes=True)
        code, text = self.run_with(env, lambda: [("javascript_webcrypto", "motivo de prueba")])

        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("se omitirían al generar", text)
        self.assertNotIn("no continúe", text)

    def test_35_other_pending_checks_keep_the_strict_message(self):
        env = Environment(self.tmp.name)
        code, text = self.run_with(env, lambda: [])

        self.assertEqual(code, prep.EXIT_INCOMPLETE)
        self.assertIn("no continúe", text)
        self.assertNotIn("se omitirían al generar", text)


if __name__ == "__main__":
    unittest.main()
