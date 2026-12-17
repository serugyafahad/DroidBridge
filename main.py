import sys, tempfile, pathlib, os
from PySide6.QtCore import Qt,QThread,Signal,QSettings
from PySide6.QtWidgets import (QApplication,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,QListWidget,QListWidgetItem,QPlainTextEdit,QFileDialog,QMessageBox,QTabWidget,QLineEdit,QCheckBox,QInputDialog,QProgressBar,QFrame,QSplitter,QToolButton,QStyle,QSizePolicy)
import core, advanced, adb_runtime
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl,QSize,QTimer
from PySide6.QtGui import QPalette,QIcon,QFont
import appearance, updater
import history_ui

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
        super().__init__(); self.setWindowTitle('DroidBridge | Android Package Manager'); self.resize(1100,680); self.setMinimumSize(780,500); self.setAcceptDrops(True)
        self.temp=None; self.worker=None; self.last_install=None; self.operation_success=False; self.paths=[]; self.info={}; self.all_apps=[]; self.settings=QSettings('DroidBridge','DroidBridge')
        self.root=QVBoxLayout(self); self.root.setContentsMargins(0,0,0,0); self.root.setSpacing(0)
        shell=QHBoxLayout(); shell.setContentsMargins(0,0,0,0); shell.setSpacing(0); self.root.addLayout(shell,1)
        self.rail=QFrame(); self.rail.setObjectName('rail'); self.rail.setFixedWidth(178); self.rail_layout=QVBoxLayout(self.rail); self.rail_layout.setContentsMargins(8,12,8,12); self.rail_layout.setSpacing(7); shell.addWidget(self.rail)
        brand=QLabel(); brand.setPixmap(appearance.brand_icon().pixmap(42,42)); brand.setAlignment(Qt.AlignmentFlag.AlignCenter); self.rail_layout.addWidget(brand)
        brand_name=QLabel('DroidBridge'); brand_name.setObjectName('brandName'); brand_name.setAlignment(Qt.AlignmentFlag.AlignCenter); self.rail_layout.addWidget(brand_name)
        body=QWidget(); shell.addWidget(body,1); self.root=QVBoxLayout(body); self.root.setContentsMargins(20,16,20,12); self.root.setSpacing(10)
        header=QHBoxLayout(); title=QLabel('DroidBridge'); title.setObjectName('mainTitle'); header.addWidget(title); header.addStretch()
        self.theme=QComboBox(); self.theme.addItems(['System','Light','Dark']); header.addWidget(self.theme); self.root.addLayout(header)
        self.root.addWidget(QLabel('Android package manager  ·  '+updater.VERSION))
        row=QHBoxLayout(); self.device=QComboBox(); row.addWidget(self.device,1); self.button(row,'Refresh devices',self.scan); self.root.addLayout(row)
        self.details=QLabel('Connect an authorized device.'); self.details.setWordWrap(True); self.root.addWidget(self.details)
        self.tabs=QTabWidget(); self.tabs.tabBar().hide(); self.root.addWidget(self.tabs,1); self.nav=[]
        p=self.page('Installer'); self.name=QLabel('Drop an APK, XAPK or APKS file here'); p.addWidget(self.name)
        row=QHBoxLayout(); self.button(row,'Choose package',self.choose); self.button(row,'Recommend splits',self.suggest); p.addLayout(row)
        p.addWidget(QLabel('Review the base APK and compatible configuration splits before installing.'))
        self.parts=QListWidget(); p.addWidget(self.parts,1); self.install_button=self.button(p,'Install selected APKs',self.install); self.install_button.setProperty('role','primary'); self.install_button.setEnabled(False)
        self.install_result=QLabel('Select a package to begin.'); self.install_result.setWordWrap(True); p.addWidget(self.install_result)
        self.parts.itemChanged.connect(self.sync_install_button)
        p=self.page('Applications'); split=QSplitter(Qt.Orientation.Horizontal); p.addWidget(split,1); left=QWidget(); split.addWidget(left); p=QVBoxLayout(left); p.setContentsMargins(0,0,12,0); row=QHBoxLayout(); self.search=QLineEdit(); self.search.setPlaceholderText('Filter package names'); row.addWidget(self.search,1); self.system=QCheckBox('Include system apps'); row.addWidget(self.system); self.button(row,'Refresh apps',self.load_apps); p.addLayout(row)
        self.apps=QListWidget(); self.apps.setSpacing(3); p.addWidget(self.apps,1); self.app_count=QLabel('No applications loaded'); p.addWidget(self.app_count)
        right=QFrame(); right.setObjectName('detailPanel'); split.addWidget(right); detail=QVBoxLayout(right); detail.setContentsMargins(20,20,20,20); detail.setSpacing(12)
        self.app_title=QLabel('Select an application'); self.app_title.setWordWrap(True); self.app_title.setObjectName('detailTitle'); detail.addWidget(self.app_title)
        self.app_summary=QLabel('Package information and actions appear here.'); self.app_summary.setWordWrap(True); detail.addWidget(self.app_summary)
        self.app_meta=QPlainTextEdit(); self.app_meta.setReadOnly(True); self.app_meta.setPlaceholderText('Select Details to retrieve version information'); detail.addWidget(self.app_meta,1)
        row=QHBoxLayout(); self.button(row,'Details',self.app_details); self.button(row,'Backup APKs',self.backup); detail.addLayout(row); danger=self.button(detail,'Uninstall',self.remove); danger.setObjectName('danger'); split.setSizes([570,350]); split.setChildrenCollapsible(False); self.apps.currentItemChanged.connect(self.app_selection)
        p=self.page('Wireless'); p.addWidget(QLabel('Android 11+: enable Wireless debugging. Pair using the pairing endpoint and code, then connect using the separate debugging endpoint.'))
        self.pair_address=QLineEdit(); self.pair_address.setPlaceholderText('Pairing IP:port'); p.addWidget(self.pair_address); self.code=QLineEdit(); self.code.setPlaceholderText('Six-digit pairing code'); self.code.setEchoMode(QLineEdit.EchoMode.Password); p.addWidget(self.code); self.button(p,'Pair device',self.pair)
        self.address=QLineEdit(); self.address.setPlaceholderText('Debugging IP:port'); p.addWidget(self.address); row=QHBoxLayout(); self.button(row,'Connect',self.connect); self.button(row,'Disconnect',self.disconnect); p.addLayout(row); p.addStretch()
        p=self.page('History'); self.history_view=history_ui.HistoryView(); p.addWidget(self.history_view,1); row=QHBoxLayout(); self.button(row,'Refresh history',self.load_history); self.button(row,'Export history',self.export_history); p.addLayout(row)
        p=self.page('ADB Setup'); self.adb_status=QLabel(); self.adb_status.setObjectName('infoCard'); self.adb_status.setWordWrap(True); p.addWidget(self.adb_status)
        p.addWidget(QLabel('Use existing ADB or import the official Windows Platform Tools ZIP. No PATH changes or administrator access required.'))
        actions=QHBoxLayout(); actions.setSpacing(10); p.addLayout(actions)
        self.button(actions,'Official download & license',lambda:QDesktopServices.openUrl(QUrl('https://developer.android.com/tools/releases/platform-tools')))
        self.button(actions,'Import Platform Tools ZIP',self.import_adb).setProperty('role','primary'); self.button(actions,'Check ADB version',self.check_adb); p.addStretch()
        p=self.page('Updates')
        self.update_status=QLabel('Installed version: '+updater.VERSION); self.update_status.setObjectName('infoCard'); self.update_status.setWordWrap(True); p.addWidget(self.update_status)
        self.update_info=None; self.update_button=self.button(p,'Check for updates',self.check_updates)
        self.install_update_button=self.button(p,'Download and install update',self.install_update); self.install_update_button.setProperty('role','primary'); self.install_update_button.setEnabled(False)
        self.button(p,'Open GitHub Releases',lambda:QDesktopServices.openUrl(QUrl('https://github.com/serugyafahad/DroidBridge/releases')))
        self.auto_updates=QCheckBox('Automatically check at startup'); self.auto_updates.setChecked(self.settings.value('auto_updates',False,type=bool)); self.auto_updates.toggled.connect(lambda v:self.settings.setValue('auto_updates',v)); p.addWidget(self.auto_updates)
        p.addWidget(QLabel('Only the executable is replaced. ADB files, backups and preferences are preserved.')); p.addStretch()
        self.progress=QProgressBar(); self.progress.setRange(0,0); self.progress.hide(); self.root.addWidget(self.progress)
        self.log=QPlainTextEdit(); self.log.setReadOnly(True); self.log.setMaximumHeight(145); self.log.setPlaceholderText('Diagnostics'); self.log.hide(); self.diag=QPushButton('Diagnostics  ▾'); self.diag.setCheckable(True); self.diag.toggled.connect(self.log.setVisible); self.root.addWidget(self.log)
        self.status=QLabel('Ready'); footer=QHBoxLayout(); footer.addWidget(self.status,1); footer.addWidget(self.diag); self.root.addLayout(footer)
        self.device.currentIndexChanged.connect(self.device_changed); self.search.textChanged.connect(self.filter_apps); self.theme.currentTextChanged.connect(self.apply_theme)
        self.rail_layout.addStretch(); self.tabs.currentChanged.connect(self.sync_nav); self.sync_nav(0); self.theme.setCurrentText(self.settings.value('theme','System')); self.apply_theme(self.theme.currentText()); self.load_history(); self.adb_status_refresh(); self.scan() if adb_runtime.locate()[0] else self.tabs.setCurrentIndex(4)
        if self.auto_updates.isChecked() and not any(a in sys.argv for a in ('--smoke-test','--update-integration-child')): QTimer.singleShot(1500,self.startup_update_check)
    def startup_update_check(self):
        if self.worker:
            QTimer.singleShot(1500,self.startup_update_check); return
        self.check_updates()
    def check_updates(self):
        self.update_info=None; self.install_update_button.setEnabled(False)
        self.task(updater.check,self.show_update,'Checking GitHub Releases')
    def show_update(self,info):
        self.update_info=info
        self.update_status.setText('Installed version: '+updater.VERSION+ (' | Available: '+info['tag']+f" ({info['size']/1048576:.1f} MiB)" if info else ' | Up to date'))
        self.install_update_button.setEnabled(info is not None and getattr(sys,'frozen',False) and not updater.folder_build())
        if info and updater.folder_build(): self.update_status.setText(self.update_status.text()+' | Folder edition: download the new full folder from GitHub Releases.')
        if info and self.tabs.currentIndex()!=5: self.nav[5].setToolTip('Updates — new version available')
    def install_update(self):
        if not self.update_info or not getattr(sys,'frozen',False) or updater.folder_build(): return
        if QMessageBox.question(self,'Install update','Download the verified executable and restart DroidBridge automatically?')!=QMessageBox.StandardButton.Yes:return
        info=self.update_info.copy()
        def downloaded(result):
            staged,expected=result
            try: updater.schedule(staged,expected)
            except Exception as e:
                staged.unlink(missing_ok=True); self.failure(str(e)); return
            self.restart_after_update=True
        self.restart_after_update=False
        self.task(lambda:updater.download(info,pathlib.Path(sys.executable).parent),downloaded,'Downloading and verifying update')
    def page(self,name):
        w=QWidget(); l=QVBoxLayout(w); l.setContentsMargins(14,14,14,14); idx=self.tabs.addTab(w,name)
        heading=QLabel(name); heading.setObjectName('pageTitle'); l.addWidget(heading)
        b=QToolButton(); b.setText(name); b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon); b.setIconSize(QSize(20,20)); b.setMinimumHeight(40); b.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed); b.setCursor(Qt.CursorShape.PointingHandCursor); b.setToolTip(name); b.setAccessibleName(name); b.setCheckable(True); b.clicked.connect(lambda checked=False,i=idx:self.tabs.setCurrentIndex(i)); self.nav.append(b); self.rail_layout.addWidget(b); return l
    def sync_nav(self,index):
        if index==3:
            self.history_view.detail.hide(); self.history_view.list.clearSelection()
        for i,b in enumerate(self.nav): b.setChecked(i==index)
    def app_selection(self,current,previous):
        self.app_title.setText(current.text() if current else 'Select an application'); self.app_summary.setText('Installed Android package' if current else 'Package information and actions appear here.'); self.app_meta.clear()
    def button(self,layout,text,fn):
        b=QPushButton(text); b.setCursor(Qt.CursorShape.PointingHandCursor); b.setSizePolicy(QSizePolicy.Policy.Preferred,QSizePolicy.Policy.Fixed); b.clicked.connect(fn)
        if isinstance(layout,QVBoxLayout): layout.addWidget(b,0,Qt.AlignmentFlag.AlignLeft)
        else: layout.addWidget(b)
        return b
    def apply_theme(self,mode):
        self.settings.setValue('theme',mode)
        dark=mode=='Dark' or (mode=='System' and QApplication.palette().color(QPalette.ColorRole.Window).lightness()<128)
        self.setStyleSheet(appearance.stylesheet(dark))
        for i,b in enumerate(self.nav): b.setIcon(appearance.nav_icon(i,dark))
    def task(self,fn,callback=None,label='Working',audit=None):
        if self.worker is not None: return
        self.operation_success=False
        self.tabs.setEnabled(False); self.rail.setEnabled(False); self.device.setEnabled(False); self.progress.show(); self.status.setText(label)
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
            self.operation_success=True
            if warning: self.log.appendPlainText(warning)
            if callback: callback(result)
            if audit: self.load_history()
        self.worker.done.connect(done); self.worker.failed.connect(self.failure); self.worker.finished.connect(self.ready); self.worker.start()
    def failure(self,e):
        if self.status.text()=='Installing APKs': self.install_result.setText('✕ Installation failed. Reconnect the device if needed, then retry.')
        self.diag.setChecked(True); self.log.appendPlainText('ERROR: '+e); self.status.setText('Failed — see diagnostics'); self.load_history(); QMessageBox.warning(self,'Operation failed',e)
    def ready(self):
        self.tabs.setEnabled(True); self.rail.setEnabled(True); self.device.setEnabled(True); self.progress.hide()
        if not self.status.text().startswith(('Failed','Installed')): self.status.setText('Ready')
        self.worker.deleteLater(); self.worker=None
        self.sync_install_button()
        if getattr(self,'restart_after_update',False): self.close()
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
        self.sync_install_button()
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
        self.paths=[]; self.parts.clear(); self.last_install=None; self.install_result.setText('Inspecting package…'); self.name.setText(pathlib.Path(path).name)
        if self.temp: self.temp.cleanup()
        self.temp=tempfile.TemporaryDirectory(prefix='DroidBridge-')
        self.task(lambda:core.extract(path,self.temp.name),self.show_parts,'Inspecting archive')
    def show_parts(self,paths):
        self.paths=paths
        for p in paths:
            i=QListWidgetItem(f'{p.name}  |  {p.stat().st_size/1048576:.2f} MiB'); i.setFlags(i.flags()|Qt.ItemFlag.ItemIsUserCheckable); i.setCheckState(Qt.CheckState.Unchecked); self.parts.addItem(i)
        self.suggest()
        self.install_result.setText('Ready to install. Review the selected components.')
    def suggest(self):
        selected,notes=advanced.recommend(self.paths,self.info.get(self.serial(),{}))
        for n,p in enumerate(self.paths): self.parts.item(n).setCheckState(Qt.CheckState.Checked if p in selected else Qt.CheckState.Unchecked)
        if self.paths: self.log.appendPlainText('\n'.join(notes))
        self.sync_install_button()
    def selected_paths(self):
        return [p for n,p in enumerate(self.paths) if n<self.parts.count() and self.parts.item(n).checkState()==Qt.CheckState.Checked]
    def install_key(self):
        return (self.serial(),tuple(str(p) for p in self.selected_paths()))
    def sync_install_button(self,*args):
        if not hasattr(self,'install_button'): return
        key=self.install_key()
        done=self.last_install==key
        self.install_button.setText('Installed successfully' if done else 'Install selected APKs')
        self.install_button.setEnabled(bool(key[0] and key[1] and not done and self.worker is None))
    def install(self):
        if self.worker is not None: return
        s=self.require()
        if not s: return
        paths=self.selected_paths()
        if not paths or self.last_install==self.install_key(): return
        if QMessageBox.question(self,'Confirm installation',f'Install {len(paths)} APK(s) on the selected device? Only install trusted packages.')!=QMessageBox.StandardButton.Yes:return
        key=self.install_key()
        self.install_result.setText('Installing… Do not disconnect your device.')
        self.install_button.setEnabled(False)
        def success(result):
            self.last_install=key
            self.log.appendPlainText(result)
            self.install_result.setText('✓ Installation successful. The operation has finished.')
            self.status.setText('Installed successfully')
            self.sync_install_button()
            QMessageBox.information(self,'Installation complete','The application was installed successfully.')
        self.task(lambda:core.install(s,paths),success,'Installing APKs',('Install',s,self.name.text()))
    def load_apps(self):
        s=self.require()
        if s:
            system=self.system.isChecked(); self.task(lambda:advanced.apps(s,system),self.show_apps,'Loading applications')
    def show_apps(self,apps): self.all_apps=apps; self.filter_apps()
    def filter_apps(self):
        q=self.search.text().lower(); self.apps.clear(); matches=[p for p in self.all_apps if q in p.lower()]; self.apps.addItems(matches); self.app_count.setText(f'{len(matches)} of {len(self.all_apps)} packages')
    def chosen(self):
        i=self.apps.currentItem()
        if not i: QMessageBox.warning(self,'Application','Select an application first.')
        return i.text() if i else None
    def app_details(self):
        s=self.require(); p=self.chosen() if s else None
        if p: self.task(lambda:advanced.app_info(s,p),self.app_meta.setPlainText,'Reading package details')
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
        try: self.history_view.set_records(advanced.history(HISTORY))
        except (OSError,ValueError) as e: self.log.appendPlainText(str(e))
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
    if '--restart-smoke-test' in sys.argv:
        import subprocess
        p=subprocess.run([sys.executable,'--smoke-test'],env=updater.restart_environment(os.environ),timeout=120)
        sys.exit(p.returncode)
    if '--update-integration-parent' in sys.argv:
        import hashlib
        staged=pathlib.Path(sys.argv[-1]); expected=hashlib.sha256(staged.read_bytes()).hexdigest()
        updater.schedule(staged,expected,integration=True); sys.exit(0)
    if '--smoke-test' in sys.argv or '--update-integration-child' in sys.argv:
        from PySide6.QtCore import QTimer
        app=QApplication([sys.argv[0]]); appearance.configure_app(app)
        # Avoid device scans on CI; exercise actual widget initialization.
        Window.scan=lambda self: None
        w=Window(); w.show()
        if '--update-integration-child' in sys.argv: QTimer.singleShot(100,updater.acknowledge_startup)
        QTimer.singleShot(1200,app.quit)
        sys.exit(app.exec())
    app=QApplication(sys.argv); appearance.configure_app(app); w=Window(); w.show()
    if '--updated-launch' in sys.argv:
        def update_ready():
            updater.acknowledge_startup()
            w.status.setText('Updated successfully to '+updater.VERSION)
            w.log.appendPlainText('Automatic update and restart completed: '+updater.VERSION)
        QTimer.singleShot(250,update_ready)
    sys.exit(app.exec())
