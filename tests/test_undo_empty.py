import tempfile
import unittest
from pathlib import Path
import folder_ops
from smart_rules import RuleViolation
from smart_service import SmartService


class UndoTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / '01_업무').mkdir()
        (self.root / '01_업무' / '회의록.txt').write_text('a', encoding='utf-8')
        self.s = SmartService()
        self.s.select(self.root)

    def test_move_then_undo(self):
        self.s.handle({'op': 'mkdir', 'name': '보관', 'number': 2})
        state = self.s.handle({'op': 'move', 'source': '01_업무/회의록.txt', 'target': '02_보관/회의록.txt'})
        self.assertEqual(state['undo']['to'], str(Path('01_업무/회의록.txt')))
        self.assertFalse((self.root / '01_업무' / '회의록.txt').exists())
        state = self.s.handle({'op': 'undo'})
        self.assertTrue((self.root / '01_업무' / '회의록.txt').exists())
        self.assertIsNone(state['undo'])
        with self.assertRaisesRegex(RuleViolation, '기록이 없어요'):
            self.s.handle({'op': 'undo'})

    def test_archive_undo_refuses_when_original_taken(self):
        self.s.handle({'op': 'archive', 'source': '01_업무/회의록.txt'})
        (self.root / '01_업무' / '회의록.txt').write_text('new', encoding='utf-8')
        with self.assertRaisesRegex(RuleViolation, '같은 이름'):
            self.s.handle({'op': 'undo'})
        self.assertTrue((self.root / '99_아카이브' / '회의록.txt').exists())


class EmptyFolderTests(unittest.TestCase):
    def test_find_and_recheck(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a' / 'b' / 'c').mkdir(parents=True)  # 통째로 빈 폴더 -> a만 표시
            (root / 'd' / 'e').mkdir(parents=True)
            (root / 'd' / 'file.txt').write_text('x')  # d는 파일이 있어 제외, e는 빈 폴더
            (root / 'f').mkdir()
            (root / 'f' / 'desktop.ini').write_text('x')  # 설정 파일만 있어도 제외
            self.assertEqual(folder_ops.find_empty(root), [root / 'a', root / 'd' / 'e'])
            self.assertTrue(folder_ops.still_empty(root, root / 'a'))
            (root / 'a' / 'b' / 'new.txt').write_text('x')
            self.assertFalse(folder_ops.still_empty(root, root / 'a'))
            with self.assertRaises(ValueError):
                folder_ops.still_empty(root, root)


class DriveRootTests(unittest.TestCase):
    def test_system_folders_blocked(self):
        from engine import safe, system_path

        self.assertTrue(system_path(Path('C:/Windows/System32/notepad.exe')))
        self.assertTrue(system_path(Path('D:/$RECYCLE.BIN/x')))
        self.assertTrue(system_path(Path('C:/Program Files (x86)')))
        self.assertFalse(system_path(Path('C:/Users/me/Downloads/a.zip')))
        self.assertFalse(system_path(Path('C:/')))
        self.assertFalse(safe(Path('C:/'), Path('C:/Windows/notepad.exe')))

    def test_app_data(self):
        from engine import app_data

        self.assertTrue(app_data(Path('C:/Users/me/AppData/Local/x')))
        self.assertFalse(app_data(Path('C:/Users/me/Documents/AppData')))
        self.assertFalse(app_data(Path('C:/AppData')))


if __name__ == '__main__':
    unittest.main()
