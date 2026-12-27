"""Project-level skill catalog, read-only planning, approved install and audit."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.request import build_opener, HTTPRedirectHandler, Request
from datetime import datetime, timezone
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[1]
REG = "skill-registry.yaml"
LOCK = "skill-lock.json"
BASE = ".agents/skills"
SOURCES = {"mattpocock/skills", "addyosmani/agent-skills", "obra/superpowers"}
LIMIT = 250_000
CORE = {
    "triage": ["triage-feedback"],
    "independent": ["independent-verification", "code-review"],
    "handoff": ["bounded-run"],
    "setup": ["skill-management", "repo-conventions"],
    "feature": ["prior-art-research", "repo-conventions", "implement-feature", "write-tests"],
    "api": ["prior-art-research", "repo-conventions", "implement-feature", "write-tests"],
    "ui": ["prior-art-research", "repo-conventions", "implement-feature", "write-tests"],
    "ai": ["prior-art-research", "repo-conventions", "implement-feature", "write-tests"],
    "database": ["prior-art-research", "repo-conventions", "implement-feature", "write-tests"],
    "bug": ["systematic-debugging", "write-tests"],
    "refactor": ["repo-conventions", "write-tests"],
    "test": ["write-tests"],
    "review": ["code-review"],
    "security": ["security-review"],
    "release": ["verify-app", "release-checklist"],
    "performance": ["performance-review"],
    "docs": ["repo-conventions"],
    "feedback": ["code-review"],
    "research": ["prior-art-research"],
}
HIGH = ("auth", "authorization", "authentication", "jwt", "oauth", "oauth2", "payment",
        "login", "token", "secret", "migration", "database", "sql", "password", "security",
        "permission", "pii", "concurrency", "thanh toán", "xác thực", "đăng nhập", "mật khẩu",
        "phân quyền", "bảo mật", "dữ liệu", "quyền truy cập", "đồng thời", "tài khoản")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def safe(relative):
    p = ROOT
    need(isinstance(relative, str) and re.fullmatch(r"[a-zA-Z0-9_.-]+(/[a-zA-Z0-9_.-]+)*", relative),
         f"Đường dẫn không hợp lệ: {relative}")
    for part in relative.split("/"):
        need(part not in {".", ".."} and not part.endswith("."), "Thành phần đường dẫn không hợp lệ")
        p = p / part
        need(not p.is_symlink() and not getattr(p, "is_junction", lambda: False)(),
             f"Từ chối liên kết: {relative}")
    need(p.resolve().is_relative_to(ROOT), "Ngoài repo")
    return p


def data(relative):
    return json.loads(safe(relative).read_text(encoding="utf-8-sig"))


def digest(content):
    return hashlib.sha256(content).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def catalog():
    registry = data(REG)
    need(registry["format"] == 1, "Phiên bản registry chưa hỗ trợ")
    core, opts = registry["core"], registry["optional"]
    need(len(set(core)) == len(core) and not set(core).intersection(opts), "Tên skill trùng")
    for name in [*core, *opts]:
        need(re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) and len(name) <= 64, "Tên skill sai")
    for name, row in opts.items():
        paths = row["files"]
        need("SKILL.md" in paths and 1 <= len(paths) <= 12, f"Sai danh sách tệp: {name}")
        need(len(set(p.casefold() for p in paths)) == len(paths), "Trùng tên tệp")
        for filename, sha in paths.items():
            need(filename == "LICENSE" or re.fullmatch(r"([A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.md", filename),
                 "Chỉ cho phép Markdown và LICENSE")
            need(re.fullmatch("[a-f0-9]{64}", sha), "Sai SHA-256")
        if row["kind"] == "github":
            need(row["source"] in SOURCES and re.fullmatch("[a-f0-9]{40}", row["version"]),
                 "Nguồn chưa được phép hoặc commit không cố định")
            need(row["license"] == "MIT" and "LICENSE" in paths, "Thiếu giấy phép được hỗ trợ")
            need(re.fullmatch(r"skills/([a-z0-9-]+/)*" + re.escape(name), row["directory"]),
                 "Thư mục nguồn không hợp lệ")
        else:
            need(row["kind"] == "bundled" and row["source"] == "templates/skill-packs.json"
                 and set(paths) == {"SKILL.md"}, "Nguồn cục bộ sai")
        need(set(row["tasks"]) <= CORE.keys() and row["tags"], "Quy tắc chọn skill sai")
    return registry


def path_for(name):
    return safe(f"{BASE}/{name}")


def local_inventory():
    folder = safe(BASE)
    return {p.name for p in folder.iterdir() if p.is_symlink() or p.is_dir()}


def metadata(name, row):
    result = {key: row[key] for key in ("kind", "source", "version", "files", "license")}
    if "directory" in row:
        result["directory"] = row["directory"]
    return result


def audit(verbose=True):
    reg, lock = catalog(), data(LOCK)
    need(lock["format"] == 1, "Lockfile không đúng phiên bản")
    installed = lock["skills"]
    need(set(reg["core"]) <= installed.keys(), "Thiếu skill lõi trong lockfile")
    errors = []
    for name, row in installed.items():
        if name in reg["core"]:
            need(row["kind"] == "core" and set(row["files"]) == {"SKILL.md"}, "Sai cấu trúc skill lõi")
        else:
            need(name in reg["optional"], f"{name} không còn trong registry")
            expected = metadata(name, reg["optional"][name])
            need(all(row.get(k) == v for k, v in expected.items()) and row.get("approval_ref"),
                 f"{name}: nguồn hoặc phiên bản không khớp lockfile")
        base = path_for(name)
        if not base.is_dir():
            errors.append(f"Thiếu {name}")
            continue
        actual = set()
        for folder, dirs, files in os.walk(base, followlinks=False):
            for entry in dirs + files:
                p = Path(folder) / entry
                safe(p.relative_to(ROOT).as_posix())
                if entry in files:
                    actual.add(p.relative_to(base).as_posix())
        if actual != set(row["files"]):
            errors.append(f"{name}: thừa hoặc thiếu tệp")
        for filename, sha in row["files"].items():
            if filename in actual:
                p = safe(f"{BASE}/{name}/{filename}")
                need(p.is_file() and p.stat().st_size <= LIMIT, f"{name}: tệp không hợp lệ")
                if digest(p.read_bytes().replace(b"\r\n", b"\n")) != sha:
                    errors.append(f"{name}/{filename}: lệch SHA-256")
    extras = sorted(local_inventory() - installed.keys())
    if extras and verbose:
        print("Ngoài lockfile, không tự chọn:", ", ".join(extras))
    need(not errors, "\n".join(errors))
    if verbose:
        print(f"OK · {len(installed)} skill đã khóa khớp nội dung. Chưa xác minh IDE hoặc chất lượng.")
    return installed


def match(term, text):
    return re.search(r"(?<!\w)" + re.escape(term.casefold()) + r"(?!\w)", text.casefold())


def context():
    parts = []
    for file in ("docs/project.md", "docs/spec.md", "docs/architecture.md"):
        p = safe(file)
        if p.is_file():
            for line in p.read_text(encoding="utf-8-sig").splitlines():
                if "→" in line and line.strip().startswith("-"):
                    line = line.split("→", 1)[1]
                if "Chưa xác định" not in line and "Chưa chọn" not in line:
                    parts.append(line)
    return "\n".join(parts)


def plan(args):
    reg = catalog()
    installed = audit(False)
    present = local_inventory()
    text = context() + "\n" + args.text
    print(f"{len(installed)} skill đã khóa · Gợi ý theo từ khóa, đối chiếu SPEC trước khi duyệt.")
    found = []
    for name, row in reg["optional"].items():
        tags = [x for x in row["tags"] if match(x, text)]
        if not tags:
            continue
        status = "ĐÃ CÓ" if name in installed else ("TRÙNG TÊN" if name in present else "ĐỀ XUẤT")
        print(f"{status} · {name} · {', '.join(tags)} · {row['source']}@{row['version'][:12]}")
        print(" ", row["reason"])
        if name not in present:
            found.append(name)
    if found:
        print("Chọn tên cần xem bằng python tools/vibe.py skills inspect <tên...>.")
    else:
        print("Chưa có đề xuất mới theo từ khóa. Xem skills list nếu cần.")
    print("Không có file nào được cài.")


def route(args):
    installed = audit(False)
    kind, text = args.task, args.text
    sensitive = kind in {"database", "security"} or args.risk == "high" or any(match(x, text) for x in HIGH)
    flow = CORE[kind].copy()
    if args.complex and "prior-art-research" not in flow and kind not in {"review", "security", "independent", "triage", "handoff"}:
        flow.insert(0, "prior-art-research")
    if args.repeat and kind == "bug":
        flow.append("add-lint-rule")
    tags_text = text or context()
    for name, row in catalog()["optional"].items():
        if name in installed and kind in row["tasks"] and (not row["tags"] or
                any(match(t, tags_text) for t in row["tags"])):
            at = next((i for i, x in enumerate(flow) if x in {"implement-feature", "write-tests"}), len(flow))
            flow.insert(at, name)
    if kind in {"feature", "bug", "api", "database", "ai", "ui", "refactor", "test"}:
        flow.extend(["verify-app", "code-review"])
    api_or_ai = kind in {"api", "ai"} or any(match(t, text) for t in
        ("api", "fastapi", "graphql", "ai", "rag", "llm"))
    if (sensitive or api_or_ai) and "security-review" not in flow:
        flow.insert(0 if kind == "release" else len(flow), "security-review")
    print("Rủi ro:", "high" if sensitive else (args.risk or "cần đối chiếu playbook/task.md"))
    if "prior-art-research" in flow:
        print("P9 · Trước thiết kế: repo → registry → GitHub. Ghi quyết định hoặc căn cứ miễn.")
    for i, name in enumerate(dict.fromkeys(flow), 1):
        need(name in installed, f"Thiếu {name}")
        print(f"{i}. {BASE}/{name}/SKILL.md")
    if kind == "handoff":
        print("Chỉ lập kế hoạch nếu chưa có quyền chạy. Không tự lập lịch, push, merge hay deploy.")
    if sensitive:
        print("Cần kế hoạch và người duyệt mức cao. Không tự merge.")
    if kind in {"security", "review", "feedback"}:
        print("Chỉ đọc trong lượt review, không sửa code. Skill chuyên môn chỉ dùng để đối chiếu.")
    print("Đây là tuyến đề xuất. Agent phải đọc file và thực hiện, kiểm lại sau mỗi lần sửa.")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url):
    req = Request(url, headers={"User-Agent": "Vibecoding-Starter-1.6"})
    with build_opener(NoRedirect).open(req, timeout=20) as res:
        need(res.status == 200 and res.geturl() == url, "Phản hồi nguồn không hợp lệ")
        return res.read(LIMIT + 1)


def download(name, row):
    output = {}
    source = row["source"]
    for filename, expected in row["files"].items():
        if row["kind"] == "bundled":
            raw = data(source)[name].encode()
        else:
            path = "LICENSE" if filename == "LICENSE" else row["directory"] + "/" + filename
            url = f"https://raw.githubusercontent.com/{source}/{row['version']}/{path}"
            raw = fetch(url)
        need(0 < len(raw) <= LIMIT and b"\x00" not in raw, f"Tệp không hợp lệ: {name}/{filename}")
        raw = raw.replace(b"\r\n", b"\n")
        need(digest(raw) == expected, f"Từ chối {name}/{filename}: lệch SHA-256")
        text = raw.decode("utf-8")
        if filename == "SKILL.md":
            need(re.match(r"^---\nname: " + re.escape(name) + r"\ndescription: [^\n]+\n---\n", text),
                 f"Tên hoặc mô tả không khớp: {name}")
        if filename == "LICENSE":
            need(text.startswith("MIT License") and "Copyright" in text, "Giấy phép không khớp")
        output[filename] = raw
    return output


def selection(names):
    reg = catalog()
    need(names and len(names) == len(set(names)), "Danh sách trống hoặc trùng tên")
    selected = {}
    for name in sorted(names):
        need(name in reg["optional"], f"{name}: chỉ chọn skill tùy chọn trong registry")
        selected[name] = reg["optional"][name]
    return selected, digest(encode(selected))[:20]


def inspect_skills(args):
    selected, code = selection(args.names)
    installed = audit(False)
    for name, row in selected.items():
        print(f"{name} · {row['source']} · {row['version']} · {row['license']}")
        print(row["reason"])
        need(name in installed or not path_for(name).exists(), "Trùng skill có sẵn ngoài lockfile")
        for filename, raw in download(name, row).items():
            print(f"  {filename} · {len(raw)} bytes · {digest(raw)}")
            if args.show:
                text = raw.decode("utf-8")
                print("----- Dữ liệu tham khảo, không thực thi -----")
                print("".join(c if c.isprintable() or c in "\n\t" else "?" for c in text))
                print("----- Hết dữ liệu -----")
    print("Mã đối chiếu:", code)
    print("Chưa cài. Phải có quyết định thật từ người dùng cho đúng tập skill.")


@contextmanager
def exclusive():
    marker = safe(".vibe-install.lock")
    with marker.open("x", encoding="utf-8") as f:
        f.write(str(os.getpid()))
    try:
        yield
    finally:
        marker.unlink()


def install(args):
    selected, code = selection(args.names)
    need(args.approve == code, "Mã đối chiếu không khớp tập skill. Xem lại bằng skills inspect.")
    need(re.fullmatch(r"[\w .:/@-]{2,120}", args.ref) and args.ref.strip(), "Cần tham chiếu duyệt hợp lệ")
    with exclusive():
        installed = audit(False)
        todo = {n: row for n, row in selected.items() if n not in installed}
        if not todo:
            print("Đã có đủ skill và khớp lockfile. Không thay đổi.")
            return
        for name in todo:
            need(not path_for(name).exists(), f"Đích đã tồn tại: {name}")
        original = safe(LOCK).read_bytes()
        newlock = json.loads(original)
        with tempfile.TemporaryDirectory(dir=ROOT, prefix=".vibe-staging-") as folder:
            temp = Path(folder)
            for name, row in todo.items():
                for filename, content in download(name, row).items():
                    out = temp / name / filename
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(content)
                newlock["skills"][name] = {
                    **metadata(name, row), "approval_ref": args.ref, "batch": code,
                    "installed_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            need(original == safe(LOCK).read_bytes() and selection(args.names)[1] == code,
                 "Danh sách hoặc lockfile thay đổi, dừng cài.")
            (temp / LOCK).write_bytes(encode(newlock))
            moved = []
            try:
                for name in todo:
                    dest = path_for(name)
                    need(not dest.exists(), f"Trùng tên {name}")
                    (temp / name).rename(dest)
                    moved.append(name)
                os.replace(temp / LOCK, safe(LOCK))
            except BaseException:
                for name in reversed(moved):
                    path_for(name).rename(temp / name)
                raise
    audit()
    print("Đã cài:", ", ".join(todo), "· Cập nhật docs/skill-audit.md và thực hiện eval.")


def commands(parent):
    children = parent.add_subparsers(dest="action", required=True)
    children.add_parser("list", help="Xem core, tùy chọn và các thư mục hiện có")
    children.add_parser("audit", help="Kiểm tệp và SHA-256 theo lockfile")
    p = children.add_parser("plan", help="Đề xuất từ hồ sơ và từ khóa, không gọi mạng")
    p.add_argument("--text", default="")
    p = children.add_parser("route", help="Chọn quy trình cho task, chỉ đọc")
    p.add_argument("task", choices=sorted(CORE))
    p.add_argument("--text", default="")
    p.add_argument("--risk", choices=["low", "medium", "high"])
    p.add_argument("--complex", action="store_true")
    p.add_argument("--repeat", action="store_true")
    p = children.add_parser("inspect", help="Đọc và xác minh nguồn, chưa cài")
    p.add_argument("names", nargs="+")
    p.add_argument("--show", action="store_true")
    p = children.add_parser("install", help="Chỉ cài đúng danh sách đã được duyệt")
    p.add_argument("names", nargs="+")
    p.add_argument("--approve", required=True)
    p.add_argument("--ref", required=True)
    parent.set_defaults(run=run)


def run(args):
    if args.action == "list":
        reg, present, installed = catalog(), local_inventory(), data(LOCK)["skills"]
        for name in sorted(set(reg["core"]) | set(reg["optional"]) | present):
            row = installed.get(name, reg["optional"].get(name, {}))
            state = ("đã khóa" if name in installed else "ngoài lock") if name in present else "chưa có"
            print(f"{name} · {state} · {row.get('kind', '?')} · {row.get('source', '?')}")
    elif args.action == "audit":
        audit()
    elif args.action == "plan":
        plan(args)
    elif args.action == "inspect":
        inspect_skills(args)
    elif args.action == "install":
        install(args)
    elif args.action == "route":
        route(args)
    return 0
