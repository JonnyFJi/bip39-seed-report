"""Regresión del protocolo de la batería con registros y programas ficticios."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location(
    "battery_under_test", Path(__file__).with_name("ejecutar_bateria_local.py")
)
battery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(battery)


def record(*, methods=1, failures=0, errors=0, skipped=None,
           expected_failures=0, unexpected_successes=0, code=0):
    return {"exit_code": code, "calls_by_line": {"1": 1}, "unittest": [{
        "methods": methods, "failures": failures, "errors": errors,
        "skipped": [] if skipped is None else skipped,
        "expected_failures": expected_failures,
        "unexpected_successes": unexpected_successes,
    }]}


class BatteryRecordTests(unittest.TestCase):
    def totals(self, value, code=0, requires=True):
        return battery.validate_worker_record(value, code, requires_unittest=requires)

    def run_worker(self, program):
        with tempfile.TemporaryDirectory(prefix="battery-regression-") as directory:
            target = Path(directory) / "fictitious.py"
            path = Path(directory) / "record.json"
            target.write_text(program, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(Path(battery.__file__).resolve()),
                 "--worker", str(target), str(path)],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, timeout=20,
            )
            data, totals = battery.load_worker_record(
                path, result.returncode, requires_unittest=False,
            )
        return result.returncode, data, totals

    def test_01_valid_record(self):
        totals = self.totals(record())
        self.assertEqual(totals["methods"], 1)
        self.assertEqual(battery.stage_outcome(0, totals), (0, "OK"))

    def test_02_invalid_root(self):
        for value in (None, [], False, "x", {}, {**record(), "extra": 1}):
            with self.subTest(value=value):
                with self.assertRaises(battery.WorkerRecordError):
                    self.totals(value)

    def test_03_exit_code_type_and_mismatch(self):
        for value in (False, "0", 0.0, 1):
            with self.subTest(value=value):
                with self.assertRaises(battery.WorkerRecordError):
                    self.totals(record(code=value))

    def test_04_invalid_inventory(self):
        for value in ([], {"0": 1}, {"1": True}, {"1": 0}, {"x": 1}):
            with self.subTest(value=value):
                data = record()
                data["calls_by_line"] = value
                with self.assertRaises(battery.WorkerRecordError):
                    self.totals(data)

    def test_05_invalid_unittest_counts(self):
        for name in ("methods", "failures", "errors", "expected_failures", "unexpected_successes"):
            for value in (-1, False, 1.0, "1"):
                with self.subTest(name=name, value=value):
                    data = record()
                    data["unittest"][0][name] = value
                    with self.assertRaises(battery.WorkerRecordError):
                        self.totals(data)
        data = record()
        del data["unittest"][0]["methods"]
        with self.assertRaises(battery.WorkerRecordError):
            self.totals(data)

    def test_06_invalid_skip_details(self):
        for value in ({}, [None], [{"test": "x"}], [{"test": "x", "reason": 1}]):
            with self.subTest(value=value):
                with self.assertRaises(battery.WorkerRecordError):
                    self.totals(record(skipped=value))

    def test_07_missing_unittest_run_is_incomplete(self):
        data = record()
        data["unittest"] = []
        totals = self.totals(data)
        self.assertTrue(totals["incomplete"])
        self.assertEqual(battery.stage_outcome(0, totals), (0, "INCOMPLETO"))

    def test_08_zero_methods_are_incomplete(self):
        self.assertEqual(battery.stage_outcome(0, self.totals(record(methods=0))),
                         (0, "INCOMPLETO"))

    def test_09_failure_even_if_process_exits_zero(self):
        self.assertEqual(battery.stage_outcome(0, self.totals(record(failures=1))),
                         (1, "FALLO"))

    def test_10_error_even_if_process_exits_zero(self):
        self.assertEqual(battery.stage_outcome(0, self.totals(record(errors=1))),
                         (1, "FALLO"))

    def test_11_omissions_remain_incomplete(self):
        for data in (record(skipped=[{"test": "x", "reason": "ficticia"}]),
                     record(expected_failures=1)):
            with self.subTest(data=data):
                totals = self.totals(data)
                self.assertTrue(totals["incomplete"])
                self.assertEqual(battery.stage_outcome(0, totals), (0, "OK_CON_OMISIONES"))

    def test_12_unexpected_success_is_failure(self):
        self.assertEqual(battery.stage_outcome(0, self.totals(record(unexpected_successes=1))),
                         (1, "FALLO"))

    def test_13_non_unittest_stage_can_have_no_runs(self):
        data = record()
        data["unittest"] = []
        self.assertEqual(battery.stage_outcome(0, self.totals(data, requires=False)), (0, "OK"))

    def test_14_invalid_or_missing_files(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "record.json"
            with self.assertRaises(battery.WorkerRecordError):
                battery.load_worker_record(path, 0, requires_unittest=True)
            for raw in (b"{", b"\xff", b'{"x":NaN}', b'{"x":1,"x":2}'):
                path.write_bytes(raw)
                with self.assertRaises(battery.WorkerRecordError):
                    battery.load_worker_record(path, 0, requires_unittest=True)
            path.write_bytes(b"x" * 17)
            with patch.object(battery, "MAX_WORKER_RECORD_BYTES", 16):
                with self.assertRaises(battery.WorkerRecordError):
                    battery.load_worker_record(path, 0, requires_unittest=True)

    def test_15_valid_file_and_controlled_record_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "record.json"
            path.write_text(json.dumps(record()), encoding="utf-8")
            data, totals = battery.load_worker_record(path, 0, requires_unittest=True)
        self.assertEqual(data, record())
        self.assertEqual(battery.stage_outcome(0, totals, "Registro rechazado"), (1, "FALLO"))

    def test_16_worker_normalizes_false_exit(self):
        code, data, _ = self.run_worker("import sys; sys.exit(False)\n")
        self.assertEqual(code, 0)
        self.assertIs(type(data["exit_code"]), int)

    def test_17_real_captured_failure_cannot_be_ok(self):
        program = ("import unittest\n"
                   "class Fictitious(unittest.TestCase):\n"
                   "    def test_failure(self): self.fail('fallo ficticio')\n"
                   "unittest.main(exit=False)\n")
        code, _, totals = self.run_worker(program)
        self.assertEqual(code, 0)
        self.assertEqual(totals["failures"], 1)
        self.assertEqual(battery.stage_outcome(code, totals), (1, "FALLO"))

    def test_18_real_empty_suite_is_incomplete(self):
        code, data, _ = self.run_worker("import unittest; unittest.main(exit=False)\n")
        totals = self.totals(data, code)
        self.assertEqual(battery.stage_outcome(code, totals), (0, "INCOMPLETO"))

    def test_19_worker_normalizes_true_exit(self):
        code, data, totals = self.run_worker("import sys; sys.exit(True)\n")
        self.assertEqual(code, 1)
        self.assertIs(type(data["exit_code"]), int)
        self.assertEqual(battery.stage_outcome(code, totals), (1, "FALLO"))

    def test_20_real_success_keeps_zero(self):
        program = ("import unittest\n"
                   "class Fictitious(unittest.TestCase):\n"
                   "    def test_success(self): self.assertEqual(1, 1)\n"
                   "unittest.main()\n")
        code, data, totals = self.run_worker(program)
        self.assertEqual(totals["methods"], 1)
        self.assertIs(type(data["exit_code"]), int)
        self.assertEqual(battery.stage_outcome(code, totals), (0, "OK"))



class BatteryConfigurationTests(unittest.TestCase):
    def fixture(self, root):
        names = set(battery.PROTECTED_FILES)
        names.update(relative for _, relative, _ in battery.STAGES)
        for name in names:
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("pass\n" if path.suffix == ".py" else "fixture\n", encoding="utf-8")

    def test_21_stages_and_unittest_requirements(self):
        battery.validate_configuration()
        self.assertEqual(len(battery.STAGES), 40)
        self.assertEqual(len(battery.ENTROPY_TEST_FILES), 15)
        self.assertEqual(
            set(battery.NON_UNITTEST_STAGES),
            {"01_vectores", "02_cifrado", "03_entrada"},
        )
        targets = [target for _, target, _ in battery.STAGES]
        for target in battery.ENTROPY_TEST_FILES:
            self.assertEqual(targets.count(target), 1)
        self.assertEqual(battery.EXPECTED_SHA256,
                         "daf1a69c66b9431416364beb7afae5d242daec33961e7a931f11602c63d763c8")

    def test_22_duplicate_label_rejected(self):
        stages = list(battery.STAGES) + [("01_vectores", "test/other.py", [])]
        with self.assertRaises(battery.ConfigurationError):
            battery.validate_configuration(stages)

    def test_23_duplicate_target_rejected(self):
        stages = list(battery.STAGES) + [("extra", "bip39_seed_report.py", [])]
        with self.assertRaises(battery.ConfigurationError):
            battery.validate_configuration(stages)

    def test_24_unknown_non_unittest_rejected(self):
        with self.assertRaises(battery.ConfigurationError):
            battery.validate_configuration(non_unittest={"unknown"})
        entropy_label = battery.STAGES[10][0]
        with self.assertRaises(battery.ConfigurationError):
            battery.validate_configuration(
                non_unittest=set(battery.NON_UNITTEST_STAGES) | {entropy_label}
            )

    def test_25_unsafe_target_rejected(self):
        for target in ("../outside.py", "/outside.py"):
            with self.subTest(target=target):
                stages = list(battery.STAGES) + [("extra", target, [])]
                with self.assertRaises(battery.ConfigurationError):
                    battery.validate_configuration(stages)

    def test_26_manifest_includes_sources_and_excludes_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            for name in ("helpers/Fictitious.java", "helpers/fictitious.js",
                         "output/private.py", "backups/old.py", ".venv/lib/fake.py"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("fixture", encoding="utf-8")
            names = {path.relative_to(root).as_posix()
                     for path in battery.collect_protected_files(root)}
            self.assertIn("test/ejecutar_bateria_local.py", names)
            self.assertIn("entropy_cli_support.py", names)
            self.assertIn("helpers/Fictitious.java", names)
            self.assertIn("helpers/fictitious.js", names)
            self.assertNotIn("output/private.py", names)
            self.assertNotIn("backups/old.py", names)
            self.assertNotIn(".venv/lib/fake.py", names)

    def test_27_changed_entropy_test_inventory_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            missing = root / battery.ENTROPY_TEST_FILES[0]
            missing.unlink()
            with self.assertRaises(battery.ConfigurationError):
                battery.collect_protected_files(root)
            missing.write_text("pass\n", encoding="utf-8")
            (root / "test/test_entropy_unregistered.py").write_text("pass\n", encoding="utf-8")
            with self.assertRaises(battery.ConfigurationError):
                battery.collect_protected_files(root)

    def test_28_missing_protected_file_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            (root / "entropy_cli_support.py").unlink()
            with self.assertRaises(battery.ConfigurationError):
                battery.collect_protected_files(root)

    def test_29_symlink_source_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            target = root / "linked.py"
            try:
                target.symlink_to(root / "entropy_cli_support.py")
            except (OSError, NotImplementedError):
                self.skipTest("No se pudo crear un enlace simbolico.")
            with self.assertRaises(battery.ConfigurationError):
                battery.collect_protected_files(root)

    def check_main_preparation(self, checksum_case):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)
            script = root / "bip39_seed_report.py"
            expected = battery.digest(script) if checksum_case else battery.EXPECTED_SHA256
            with patch.object(battery, "ROOT", root), \
                 patch.object(battery, "SCRIPT", script), \
                 patch.object(battery, "EXPECTED_SHA256", expected), \
                 patch.object(sys, "argv", ["battery"]), \
                 patch.object(battery.subprocess, "run") as run:
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(battery.main(), 3)
                run.assert_not_called()
                self.assertFalse((root / "output").exists())

    def test_30_main_rejects_wrong_core_hash_before_subprocesses(self):
        self.check_main_preparation(False)

    def test_31_main_rejects_wrong_checksum_before_subprocesses(self):
        self.check_main_preparation(True)

    def test_32_cjs_helpers_are_mandatory_and_protected(self):
        required_helpers = {
            "entropy_helpers/node_entropy_probe.cjs",
            "entropy_helpers/webcrypto_provider.cjs",
        }

        self.assertTrue(
            required_helpers.issubset(
                set(battery.PROTECTED_FILES)
            )
        )

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)

            names = {
                path.relative_to(root).as_posix()
                for path in battery.collect_protected_files(root)
            }

            self.assertTrue(
                required_helpers.issubset(names)
            )

            for relative in sorted(required_helpers):
                with self.subTest(missing=relative):
                    path = root / relative
                    original = path.read_bytes()
                    path.unlink()

                    try:
                        with self.assertRaises(
                            battery.ConfigurationError
                        ):
                            battery.collect_protected_files(root)
                    finally:
                        path.write_bytes(original)

    def test_33_cjs_mjs_selected_and_cache_excluded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)

            selected_sources = (
                "helpers/fictitious.cjs",
                "helpers/fictitious.mjs",
            )

            excluded_sources = (
                "entropy_helpers/__pycache__/ignored.cjs",
                "entropy_helpers/__pycache__/ignored.pyc",
            )

            for relative in selected_sources + excluded_sources:
                path = root / relative
                path.parent.mkdir(
                    parents=True,
                    exist_ok=True,
                )
                path.write_text(
                    "fixture\n",
                    encoding="utf-8",
                )

            names = {
                path.relative_to(root).as_posix()
                for path in battery.collect_protected_files(root)
            }

            for relative in selected_sources:
                self.assertIn(relative, names)

            for relative in excluded_sources:
                self.assertNotIn(relative, names)

    def test_34_integrity_manifest_is_protected(self):
        manifest = "entropy_helpers.sha256"
        self.assertIn(manifest, battery.PROTECTED_FILES)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.fixture(root)

            names = {
                path.relative_to(root).as_posix()
                for path in battery.collect_protected_files(root)
            }
            self.assertIn(manifest, names)

            (root / manifest).unlink()

            with self.assertRaises(battery.ConfigurationError):
                battery.collect_protected_files(root)


class BatteryStageRunnerTests(unittest.TestCase):
    # Captura acotada de la salida de cada etapa (robustez, 30 de diciembre de 2026).
    def setUp(self):
        self._directory = tempfile.TemporaryDirectory(prefix="battery-stage-")
        self.addCleanup(self._directory.cleanup)
        self.directory = Path(self._directory.name)
        self.log = self.directory / "etapa.log"

    def run_program(self, program, **options):
        return battery.run_stage(
            [sys.executable, "-B", "-c", program], cwd=self.directory,
            env=dict(os.environ), log_path=self.log, **options,
        )

    def test_35_limits_and_main_uses_the_bounded_runner(self):
        import inspect
        self.assertEqual(battery.MAX_STAGE_LOG_BYTES, 16 * 1024 * 1024)
        self.assertEqual(battery.STAGE_TIMEOUT_SECONDS, 900)
        self.assertEqual((battery.EXIT_TIMEOUT, battery.EXIT_OUTPUT_LIMIT), (124, 125))
        self.assertEqual(set(battery.STOP_REASON_TEXT), {"timeout", "output_limit"})
        source = inspect.getsource(battery.main)
        self.assertIn("run_stage(", source)
        self.assertNotIn("timeout=900", source)

    def test_36_normal_output_and_exit_code_are_kept(self):
        program = "import sys; print('salida'); print('error', file=sys.stderr); sys.exit(3)"
        self.assertEqual(self.run_program(program), (3, None))
        text = self.log.read_text(encoding="utf-8")
        self.assertIn("salida", text)
        self.assertIn("error", text)

    def test_37_runaway_output_is_cut_and_the_log_stays_bounded(self):
        started = time.monotonic()
        code, reason = self.run_program(
            "while True: print('x' * 1000)", max_bytes=1024 * 1024, timeout=60,
        )
        self.assertEqual((code, reason), (battery.EXIT_OUTPUT_LIMIT, "output_limit"))
        self.assertLess(time.monotonic() - started, 15)
        self.assertLess(self.log.stat().st_size, 1024 * 1024 + 200)
        self.assertIn(b"SALIDA EXCEDIDA", self.log.read_bytes()[-200:])

    def test_38_timeout_is_reported_with_its_code(self):
        code, reason = self.run_program("import time; time.sleep(60)", timeout=1)
        self.assertEqual((code, reason), (battery.EXIT_TIMEOUT, "timeout"))
        self.assertIn("TIMEOUT", self.log.read_text(encoding="utf-8"))

    @staticmethod
    def _is_running(pid):
        # Un proceso zombi (terminado y sin recoger) no cuenta como vivo.
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        try:
            with open("/proc/%d/stat" % pid, "rb") as handle:
                return handle.read().rsplit(b")", 1)[1].split()[0] != b"Z"
        except OSError:
            return True

    def test_39_child_processes_of_the_stage_are_terminated(self):
        if os.name != "posix":
            self.skipTest("La terminacion por grupo solo se comprueba en POSIX.")
        pidfile = self.directory / "child.pid"
        program = (
            "import subprocess, sys, time\n"
            "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
            f"open({str(pidfile)!r}, 'w').write(str(child.pid))\n"
            "time.sleep(60)\n"
        )
        self.assertEqual(self.run_program(program, timeout=2)[1], "timeout")
        pid = int(pidfile.read_text())
        deadline = time.monotonic() + 5
        while self._is_running(pid) and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertFalse(self._is_running(pid))

    def test_40_output_exactly_at_the_limit_and_binary_output_are_not_cut(self):
        self.assertEqual(
            self.run_program("import sys; sys.stdout.write('y' * 5000)", max_bytes=5000),
            (0, None),
        )
        self.assertEqual(self.log.stat().st_size, 5000)
        program = "import sys; sys.stdout.buffer.write(bytes(range(256)) * 10)"
        self.assertEqual(self.run_program(program), (0, None))

    def test_41_excess_output_of_a_stage_that_ends_by_itself_is_flagged(self):
        # Con un sondeo largo el bucle no llega a medir: la etapa termina antes con exceso de salida.
        code, reason = self.run_program(
            "import sys; sys.stdout.write('z' * 5000)", max_bytes=1000, poll=5, timeout=60,
        )
        self.assertEqual((code, reason), (battery.EXIT_OUTPUT_LIMIT, "output_limit"))
        self.assertLess(self.log.stat().st_size, 1000 + 200)
        self.assertIn(b"SALIDA EXCEDIDA", self.log.read_bytes()[-200:])


class BatteryEnvironmentTests(unittest.TestCase):
    # Registro del entorno de la bateria (30 de diciembre de 2026).
    def test_42_missing_package_metadata_is_recorded_not_raised(self):
        import inspect
        self.assertEqual(battery.package_version("paquete-ficticio-inexistente"), "no instalado")
        with patch.object(battery.metadata, "version", return_value="1.2.3") as version:
            self.assertEqual(battery.package_version("pip"), "1.2.3")
        version.assert_called_once_with("pip")
        error = battery.metadata.PackageNotFoundError("pip")
        with patch.object(battery.metadata, "version", side_effect=error):
            self.assertEqual(battery.package_version("pip"), "no instalado")
        source = inspect.getsource(battery.main)
        self.assertIn("package_version(p)", source)
        self.assertNotIn("metadata.version(", source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
