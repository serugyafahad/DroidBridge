import datetime
from PySide6.QtCore import Qt,QSize,QRectF
from PySide6.QtGui import QIcon,QPixmap,QPainter,QPen,QColor
from PySide6.QtWidgets import QWidget,QVBoxLayout,QHBoxLayout,QListWidget,QListWidgetItem,QLabel,QComboBox,QPlainTextEdit,QLineEdit

def display_time(value):
    try:
        d=datetime.datetime.fromisoformat(str(value))
        return d.astimezone().strftime('%d %b %Y  ·  %H:%M:%S') if d.tzinfo else d.strftime('%d %b %Y  ·  %H:%M:%S')
    except (ValueError,TypeError): return str(value or 'Unknown time')

def status_icon(status):
    pm=QPixmap(40,40); pm.fill(Qt.GlobalColor.transparent)
    p=QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    color='#2da44e' if status=='Success' else '#d73a49' if status=='Failed' else '#8796a5'
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(color)); p.drawEllipse(QRectF(3,3,34,34))
    p.setPen(QPen(QColor('#ffffff'),3,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
    if status=='Success': p.drawLine(11,20,17,26); p.drawLine(17,26,29,14)
    elif status=='Failed': p.drawLine(13,13,27,27); p.drawLine(27,13,13,27)
    else: p.drawLine(12,20,28,20)
    p.end(); return QIcon(pm)

class HistoryView(QWidget):
    def __init__(self):
        super().__init__(); self.records=[]
        l=QVBoxLayout(self); l.setContentsMargins(0,0,0,0); l.setSpacing(8)
        top=QHBoxLayout(); self.count=QLabel(); top.addWidget(self.count,1)
        self.search=QLineEdit(); self.search.setPlaceholderText('Search history'); top.addWidget(self.search,1)
        self.filter=QComboBox(); self.filter.addItems(['All','Success','Failed']); top.addWidget(self.filter); l.addLayout(top)
        self.list=QListWidget(); self.list.setIconSize(QSize(24,24)); self.list.setSpacing(3); self.list.setUniformItemSizes(True); l.addWidget(self.list,1)
        self.detail=QPlainTextEdit(); self.detail.setReadOnly(True); self.detail.setMaximumHeight(110); self.detail.setPlaceholderText('Select an operation to see its full details'); l.addWidget(self.detail); self.detail.hide()
        self.search.textChanged.connect(self.render); self.filter.currentTextChanged.connect(self.render); self.list.itemClicked.connect(self.selected); self.list.itemActivated.connect(self.selected)
    def set_records(self,rows):
        self.records=[x for x in rows if isinstance(x,dict)]; self.render()
    def render(self,*args):
        self.list.clear(); self.detail.clear(); self.detail.hide(); q=self.search.text().casefold(); f=self.filter.currentText()
        for r in self.records:
            status=str(r.get('status','Unknown')); subject=str(r.get('subject','Unknown package')); op=str(r.get('operation','Operation'))
            if f!='All' and status!=f: continue
            if q and q not in (subject+' '+op+' '+status).casefold(): continue
            item=QListWidgetItem(status_icon(status),f"{subject}  ·  {op} {status}\n{display_time(r.get('time'))}")
            item.setData(Qt.ItemDataRole.UserRole,r); item.setSizeHint(QSize(0,50)); self.list.addItem(item)
        self.count.setText(f"{self.list.count()} operations  ·  {sum(r.get('status')=='Success' for r in self.records)} successful  ·  {sum(r.get('status')=='Failed' for r in self.records)} failed")
    def selected(self,item):
        if not item: self.detail.clear(); self.detail.hide(); return
        r=item.data(Qt.ItemDataRole.UserRole)
        self.detail.show()
        self.detail.setPlainText(f"Device: {r.get('device','Unknown')}\n{r.get('detail','')}")
