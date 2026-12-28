BG, PANEL, LINE = "#07111D", "#0D1B2A", "#1B3851"
CYAN, BLUE, TEXT, MUTED, AMBER = "#54D8F3", "#247FC1", "#E8F3FA", "#829BAF", "#FFC66D"
GREEN, PANEL_HI = "#6FE0B0", "#13283B"

STYLE = f"""
QWidget {{
    background:{BG};
    color:{TEXT};
    font-family:'Segoe UI';
    font-size:14px;
}}
QLabel, QCheckBox {{ background:transparent; }}
QFrame#topbar {{
    background:qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {PANEL_HI}, stop:1 {PANEL});
    border:1px solid {LINE};
    border-radius:12px;
}}
QLabel#brandMark {{
    color:{CYAN};
    font-family:'Bahnschrift';
    font-size:30px;
    font-weight:700;
    min-width:42px;
    max-width:42px;
}}
QLabel#brandTitle {{
    color:{TEXT};
    font-family:'Bahnschrift';
    font-size:18px;
    font-weight:700;
    letter-spacing:3px;
}}
QLabel#brandSubtitle, QLabel#navLabel, QLabel#navFooter {{
    color:{MUTED};
    font-size:9px;
    letter-spacing:1.8px;
}}
QLabel#pageHeading {{
    color:{TEXT};
    font-family:'Bahnschrift';
    font-size:18px;
    font-weight:600;
}}
QFrame#headerSeparator {{ color:{LINE}; max-width:1px; }}
QLabel#connectionPill {{
    color:{AMBER};
    background:#332B1C;
    border:1px solid #6D542B;
    border-radius:12px;
    padding:7px 12px;
    font-size:10px;
    font-weight:700;
    letter-spacing:1px;
}}
QLabel#connectionPill[online="true"] {{
    color:{GREEN};
    background:#123128;
    border:1px solid #28624D;
}}
QFrame#navPanel {{
    background:{PANEL};
    border:1px solid {LINE};
    border-radius:12px;
}}
QLabel#navLabel, QLabel#navFooter {{ padding:7px 10px; }}
QLabel#title {{
    color:{TEXT};
    font-family:'Bahnschrift';
    font-size:25px;
    font-weight:600;
    padding-bottom:4px;
}}
QLabel#heading {{
    color:{CYAN};
    font-family:'Bahnschrift';
    font-size:15px;
    font-weight:600;
}}
QLabel#value {{
    color:{TEXT};
    font-family:'Bahnschrift';
    font-size:23px;
    font-weight:600;
}}
QLabel#muted {{ color:{MUTED}; }}
QLabel#status {{ color:{AMBER}; font-weight:600; }}
QFrame#card {{
    background:qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 {PANEL_HI}, stop:1 {PANEL});
    border:1px solid {LINE};
    border-top:2px solid {BLUE};
    border-radius:10px;
}}
QListWidget {{
    background:{PANEL};
    border:1px solid {LINE};
    border-radius:8px;
    padding:6px;
    outline:0;
}}
QListWidget#nav {{
    border:0;
    background:transparent;
    font-size:13px;
}}
QListWidget#nav::item {{
    color:{MUTED};
    padding:12px 11px;
    border:1px solid transparent;
    border-radius:7px;
}}
QListWidget#nav::item:hover {{
    color:{TEXT};
    background:#112438;
}}
QListWidget#nav::item:selected {{
    color:{CYAN};
    background:#143149;
    border:1px solid #24516B;
}}
QPushButton {{
    color:{TEXT};
    background:#11263A;
    border:1px solid {BLUE};
    border-radius:7px;
    padding:9px 14px;
    font-weight:600;
}}
QPushButton:hover, QPushButton:focus {{
    background:#183B55;
    border-color:{CYAN};
}}
QPushButton:pressed {{ background:#0C1C2B; }}
QPushButton:disabled {{
    color:{MUTED};
    background:#101B27;
    border-color:{LINE};
}}
QLineEdit, QComboBox, QPlainTextEdit, QSpinBox {{
    color:{TEXT};
    background:#081522;
    border:1px solid {LINE};
    border-radius:7px;
    padding:8px 10px;
    selection-background-color:{BLUE};
}}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus, QSpinBox:focus {{
    border-color:{CYAN};
}}
QComboBox::drop-down {{ border:0; width:24px; }}
QScrollArea {{ background:transparent; border:0; }}
QScrollBar:vertical {{
    background:{BG};
    width:9px;
    margin:2px;
}}
QScrollBar::handle:vertical {{
    background:#29465D;
    min-height:24px;
    border-radius:4px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height:0; }}
QCheckBox {{ spacing:8px; }}
QCheckBox::indicator {{
    width:16px;
    height:16px;
    border:1px solid {MUTED};
    border-radius:4px;
    background:#081522;
}}
QCheckBox::indicator:checked {{
    background:{BLUE};
    border-color:{CYAN};
}}
QStatusBar {{ color:{MUTED}; background:{PANEL}; border-top:1px solid {LINE}; }}
QToolTip {{
    color:{TEXT};
    background:{PANEL};
    border:1px solid {LINE};
    padding:5px;
}}
"""
