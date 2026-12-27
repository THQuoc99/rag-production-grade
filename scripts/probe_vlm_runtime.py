"""Resource-bounded Q-029 CLI probes. No server, RPC, external inputs or providers."""

import ctypes
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from scripts.install_vlm_runtime import ROOT, verify

OUTPUT = ROOT / "artifacts/T-014/local-runtime"
EXECUTABLE = ROOT / "tools/vlm-q029/b13718/llama-mtmd-cli.exe"
VLM_JOB_MEMORY = 2 * 1024**3


def _vlm_windows_job(process):
    """Bound only the synthetic VLM probe; leave the app parser's 1 GiB cap intact."""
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
    limits.basic.process_time = 90 * 10_000_000
    limits.basic.active = 4
    limits.process_memory = VLM_JOB_MEMORY
    limits.job_memory = VLM_JOB_MEMORY
    if (
        not job
        or not api.SetInformationJobObject(
            job, 9, ctypes.byref(limits), ctypes.sizeof(limits)
        )
        or not api.AssignProcessToJobObject(job, w.HANDLE(process._handle))
    ):
        if job:
            api.CloseHandle(job)
        raise OSError("VLM Job isolation unavailable")
    return api, job


def _available_memory():
    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [
            (key, ctypes.c_uint64)
            for key in (
                "total_physical",
                "available_physical",
                "total_commit",
                "available_commit",
                "total_virtual",
                "available_virtual",
                "extended",
            )
        ]

    status = Status()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise ctypes.WinError()
    return status.available_physical, status.available_commit


def checked_runtime():
    report = json.loads((OUTPUT / "runtime-files.json").read_text(encoding="utf-8"))
    for item in report["files"]:
        path = ROOT / item["path"]
        if not path.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError("runtime file outside repository")
        verify(path, item["bytes"], item["sha256"])
    return report


def child():
    # Parent attaches the Windows Job before releasing the launch payload.
    payload = sys.stdin.buffer.read(32769)
    if len(payload) > 32768:
        raise ValueError("probe argument bound")
    args = json.loads(payload)
    if not isinstance(args, list) or args[0] != str(EXECUTABLE):
        raise ValueError("unapproved executable")
    result = subprocess.run(
        args,
        stdin=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=False,
    )
    raise SystemExit(result.returncode)


def run(arguments, label, timeout=120):
    if os.name != "nt" or ctypes.sizeof(ctypes.c_void_p) != 8:
        raise ValueError("Windows x64 resource Job required")
    if not re.fullmatch(r"[a-z0-9-]{1,64}", label):
        raise ValueError("invalid probe label")
    checked_runtime()
    from ctypes import wintypes as w

    scratch = OUTPUT / "scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix=label + "-", dir=scratch))
    if not work.resolve().is_relative_to(OUTPUT.resolve()):
        raise ValueError("probe workspace outside artifact directory")
    env = {
        k: v
        for k, v in os.environ.items()
        if k.upper() in {"SYSTEMROOT", "WINDIR", "SYSTEMDRIVE"}
    }
    env.update(
        PATH=str(EXECUTABLE.parent)
        + os.pathsep
        + str(Path(env["SYSTEMROOT"]) / "System32"),
        TEMP=str(work),
        TMP=str(work),
        PYTHONPATH=str(ROOT),
        PYTHONUTF8="1",
        HF_HUB_OFFLINE="1",
    )
    commands = [str(EXECUTABLE), *arguments]
    started = time.monotonic()
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        process = subprocess.Popen(
            [sys.executable, "-B", "-m", "scripts.probe_vlm_runtime", "--child"],
            stdin=subprocess.PIPE,
            stdout=stdout,
            stderr=stderr,
            cwd=work,
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        job = None
        reason = None
        metrics = {}
        minimum_physical = None
        minimum_commit = None
        stop_sample = None
        try:
            job = _vlm_windows_job(process)
            payload = json.dumps(commands).encode("utf-8")
            while True:
                if time.monotonic() - started > timeout:
                    reason = "wall_timeout"
                    break
                physical, commit = _available_memory()
                minimum_physical = (
                    physical
                    if minimum_physical is None
                    else min(minimum_physical, physical)
                )
                minimum_commit = (
                    commit if minimum_commit is None else min(minimum_commit, commit)
                )
                if physical < 256 * 1024**2 or commit < 1024**3:
                    reason = "host_memory_floor"
                    stop_sample = {
                        "available_physical": physical,
                        "available_commit": commit,
                    }
                    break
                if (
                    max(
                        os.fstat(stdout.fileno()).st_size,
                        os.fstat(stderr.fileno()).st_size,
                    )
                    > 4 * 1024**2
                ):
                    reason = "output_limit"
                    break
                try:
                    process.communicate(payload, timeout=0.25)
                    break
                except subprocess.TimeoutExpired:
                    payload = None
            api, handle = job
            info = ctypes.create_string_buffer(144)
            query = api.QueryInformationJobObject
            query.argtypes = [
                w.HANDLE,
                ctypes.c_int,
                ctypes.c_void_p,
                w.DWORD,
                ctypes.c_void_p,
            ]
            query.restype = w.BOOL
            if not query(handle, 9, info, len(info), None):
                raise ctypes.WinError(ctypes.get_last_error())
            peak_process, peak_job = struct.unpack_from("QQ", info.raw, 128)
            metrics = {
                "peak_process_commit_bytes": peak_process,
                "peak_job_commit_bytes": peak_job,
                "minimum_available_physical": minimum_physical,
                "minimum_available_commit": minimum_commit,
            }
        finally:
            if job:
                job[0].CloseHandle(job[1])  # Kill any remaining native descendants.
            if process.poll() is None:
                process.kill()
            process.communicate()
        stdout.seek(0)
        stderr.seek(0)
        output = stdout.read(4 * 1024**2)
        errors = stderr.read(4 * 1024**2)
    (OUTPUT / (label + "-stdout.txt")).write_bytes(output)
    (OUTPUT / (label + "-stderr.txt")).write_bytes(errors)
    report = {
        "label": label,
        "command": commands,
        "native_launcher_exit": process.returncode,
        "stop_reason": reason,
        "elapsed_seconds": time.monotonic() - started,
        "limits": {
            "memory_bytes": VLM_JOB_MEMORY,
            "cpu_seconds": 90,
            "wall_seconds": timeout,
            "output_bytes_per_stream": 4 * 1024**2,
        },
        "metrics": metrics,
        "stop_sample": stop_sample,
        "scope": "local synthetic dev; Windows Job is not OS network/filesystem isolation",
    }
    checked_runtime()
    (OUTPUT / (label + "-result.json")).write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    return report


def main():
    if sys.argv[1:] == ["--child"]:
        child()
    for label, args in (
        ("version", ["--version"]),
        ("help", ["--help"]),
        ("devices", ["--list-devices"]),
    ):
        report = run(args, label, timeout=40)
        print(json.dumps(report), flush=True)
        if report["native_launcher_exit"] or report["stop_reason"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
