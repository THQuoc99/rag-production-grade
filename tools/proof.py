"""Local proof receipts. Never reads a command from a report or merges a PR."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
STAGES = ("red", "green", "live", "regression")
LIMIT = 4 * 1024 * 1024


def need(ok, message):
    if not ok:
        raise ValueError(message)


def git(*args):
    r = subprocess.run(["git", "--no-optional-locks", *args], cwd=ROOT,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    need(r.returncode == 0, "Cần Git, lịch sử liên quan và ít nhất một commit trong repo.")
    return r.stdout.decode("utf-8", "replace").strip()


def head(clean):
    need(Path(git("rev-parse", "--show-toplevel")).resolve() == ROOT,
         "Chạy từ bộ khung ở gốc repo Git.")
    sha = git("rev-parse", "--verify", "HEAD")
    if clean:
        need(not git("status", "--porcelain", "--untracked-files=all", "--ignore-submodules=none"),
             "Có thay đổi chưa commit. Không dùng bằng chứng cũ. Không tự commit để vượt kiểm tra.")
    return sha


def folder(task):
    need(re.fullmatch(r"[A-Z][A-Z0-9]{0,12}-[0-9]{1,8}", task), "ID mẫu T-001")
    base = Path(git("rev-parse", "--absolute-git-dir")).resolve()
    p = base / "vibe-proof" / task
    for d in (p.parent, p):
        need(not d.is_symlink() and d.resolve().is_relative_to(base), "Đường dẫn không hợp lệ")
    return p


def write(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=p.parent, delete=False) as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(f.name, p)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(args):
    task, stage, marker = args.task, args.stage, args.marker
    cmd = args.argv
    if cmd[:1] == ["--"]:
        cmd = cmd[1:]
    need(cmd and cmd[0] and marker.strip() and len(marker) <= 200, "Thiếu lệnh hoặc dấu hiệu cần tìm")
    clean = stage != "red"
    original = head(clean)
    p = folder(task) / (stage + ".json")
    receipt = dict(task=task, stage=stage, head=original, ok=False,
                   command_sha256=digest(json.dumps(cmd, ensure_ascii=False).encode()),
                   marker_sha256=digest(marker.encode()), started=time.time_ns(),
                   utc=datetime.now(timezone.utc).isoformat())
    # Invalidate the previous attempt before launching a new process.
    write(p, receipt)
    try:
        with tempfile.TemporaryFile() as output:
            proc = subprocess.run(cmd, cwd=ROOT, shell=False, stdin=subprocess.DEVNULL,
                                  stdout=output, stderr=subprocess.STDOUT, timeout=180)
            output.seek(0)
            raw = output.read(LIMIT + 1)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Quá 180 giây, kiểm tra và dọn tiến trình con nếu có.") from exc
    need(head(clean) == original, "HEAD thay đổi trong khi chạy.")
    need(len(raw) <= LIMIT, "Đầu ra vượt 4 MiB. Dùng phép kiểm tập trung hơn.")
    matched = marker.encode() in raw
    ok = proc.returncode == (1 if stage == "red" else 0) and matched
    receipt.update(ok=ok, code=proc.returncode, output_sha256=digest(raw),
                   matched=matched, finished=time.time_ns())
    write(p, receipt)
    print(f"{task} {stage} HEAD={original} exit={proc.returncode} marker={matched}")
    print(f"SHA-256 output={receipt['output_sha256']}")
    need(ok, "Sai mã thoát hoặc không thấy dấu hiệu. Xem lại phép kiểm trực tiếp.")
    print("Khớp tín hiệu cơ học. Lưu bằng chứng đã che bí mật và kiểm nghĩa kết quả riêng.")
    return 0


def check(args):
    current = head(True)
    root = folder(args.task)
    need(args.kind == "bug" or not (root / "red.json").exists(),
         "Đã có lượt đỏ cho ID này. Kiểm bằng chế độ bug hoặc dùng ID riêng cho việc khác.")
    rows = {}
    for stage in (STAGES if args.kind == "bug" else STAGES[1:]):
        p = root / (stage + ".json")
        need(p.is_file() and not p.is_symlink() and p.stat().st_size < 8192, "Thiếu lượt " + stage)
        item = json.loads(p.read_text(encoding="utf-8"))
        need(item["task"] == args.task and item["stage"] == stage and item["ok"] is True
             and item["matched"] is True and item["code"] == (1 if stage == "red" else 0)
             and item["started"] <= item["finished"], "Chưa đạt " + stage)
        for field in ("command_sha256", "marker_sha256", "output_sha256"):
            need(re.fullmatch("[a-f0-9]{64}", item[field]), "Sai cấu trúc biên nhận.")
        if stage != "red":
            need(item["head"] == current, "Bản mã đã đổi. Chạy lại " + stage + " và các kiểm tra liên quan.")
        rows[stage] = item
    if args.kind == "bug":
        red = rows["red"]
        need(red["command_sha256"] == rows["green"]["command_sha256"], "Lệnh tái hiện đã đổi.")
        need(red["finished"] <= min(rows[s]["started"] for s in STAGES[1:]),
             "Cần chạy lại các bước sau lần tái hiện mới nhất.")
        need(re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", red["head"]), "SHA nền không hợp lệ.")
        need(git("merge-base", red["head"], current) == red["head"], "Bản nền khác lịch sử.")
    need(head(True) == current, "HEAD đã đổi.")
    print(f"Đủ biên nhận cục bộ cho {args.task} tại {current}.")
    print("Chưa xác nhận nội dung test, CI, kiểm tra độc lập hay quyền merge.")
    return 0


def commands(parser):
    actions = parser.add_subparsers(dest="proof_action", required=True)
    p = actions.add_parser("run", help="Chạy trực tiếp lệnh đã được phép, kỳ vọng exit 1 cho red, 0 cho bước khác")
    p.add_argument("task")
    p.add_argument("stage", choices=STAGES)
    p.add_argument("marker", help="Chuỗi UTF-8 đặc trưng của kết quả")
    p.add_argument("argv", nargs=argparse.REMAINDER)
    p.set_defaults(run=run)
    p = actions.add_parser("check", help="Đối chiếu biên nhận với HEAD, chỉ đọc")
    p.add_argument("task")
    p.add_argument("kind", choices=["bug", "feature"])
    p.set_defaults(run=check)
