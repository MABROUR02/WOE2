# -*- coding: utf-8 -*-
# themes WOE2 : palettes de couleurs de l'habillage du plugin
THEMES = (
    {"id": "midnight", "name": "Midnight",
     "bg": "#12101a", "panel": "#1c1828", "head": "#252036", "line": "#3a2f52",
     "accent": "#43e8d8", "accent2": "#d45cff", "text": "#ece7f3", "dim": "#b7a9cc",
     "sel": "#6a2fa3", "sel_fg": "#ffffff"},
    {"id": "ocean", "name": "Ocean",
     "bg": "#0b1524", "panel": "#132238", "head": "#1b304d", "line": "#274666",
     "accent": "#4fc3f7", "accent2": "#7c9dff", "text": "#e6f0f8", "dim": "#9fb6cc",
     "sel": "#1f6feb", "sel_fg": "#ffffff"},
    {"id": "forest", "name": "Forest",
     "bg": "#0f1712", "panel": "#16241b", "head": "#1f3327", "line": "#2f4d3a",
     "accent": "#5fe3a1", "accent2": "#f0c05a", "text": "#e7f3ea", "dim": "#a5bfae",
     "sel": "#2e8b57", "sel_fg": "#ffffff"},
    {"id": "sunset", "name": "Sunset",
     "bg": "#1a1014", "panel": "#261820", "head": "#35212c", "line": "#4d2f3f",
     "accent": "#ffb86b", "accent2": "#ff6b9d", "text": "#f8ecf1", "dim": "#c9a9b8",
     "sel": "#b3407a", "sel_fg": "#ffffff"},
    {"id": "coral", "name": "Corail Orange",
     "bg": "#1a1210", "panel": "#261a17", "head": "#201513", "line": "#3a2a26",
     "accent": "#ff6b4a", "accent2": "#ff9a76", "text": "#f0e4e0", "dim": "#c9b8b2",
     "sel": "#c44a2f", "sel_fg": "#ffffff"},
    {"id": "gold", "name": "Gold",
     "bg": "#14130f", "panel": "#211e18", "head": "#1b1914", "line": "#3a352c",
     "accent": "#d4af37", "accent2": "#f0d77a", "text": "#efe8d5", "dim": "#b8ad93",
     "sel": "#8a6d1d", "sel_fg": "#ffffff"},
)
DEFAULT = "midnight"

def ids():
    return [t["id"] for t in THEMES]

def choices():
    return [(t["id"], t["name"]) for t in THEMES]

def get(theme_id):
    for t in THEMES:
        if t["id"] == theme_id:
            return t
    return THEMES[0]

def current(conf):
    return get(conf.get("theme", DEFAULT))

def lab(x, y, w, h, color, z=0):
    return '<eLabel position="%d,%d" size="%d,%d" backgroundColor="%s" zPosition="%s"/>' % (x, y, w, h, color, z)

def frame(t, body):
    # fond du theme + entete commune (barre haute et ligne accent)
    b = lab(0, 0, 1920, 1080, t["bg"], -2)
    b += lab(0, 0, 1920, 90, t["head"], -1) + lab(0, 88, 1920, 2, t["accent"], 0)
    return '<screen position="0,0" size="1920,1080" flags="wfNoBorder" backgroundColor="%s">%s%s</screen>' % (t["bg"], b, body)
