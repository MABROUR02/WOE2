# -*- coding: utf-8 -*-
# petit ecran (afficheur) de la DreamTwo : nom du flux ou de l'ecran WOE2 en cours
import time
from enigma import eTimer
from Screens.Screen import Screen
from Components.Label import Label

def s(text):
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

def clip(text, limit):
    t = " ".join(s(text).split())
    return t if len(t) <= limit else t[:limit - 1].rstrip() + "..."

class LcdSummary(Screen):
    # afficheur 240x80 : ligne 1 = nom, ligne 2 = info + heure
    skinName = "WOE2Lcd"
    skin = ('<screen position="0,0" size="240,80">'
            '<widget name="name" position="2,2" size="236,42" font="FdLcD;22" halign="center" valign="center" '
            'foregroundColor="#00ffff00" backgroundColor="#00000000" transparent="1"/>'
            '<widget name="sub" position="2,46" size="236,30" font="Regular;16" halign="center" valign="center" '
            'foregroundColor="#00ffffff" backgroundColor="#00000000" transparent="1"/>'
            '</screen>')

    def __init__(self, session, parent=None):
        Screen.__init__(self, session, parent=parent)
        self.parent_screen = parent
        self["name"] = Label("")
        self["sub"] = Label("")
        self.last = None
        self.timer = eTimer()
        try:
            self.timer.timeout.connect(self.update)
        except AttributeError:
            self.timer.callback.append(self.update)
        self.onShow.append(self.start)
        self.onHide.append(self.stop)
        self.onClose.append(self.stop)

    def start(self):
        self.update()
        try:
            self.timer.start(1000, False)
        except Exception:
            pass

    def stop(self):
        try:
            self.timer.stop()
        except Exception:
            pass

    def update(self):
        try:
            info = getattr(self.parent_screen, "lcd_info", None)
            name, sub = info() if callable(info) else ("WOE2", "")
        except Exception:
            name, sub = "WOE2", ""
        name, sub = clip(name, 18), clip(sub, 28)
        if (name, sub) != self.last:
            self.last = (name, sub)
            self["name"].setText(s(name))
            self["sub"].setText(s(sub))
