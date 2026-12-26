# -*- coding: utf-8 -*-
# infobar WOE2 (style de la box) : bandeau transparent, sans image de fond plein ecran,
# pour ne jamais masquer la video. Skin et widgets communs au lecteur Live et au lecteur films.
import os, time
from enigma import eSize, gRGB
from Components.Label import Label
from Components.Pixmap import Pixmap
from Components.MenuList import MenuList

IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img") + "/"
BLUE = "#000a3a84"
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
BAR_W = 1314
TEXTS = ("info_num", "info_name", "info_meta", "info_time", "now_key", "now_t", "next_key", "next_t",
         "arrow_l", "arrow_r", "info_d0", "info_d1", "info_d2")
PIXMAPS = ("num_bg", "info_logo", "bar_bg", "bar_fg")

def png(name, x, y, w, h, z, widget=""):
    attr = 'name="%s"' % widget if widget else ""
    return '<%s %s pixmap="%s%s" position="%d,%d" size="%d,%d" zPosition="%d" alphatest="blend"/>' % (
        "widget" if widget else "ePixmap", attr, IMG, name, x, y, w, h, z)

def label(name, x, y, w, h, size, align, bold=False):
    return ('<widget name="%s" position="%d,%d" size="%d,%d" font="%s;%d" halign="%s" valign="center" '
            'foregroundColor="#00ffffff" backgroundColor="%s" transparent="1" zPosition="4"/>') % (
        name, x, y, w, h, "Bold" if bold else "Regular", size, align, BLUE)

def skin(with_title=False):
    # pas de fond : seuls les elements du bandeau sont dessines, le reste est transparent
    b = png("info_num.png", 108, 828, 132, 50, 2, "num_bg")
    b += '<widget name="info_logo" position="230,712" size="280,178" alphatest="blend" zPosition="3"/>'
    b += label("info_num", 108, 828, 132, 50, 30, "center", True)
    b += label("info_name", 498, 556, 860, 42, 30, "left", True)
    b += label("info_meta", 1300, 560, 512, 40, 26, "right")
    for i in range(3):
        b += label("info_d%d" % i, 498, 604 + i * 44, 1314, 38, 26, "left")
    b += label("now_key", 498, 750, 110, 38, 26, "left", True)
    b += label("now_t", 610, 750, 500, 38, 26, "left")
    b += label("next_key", 1120, 750, 220, 38, 26, "left", True)
    b += label("next_t", 1345, 750, 470, 38, 26, "left")
    b += png("info_bar_bg.png", 498, 814, 1314, 24, 3, "bar_bg")
    b += png("info_bar_fg.png", 498, 814, 1314, 24, 4, "bar_fg")
    b += label("arrow_l", 36, 818, 60, 44, 34, "center")
    b += label("arrow_r", 1824, 818, 60, 44, 34, "center")
    b += label("info_time", 1400, 992, 450, 50, 30, "right")
    if with_title:
        b += label("title", 0, 0, 2, 2, 10, "left")
    # panneau de choix des sous-titres (cache par defaut, affiche par la touche SUBTITLES)
    b += '<widget name="sub_panel" position="500,80" size="920,560" backgroundColor="#0a1224" transparent="0" zPosition="5"/>'
    b += ('<widget name="sub_title" position="536,96" size="848,54" font="Bold;36" halign="left" valign="center" '
          'foregroundColor="#00ffffff" backgroundColor="#0a1224" transparent="1" zPosition="8"/>')
    b += ('<widget name="sub_list" position="536,164" size="848,400" font="Regular;30" itemHeight="52" '
          'foregroundColor="#00ffffff" backgroundColor="#0a1224" foregroundColorSelected="#00ffffff" '
          'backgroundColorSelected="#2a4a7a" scrollbarMode="showOnDemand" transparent="1" zPosition="7"/>')
    b += ('<widget name="sub_hint" position="536,578" size="848,44" font="Regular;26" halign="left" valign="center" '
          'foregroundColor="#00b7a9cc" backgroundColor="#0a1224" transparent="1" zPosition="8"/>')
    # texte des sous-titres (cache par defaut, affiche quand une piste est active)
    b += ('<widget name="sub_text" position="0,-100" size="1920,1180" font="Bold;56" halign="center" valign="bottom" '
          'foregroundColor="#00ffff00" backgroundColor="transparent" transparent="1" zPosition="6"/>')
    return '<screen position="0,0" size="1920,1080" flags="wfNoBorder" backgroundColor="transparent" transparent="1">%s</screen>' % b

def on_tick(timer, func):
    # certaines images n'ont pas timer.timeout.connect : elles utilisent timer.callback
    try:
        timer.timeout.connect(func)
    except AttributeError:
        timer.callback.append(func)

SUB_WIDGETS = ("sub_panel", "sub_title", "sub_list", "sub_hint")
SUB_TEXT = "sub_text"

def widgets(screen):
    # cree les widgets de l'infobar dans un ecran
    for key in TEXTS:
        screen[key] = Label("")
    for key in PIXMAPS:
        screen[key] = Pixmap()
    for key in SUB_WIDGETS:
        screen[key] = MenuList([]) if key == "sub_list" else Label("")
        screen[key].hide()
    screen[SUB_TEXT] = Label("")
    screen[SUB_TEXT].hide()
    # contour noir autour du texte, comme la fenetre de sous-titres de la box
    try:
        screen[SUB_TEXT].instance.setBorderWidth(3)
        screen[SUB_TEXT].instance.setBorderColor(gRGB(0xFF000000))
    except Exception as e:
        print("[WOE2] subtitle style:", e)
    screen.selected_subtitle = None
    screen.sub_open = False

def clear(screen):
    # masque l'infobar et vide ses textes
    for key in PIXMAPS:
        screen[key].hide()
    for key in TEXTS:
        screen[key].setText("")
    sub_close(screen)

def clock_text():
    t = time.localtime()
    return "%s %02d.%02d. | %02d:%02d" % (DAYS[t.tm_wday], t.tm_mday, t.tm_mon, t.tm_hour, t.tm_min)

def clip_text(txt, n):
    t = " ".join((txt or "").split())
    return t if len(t) <= n else t[:n - 1].rstrip() + u"\u2026"

def wrap3(txt, width):
    # coupe un texte en 3 lignes (longueurs approx. en caracteres)
    t = " ".join((txt or "").split())
    out = []
    while t and len(out) < 3:
        if len(t) <= width:
            out.append(t)
            break
        cut = t.rfind(" ", 0, width + 1)
        if cut < width // 2:
            cut = width
        out.append(t[:cut].strip())
        t = t[cut:].strip()
    while len(out) < 3:
        out.append("")
    return out

def set_bar(screen, frac):
    wid = int(BAR_W * max(0.0, min(1.0, frac)))
    if wid < 2:
        screen["bar_fg"].hide()
        return
    screen["bar_fg"].instance.resize(eSize(wid, 24))
    screen["bar_fg"].show()

def sub_open(screen):
    # affiche la liste des sous-titres par-dessus la video, dans l'ecran de lecture
    from . import core
    from .ui import s, subtitle_label
    tracks = []
    try:
        svc = screen.session.nav.getCurrentService()
        sub = svc and svc.subtitle()
        if sub:
            tracks = list(sub.getSubtitleList() or [])
    except Exception as e:
        print("[WOE2] subtitles list:", e)
    rows = [(core.tr("sub_off"), None)]
    for track in tracks:
        rows.append((subtitle_label(track) or core.tr("subtitles"), track))
    screen.sub_rows = rows
    screen.sub_index = 0
    sel = getattr(screen, "selected_subtitle", None)
    for i, (name, track) in enumerate(rows):
        if track is not None and sel is not None and tuple(sel) == tuple(track):
            screen.sub_index = i
            break
    screen["sub_title"].setText(s(core.tr("subtitles")))
    screen["sub_list"].setList([s(name) for name, track in rows])
    screen["sub_hint"].setText(s(core.tr("sub_hint") if tracks else core.tr("sub_none")))
    for key in SUB_WIDGETS:
        screen[key].show()
    screen.sub_open = True
    screen["sub_list"].moveToIndex(screen.sub_index)

def sub_move(screen, step):
    if not getattr(screen, "sub_open", False):
        return
    n = len(getattr(screen, "sub_rows", []))
    if not n:
        return
    screen.sub_index = (screen.sub_index + step) % n
    try:
        screen["sub_list"].moveToIndex(screen.sub_index)
    except Exception:
        pass

def sub_apply(screen, track):
    # branche le texte des sous-titres sur le widget sub_text de l'ecran WOE2
    # (l'ecran natif SubtitleDisplay reste cache derriere le Player)
    label = screen[SUB_TEXT]
    svc = screen.session.nav.getCurrentService()
    sub = svc and svc.subtitle()
    if not sub:
        return False
    if track:
        sub.enableSubtitles(label.instance, track)
        screen.selected_subtitle = tuple(track)
        label.show()
    else:
        sub.disableSubtitles(label.instance)
        screen.selected_subtitle = None
        label.hide()
    screen["sub_text"].setText("")
    return True

def sub_reset(screen):
    # change de flux : les sous-titres du flux precedent ne s'appliquent plus
    screen.selected_subtitle = None
    try:
        screen[SUB_TEXT].hide()
        screen[SUB_TEXT].setText("")
    except Exception:
        pass

def sub_choose(screen):
    rows = getattr(screen, "sub_rows", [])
    idx = getattr(screen, "sub_index", 0)
    if 0 <= idx < len(rows):
        track = rows[idx][1]
        try:
            sub_apply(screen, track)
        except Exception as e:
            print("[WOE2] subtitles choose:", e)
    sub_close(screen)

def sub_close(screen):
    for key in SUB_WIDGETS:
        try:
            screen[key].hide()
        except Exception:
            pass
    screen.sub_open = False
