import pathlib,sys,os,ctypes
from PySide6.QtGui import QIcon,QPixmap,QPainter,QPen,QColor,QFont,QPainterPath
from PySide6.QtCore import Qt,QPointF,QRectF

def brand_icon():
    root=pathlib.Path(getattr(sys,'_MEIPASS',pathlib.Path(__file__).resolve().parent))
    icon=QIcon(str(root/'assets'/'loader-icon.png'))
    if icon.isNull(): icon=QIcon(str(root/'assets'/'DroidBridge.ico'))
    return icon

def configure_app(app):
    if os.name=='nt':
        try: ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('DroidBridge.PackageManager')
        except Exception: pass
    app.setApplicationName('DroidBridge')
    app.setApplicationDisplayName('DroidBridge')
    app.setStyle('Fusion')
    app.setFont(QFont('Segoe UI',10))
    app.setWindowIcon(brand_icon())

def nav_icon(index,dark):
    pix=QPixmap(48,48); pix.fill(Qt.GlobalColor.transparent)
    p=QPainter(pix); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.scale(2,2)
    pen=QPen(QColor('#b9d7ea' if dark else '#28536c'),1.65,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin); p.setPen(pen)
    def line(x,y,a,b): p.drawLine(QPointF(x,y),QPointF(a,b))
    def rect(x,y,w,h,r=2): p.drawRoundedRect(QRectF(x,y,w,h),r,r)
    if index==0:
        rect(3,14,18,7); line(12,3,12,14); line(7,9,12,14); line(12,14,17,9)
    elif index==1:
        for x in (3,13):
            for y in (3,13): rect(x,y,8,8)
    elif index==2:
        for y,w in ((3,20),(8,14),(13,8)): p.drawArc(QRectF(12-w/2,y,w,w),45*16,90*16)
        p.drawEllipse(QRectF(11,19,2,2))
    elif index==3:
        p.drawEllipse(QRectF(4,4,16,16)); line(12,7,12,12); line(12,12,16,14)
    elif index==4:
        rect(2,4,20,16); line(6,8,10,12); line(10,12,6,16); line(13,16,18,16)
    else:
        p.drawArc(QRectF(4,4,16,16),35*16,285*16); line(20,3,20,9); line(20,9,14,9)
    p.end(); return QIcon(pix)

def stylesheet(dark):
    p=dict(bg='#101923',rail='#0d1721',panel='#142230',field='#1b2c3b',text='#eaf3fa',muted='#91a7b9',border='#30485a',hover='#25465a',accent='#49c9f5',selected='#204257',danger='#ff9eaa',pressed='#153447',primary='#087fa5',primaryHover='#0a9cc0',primaryText='#ffffff') if dark else dict(bg='#f5f8fc',rail='#eaf1f7',panel='#ffffff',field='#ffffff',text='#182c3c',muted='#627b8c',border='#cedce7',hover='#e0f1fa',accent='#087fa5',selected='#d2eaf7',danger='#b42338',pressed='#c4e4f4',primary='#087fa5',primaryHover='#056887',primaryText='#ffffff')
    return """
QWidget {{font-family:'Segoe UI';font-size:13px;background:{bg};color:{text};}}
QFrame#rail {{background:{rail};border-right:1px solid {border};}}
QFrame#detailPanel {{background:{panel};border:1px solid {border};border-radius:12px;}}
QFrame#detailPanel QLabel,QFrame#rail QLabel {{background:transparent;}}
QLabel#mainTitle {{font-size:26px;font-weight:700;}}
QLabel#brandName {{font-size:16px;font-weight:600;padding-bottom:12px;}}
QLabel#pageTitle {{font-size:21px;font-weight:600;padding:4px 0 8px;}}
QLabel#detailTitle {{font-size:19px;font-weight:600;}}
QLabel#infoCard {{background:{panel};border:1px solid {border};border-radius:10px;padding:14px;}}
QPushButton {{background:{field};border:1px solid {border};border-radius:9px;padding:7px 13px;min-height:19px;font-weight:500;}}
QPushButton:hover {{background:{hover};border-color:{accent};}}
QPushButton:pressed {{background:{pressed};border-color:{accent};}}
QPushButton[role="primary"] {{background:{primary};color:{primaryText};border:1px solid {accent};font-weight:600;}}
QPushButton[role="primary"]:hover {{background:{primaryHover};border-color:{accent};}}
QPushButton[role="primary"]:pressed {{background:{pressed};}}
QPushButton#danger {{color:{danger};}}
QPushButton#danger:hover {{border-color:{danger};}}
QToolButton {{background:transparent;border:1px solid transparent;border-radius:9px;padding:7px 9px;text-align:left;font-weight:500;}}
QToolButton:hover {{background:{hover};border-color:{border};}}
QToolButton:checked {{background:{selected};border-color:{accent};}}
QPushButton:focus,QToolButton:focus,QLineEdit:focus,QComboBox:focus {{border:1px solid {accent};}}
QPushButton:disabled,QToolButton:disabled,QPushButton[role="primary"]:disabled {{background:{panel};color:{muted};border-color:{border};}}
QLineEdit,QComboBox,QPlainTextEdit,QListWidget {{background:{field};border:1px solid {border};border-radius:9px;padding:6px;selection-background-color:{selected};selection-color:{text};}}
QComboBox::drop-down {{border:0;width:24px;}}
QListWidget {{background:{panel};}}
QListWidget::item {{padding:8px;border-radius:7px;}}
QListWidget::item:hover {{background:{hover};}}
QListWidget::item:selected {{background:{selected};color:{text};}}
QTabWidget::pane {{border:1px solid {border};border-radius:12px;}}
QSplitter::handle {{background:{border};width:2px;}}
QScrollBar:vertical {{width:8px;background:transparent;}}
QScrollBar::handle:vertical {{background:{muted};border-radius:4px;min-height:24px;}}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0;}}
QProgressBar {{border:0;background:{field};max-height:5px;}}
QProgressBar::chunk {{background:{accent};}}
""".format(**p)
