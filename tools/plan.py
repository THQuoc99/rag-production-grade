"""Optional, read-only checks for the Vibecoding v1.6 Markdown backlog."""
from __future__ import annotations
import argparse
from collections import Counter
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
HEADER = ('ID', 'Mốc', 'Yêu cầu', 'Kết quả', 'Ưu tiên', 'Rủi ro', 'Phụ thuộc',
          'Trạng thái', 'Căn cứ hoặc điểm chặn')
STATES = {'Nháp', 'Sẵn sàng', 'Đang làm', 'Đang kiểm chứng', 'Chờ duyệt',
          'Hoàn tất', 'Bị chặn', 'Hoãn', 'Thay thế'}
ACTIVE = {'Sẵn sàng', 'Đang làm'}
ID = re.compile(r'[A-Z][A-Z0-9]{0,12}-[0-9]{1,8}')
EMPTY = {'', '—', '-', '[…]', '...', 'Chưa xác nhận'}


def cells(line):
    return tuple(x.strip() for x in line.strip().strip('|').split('|'))


def local(root, name):
    f = root / name
    if not f.resolve().is_relative_to(root.resolve()):
        raise ValueError(f'Đường dẫn ra ngoài repo: {name}')
    return f.read_text(encoding='utf-8-sig')


def read_plan(root):
    data = local(root, 'docs/backlog.md')
    matches = re.findall(r'^## Task[ \t]*\n(.*?)(?=^## |\Z)', data, re.M | re.S)
    if len(matches) != 1:
        raise ValueError('Cần một mục ## Task theo mẫu v1.6')
    lines = [s.strip() for s in matches[0].splitlines() if s.strip()]
    if (len(lines) < 2 or cells(lines[0]) != HEADER or len(cells(lines[1])) != len(HEADER)
            or any(not re.fullmatch(r':?-{3,}:?', c) for c in cells(lines[1]))):
        raise ValueError('Kiểm tra tiêu đề bảng backlog v1.6')
    seen, edges = {}, {}
    for line in lines[2:]:
        if len(cells(line)) != len(HEADER):
            raise ValueError('Một dòng backlog sai số cột')
        key, milestone, req, goal, priority, risk, deps, state, reason = cells(line)
        if not ID.fullmatch(key) or key in seen:
            raise ValueError(f'ID sai hoặc trùng: {key}')
        if priority not in {'P0','P1','P2'} or risk not in {'Thấp','Vừa','Cao'} or state not in STATES:
            raise ValueError(f'{key} sai ưu tiên, rủi ro hoặc trạng thái')
        if goal in EMPTY or (state != 'Nháp' and reason in EMPTY) or (state in ACTIVE and req in EMPTY):
            raise ValueError(f'{key} thiếu kết quả, yêu cầu hoặc căn cứ')
        links = [] if deps in ('—', '-') else [d.strip() for d in deps.split(',')]
        if len(links) != len(set(links)) or not all(ID.fullmatch(d) for d in links):
            raise ValueError(f'{key} có phụ thuộc trùng hoặc sai ID')
        ticket = local(root, f'docs/tasks/{key}.md')
        if not re.search(r'^# '+re.escape(key)+r'(?:\s|$)', ticket, re.M):
            raise ValueError(f'{key} không khớp tiêu đề phiếu')
        for label, value in [('Trạng thái',state), ('Mức rủi ro',risk),('Ưu tiên',priority)]:
            row = [cells(l) for l in ticket.splitlines() if l.strip().startswith('|') and cells(l)[0]==label]
            if row != [(label,value)]:
                raise ValueError(f'{key} không khớp trường {label} trên phiếu')
        seen[key] = (priority, state, goal)
        edges[key] = links
    for key, deps in edges.items():
        missing = set(deps) - set(seen)
        if missing:
            raise ValueError(f'{key} thiếu phụ thuộc {sorted(missing)}')
    try:
        tuple(TopologicalSorter(edges).static_order())
    except CycleError as e:
        raise ValueError('Phụ thuộc vòng: ' + ' → '.join(e.args[1])) from e
    for key, deps in edges.items():
        if seen[key][1] in ACTIVE | {'Đang kiểm chứng','Chờ duyệt','Hoàn tất'}:
            missing = [d for d in deps if seen[d][1] != 'Hoàn tất']
            if missing:
                raise ValueError(f'{key} còn chờ {", ".join(missing)}')
    return seen, edges


def suggest(seen, edges):
    counts = Counter(d for k,refs in edges.items()
                     if seen[k][1] in {'Nháp','Bị chặn'} for d in refs)
    eligible = [k for k in seen if seen[k][1] in ACTIVE]
    if not eligible:
        return None
    return min(eligible, key=lambda k: (seen[k][1]!='Đang làm', seen[k][0], -counts[k]))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('check','next'))
    opt = ap.parse_args()
    try:
        seen, edges = read_plan(ROOT)
    except (OSError,ValueError) as e:
        print('Cần đối chiếu:',e,file=sys.stderr)
        return 2
    print('Bảng hợp lệ về cấu trúc ·',len(seen),'task. Chưa xác minh quyền, AC hoặc bằng chứng.')
    if opt.action == 'next':
        key = suggest(seen, edges)
        if key is None:
            print('Chưa có ứng viên. Kiểm tra trạng thái, phụ thuộc và quyết định còn thiếu.')
        else:
            priority,state,goal=seen[key]
            print(f'Gợi ý {key} · {state} · {priority} · {goal}. Đối chiếu P23 trước khi làm.')
    return 0


if __name__ == '__main__':
    if sys.platform == 'win32':
        for stream in (sys.stdout,sys.stderr):
            if hasattr(stream,'reconfigure'):
                stream.reconfigure(encoding='utf-8')
    raise SystemExit(main())
