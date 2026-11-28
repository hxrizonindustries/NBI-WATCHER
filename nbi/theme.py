"""NBI theme: every color comes from the logo (purple -> indigo gradient, white, light gray)."""
from string import Template

PURPLE = "#682165"
PURPLE_HI = "#822f7f"
INDIGO = "#483478"
INDIGO_HI = "#5c4690"
BG = "#1a0e20"
FIELD = "#241230"
PANEL = "#2a1431"
TINT = "#c9a3d4"
FG = "#ffffff"
GRAY = "#e0e0e0"
MUTED = "#9d8aa8"
DANGER = "#b03060"
OK = "#7dffc2"
OFF = "#5a4766"

FONT_UI = '"Bahnschrift", "Segoe UI", "Ubuntu", "Noto Sans", "DejaVu Sans", sans-serif'
FONT_MONO = '"Consolas", "DejaVu Sans Mono", "Ubuntu Mono", monospace'

_QSS = Template("""
* { font-family: $FONT_UI; font-size: 13px; }
QWidget { color: $FG; }
QLabel { background: transparent; }
QLabel#h1 { font-size: 20px; font-weight: bold; }
QLabel#muted { color: $MUTED; }
QLabel#tint { color: $TINT; font-weight: bold; }
QLabel#warn { color: #ffd166; }
QLabel#mono { font-family: $FONT_MONO; }
QLabel#clock { font-family: $FONT_MONO; font-size: 40px; font-weight: bold; }
QLabel#clockSmall { font-family: $FONT_MONO; font-size: 22px; font-weight: bold; }
QFrame#card { background: $PANEL; border: 1px solid $PURPLE; border-radius: 12px; }
QToolTip { background: $FIELD; color: $FG; border: 1px solid $PURPLE; padding: 4px; }

QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTimeEdit {
  background: $FIELD; border: 1px solid $PURPLE; border-radius: 7px; padding: 4px 8px;
  selection-background-color: $PURPLE; selection-color: $FG; }
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus,
QComboBox:focus, QTimeEdit:focus { border: 1px solid $TINT; }
QComboBox QAbstractItemView { background: $FIELD; border: 1px solid $PURPLE;
  selection-background-color: $PURPLE; outline: 0; }

QPushButton { background: $PANEL; border: 1px solid $PURPLE; border-radius: 9px;
  padding: 7px 14px; font-weight: bold; }
QPushButton:hover { background: $PURPLE; border-color: $TINT; }
QPushButton:pressed { background: $INDIGO; }
QPushButton:disabled { color: #7d6b86; border-color: #3a2442; background: #1f1226; }
QPushButton#primary { background: $INDIGO; border-color: $INDIGO_HI; }
QPushButton#primary:hover { background: $INDIGO_HI; border-color: $TINT; }
QPushButton#stop { background: $GRAY; color: $PURPLE; border-color: $FG; }
QPushButton#stop:hover { background: $FG; }
QPushButton#danger:hover { background: $DANGER; border-color: $DANGER; }
QPushButton#small { padding: 4px 10px; border-radius: 7px; }
QPushButton#titlebtn, QPushButton#closebtn { background: rgba(255,255,255,0.12); border: none;
  border-radius: 8px; padding: 0; font-size: 14px; min-width: 30px; max-width: 30px;
  min-height: 28px; max-height: 28px; }
QPushButton#titlebtn:hover { background: rgba(255,255,255,0.30); }
QPushButton#titlebtn:checked { background: $FG; color: $PURPLE; }
QPushButton#closebtn:hover { background: $DANGER; }

QGroupBox { border: 1px solid $PURPLE; border-radius: 10px; margin-top: 14px;
  padding: 14px 8px 8px 8px; font-weight: bold; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 6px; color: $TINT; }
QCheckBox, QRadioButton { spacing: 8px; background: transparent; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid $PURPLE_HI;
  border-radius: 4px; background: $FIELD; }
QCheckBox::indicator:checked { background: $INDIGO_HI; border-color: $TINT; }
QRadioButton::indicator { width: 16px; height: 16px; border: 1px solid $PURPLE_HI;
  border-radius: 9px; background: $FIELD; }
QRadioButton::indicator:checked { background: $TINT; border: 4px solid $FIELD; }

QListWidget { background: $FIELD; border: 1px solid $PURPLE; border-radius: 8px;
  padding: 4px; outline: 0; }
QListWidget::item { padding: 6px 8px; border-radius: 6px; }
QListWidget::item:selected { background: $PURPLE; }
QListWidget::item:hover { background: $INDIGO; }
QListWidget#nav { background: transparent; border: none; }
QListWidget#nav::item { padding: 11px 12px; margin: 2px 0; font-weight: bold; }
QListWidget#nav::item:selected { background: $INDIGO; border-left: 3px solid $TINT; }

QTableWidget { background: $FIELD; border: 1px solid $PURPLE; border-radius: 8px;
  gridline-color: #3a2442; alternate-background-color: #2a1633;
  selection-background-color: $PURPLE; }
QHeaderView::section { background: $INDIGO; color: $FG; padding: 5px; border: none;
  font-weight: bold; }
QTabWidget::pane { border: 1px solid $PURPLE; border-radius: 8px; top: -1px; }
QTabBar::tab { background: $PANEL; border: 1px solid $PURPLE; padding: 6px 16px;
  border-top-left-radius: 8px; border-top-right-radius: 8px; margin-right: 2px; }
QTabBar::tab:selected { background: $INDIGO; }
QProgressBar { border: 1px solid $PURPLE; border-radius: 6px; background: $FIELD;
  max-height: 10px; text-align: center; }
QProgressBar::chunk { background: $INDIGO_HI; border-radius: 5px; }

QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: $PURPLE; border-radius: 5px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 0; }
QScrollBar::handle:horizontal { background: $PURPLE; border-radius: 5px; min-width: 24px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QSlider::groove:horizontal { height: 6px; background: $FIELD; border-radius: 3px; }
QSlider::sub-page:horizontal { background: $PURPLE; border-radius: 3px; }
QSlider::handle:horizontal { background: $TINT; width: 14px; margin: -5px 0; border-radius: 7px; }
QMessageBox, QDialog { background: $BG; }
QSplitter::handle { background: $PURPLE; }
""")

QSS = _QSS.substitute(
    FONT_UI=FONT_UI, FONT_MONO=FONT_MONO, FG=FG, PURPLE=PURPLE, PURPLE_HI=PURPLE_HI,
    INDIGO=INDIGO, INDIGO_HI=INDIGO_HI, BG=BG, FIELD=FIELD, PANEL=PANEL, TINT=TINT,
    GRAY=GRAY, MUTED=MUTED, DANGER=DANGER)
