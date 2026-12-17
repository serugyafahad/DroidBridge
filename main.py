import sys, tempfile, pathlib
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (QApplication,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QListWidget,QListWidgetItem,QPlainTextEdit,QFileDialog,QMessageBox)
import core

class Worker(QThread):
    done=Signal(object); failed=Signal(str)
    def __init__(self,fn): super().__init__(); self.fn=fn
    def run(self):
        try: self.done.emit(self.fn())
        except Exception as e: self.failed.emit(str(e))

class Window(QWidget):
    def __init__(self):
        super().__init__(); self.setWindowTitle('DroidBridge  |  Android Package Manager'); self.resize(850,650); self.setAcceptDrops(True)
        self.temp=None; self.worker=None
        l=QVBoxLayout(self); l.setContentsMargins(24,24,24,24); l.setSpacing(12)
        title=QLabel('DroidBridge'); title.setStyleSheet('font-size:30px;font-weight:700'); l.addWidget(title)
        l.addWidget(QLabel('Android package manager  /  Stage 01'))
        row=QHBoxLayout(); self.device=QComboBox(); row.addWidget(self.device,1); self.refresh=QPushButton('Refresh devices'); row.addWidget(self.refresh); l.addLayout(row)
        self.info=QLabel('Connect an authorized Android device.'); l.addWidget(self.info)
        self.open=QPushButton('Choose APK / XAPK / APKS  •  or drop file here'); l.addWidget(self.open)
        self.name=QLabel('No package selected'); l.addWidget(self.name)
        l.addWidget(QLabel('APK components — select only compatible splits for your device.'))
        self.parts=QListWidget(); l.addWidget(self.parts,1)
        self.go=QPushButton('Install selected APKs'); l.addWidget(self.go)
        self.log=QPlainTextEdit(); self.log.setReadOnly(True); self.log.setPlaceholderText('ADB output and diagnostics'); l.addWidget(self.log,1)
        self.refresh.clicked.connect(self.scan); self.open.clicked.connect(self.choose); self.go.clicked.connect(self.install); self.device.currentIndexChanged.connect(self.details)
        self.setStyleSheet('QWidget{font-family:Arial;font-size:13px} QPushButton{padding:9px 14px;border:1px solid #64748b;border-radius:6px} QPushButton:hover{border-color:#38bdf8} QListWidget,QPlainTextEdit,QComboBox{border:1px solid #64748b;border-radius:5px;padding:6px}')
        self.scan()
    def task(self,fn,callback):
        if self.worker and self.worker.isRunning(): return
        for w in (self.open,self.refresh,self.go,self.device): w.setEnabled(False)
        self.worker=Worker(fn); self.worker.done.connect(callback); self.worker.failed.connect(lambda e:self.log.appendPlainText('ERROR: '+e)); self.worker.finished.connect(self.ready); self.worker.start()
    def ready(self):
        for w in (self.open,self.refresh,self.go,self.device): w.setEnabled(True)
    def scan(self): self.task(core.devices,self.show_devices)
    def show_devices(self,rows):
        self.device.blockSignals(True); self.device.clear()
        for serial,state in rows: self.device.addItem(f'{serial} — {state}',serial if state=='device' else None)
        self.device.blockSignals(False); self.info.setText('Select Refresh device details after connecting.' if rows else 'No devices detected. Enable USB debugging.')
        if rows and self.device.currentData():
            serial=self.device.currentData(); self.log.appendPlainText('Authorized device: '+serial)
    def details(self):
        serial=self.device.currentData()
        if serial: self.info.setText('Selected device: '+serial)
    def choose(self):
        path,_=QFileDialog.getOpenFileName(self,'Choose package','','Android packages (*.apk *.xapk *.apks)')
        if path: self.load(path)
    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
    def dropEvent(self,e):
        if self.worker and self.worker.isRunning(): return
        urls=e.mimeData().urls()
        if urls and urls[0].isLocalFile(): self.load(urls[0].toLocalFile())
    def load(self,path):
        self.parts.clear(); self.name.setText(pathlib.Path(path).name)
        if self.temp: self.temp.cleanup()
        self.temp=tempfile.TemporaryDirectory(prefix='DroidBridge-')
        self.task(lambda:core.extract(path,self.temp.name),self.show_parts)
    def show_parts(self,paths):
        for p in paths:
            i=QListWidgetItem(f'{p.name}  |  {p.stat().st_size/1048576:.2f} MiB'); i.setData(Qt.ItemDataRole.UserRole,str(p)); i.setFlags(i.flags()|Qt.ItemFlag.ItemIsUserCheckable); i.setCheckState(Qt.CheckState.Checked if len(paths)==1 else Qt.CheckState.Unchecked); self.parts.addItem(i)
        self.log.appendPlainText(f'Loaded {len(paths)} APK component(s). For split archives, check the base and compatible splits manually.')
    def install(self):
        serial=self.device.currentData()
        if not serial: QMessageBox.warning(self,'Device','Connect and authorize an Android device first.'); return
        paths=[pathlib.Path(self.parts.item(i).data(Qt.ItemDataRole.UserRole)) for i in range(self.parts.count()) if self.parts.item(i).checkState()==Qt.CheckState.Checked]
        if not paths: QMessageBox.warning(self,'Package','Select APK components first.'); return
        if QMessageBox.question(self,'Confirm installation',f'Install {len(paths)} APK(s) on {serial}? Only install trusted packages.')!=QMessageBox.StandardButton.Yes: return
        self.log.appendPlainText('Installing...'); self.task(lambda:core.install(serial,paths),self.log.appendPlainText)
    def closeEvent(self,e):
        if self.worker and self.worker.isRunning(): e.ignore(); return
        if self.temp: self.temp.cleanup()
        e.accept()
if __name__=='__main__':
    app=QApplication(sys.argv); w=Window(); w.show(); sys.exit(app.exec())
