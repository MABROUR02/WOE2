# -*- coding: utf-8 -*-
# helpers communs aux ecrans WOE2 : Base, styles, textes, listes
from __future__ import print_function
import os
from twisted.internet import threads
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Components.ActionMap import ActionMap
from Components.Label import Label
from . import core, lcd
from .core import tr

IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img") + "/"
BLUE = "#000a3a84"

def s(text):
    # str natif pour les widgets (unicode -> utf-8 en Python 2)
    if text is None:
        return ""
    if str is bytes:
        if isinstance(text, unicode):
            return text.encode("utf-8", "replace")
        if isinstance(text, str):
            return text
        return unicode(text).encode("utf-8", "replace")
    if isinstance(text, bytes):
        return text.decode("utf-8", "replace")
    return text if isinstance(text, str) else str(text)

def utext(value):
    # texte unicode sans espaces en trop
    v = value or u""
    if isinstance(v, bytes) and not isinstance(v, str):
        v = v.decode("utf-8", "replace")
    elif isinstance(v, str) and str is bytes:
        v = v.decode("utf-8", "replace")
    if not isinstance(v, type(u"")):
        v = u"%s" % (v,)
    return u" ".join(v.split())

def clip(value, limit):
    v = utext(value)
    return v if len(v) <= limit else v[:limit - 1].rstrip() + u"\u2026"

def wrap_lines(txt, width, count, dots=False):
    # coupe un texte en plusieurs lignes ; dots: ajoute ... si le texte est trop long
    t, out = utext(txt), []
    while t and len(out) < count:
        if len(t) <= width:
            out.append(t)
            t = u""
            break
        cut = t.rfind(u" ", 0, width + 1)
        if cut < width // 2:
            cut = width
        out.append(t[:cut].strip())
        t = t[cut:].strip()
    if dots and t and out:
        last = out[-1]
        out[-1] = (last[:width - 1].rstrip() + u"\u2026") if len(last) >= width else (last + u"\u2026")
    return out

def png(name, x, y, w, h, z=1, widget=""):
    attr = 'name="%s"' % widget if widget else ""
    return '<%s %s pixmap="%s%s" position="%d,%d" size="%d,%d" zPosition="%d" alphatest="blend"/>' % (
        "widget" if widget else "ePixmap", attr, IMG, name, x, y, w, h, z)

def text(name, x, y, w, h, size, align="left", color="#00ffffff", bold=False):
    return ('<widget name="%s" position="%d,%d" size="%d,%d" font="%s;%d" halign="%s" valign="center" '
            'foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="4"/>') % (
        name, x, y, w, h, "Bold" if bold else "Regular", size, align, color, BLUE)

def skin(body, bg="plain.png"):
    bg_part = png(bg, 0, 0, 1920, 1080, -1) if bg else ""
    return '<screen position="0,0" size="1920,1080" flags="wfNoBorder">%s%s</screen>' % (bg_part, body)

def keys():
    out = ""
    for i, (name, color) in enumerate((("red", "#00ff4040"), ("green", "#0040e060"),
                                       ("yellow", "#00ffd500"), ("blue", "#0040b0ff"))):
        out += text("key_" + name, 100 + i * 430, 990, 420, 60, 34, "center", color)
    return out

def listbox(y=170, w=1720, h=780):
    return ('<widget name="list" position="100,%d" size="%d,%d" itemHeight="60" '
            'backgroundColor="%s" transparent="1" scrollbarMode="showOnDemand"/>') % (y, w, h, BLUE)

def subtitle_label(track):
    # nom lisible d'une piste de sous-titres (langue + description si dispo)
    if not track:
        return ""
    parts = []
    for x in track[4:]:
        if not x or isinstance(x, (int, float)) or (str is bytes and isinstance(x, long)):
            continue
        parts.append("%s" % (x,))
    return utext(" / ".join(parts) or "%s" % (track,))

class Base(Screen):
    def __init__(self, session, actions, title=""):
        Screen.__init__(self, session)
        # nom unique : le skin de la box a ses propres ecrans Browser, Player...
        self.skinName = "WOE2" + self.__class__.__name__
        self["title"] = Label(s(title))
        self.alive = True
        self.lcd_title = title
        self.lcd_sub = ""
        self.onClose.append(self.dead)
        actions.setdefault("cancel", self.close)
        contexts = ["OkCancelActions", "ColorActions", "DirectionActions", "InfobarEPGActions"]
        if "nextBouquet" in actions or "prevBouquet" in actions:
            contexts.append("ChannelSelectBaseActions")  # P+ / P- sur la telecommande
        self["actions"] = ActionMap(contexts, actions, -1)

    def dead(self):
        self.alive = False

    def createSummary(self):
        return lcd.LcdSummary

    def lcd_info(self):
        # (nom, sous-titre) affiches sur le petit ecran
        return self.lcd_title or "WOE2", self.lcd_sub

    def colors(self, *labels):
        for name, label in zip(("red", "green", "yellow", "blue"), labels):
            self["key_" + name] = Label(s(label))

    def msg(self, message, error=False):
        self.session.open(MessageBox, s(message), MessageBox.TYPE_ERROR if error else MessageBox.TYPE_INFO, timeout=10)

    def run(self, func, done, *args):
        # reseau hors du thread de l'interface
        def ok(result):
            if self.alive:
                done(result)
        def fail(failure):
            if self.alive:
                self["title"].setText(s(tr("error")))
                self.msg("%s : %s" % (tr("error"), failure.getErrorMessage()), True)
        threads.deferToThread(func, *args).addCallbacks(ok, fail)
