import base64
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.core.errors import Problem
from app.ingest.doc_converter import (
    OLE,
    _communicate_bounded,
    _inspect,
    _sandbox,
    convert,
)
from app.ingest.document_formats import extension
from app.ingest.document_parser import parse
from app.ingest.parser_process import parse_isolated


class DocConverter(unittest.TestCase):
    def inspect_payload(self):
        return json.loads(
            (
                Path(__file__).parents[1] / "fixtures/doc_converter_inspect.json"
            ).read_text(encoding="utf-8")
        )

    def assert_inspect_rejected(self, payload):
        result = SimpleNamespace(stdout=json.dumps(payload).encode())
        with (
            patch("app.ingest.doc_converter.subprocess.run", return_value=result),
            self.assertRaises(Problem) as caught,
        ):
            _inspect("synthetic-inspect", payload[0]["Image"])
        self.assertEqual(caught.exception.code, "converter_sandbox_unverified")

    def test_inspect_accepts_sanitized_real_synthetic_sandbox(self):
        payload = self.inspect_payload()
        result = SimpleNamespace(stdout=json.dumps(payload).encode())
        with patch("app.ingest.doc_converter.subprocess.run", return_value=result):
            _inspect("synthetic-inspect", payload[0]["Image"])

    def test_inspect_rejects_cpu_and_tmpfs_configuration_drift(self):
        baseline = self.inspect_payload()
        cases = []
        for cpu in (0, 2_000_000_000, None):
            payload = deepcopy(baseline)
            payload[0]["HostConfig"]["NanoCpus"] = cpu
            cases.append(("cpu-" + str(cpu), payload))
        for option in ("noexec", "nosuid", "size=112m"):
            payload = deepcopy(baseline)
            payload[0]["HostConfig"]["Tmpfs"]["/work"] = ",".join(
                item
                for item in payload[0]["HostConfig"]["Tmpfs"]["/work"].split(",")
                if item != option
            )
            cases.append(("work-without-" + option, payload))
        for tmpfs in (None, {}, {"/work": "rw"}):
            payload = deepcopy(baseline)
            payload[0]["HostConfig"]["Tmpfs"] = tmpfs
            cases.append(("tmpfs-" + str(tmpfs), payload))
        for name, payload in cases:
            with self.subTest(name=name):
                self.assert_inspect_rejected(payload)

    def test_inspect_rejects_mount_specs_and_unexpected_realized_mounts(self):
        baseline = self.inspect_payload()
        cases = []
        for key in ("Mounts", "VolumesFrom"):
            payload = deepcopy(baseline)
            payload[0]["HostConfig"][key] = (
                [{"Type": "bind", "Source": "synthetic-only", "Target": "/data"}]
                if key == "Mounts"
                else ["synthetic-container"]
            )
            cases.append((key, payload))
        for kind in ("bind", "volume", "tmpfs"):
            payload = deepcopy(baseline)
            payload[0]["Mounts"] = [{"Type": kind, "Destination": "/data", "RW": True}]
            cases.append(("realized-" + kind, payload))
        payload = deepcopy(baseline)
        payload[0]["Mounts"] = None
        cases.append(("missing-realized-mounts", payload))
        for name, payload in cases:
            with self.subTest(name=name):
                self.assert_inspect_rejected(payload)

    def test_legacy_doc_extension_is_internal_only(self):
        with self.assertRaises(Problem) as caught:
            extension("source.doc")
        self.assertEqual(caught.exception.code, "unsupported_file")
        self.assertEqual(extension("source.doc", allow_legacy_doc=True), "doc")

    def test_bounded_communication_roundtrips_child_output(self):
        process = subprocess.Popen(
            [
                sys.executable,
                "-c",
                "import sys; raw=sys.stdin.buffer.read(); sys.stdout.buffer.write(raw[:32])",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        output = _communicate_bounded(process, OLE + bytes(128))
        self.assertEqual(output, OLE + bytes(24))
        self.assertEqual(process.returncode, 0)

    def test_converter_output_limit_kills_child_before_unbounded_buffering(self):
        process = subprocess.Popen(
            [
                sys.executable,
                "-c",
                "import sys; sys.stdin.buffer.read(); sys.stdout.buffer.write(b'x'*100000)",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        with (
            patch("app.ingest.doc_converter.MAX_STDOUT", 1024),
            self.assertRaises(Problem) as caught,
        ):
            _communicate_bounded(process, b"synthetic input")
        self.assertEqual(caught.exception.code, "converter_output_limit")
        self.assertIsNotNone(process.returncode)

    def test_converter_timeout_kills_child_and_reaps_process(self):
        process = subprocess.Popen(
            [
                sys.executable,
                "-c",
                "import sys,time; sys.stdin.buffer.read(); time.sleep(10)",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        with (
            patch("app.ingest.doc_converter.CONVERTER_TIMEOUT", 0.1),
            self.assertRaises(Problem) as caught,
        ):
            _communicate_bounded(process, b"synthetic input")
        self.assertEqual(caught.exception.code, "converter_timeout")
        self.assertIsNotNone(process.returncode)

    def test_rejects_invalid_input_before_runtime_lookup(self):
        with self.assertRaises(Problem) as caught:
            convert(b"not an OLE document", image="mutable:tag")
        self.assertEqual(caught.exception.code, "invalid_doc_input")

    def test_requires_a_pinned_image_before_running_docker(self):
        with (
            patch.dict(
                os.environ,
                {"RAG_DOC_CONVERTER_IMAGE": "sha256:" + "b" * 64},
            ),
            patch("app.ingest.doc_converter.subprocess.Popen") as popen,
            self.assertRaises(Problem) as caught,
        ):
            convert(OLE + bytes(128))
        self.assertEqual(caught.exception.code, "converter_unavailable")
        popen.assert_not_called()

    def test_container_command_has_no_network_mounts_or_published_ports(self):
        image = "sha256:" + "a" * 64
        command = _sandbox(image, "synthetic-test")
        self.assertIn("--network", command)
        self.assertEqual(command[command.index("--network") + 1], "none")
        self.assertIn("--read-only", command)
        self.assertIn("--cap-drop", command)
        self.assertEqual(command[command.index("--cap-drop") + 1], "ALL")
        self.assertNotIn("--volume", command)
        self.assertNotIn("-v", command)
        self.assertNotIn("--publish", command)
        self.assertNotIn("-p", command)
        self.assertEqual(command[-1], image)

    def test_parser_records_conversion_provenance_and_original_format(self):
        original = OLE + bytes(128)
        derived = b"PK\x03\x04synthetic-docx"
        converted = {
            "content": derived,
            "engine": "LibreOffice",
            "engine_version": "LibreOffice 26.8.3.1 680(Build:1)",
            "profile": "uno-word97-docx-v1",
            "source_sha256": "source-sha",
            "output_sha256": "derived-sha",
            "output_bytes": len(derived),
            "elapsed_seconds": 1.0,
            "warnings": ["conversion_requires_source_comparison"],
        }
        extraction = {"format": "docx", "reader": "docx-v3", "sources": []}
        with (
            patch(
                "app.ingest.doc_converter.convert", return_value=converted
            ) as converter,
            patch(
                "app.ingest.document_formats.extract", return_value=extraction
            ) as reader,
        ):
            result = parse("synthetic.doc", original)
        converter.assert_called_once_with(original)
        reader.assert_called_once_with("converted.docx", derived)
        self.assertEqual(result["original_format"], "doc")
        self.assertEqual(result["provenance"]["method"], "converted")
        self.assertEqual(
            result["provenance"]["engine_version"], converted["engine_version"]
        )
        self.assertEqual(result["conversion"]["output_sha256"], "derived-sha")
        self.assertEqual(base64.b64decode(result["derived_content_base64"]), derived)

    def test_parser_parent_cleans_named_container_after_lease_loss(self):
        class Child:
            returncode = None

            def poll(self):
                return self.returncode

            def kill(self):
                self.returncode = -9

            def communicate(self, *args, **kwargs):
                return b"", None

        child = Child()
        with (
            patch.dict(
                os.environ,
                {"RAG_DOC_CONVERTER_IMAGE": "sha256:" + "a" * 64},
            ),
            patch(
                "app.ingest.parser_process.uuid4",
                return_value=SimpleNamespace(hex="a" * 32),
            ),
            patch(
                "app.ingest.parser_process.subprocess.Popen", return_value=child
            ) as popen,
            patch("app.ingest.parser_process._windows_job", return_value=None),
            patch("app.ingest.doc_converter.cleanup") as cleanup,
            self.assertRaises(Problem) as caught,
        ):
            parse_isolated("synthetic.doc", OLE + bytes(128), renew=lambda: False)

        self.assertEqual(caught.exception.code, "lost_lease")
        self.assertEqual(
            popen.call_args.kwargs["env"]["RAG_DOC_CONVERTER_CONTAINER"],
            "doc-convert-" + "a" * 32,
        )
        cleanup.assert_called_once_with("doc-convert-" + "a" * 32)


if __name__ == "__main__":
    unittest.main()
