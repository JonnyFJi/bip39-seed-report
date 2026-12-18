import json
import unittest

from unittest.mock import patch

import inspect_java_entropy as inspection


VALID = {
    "inspection_version": 1,
    "java_version": "test-version",
    "runtime_version": "test-runtime",
    "java_vendor": "test-vendor",
    "java_home": "/test-jdk",
    "vm_name": "test-vm",
    "strong_algorithms": (
        "test-algorithm:test-provider"
    ),
    "algorithm": "test-algorithm",
    "provider": "test-provider",
}


class JavaInspectionTests(unittest.TestCase):
    def test_valid_metadata(self):
        self.assertEqual(
            inspection.parse_metadata(
                json.dumps(VALID)
            ),
            VALID,
        )

    def test_missing_and_extra_keys(self):
        missing = dict(VALID)
        del missing["algorithm"]

        extra = dict(
            VALID,
            unexpected="value",
        )

        for value in (
            missing,
            extra,
            [],
            None,
        ):
            with self.subTest(
                kind=type(value)
            ):
                with self.assertRaises(ValueError):
                    inspection.validate_metadata(
                        value
                    )

    def test_invalid_version(self):
        for version in (
            True,
            0,
            2,
            "1",
            None,
        ):
            with self.subTest(
                version=version
            ):
                with self.assertRaises(ValueError):
                    inspection.validate_metadata(
                        dict(
                            VALID,
                            inspection_version=version,
                        )
                    )

    def test_empty_fields(self):
        keys = (
            inspection.METADATA_KEYS
            - {"inspection_version"}
        )

        for key in keys:
            for value in (
                "",
                "   ",
            ):
                with self.subTest(
                    key=key,
                    value=value,
                ):
                    changed = dict(VALID)
                    changed[key] = value

                    with self.assertRaises(
                        ValueError
                    ):
                        inspection.validate_metadata(
                            changed
                        )

    def test_non_text_fields(self):
        for value in (
            None,
            1,
            True,
            [],
        ):
            with self.subTest(
                value=value
            ):
                with self.assertRaises(ValueError):
                    inspection.validate_metadata(
                        dict(
                            VALID,
                            provider=value,
                        )
                    )

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            inspection.parse_metadata(
                '{"provider":"a","provider":"b"}'
            )

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            inspection.parse_metadata(
                "not-json"
            )

    def test_missing_runtime_does_not_launch_processes(self):
        with patch.object(
            inspection.shutil,
            "which",
            return_value=None,
        ):
            with patch.object(
                inspection.subprocess,
                "run",
            ) as run:
                with self.assertRaises(
                    RuntimeError
                ):
                    inspection.inspect_java()

                run.assert_not_called()


import contextlib
import io
import os
import pathlib
import sys
import tempfile


def make_tool(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!" + sys.executable + "\n" + body, encoding="utf-8")
    path.chmod(0o755)


FAKE_JAVA = "import json\nprint(json.dumps(%r))\n" % (VALID,)
FAKE_JAVAC = "import sys\n"


class ExplicitJavaTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bin = pathlib.Path(self.tmp.name) / "jvm" / "bin"
        self.java = self.bin / "java"
        self.javac = self.bin / "javac"

    def install(self):
        make_tool(self.java, FAKE_JAVA)
        make_tool(self.javac, FAKE_JAVAC)

    def test_invalid_explicit_paths_never_launch_processes(self):
        self.install()
        self.javac.chmod(0o644)

        for value in (
            "java",
            str(pathlib.Path(self.tmp.name) / "no_existe" / "java"),
            str(self.java),
        ):
            with self.subTest(value=value):
                with patch.object(inspection.subprocess, "run") as run:
                    with self.assertRaises(RuntimeError):
                        inspection.inspect_java(value)

                    run.assert_not_called()

    def test_explicit_java_is_used_and_path_is_ignored(self):
        self.install()
        resolved = str(self.java.resolve())

        with patch.object(inspection.shutil, "which", return_value="/no/debe/usarse"):
            with patch.object(inspection, "configured_java", return_value="/otro/java"):
                report = inspection.inspect_java(str(self.java))

            with patch.object(inspection, "configured_java", return_value=resolved):
                same = inspection.inspect_java(str(self.java))

        self.assertEqual(report["java_executable"], resolved)
        self.assertTrue(report["same_bin_directory"])
        self.assertEqual(report["configured_java_executable"], "/otro/java")
        self.assertFalse(report["matches_configured_java"])
        self.assertTrue(same["matches_configured_java"])

    def test_options_are_mutually_exclusive(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                inspection.main(["--java", "/x", "--configurado"])

        self.assertEqual(caught.exception.code, 2)

    def test_configured_option_uses_the_project_java(self):
        output = io.StringIO()

        with patch.object(inspection, "configured_java_path", return_value="/cfg/java"):
            with patch.object(inspection, "inspect_java", return_value={"a": 1}) as inspect:
                with contextlib.redirect_stdout(output):
                    code = inspection.main(["--configurado"])

        self.assertEqual(code, 0)
        inspect.assert_called_once_with("/cfg/java")
        self.assertEqual(json.loads(output.getvalue()), {"a": 1})

    def test_default_keeps_the_path_lookup(self):
        with patch.object(inspection, "inspect_java", return_value={}) as inspect:
            with contextlib.redirect_stdout(io.StringIO()):
                code = inspection.main([])

        self.assertEqual(code, 0)
        inspect.assert_called_once_with(None)

    def test_failures_are_reported_with_exit_code_one(self):
        errors = io.StringIO()

        with patch.object(inspection, "inspect_java", side_effect=RuntimeError("falla de prueba")):
            with contextlib.redirect_stderr(errors):
                code = inspection.main(["--java", "/x/java"])

        self.assertEqual(code, 1)
        self.assertIn("Inspeccion no completada: falla de prueba", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
