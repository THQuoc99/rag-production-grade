"""Resource and lease bounded parser execution, never executes the uploaded file."""

import base64
import ctypes
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from uuid import uuid4

from app.core.errors import Problem


def _windows_job(process):
    if sys.platform != "win32":
        return None
    from ctypes import wintypes as w

    class Basic(ctypes.Structure):
        _fields_ = [
            ("process_time", ctypes.c_int64),
            ("job_time", ctypes.c_int64),
            ("flags", w.DWORD),
            ("minimum", ctypes.c_size_t),
            ("maximum", ctypes.c_size_t),
            ("active", w.DWORD),
            ("affinity", ctypes.c_size_t),
            ("priority", w.DWORD),
            ("scheduling", w.DWORD),
        ]

    class IO(ctypes.Structure):
        _fields_ = [
            (name, ctypes.c_uint64)
            for name in (
                "read",
                "write",
                "other",
                "read_bytes",
                "write_bytes",
                "other_bytes",
            )
        ]

    class Extended(ctypes.Structure):
        _fields_ = [
            ("basic", Basic),
            ("io", IO),
            ("process_memory", ctypes.c_size_t),
            ("job_memory", ctypes.c_size_t),
            ("peak_process", ctypes.c_size_t),
            ("peak_job", ctypes.c_size_t),
        ]

    api = ctypes.WinDLL("kernel32", use_last_error=True)
    api.CreateJobObjectW.restype = w.HANDLE
    api.CreateJobObjectW.argtypes = [ctypes.c_void_p, w.LPCWSTR]
    api.SetInformationJobObject.argtypes = [
        w.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        w.DWORD,
    ]
    api.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    api.CloseHandle.argtypes = [w.HANDLE]
    job = api.CreateJobObjectW(None, None)
    limits = Extended()
    limits.basic.flags = 0x100 | 0x200 | 0x2000 | 0x2 | 0x8
    limits.basic.process_time = 30 * 10_000_000
    limits.basic.active = 4
    limits.process_memory = 1024**3
    limits.job_memory = 1024**3
    if (
        not job
        or not api.SetInformationJobObject(
            job, 9, ctypes.byref(limits), ctypes.sizeof(limits)
        )
        or not api.AssignProcessToJobObject(job, w.HANDLE(process._handle))
    ):
        if job:
            api.CloseHandle(job)
        raise Problem(503, "parser_isolation_unavailable")
    return (api, job)


def parse_isolated(
    filename,
    raw,
    renew=lambda: True,
    timeout=40,
    *,
    encoding="auto",
    image_frame=None,
    pdf_ocr=False,
    pdf_page=None,
    pdf_ocr_inspect=False,
    pdf_ocr_pages=None,
    docx_ocr=False,
    docx_picture=None,
    ocr_profile="latin",
    visual_image=False,
):
    from app.ingest.ocr_profile import validate

    validate(ocr_profile)
    if image_frame is not None and (
        type(image_frame) is not int or not 1 <= image_frame <= 8
    ):
        raise Problem(422, "invalid_image_frame")
    if pdf_page is not None and (type(pdf_page) is not int or not 1 <= pdf_page <= 300):
        raise Problem(422, "invalid_pdf_page")
    if pdf_ocr_pages is not None:
        if (
            not isinstance(pdf_ocr_pages, (list, tuple))
            or not 1 <= len(pdf_ocr_pages) <= 8
            or any(type(p) is not int or not 1 <= p <= 10000 for p in pdf_ocr_pages)
        ):
            raise Problem(422, "invalid_pdf_ocr_pages")
    if (
        sum(
            (
                image_frame is not None,
                pdf_page is not None,
                bool(pdf_ocr),
                bool(pdf_ocr_inspect),
                pdf_ocr_pages is not None,
                bool(docx_ocr),
                docx_picture is not None,
                bool(visual_image),
            )
        )
        > 1
    ):
        raise Problem(422, "conflicting_parser_mode")
    picture_mode = None
    if docx_picture is not None:
        if not isinstance(docx_picture, dict):
            raise Problem(422, "invalid_docx_picture_source")
        payload = json.dumps(docx_picture).encode("utf-8")
        if len(payload) > 8192:
            raise Problem(413, "picture_locator_limit")
        picture_mode = "docx-picture:" + base64.urlsafe_b64encode(payload).decode(
            "ascii"
        )
    mode = (
        str(image_frame)
        if image_frame is not None
        else (
            "pdf-page:" + str(pdf_page)
            if pdf_page is not None
            else (
                "pdf-ocr-inspect"
                if pdf_ocr_inspect
                else (
                    "pdf-ocr-pages:" + ",".join(str(p) for p in pdf_ocr_pages)
                    if pdf_ocr_pages is not None
                    else (
                        "image-visual"
                        if visual_image
                        else (
                            "pdf-ocr"
                            if pdf_ocr
                            else "docx-ocr" if docx_ocr else picture_mode or ""
                        )
                    )
                )
            )
        )
    )
    root = str(Path(__file__).resolve().parents[2])
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper()
        in {
            "PATH",
            "SYSTEMROOT",
            "TEMP",
            "TMP",
            "WINDIR",
            "SYSTEMDRIVE",
            "RAG_DOC_CONVERTER_IMAGE",
        }
    }
    env.update({"PYTHONPATH": root, "PYTHONUTF8": "1", "HF_HUB_OFFLINE": "1"})
    converter_name = None
    if Path(filename).suffix.lower() == ".doc" and env.get("RAG_DOC_CONVERTER_IMAGE"):
        converter_name = "doc-convert-" + uuid4().hex
        env["RAG_DOC_CONVERTER_CONTAINER"] = converter_name
    with tempfile.TemporaryFile() as output:
        process = subprocess.Popen(
            [
                sys.executable,
                "-B",
                "-m",
                "app.ingest.document_parser",
                filename,
                encoding,
                mode,
                ocr_profile,
            ],
            stdin=subprocess.PIPE,
            stdout=output,
            stderr=subprocess.DEVNULL,
            cwd=root,
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        job = None
        try:
            job = _windows_job(process)
            started = time.monotonic()
            payload = raw
            while True:
                if time.monotonic() - started >= timeout:
                    raise Problem(422, "parser_timeout")
                if not renew():
                    raise Problem(409, "lost_lease")
                try:
                    process.communicate(input=payload, timeout=0.5)
                    break
                except subprocess.TimeoutExpired:
                    payload = None
            if process.returncode != 0:
                raise Problem(422, "parser_resource_limit")
            if output.tell() > 24 * 1024**2:
                raise Problem(413, "parser_output_limit")
            output.seek(0)
            try:
                result = json.load(output)
            except (ValueError, UnicodeError):
                raise Problem(422, "parser_failed") from None
            if "error" in result:
                raise Problem(result["status"], result["error"])
            return result["ok"]
        finally:
            if process.poll() is None:
                if job:
                    job[0].CloseHandle(job[1])
                    job = None
                try:
                    process.kill()
                except OSError:
                    pass
                process.communicate()
            if converter_name:
                from app.ingest.doc_converter import cleanup

                cleanup(converter_name)
            if job:
                job[0].CloseHandle(job[1])
