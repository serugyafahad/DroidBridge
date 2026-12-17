import os, unittest
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PySide6.QtWidgets import QApplication
from history_ui import HistoryView
class HistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])
    def test_details_on_explicit_activation_only(self):
        w=HistoryView()
        w.set_records([dict(subject='test.apk',status='Success',operation='Install',detail='Success',device='test')])
        self.assertTrue(w.detail.isHidden())
        w.list.setCurrentRow(0)
        self.assertTrue(w.detail.isHidden())
        w.list.itemClicked.emit(w.list.item(0))
        self.assertFalse(w.detail.isHidden())
        self.assertIn('Success',w.detail.toPlainText())
        w.render()
        self.assertTrue(w.detail.isHidden())
        w.close()
