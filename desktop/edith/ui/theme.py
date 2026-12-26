BG, PANEL, LINE = "#050B14", "#0A1726", "#153A5B"
CYAN, BLUE, TEXT, MUTED, AMBER = "#22D3FF", "#1677FF", "#E6F6FF", "#7896B0", "#FFB547"

STYLE = f"""
QWidget {{ background:{BG}; color:{TEXT}; font-family:'Segoe UI'; font-size:14px; }}
QLabel, QCheckBox {{ background:transparent; }}
#card {{ background:{PANEL}; border:1px solid {LINE}; border-top:2px solid {BLUE}; border-radius:8px; }}
#title {{ font-family:'Bahnschrift'; font-size:28px; }}
#heading {{ font-family:'Bahnschrift'; font-size:16px; color:{CYAN}; }}
#value {{ font-family:'Bahnschrift'; font-size:24px; }}
#muted {{ color:{MUTED}; }}
#status {{ color:{AMBER}; }}
QListWidget {{ background:{PANEL}; border:1px solid {LINE}; border-radius:8px; padding:6px; }}
#nav {{ font-size:15px; }}
#nav::item {{ padding:11px; border-left:3px solid transparent; }}
#nav::item:selected {{ background:#0E2C4A; color:{CYAN}; border-left:3px solid {CYAN}; }}
QPushButton, QSpinBox {{ background:{PANEL}; border:1px solid {BLUE}; border-radius:6px; padding:8px 14px; }}
QPushButton:hover, QPushButton:focus {{ border-color:{CYAN}; }}
QPushButton:disabled {{ color:{MUTED}; border-color:{LINE}; }}
"""
