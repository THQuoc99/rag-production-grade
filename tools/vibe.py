"""Vibecoding Starter. Python 3.10+, standard library only."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

sys.dont_write_bytecode = True
import skill_manager
import proof

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "tools/manifest.json"
GROUPS = {
    "typecheck": 1, "format": 1, "lint": 1, "imports": 2, "deadcode": 2,
    "test": 1, "vulnerability": 1, "license": 1, "e2e": 3,
}
SKILLS = {"triage-feedback", "independent-verification", "bounded-run", "add-lint-rule", "repo-conventions", "verify-app",
          "prior-art-research", "release-checklist", "implement-feature", "write-tests",
          "code-review", "security-review", "systematic-debugging", "performance-review", "skill-management"}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def read(file):
    return (ROOT / file).read_text(encoding="utf-8-sig")


def inside(base: Path, relative: str) -> Path:
    entry = Path(relative)
    require(not entry.is_absolute() and ".." not in entry.parts,
            f"Đường dẫn ngoài phạm vi: {relative}")
    path = base / entry
    require(path.resolve().is_relative_to(base), f"Ngoài gốc: {relative}")
    for part in entry.parts:
        base = base / part
        require(not base.is_symlink(), f"Không ghi qua liên kết: {base}")
    return path


def manifest():
    items = json.loads(read(MANIFEST))
    require(isinstance(items, dict) and "AGENTS.md" in items and "tools/vibe.py" in items,
            "Thiếu danh sách file của bộ khung")
    return items


def check_map(path, minimum=0):
    rows = json.loads(read(path))
    require(isinstance(rows, list) and len(rows) >= minimum,
            f"{path} cần ít nhất {minimum} mục")
    seen = set()
    for item in rows:
        require(isinstance(item, dict), f"Sai bản ghi trong {path}")
        for field in ("name", "id", "reach", "owner", "verify_cmd"):
            value = item.get(field)
            require(isinstance(value, str) and value.strip(), f"{path} thiếu {field}")
        for field in ("expect", "evidence"):
            values = item.get(field)
            require(isinstance(values, list) and values and
                    all(isinstance(v, str) and v.strip() for v in values),
                    f"{path} cần danh sách {field}")
        require(item["id"] not in seen, f"ID trùng trong {path}: {item['id']}")
        seen.add(item["id"])
    return len(rows)


def config():
    settings = json.loads(read("vibe.json"))
    require(isinstance(settings, dict), "vibe.json phải là object")
    phase = settings.get("phase")
    require(type(phase) is int and 0 <= phase <= 8, "phase phải là số nguyên 0–8")
    checks = settings.get("checks")
    require(isinstance(checks, dict) and set(checks) == set(GROUPS),
            "Cần đủ các nhóm lệnh theo playbook/verify.md")
    for key, steps in checks.items():
        require(isinstance(steps, list), f"Sai định dạng nhóm {key}")
        for step in steps:
            require(isinstance(step, list) and step and
                    all(isinstance(x, str) and x.strip() for x in step),
                    f"{key} cần mảng các mảng đối số")
    return settings


def check(_):
    files = manifest()
    for name in files:
        path = inside(ROOT, name)
        require(path.is_file() and path.stat().st_size, f"File thiếu hoặc trống: {name}")
        if name.endswith(".md"):
            for target in re.findall(r"\]\(([^)\n]+)\)", read(name)):
                if re.match(r"(https?://|mailto:|#)", target):
                    continue
                link = target.split("#")[0]
                require((path.parent / link).is_file(), f"Liên kết hỏng: {name} → {link}")
    sections = re.findall(r"^\| (\d+|A|B) \|", read("playbook/sources.md"), re.M)
    require(sections == [str(i) for i in range(1, 15)] + ["A", "B"], "Thiếu mục nguồn")
    for name in SKILLS:
        content = read(f".agents/skills/{name}/SKILL.md")
        require(re.match(r"^---\nname: " + re.escape(name) +
                         r"\ndescription: .+\n---\n", content), f"Sai đầu file skill {name}")
    case_types = [r["category"] for r in csv.DictReader(read("evals/cases.csv").splitlines())]
    for kind, minimum in {"bug": 3, "feature": 3, "refactor": 2}.items():
        require(case_types.count(kind) >= minimum, f"Thiếu ca eval {kind}")
    require(sum(c in {"ui", "api", "cli"} for c in case_types) >= 2, "Cần 2 ca eval giao diện ui, api hoặc cli")
    check_map("templates/feature-map.yaml", 1)
    count = check_map("docs/feature-map.yaml")
    config()
    intake_data()
    profile_files(True)
    skill_manager.audit()
    lines = len(read("AGENTS.md").splitlines())
    if lines > 60:
        print("Lưu ý: AGENTS.md dài hơn 60 dòng, nên audit.")
    print(f"OK · {len(files)+1} file lõi · 14 mục + 2 phụ lục · {len(SKILLS)} skill"
          f" · {len(case_types)} ca eval · {lines} dòng AGENTS.md · {count} luồng dự án.")
    print("Đây là kiểm tra bộ khung. Chưa xác minh ứng dụng hoặc CI.")
    return 0


def status(_):
    settings = config()
    print(f"Playbook {settings['playbook']} · Kit {settings['kit']} · "
          f"GĐ kiểm tra {settings['phase']} · {check_map('docs/feature-map.yaml')} luồng")
    print("Nhóm chưa nối:", ", ".join(k for k, v in settings["checks"].items() if not v) or "không")
    intake(None)
    print(read("docs/status.md"))
    return 0


def verify(_):
    skill_manager.audit()
    settings = config()
    phase = settings["phase"]
    checks = settings["checks"]
    require(phase >= 1, "Chưa nối verify ứng dụng. Xem playbook/verify.md và vibe.json.")
    missing = [key for key, start in GROUPS.items() if phase >= start and not checks[key]]
    require(not missing, "Thiếu nhóm kiểm tra: " + ", ".join(missing))
    if phase >= 3:
        check_map("docs/feature-map.yaml", 1)
    started = time.monotonic()
    for group in GROUPS:
        for args in checks[group]:
            cmd = [sys.executable if x == "{python}" else x for x in args]
            print(f"→ {group} · {cmd[0]}", flush=True)
            result = subprocess.run(cmd, cwd=ROOT, shell=False, check=False)
            if result.returncode:
                print(f"FAIL · {group} · exit {result.returncode}", file=sys.stderr)
                return 1
    print(f"OK · lệnh đã cấu hình ở GĐ {phase} · {time.monotonic() - started:.1f}s")
    print("Đối chiếu bằng chứng ứng dụng và CI trước khi kết luận.")
    return 0


def clean(value):
    require(value.strip() and not any(c in value for c in "\r\n|"), "Cần văn bản một dòng, không có |")
    return value.strip()


def task(args):
    require(re.fullmatch(r"[A-Z][A-Z0-9]{0,12}-[0-9]{1,8}", args.id), "ID mẫu: T-001")
    dest = inside(ROOT, f"docs/tasks/{args.id}.md")
    risk = {"low": "Thấp", "medium": "Vừa", "high": "Cao"}[args.risk]
    body = read("templates/task.md").replace("{{ID}}", args.id).replace(
        "{{RISK}}", risk).replace("{{TITLE}}", clean(args.title))
    with dest.open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(body)
    print("Đã tạo", dest.relative_to(ROOT), "· Chốt phạm vi trước khi đổi docs/status.md.")
    return 0


def init(args):
    dest = Path(args.path).expanduser().resolve()
    require(not ROOT.is_relative_to(dest) and not dest.is_relative_to(ROOT),
            "Chọn thư mục đích riêng ngoài thư mục bộ khung.")
    require(not dest.exists() or dest.is_dir(), "Đích cần là thư mục")
    if args.mode == "new":
        require(not dest.exists() or not any(dest.iterdir()),
                "Thư mục đã có dữ liệu. Chọn --mode existing để chỉ thêm file thiếu.")
    else:
        require(dest.is_dir(), "Chế độ existing cần thư mục có sẵn.")
    name = clean(args.name or dest.name)
    stack = clean(args.stack) if args.stack else "Chưa chọn"
    files = manifest()
    payloads = {}
    collisions = []
    for key in sorted([*files, MANIFEST]):
        src = inside(ROOT, key)
        target = inside(dest, key)
        data = src.read_bytes().replace(b"\r\n", b"\n")
        if key != MANIFEST:
            require(hashlib.sha256(data).hexdigest() == files[key],
                    f"Bản mẫu đã thay đổi tại {key}. Hãy chạy init từ bộ khung sạch.")
        if target.exists():
            collisions.append(key)
            continue
        for parent in target.parents:
            if parent == dest:
                break
            require(not parent.exists() or parent.is_dir(), f"Vướng file {parent}")
        if key == "docs/project.md":
            data = data.decode().replace("Chưa khảo sát", "Repo đang chạy" if args.mode == "existing"
                                         else "Dự án mới", 1).replace("Chưa chọn", stack, 1).replace(
                                             "Chưa đặt", name, 1).encode()
        payloads[target] = data
    for key in collisions:
        print("GIỮ NGUYÊN · đối chiếu thủ công:", key)
    for target, data in payloads.items():
        if args.apply:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as handle:
                handle.write(data)
        else:
            print("DỰ KIẾN THÊM", target.relative_to(dest))
    print("Đã thêm" if args.apply else "Xem trước, chưa ghi", len(payloads), "file tại", dest)
    if collisions:
        print("So sánh và hợp nhất file trùng trước khi sử dụng.")
    return 0


def filled(value):
    return value.strip(" ≈–—-.…[]") != ""


def intake_data():
    questions = {}
    rows = read("docs/questions.md").split("## Các câu đang theo dõi", 1)
    require(len(rows) == 2, "Thiếu bảng trong docs/questions.md")
    table = rows[1].split("\n## ", 1)[0]
    lines = [s.strip() for s in table.splitlines() if s.lstrip().startswith("|")]
    require(len(lines) >= 3 and lines[0].startswith("| ID | Mức |"), "Thiếu bảng Q")
    for line in lines[2:]:
        cells = [s.strip() for s in line.strip("|").split("|")]
        require(len(cells) == 8, "Mỗi câu hỏi cần đúng 8 cột trong docs/questions.md")
        key, priority, question, advice, alternative, state, decision, effect = cells
        require(re.fullmatch(r"Q-\d{3,}", key) and key not in questions, f"ID sai hoặc trùng: {key}")
        require(priority in {"P0", "P1", "P2"}, f"{key} cần mức P0, P1 hoặc P2")
        require(all(filled(x) for x in (question, advice, alternative, effect)),
                f"{key} thiếu câu hỏi, đề xuất, lựa chọn khác hoặc tác động")
        require(state in {"MỞ", "CHỐT", "HOÃN", "THAY"}, f"{key} sai trạng thái")
        if state != "MỞ":
            require(filled(decision), f"{key} thiếu quyết định, nguồn hoặc mốc xem lại")
        require(not (priority == "P0" and state == "HOÃN"), f"{key} không hoãn P0")
        questions[key] = cells
    require("Q-000" in questions and questions["Q-000"][1] == "P0", "Thiếu Q-000 mức P0")
    head = questions["Q-000"]
    require(head[5] in {"MỞ", "CHỐT"}, "Giữ Q-000 ở trạng thái MỞ hoặc CHỐT")
    route = "?"
    if head[5] == "CHỐT":
        parts = head[6].split("·", 1)
        route = parts[0].strip()
        require(route in {"SPEC", "IDEA"} and len(parts) == 2 and filled(parts[1]),
                "Q-000 cần SPEC · nguồn hoặc IDEA · lời người dùng")
    for key, row in questions.items():
        if row[5] == "THAY":
            refs = re.findall(r"Q-\d{3,}", row[6])
            require(any(r in questions and int(r[2:]) > int(key[2:]) for r in refs),
                    f"{key} thiếu ID mới thay thế")
    spec = {}
    for line in read("docs/spec.md").split("\n## ", 1)[0].splitlines():
        cols = [s.strip() for s in line.strip().strip("|").split("|")]
        if len(cols) == 2:
            spec[cols[0]] = cols[1]
    scope = spec.get("Trạng thái phạm vi")
    require(scope in {"NHÁP", "CHỜ DUYỆT", "ĐÃ CHỐT"}, "Kiểm tra Trạng thái phạm vi trong docs/spec.md")
    if scope == "ĐÃ CHỐT":
        require(filled(spec.get("Căn cứ xác nhận", "")), "Thiếu Căn cứ xác nhận trong docs/spec.md")
    pending = sorted([r for r in questions.values() if r[5] == "MỞ"], key=lambda r:(r[1], r[0]))
    ready = scope == "ĐÃ CHỐT" and not any(r[1] == "P0" for r in pending)
    return route, pending, scope, ready


def intake(_):
    route, pending, scope, ready = intake_data()
    title = {"?": "Chưa xác định", "SPEC": "A · Đọc SPEC", "IDEA": "B · Tạo SPEC từ ý tưởng"}
    print(f"{title[route]} · Phạm vi {scope} · {len(pending)} câu đang mở")
    for row in pending[:1 if route == "?" else 3]:
        print(f"{row[0]} {row[1]} · {row[2]}\n  Đề xuất · {row[3]}\n  Phương án khác · {row[4]}\n  Tác động · {row[7]}")
    if ready:
        print("Đã ghi nhận chốt phạm vi, không còn P0 mở. Đọc playbook/codebase-initialization.md.")
    elif not pending or pending[0][1] != "P0":
        print("Hoàn thiện SPEC và ghi căn cứ xác nhận thật trước khi khởi tạo.")
    else:
        print("Còn P0. Làm rõ theo playbook/project-discovery.md.")
    return 0


def profile_files(docker):
    data = json.loads(read("templates/fastapi.json"))
    core = {".env.example", ".gitignore", "BOOTSTRAP.md", "requirements.txt",
            "src/app/__init__.py", "src/app/main.py", "src/app/settings.py", "tests/test_health.py"}
    optional = {".dockerignore", "Dockerfile", "compose.yaml"}
    require(isinstance(data, dict) and set(data) == core | optional, "Sai danh sách template FastAPI")
    require(all(isinstance(v, str) and v.strip() for v in data.values()), "Template trống")
    return {k: v for k, v in data.items() if docker or k in core}


def scaffold(args):
    if args.apply:
        require(intake_data()[-1],
                "Phạm vi chưa chốt hoặc còn P0. Xem python tools/vibe.py intake.")
    files = profile_files(args.docker)
    writes = {}
    conflicts = []
    for key, body in files.items():
        path = inside(ROOT, key)
        for parent in path.parents:
            if parent == ROOT:
                break
            require(not parent.exists() or parent.is_dir(), f"Đường dẫn bị chặn tại {parent}")
        if path.exists():
            if path.is_file() and path.read_bytes().replace(b"\r\n", b"\n") == body.encode():
                print("GIỮ NGUYÊN", key)
            else:
                conflicts.append(key)
                print("CẦN HỢP NHẤT", key)
        else:
            writes[path] = body
            print("DỰ KIẾN THÊM", key)
    require(not conflicts, "Có file trùng khác nội dung. Chưa ghi file nào. So sánh với templates/fastapi.json.")
    if not args.apply:
        print("Chỉ xem trước. Dùng --apply sau khi chốt phạm vi và chọn FastAPI.")
        return 0
    for path, body in writes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(body)
    print(f"Đã tạo {len(writes)} file. Chưa cài hoặc chạy. Xem BOOTSTRAP.md.")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Vibecoding Starter")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, fn, help_text in [
        ("intake", intake, "Đọc SPEC và những câu hỏi chưa chốt"),
        ("check", check, "Kiểm tra bộ khung"), ("status", status, "Xem trạng thái"),
        ("verify", verify, "Chạy lệnh ứng dụng đã cấu hình và tin cậy"),
    ]:
        commands.add_parser(name, help=help_text).set_defaults(run=fn)
    proof.commands(commands.add_parser("proof", help="Ghi và đối chiếu biên nhận kiểm thử trên Git"))
    skill_manager.commands(commands.add_parser("skills", help="Quản lý và chọn skill theo dự án"))
    p = commands.add_parser("scaffold", help="Xem trước hoặc tạo khung ứng dụng từ mẫu")
    p.add_argument("--profile", choices=("fastapi",), required=True)
    p.add_argument("--docker", action="store_true")
    p.add_argument("--apply", action="store_true")
    p.set_defaults(run=scaffold)
    p = commands.add_parser("task", help="Mở task mới")
    p.add_argument("id")
    p.add_argument("title")
    p.add_argument("--risk", choices=("low", "medium", "high"), required=True)
    p.set_defaults(run=task)
    p = commands.add_parser("init", help="Tạo bản riêng từ bộ khung sạch")
    p.add_argument("path")
    p.add_argument("--mode", choices=("new", "existing"), default="new")
    p.add_argument("--name")
    p.add_argument("--stack")
    p.add_argument("--apply", action="store_true")
    p.set_defaults(run=init)
    args = parser.parse_args()
    try:
        return args.run(args)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"Chưa đạt: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    if os.name == "nt" and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
