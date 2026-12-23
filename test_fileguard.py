import tempfile
import unittest
from pathlib import Path
import zipfile
from fileguard import FileGuard

class FileGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.guard=FileGuard(self.root)
        (self.root/'a.txt').write_text('hello')
        (self.root/'b.txt').write_text('hello')
        (self.root/'c.png').write_bytes(b'123')
    def tearDown(self):
        self.guard.close(); self.temp.cleanup()
    def test_scan(self): self.assertEqual(len(self.guard.scan()),3)
    def test_duplicates(self): self.assertEqual(len(self.guard.duplicates()[0]),2)
    def test_storage(self): self.assertEqual(self.guard.analyze()[:2],(3,13))
    def test_search(self): self.assertEqual(len(self.guard.search(extension='txt')),2)
    def test_organize_undo(self):
        self.assertEqual(self.guard.organize(),3)
        self.assertTrue((self.root/'Documents/a.txt').exists())
        self.assertEqual(self.guard.undo(),3)
        self.assertEqual((self.root/'a.txt').read_text(),'hello')
    def test_collision(self):
        (self.root/'Documents').mkdir(); (self.root/'Documents/a.txt').write_text('original')
        self.guard.organize()
        self.assertEqual((self.root/'Documents/a.txt').read_text(),'original')
        self.assertTrue((self.root/'Documents/a_1.txt').exists())
    def test_backup(self):
        with zipfile.ZipFile(self.guard.backup()) as z: self.assertEqual(z.read('a.txt'),b'hello')
    def test_changed_file_undo(self):
        self.guard.organize(); (self.root/'Images/c.png').write_bytes(b'changed')
        with self.assertRaises(ValueError): self.guard.undo()

if __name__=='__main__': unittest.main()
