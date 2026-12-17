import sys, tempfile, pathlib, os
from PySide6.QtCore import Qt,QThread,Signal,QSettings
from PySide6.QtWidgets import (QApplication,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QListWidget,QListWidgetItem,QPlainTextEdit,QFileDialog,QMessageBox,QTabWidget,QLineEdit,QCheckBox,QInputDialog,QProgressBar)
import core, advanced, adb_runtime
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl

DATA=pathlib.Path(os.getenv('LOCALAPPDATA',str(pathlib.Path.home()/'.local/share')))/'DroidBridge'
HISTORY=DATA/'history.jsonl'

class Worker(QThread):
    done=Signal(object); failed=Signal(str)
    def __init__(self,fn,parent=None): super().__init__(parent); self.fn=fn
    def run(self):
        try: self.done.emit(self.fn())
        except Exception as e: self.failed.emit(str(e))

class Window(QWidget):
    def __init__(self):
        super().__init__(); self.setWindowTitle('DroidBridge | Android Package Manager'); self.resize(1040,760); self.setAcceptDrops(True)
        self.temp=None; self.worker=None; self.paths=[]; self.info={}; self.all_apps=[]; self.settings=QSettings('DroidBridge','DroidBridge')
        self.root=QVBoxLayout(self); self.root.setContentsMargins(24,20,24,20); self.root.setSpacing(12)
        header=QHBoxLayout(); title=QLabel('DroidBridge'); title.setStyleSheet('font-size:30px;font-weight:700'); header.addWidget(title); header.addStretch()
        self.theme=QComboBox(); self.theme.addItems(['System','Light','Dark']); header.addWidget(self.theme); self.root.addLayout(header)
        self.root.addWidget(QLabel('ANDROID PACKAGE MANAGER   /   0.2.2'))
        row=QHBoxLayout(); self.device=QComboBox(); row.addWidget(self.device,1); self.button(row,'Refresh devices',self.scan); self.root.addLayout(row)
        self.details=QLabel('Connect an authorized device.'); self.details.setWordWrap(True); self.root.addWidget(self.details)
        self.tabs=QTabWidget(); self.root.addWidget(self.tabs,1)
        p=self.page('Installer'); self.name=QLabel('Drop an APK, XAPK or APKS file here'); p.addWidget(self.name)
        row=QHBoxLayout(); self.button(row,'Choose package',self.choose); self.button(row,'Recommend splits',self.suggest); p.addLayout(row)
        p.addWidget(QLabel('Review the base APK and compatible configuration splits before installing.'))
        self.parts=QListWidget(); p.addWidget(self.parts,1); self.button(p,'Install selected APKs',self.install)
        p=self.page('Applications'); row=QHBoxLayout(); self.search=QLineEdit(); self.search.setPlaceholderText('Filter package names'); row.addWidget(self.search,1); self.system=QCheckBox('Include system apps'); row.addWidget(self.system); self.button(row,'Refresh apps',self.load_apps); p.addLayout(row)
        self.apps=QListWidget(); p.addWidget(self.apps,1); row=QHBoxLayout(); self.button(row,'Details',self.app_details); self.button(row,'Backup APKs',self.backup); self.button(row,'Uninstall',self.remove); p.addLayout(row)
        p=self.page('Wireless'); p.addWidget(QLabel('Android 11+: enable Wireless debugging. Pair using the pairing endpoint and code, then connect using the separate debugging endpoint.'))
        self.pair_address=QLineEdit(); self.pair_address.setPlaceholderText('Pairing IP:port'); p.addWidget(self.pair_address); self.code=QLineEdit(); self.code.setPlaceholderText('Six-digit pairing code'); self.code.setEchoMode(QLineEdit.EchoMode.Password); p.addWidget(self.code); self.button(p,'Pair device',self.pair)
        self.address=QLineEdit(); self.address.setPlaceholderText('Debugging IP:port'); p.addWidget(self.address); row=QHBoxLayout(); self.button(row,'Connect',self.connect); self.button(row,'Disconnect',self.disconnect); p.addLayout(row); p.addStretch()
        p=self.page('History'); self.history_view=QPlainTextEdit(); self.history_view.setReadOnly(True); p.addWidget(self.history_view); row=QHBoxLayout(); self.button(row,'Refresh history',self.load_history); self.button(row,'Export history',self.export_history); p.addLayout(row)
        p=self.page('ADB Setup'); self.adb_status=QLabel(); self.adb_status.setWordWrap(True); p.addWidget(self.adb_status)
        p.addWidget(QLabel('Use existing ADB or import the official Windows Platform Tools ZIP. No PATH changes or administrator access required.'))
        self.button(p,'Open official download and license',lambda:QDesktopServices.openUrl(QUrl('https://developer.android.com/tools/releases/platform-tools')))
        self.button(p,'Import downloaded Platform Tools ZIP',self.import_adb); self.button(p,'Check ADB version',self.check_adb); p.addStretch()
        self.progress=QProgressBar(); self.progress.setRange(0,0); self.progress.hide(); self.root.addWidget(self.progress)
        self.log=QPlainTextEdit(); self.log.setReadOnly(True); self.log.setMaximumHeight(145); self.log.setPlaceholderText('Diagnostics'); self.root.addWidget(self.log)
        self.status=QLabel('Ready'); self.root.addWidget(self.status)
        self.device.currentIndexChanged.connect(self.device_changed); self.search.textChanged.connect(self.filter_apps); self.theme.currentTextChanged.connect(self.apply_theme)
        self.theme.setCurrentText(self.settings.value('theme','System')); self.apply_theme(self.theme.currentText()); self.load_history(); self.adb_status_refresh(); self.scan() if adb_runtime.locate()[0] else self.tabs.setCurrentIndex(self.tabs.count()-1)
    def page(self,name):
        w=QWidget(); l=QVBoxLayout(w); l.setContentsMargins(14,14,14,14); self.tabs.addTab(w,name); return l
    def button(self,layout,text,fn):
        b=QPushButton(text); b.clicked.connect(fn); layout.addWidget(b); return b
    def apply_theme(self,mode):
        self.settings.setValue('theme',mode)
        base='QWidget{font-family:Arial;font-size:13px} QPushButton{padding:8px 12px;border:1px solid #708399;border-radius:6px} QPushButton:hover{border-color:#38bdf8} QLineEdit,QComboBox,QListWidget,QPlainTextEdit{padding:5px;border:1px solid #708399;border-radius:5px} QTabBar::tab{padding:9px 16px} QPushButton:disabled{color:#8793a0}'
        if mode=='Dark': base+='QWidget{background:#101827;color:#e2e8f0} QLineEdit,QListWidget,QPlainTextEdit,QComboBox{background:#182438} QPushButton{background:#24354a} QTabBar::tab:selected{background:#244764}'
        if mode=='Light': base+='QWidget{background:#f5f8fc;color:#182438} QLineEdit,QListWidget,QPlainTextEdit,QComboBox{background:white} QPushButton{background:#e6f2fc} QTabBar::tab:selected{background:#dbeafe}'
        self.setStyleSheet(base)
    def task(self,fn,callback=None,label='Working',audit=None):
        if self.worker and self.worker.isRunning(): return
        self.tabs.setEnabled(False); self.device.setEnabled(False); self.progress.show(); self.status.setText(label)
        def job():
            try:
                result=fn()
            except Exception as e:
                if audit:
                    try: advanced.record(HISTORY,*audit,'Failed',str(e))
                    except OSError: pass
                raise
            if audit:
                try: advanced.record(HISTORY,*audit,'Success',result)
                except OSError as e: return (result,'History write failed: '+str(e))
            return (result,'')
        self.worker=Worker(job,self)
        def done(pair):
            result,warning=pair
            if warning: self.log.appendPlainText(warning)
            if callback: callback(result)
            if audit: self.load_history()
        self.worker.done.connect(done); self.worker.failed.connect(self.failure); self.worker.finished.connect(self.ready); self.worker.start()
    def failure(self,e):
        self.log.appendPlainText('ERROR: '+e); self.status.setText('Failed — see diagnostics'); self.load_history(); QMessageBox.warning(self,'Operation failed',e)
    def ready(self):
        self.tabs.setEnabled(True); self.device.setEnabled(True); self.progress.hide()
        if not self.status.text().startswith('Failed'): self.status.setText('Ready')
        self.worker.deleteLater(); self.worker=None
    def serial(self): return self.device.currentData()
    def require(self):
        s=self.serial()
        if not s: QMessageBox.warning(self,'Device','Connect and authorize a device first.')
        return s
    def adb_status_refresh(self):
        path,source=adb_runtime.locate(); self.adb_status.setText(f'{source}: {path or "Import Platform Tools to get started."}')
    def import_adb(self):
        path,_=QFileDialog.getOpenFileName(self,'Select official Windows Platform Tools ZIP','','ZIP archives (*.zip)')
        if not path: return
        if QMessageBox.question(self,'Trust and license','Import only a ZIP obtained from Google after reviewing its license. The included adb.exe will be executed to verify the version. Continue?')!=QMessageBox.StandardButton.Yes: return
        def done(result):
            self.log.appendPlainText('Platform Tools imported: '+result); self.adb_status_refresh()
            self.status.setText('Imported — refresh devices')
        self.task(lambda:adb_runtime.import_tools(path),done,'Importing Platform Tools')
    def check_adb(self):
        self.adb_status_refresh(); self.task(lambda:core.adb('version'),self.log.appendPlainText,'Checking ADB')
    def scan(self):
        def work():
            rows=core.devices(); data={}
            for serial,state in rows:
                if state=='device':
                    try: data[serial]=advanced.device_info(serial)
                    except Exception: data[serial]={}
            return rows,data
        self.task(work,self.show_devices,'Detecting devices')
    def show_devices(self,result):
        rows,self.info=result; previous=self.serial(); self.device.blockSignals(True); self.device.clear()
        for serial,state in rows: self.device.addItem(f'{serial} — {state}',serial if state=='device' else None)
        idx=self.device.findData(previous) if previous else -1
        if idx>=0: self.device.setCurrentIndex(idx)
        self.device.blockSignals(False); self.device_changed()
    def device_changed(self):
        s=self.serial(); d=self.info.get(s,{})
        self.details.setText(f"{d.get('model','Unknown model')} | Android {d.get('android','?')} | DPI {d.get('dpi','?')} | {', '.join(d.get('abis',[]))}" if s else 'No authorized device selected.')
        self.all_apps=[]; self.apps.clear()
        if self.paths: self.suggest()
    def choose(self):
        p,_=QFileDialog.getOpenFileName(self,'Choose package','','Android packages (*.apk *.xapk *.apks)')
        if p: self.load(p)
    def dragEnterEvent(self,e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
    def dropEvent(self,e):
        if self.worker and self.worker.isRunning(): return
        urls=e.mimeData().urls()
        if urls and urls[0].isLocalFile(): self.tabs.setCurrentIndex(0); self.load(urls[0].toLocalFile())
    def load(self,path):
        self.paths=[]; self.parts.clear(); self.name.setText(pathlib.Path(path).name)
        if self.temp: self.temp.cleanup()
        self.temp=tempfile.TemporaryDirectory(prefix='DroidBridge-')
        self.task(lambda:core.extract(path,self.temp.name),self.show_parts,'Inspecting archive')
    def show_parts(self,paths):
        self.paths=paths
        for p in paths:
            i=QListWidgetItem(f'{p.name}  |  {p.stat().st_size/1048576:.2f} MiB'); i.setFlags(i.flags()|Qt.ItemFlag.ItemIsUserCheckable); i.setCheckState(Qt.CheckState.Unchecked); self.parts.addItem(i)
        self.suggest()
    def suggest(self):
        selected,notes=advanced.recommend(self.paths,self.info.get(self.serial(),{}))
        for n,p in enumerate(self.paths): self.parts.item(n).setCheckState(Qt.CheckState.Checked if p in selected else Qt.CheckState.Unchecked)
        if self.paths: self.log.appendPlainText('\n'.join(notes))
    def install(self):
        s=self.require()
        if not s: return
        paths=[p for n,p in enumerate(self.paths) if self.parts.item(n).checkState()==Qt.CheckState.Checked]
        if not paths: QMessageBox.warning(self,'Package','Select APK components first.'); return
        if QMessageBox.question(self,'Confirm installation',f'Install {len(paths)} APK(s) on {s}? Only install trusted packages.')!=QMessageBox.StandardButton.Yes: return
        self.task(lambda:core.install(s,paths),self.log.appendPlainText,'Installing APKs',('Install',s,self.name.text()))
    def load_apps(self):
        s=self.require()
        if s:
            system=self.system.isChecked(); self.task(lambda:advanced.apps(s,system),self.show_apps,'Loading applications')
    def show_apps(self,apps): self.all_apps=apps; self.filter_apps()
    def filter_apps(self):
        q=self.search.text().lower(); self.apps.clear(); self.apps.addItems([p for p in self.all_apps if q in p.lower()])
    def chosen(self):
        i=self.apps.currentItem()
        if not i: QMessageBox.warning(self,'Application','Select an application first.')
        return i.text() if i else None
    def app_details(self):
        s=self.require(); p=self.chosen() if s else None
        if p: self.task(lambda:advanced.app_info(s,p),lambda r:QMessageBox.information(self,p,r),'Reading package details')
    def backup(self):
        s=self.require(); p=self.chosen() if s else None
        if not p:return
        out,_=QFileDialog.getSaveFileName(self,'APK-only backup',p+'.apks','APK archive (*.apks)')
        if out:
            if not out.lower().endswith('.apks'): out+='.apks'
            self.task(lambda:advanced.backup(s,p,out),self.log.appendPlainText,'Backing up APKs',('Backup',s,p))
    def remove(self):
        s=self.require(); p=self.chosen() if s else None
        if not p:return
        if QMessageBox.question(self,'Uninstall application',f'Uninstall {p}? App data may be permanently deleted.')!=QMessageBox.StandardButton.Yes:return
        self.task(lambda:advanced.uninstall(s,p),lambda r:(self.log.appendPlainText(r),self.show_apps([x for x in self.all_apps if x!=p])),'Uninstalling',('Uninstall',s,p))
    def pair(self):
        a,c=self.pair_address.text(),self.code.text(); self.code.clear(); self.task(lambda:advanced.pair(a,c),self.log.appendPlainText,'Pairing')
    def connect(self):
        a=self.address.text(); self.task(lambda:advanced.connect(a),self.log.appendPlainText,'Connecting — refresh devices afterward')
    def disconnect(self):
        a=self.address.text(); self.task(lambda:core.adb('disconnect',advanced.endpoint(a)),self.log.appendPlainText,'Disconnecting — refresh devices afterward')
    def load_history(self):
        try: self.history_view.setPlainText('\n\n'.join(f"{x['time']} | {x['operation']} | {x['status']}\n{x['subject']} | {x['device']}\n{x['detail']}" for x in advanced.history(HISTORY)))
        except (OSError,KeyError) as e: self.log.appendPlainText(str(e))
    def export_history(self):
        out,_=QFileDialog.getSaveFileName(self,'Export history','DroidBridge-history.jsonl','JSON lines (*.jsonl)')
        if out:
            try: pathlib.Path(out).write_text(HISTORY.read_text(encoding='utf-8') if HISTORY.exists() else '',encoding='utf-8')
            except OSError as e: self.failure(str(e))
    def closeEvent(self,e):
        if self.worker and self.worker.isRunning(): e.ignore(); return
        if self.temp: self.temp.cleanup()
        e.accept()

if __name__=='__main__':
    if '--smoke-test' in sys.argv:
        from PySide6.QtCore import QTimer
        app=QApplication([sys.argv[0]])
        # Avoid device scans on CI; exercise actual widget initialization.
        Window.scan=lambda self: None
        w=Window(); w.show(); QTimer.singleShot(700,app.quit)
        sys.exit(app.exec())
    app=QApplication(sys.argv); w=Window(); w.show(); sys.exit(app.exec())
