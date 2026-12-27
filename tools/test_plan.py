"""Unit tests use a temporary project. No changes to the user's repo."""
from pathlib import Path
import tempfile
import unittest
import sys
sys.dont_write_bytecode=True
import plan


class PlanTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)
        (self.root/'docs/tasks').mkdir(parents=True)
        self.rows=[]

    def row(self,key,priority='P1',state='Sẵn sàng',deps='—',reason='Q-005'):
        self.rows.append(f'| {key} | M1 | REQ-01 | Tìm trang | {priority} | Vừa | {deps} | {state} | {reason} |')
        t=(plan.ROOT/'templates/task.md').read_text(encoding='utf-8')
        t=t.replace('{{ID}}',key).replace('{{RISK}}','Vừa').replace('| Nháp |',f'| {state} |')
        t=t.replace('| Ưu tiên | […] |',f'| Ưu tiên | {priority} |')
        (self.root/f'docs/tasks/{key}.md').write_text(t,encoding='utf-8')

    def choose(self):
        d=(plan.ROOT/'docs/backlog.md').read_text(encoding='utf-8').split('## Cách điền')[0].rstrip()
        (self.root/'docs/backlog.md').write_text(d+'\n'+'\n'.join(self.rows),encoding='utf-8')
        return plan.suggest(*plan.read_plan(self.root))

    def test_empty(self):
        self.assertIsNone(self.choose())

    def test_draft(self):
        self.row('T-001',state='Nháp')
        self.assertIsNone(self.choose())

    def test_priority(self):
        self.row('T-001','P1')
        self.row('T-002','P0')
        self.assertEqual('T-002',self.choose())

    def test_resume(self):
        self.row('T-001','P2','Đang làm')
        self.row('T-002','P0')
        self.assertEqual('T-001',self.choose())

    def test_open_path(self):
        self.row('T-001')
        self.row('T-002')
        self.row('T-003',state='Bị chặn',deps='T-002')
        self.assertEqual('T-002',self.choose())

    def test_cycle(self):
        self.row('T-001',state='Nháp',deps='T-002')
        self.row('T-002',state='Nháp',deps='T-001')
        with self.assertRaisesRegex(ValueError,'vòng'):self.choose()

    def test_missing(self):
        self.row('T-001',deps='T-099')
        with self.assertRaisesRegex(ValueError,'thiếu phụ thuộc'):self.choose()

    def test_duplicate(self):
        self.row('T-001')
        self.row('T-001')
        with self.assertRaisesRegex(ValueError,'trùng'):self.choose()

    def test_waiting_review(self):
        self.row('T-001',state='Chờ duyệt')
        self.row('T-002',deps='T-001')
        with self.assertRaisesRegex(ValueError,'còn chờ'):self.choose()

    def test_done(self):
        self.row('T-001',state='Hoàn tất')
        self.row('T-002',deps='T-001')
        self.assertEqual('T-002',self.choose())

    def test_no_source(self):
        self.row('T-001',reason='—')
        with self.assertRaisesRegex(ValueError,'căn cứ'):self.choose()

    def test_stale(self):
        self.row('T-001')
        f=self.root/'docs/tasks/T-001.md'
        f.write_text(f.read_text(encoding='utf-8').replace('Sẵn sàng','Nháp'),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'Trạng thái'):self.choose()

if __name__=='__main__':
    unittest.main()
