BG, PANEL, PANEL_ALT = "#050A12", "#0A1422", "#0D1C2D"
LINE, CYAN, BLUE = "#18344D", "#32D9FF", "#287BFF"
TEXT, MUTED, AMBER, GREEN = "#E8F5FF", "#7893AA", "#FFBD59", "#48E0B0"

STYLE = f"""
QWidget {{
    background:{BG}; color:{TEXT}; font-family:'Segoe UI'; font-size:13px;
}}
QLabel, QCheckBox {{ background:transparent; }}
#sidebar {{ background:#07111E; border-right:1px solid {LINE}; }}
#brand {{ color:{CYAN}; font-family:'Bahnschrift'; font-size:27px; font-weight:700; letter-spacing:5px; }}
#brandSub {{ color:{MUTED}; font-size:9px; letter-spacing:2px; }}
#sideFooter {{ color:{MUTED}; font-size:10px; }}
#nav {{ background:transparent; border:0; padding:8px; outline:0; }}
#nav::item {{ color:#9CB3C8; padding:13px 12px; margin:3px 0; border-radius:7px; border-left:3px solid transparent; }}
#nav::item:selected {{ background:#102B42; color:{CYAN}; border-left:3px solid {CYAN}; }}
#nav::item:hover:!selected {{ background:#0C1D2D; color:{TEXT}; }}
#topbar {{ background:#081321; border-bottom:1px solid {LINE}; }}
#topbarSection {{ color:{CYAN}; font-size:10px; font-weight:700; letter-spacing:2px; }}
#topbarClock {{ color:#B8D6EA; font-family:'Bahnschrift'; font-size:12px; }}
#localBadge {{ color:{GREEN}; font-size:10px; font-weight:700; letter-spacing:1px; padding:7px 10px; border:1px solid #1C554D; border-radius:7px; }}
#moduleSearch {{ background:#0B1A2A; border:1px solid {LINE}; border-radius:7px; padding:9px 12px; color:{TEXT}; selection-background-color:{BLUE}; }}
#moduleSearch:focus {{ border-color:{CYAN}; }}
#pageTitle {{ font-family:'Bahnschrift'; font-size:27px; font-weight:600; }}
#pageSubtitle {{ color:{MUTED}; font-size:12px; }}
#eyebrow {{ color:{CYAN}; font-size:10px; font-weight:700; letter-spacing:2px; }}
#card {{ background:{PANEL}; border:1px solid {LINE}; border-radius:11px; }}
#cardHeading {{ color:#B8D6EA; font-family:'Bahnschrift'; font-size:14px; font-weight:600; }}
#value {{ color:{TEXT}; font-family:'Bahnschrift'; font-size:25px; font-weight:600; }}
#muted {{ color:{MUTED}; font-size:11px; }}
#statusOnline {{ color:{GREEN}; font-weight:700; letter-spacing:1px; }}
#statusOffline {{ color:{AMBER}; font-weight:700; letter-spacing:1px; }}
#statusPill {{ background:#102A3E; border:1px solid {LINE}; border-radius:12px; padding:7px 12px; }}
QListWidget {{ background:{PANEL}; border:1px solid {LINE}; border-radius:9px; padding:8px; }}
QListWidget::item {{ padding:10px 8px; border-bottom:1px solid #14283A; }}
QPushButton, QSpinBox, QLineEdit {{
    background:{PANEL_ALT}; border:1px solid #245273; border-radius:7px;
    padding:9px 14px; color:{TEXT};
}}
QTextEdit {{ background:#081321; border:1px solid {LINE}; border-radius:8px; padding:10px; color:{TEXT}; }}
#assistantTranscript {{ background:#081321; border:1px solid #1A3A54; }}
QLineEdit:focus, QTextEdit:focus {{ border-color:{CYAN}; }}

QPushButton:hover, QPushButton:focus {{ border-color:{CYAN}; background:#10283B; }}
QCheckBox {{ spacing:10px; padding:8px 2px; }}
QCheckBox::indicator {{ width:17px; height:17px; border:1px solid #45647D; border-radius:4px; background:{PANEL_ALT}; }}
QCheckBox::indicator:checked {{ background:{CYAN}; border-color:{CYAN}; }}
QScrollArea {{ border:0; }}
"""
