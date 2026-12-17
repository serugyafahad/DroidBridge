def stylesheet(dark):
    p = dict(bg='#171717',rail='#202020',panel='#202020',field='#2b2b2b',text='#f2f2f2',muted='#a3a3a3',border='#343434',hover='#303030',accent='#38bdf8',selected='#35434a',danger='#ff9696') if dark else dict(bg='#ffffff',rail='#f0f3f5',panel='#f7f8fa',field='#eef1f4',text='#20262b',muted='#65717a',border='#dde2e6',hover='#e5edf2',accent='#087ea4',selected='#dceef7',danger='#b42318')
    return """
QWidget {{font-family:Arial;font-size:13px;background:{bg};color:{text};}}
QFrame#rail,QFrame#detailPanel {{background:{rail};border:0;}}
QFrame#detailPanel {{border-left:1px solid {border};}}
QFrame#detailPanel QLabel {{background:transparent;}}
QLabel#detailTitle {{font-size:19px;font-weight:600;}}
QPushButton,QToolButton {{background:{field};border:0;border-radius:7px;padding:7px 12px;}}
QToolButton {{padding:0;background:transparent;}}
QToolButton:checked,QListWidget::item:selected {{background:{selected};color:{text};}}
QPushButton:hover,QToolButton:hover,QListWidget::item:hover {{background:{hover};}}
QPushButton:focus,QToolButton:focus,QLineEdit:focus {{border:1px solid {accent};}}
QPushButton#danger {{color:{danger};}}
QPushButton:disabled,QToolButton:disabled {{color:{muted};}}
QLineEdit,QComboBox,QPlainTextEdit,QListWidget {{background:{field};border:1px solid {border};border-radius:8px;padding:6px;selection-background-color:{selected};selection-color:{text};}}
QListWidget {{background:{bg};border:0;}}
QListWidget::item {{padding:10px 8px;border-radius:7px;}}
QTabWidget::pane {{border:1px solid {border};border-radius:9px;}}
QSplitter::handle {{background:{border};width:1px;}}
QScrollBar:vertical {{width:8px;background:transparent;}}
QScrollBar::handle:vertical {{background:{muted};border-radius:4px;min-height:24px;}}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0;}}
QProgressBar {{border:0;background:{field};max-height:5px;}}
QProgressBar::chunk {{background:{accent};}}
""".format(**p)
