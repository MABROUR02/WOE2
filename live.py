# -*- coding: utf-8 -*-
# Live TV : liste des bouquets et des chaines, apercu, infobar WOE2 en plein ecran
from __future__ import print_function
import os
import time
from enigma import eServiceReference, ePoint, eSize, getDesktop, eVideoWidget, gRGB, eTimer
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.MenuList import MenuList
from Components.Pixmap import Pixmap
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.VirtualKeyBoard import VirtualKeyBoard
from twisted.internet import threads
from . import core, infobar, lcd, themes
from .core import conf, tr
from .ui import Base, s, keys

IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "img") + "/"

# dernier flux lance par WOE2 (pour retrouver la chaine en cours dans la liste)
_LAST_CH = None
_LAST_OLD = None
FAV = "__fav__"

def hm(ts):
    try:
        return time.strftime("%H:%M", time.localtime(int(ts)))
    except Exception:
        return ""

def wrap2(txt, n1, n2):
    # coupe un texte sur 2 lignes (longueurs approx. en caracteres)
    t = " ".join((txt or "").split())
    if len(t) <= n1:
        return t, ""
    cut = t.rfind(" ", 0, n1 + 1)
    if cut < n1 // 2:
        cut = n1
    a, b = t[:cut].strip(), t[cut:].strip()
    if len(b) > n2:
        b = b[:n2 - 1].rstrip() + u"\u2026"
    return a, b

def now_next(epg):
    # programme en cours et programme suivant d'une liste EPG [(debut, fin, titre, description), ...]
    now = time.time()
    cur = nxt = None
    upcoming = []
    for item in sorted(epg or [], key=lambda x: x[0] or 0):
        try:
            st, sp, title, desc = int(item[0] or 0), int(item[1] or 0), item[2] or "", item[3] or ""
        except Exception:
            continue
        if st and sp and st <= now < sp:
            cur = (st, sp, title, desc)
        elif st and st > now:
            upcoming.append((st, sp, title, desc))
    if cur is None and upcoming:
        # trou de grille (remplissage ignore) : on montre le programme qui arrive
        cur = upcoming.pop(0)
    if upcoming:
        nxt = upcoming[0]
    return cur, nxt

def leave_playback(session):
    # quitte la lecture WOE2 : coupe le flux et remet le service precedent
    try:
        if not core.is_own(session):
            core.stop_own()
            return
        core.stop_own()
        session.nav.stopService()
        if _LAST_OLD is not None:
            session.nav.playService(_LAST_OLD)
    except Exception:
        pass

def video_label(session):
    # resolution et cadence du flux en cours (comme l'infobar de la box)
    try:
        from enigma import iServiceInformation
        svc = session.nav.getCurrentService()
        si = svc.info() if svc else None
        if si is None:
            return ""
        w = si.getInfo(iServiceInformation.sVideoWidth)
        h = si.getInfo(iServiceInformation.sVideoHeight)
        if not w or not h or w <= 0 or h <= 0:
            return ""
        out = "%dx%d" % (w, h)
        fps = si.getInfo(iServiceInformation.sFrameRate)
        if fps and fps > 0:
            fps = int(round(fps / 1000.0)) if fps > 1000 else int(round(fps))
            out += "p%d" % fps
        return out
    except Exception:
        return ""

class LiveInfo(Screen):
    # infobar de lecture d'une chaine (style de la box) : logo, EPG en cours / suivant, progression, horloge
    skin = infobar.skin()

    def __init__(self, session, api, name):
        Screen.__init__(self, session)
        self.skinName = "WOE2LiveInfo"
        self.api = api
        self.name = name
        self.alive = True
        self.cur = None
        infobar.widgets(self)
        self["actions"] = ActionMap(["OkCancelActions", "DirectionActions"], {
            "ok": self.key_ok, "up": lambda: self.key_move(-1), "down": lambda: self.key_move(1),
            "cancel": self.key_cancel, "left": lambda: None, "right": lambda: None}, -1)
        # priorite au-dessus de l'infobar natif (priorite 0) pour la touche SUBTITLES
        self["subtitleActions"] = ActionMap(["InfobarSubtitleSelectionActions"],
                                           {"subtitleSelection": self.subtitle}, 1)
        self.hide_timer = eTimer()
        infobar.on_tick(self.hide_timer, self.hide_bar)
        self.tick_timer = eTimer()
        infobar.on_tick(self.tick_timer, self.tick)
        self.onLayoutFinish.append(self.start)
        self.onClose.append(self.dead)

    def createSummary(self):
        return lcd.LcdSummary

    def lcd_info(self):
        return self.name, time.strftime("%H:%M")

    def dead(self):
        self.alive = False
        self.hide_timer.stop()
        self.tick_timer.stop()

    def start(self):
        self.shown_bar = True
        self["num_bg"].hide()
        self["bar_fg"].hide()
        self["arrow_l"].setText(s("<"))
        self["arrow_r"].setText(s(">"))
        self["now_key"].setText(s(tr("now")))
        self["next_key"].setText(s(tr("next")))
        self["info_name"].setText(s(infobar.clip_text(self.name, 46)))
        self["info_meta"].setText(s(video_label(self.session)))
        self.tick()
        self.tick_timer.start(1000, False)
        self.hide_timer.start(9000, True)
        self.request()

    def subtitle(self):
        # touche SUBTITLES : panneau de choix par-dessus la video
        infobar.sub_open(self)

    def key_move(self, step):
        if getattr(self, "sub_open", False):
            infobar.sub_move(self, step)
        else:
            self.open_list()

    def key_ok(self):
        if getattr(self, "sub_open", False):
            infobar.sub_choose(self)
        else:
            self.open_list()

    def key_cancel(self):
        if getattr(self, "sub_open", False):
            infobar.sub_close(self)
        else:
            self.cancel()

    def open_list(self):
        # OK / haut / bas : ferme l'infobar, la liste des chaines (en dessous) revient
        self.close()

    def cancel(self):
        # EXIT : ferme l'infobar et la liste, retour a l'ecran de choix Live TV / Films / Series
        self.close(True)

    def hide_bar(self):
        # apres 9 s : l'infobar disparait ; l'ecran reste ouvert pour OK / EXIT
        if getattr(self, "sub_open", False):
            # panneau ouvert : on reessaie dans 1 s (sinon le bandeau resterait fige)
            self.hide_timer.start(1000, True)
            return
        self.shown_bar = False
        self.tick_timer.stop()
        infobar.clear(self)

    def tick(self):
        if not getattr(self, "shown_bar", False):
            return
        self["info_time"].setText(s(infobar.clock_text()))
        if self.cur:
            st, sp = self.cur[0], self.cur[1]
            if sp > st:
                infobar.set_bar(self, (time.time() - st) / float(sp - st))

    def request(self):
        api, name = self.api, self.name
        def work():
            logo = ""
            try:
                url = api.logo(name) or ""
            except Exception:
                url = ""
            if url:
                try:
                    logo = core.logo_file(url, 280, 178)
                except Exception:
                    logo = ""
            try:
                epg = api.epg(name) or []
            except Exception:
                epg = []
            cur, nxt = now_next(epg)
            return logo, cur, nxt
        def done(result):
            if self.alive:
                self.show_info(*result)
        def fail(failure):
            pass
        threads.deferToThread(work).addCallbacks(done, fail)

    def show_info(self, logo, cur, nxt):
        # (pas "show" : c'est une methode de Screen, appelee par session.open)
        self.cur = cur
        if not getattr(self, "shown_bar", False):
            return
        try:
            if logo:
                self["info_logo"].instance.setPixmapFromFile(s(logo))
                self["info_logo"].show()
            else:
                self["info_logo"].hide()
        except Exception:
            pass
        if cur:
            lines = infobar.wrap3(cur[3], 90)
            self["now_t"].setText(s(infobar.clip_text(cur[2], 38)))
            for i in range(3):
                self["info_d%d" % i].setText(s(lines[i]))
            self.tick()
        else:
            self["info_d0"].setText(s(tr("no_epg")))
            self["info_d1"].setText("")
            self["info_d2"].setText("")
            self["now_t"].setText("")
            self["bar_fg"].hide()
        self["next_t"].setText(s(infobar.clip_text(nxt[2], 40) if nxt else ""))

def live_skin():
    # habillage Live TV fourni par l'utilisateur (skin.txt), couleurs selon le theme choisi
    t = themes.current(conf)
    def lbl(text, x, y, w, h, size, fg, bg, align):
        return ('<eLabel text="%s" position="%d,%d" size="%d,%d" font="Regular;%d" foregroundColor="%s" '
                'backgroundColor="%s" transparent="1" halign="%s" valign="center" zPosition="1"/>' % (
                    text, x, y, w, h, size, fg, bg, align))
    def wid(name, x, y, w, h, size, halign, valign, fg, bg):
        return ('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;%d" halign="%s" valign="%s" '
                'foregroundColor="%s" backgroundColor="%s" transparent="1" zPosition="4"/>' % (
                    name, x, y, w, h, size, halign, valign, fg, bg))
    def lst(name, x, y, w, h):
        return ('<widget name="%s" position="%d,%d" size="%d,%d" font="Regular;28" itemHeight="46" '
                'foregroundColor="%s" backgroundColor="%s" foregroundColorSelected="%s" '
                'backgroundColorSelected="%s" scrollbarMode="showOnDemand" transparent="1" zPosition="2"/>' % (
                    name, x, y, w, h, t["text"], t["panel"], t["sel_fg"], t["sel"]))
    b = wid("title", 760, 15, 400, 60, 44, "center", "center", "#ffffff", t["head"])
    b += ('<widget source="global.CurrentTime" render="Label" position="1650,20" size="210,50" font="Regular;40" '
          'foregroundColor="%s" backgroundColor="%s" transparent="1" halign="right" valign="center" zPosition="4">'
          '<convert type="ClockToText">Format:%%H:%%M</convert></widget>' % (t["accent"], t["head"]))
    # carte 1 : paquetes
    b += themes.lab(60, 120, 420, 740, t["panel"], -1) + themes.lab(60, 120, 420, 56, t["head"], 0)
    b += lbl("Paquetes", 80, 126, 380, 44, 30, t["accent"], t["head"], "left") + themes.lab(60, 176, 420, 2, t["line"], 1)
    b += lst("bouquets", 75, 190, 390, 650)
    # carte 2 : canales
    b += themes.lab(510, 120, 760, 740, t["panel"], -1) + themes.lab(510, 120, 760, 56, t["head"], 0)
    b += lbl("Canales", 530, 126, 720, 44, 30, t["accent2"], t["head"], "left") + themes.lab(510, 176, 760, 2, t["line"], 1)
    b += lst("channels", 525, 190, 730, 650)
    # carte 3 : apercu
    b += themes.lab(1300, 120, 560, 740, t["panel"], -1) + themes.lab(1300, 120, 560, 56, t["head"], 0)
    b += lbl("Aperçu", 1320, 126, 520, 44, 30, t["accent"], t["head"], "left") + themes.lab(1300, 176, 560, 2, t["line"], 1)
    b += themes.lab(1335, 200, 490, 280, "#000000", -1)
    b += '<widget name="preview_picon" position="1520,485" size="120,72" alphatest="blend" zPosition="3"/>'
    b += wid("preview_name", 1325, 562, 510, 36, 28, "center", "center", "#ffffff", t["panel"])
    b += wid("preview_name2", 1325, 598, 510, 28, 24, "center", "center", "#ffffff", t["panel"])
    b += lbl("Maintenant", 1325, 636, 170, 28, 22, t["accent"], t["panel"], "left")
    b += wid("epg_now_time", 1495, 636, 340, 28, 20, "right", "center", t["accent"], t["panel"])
    b += wid("epg_now_t1", 1325, 666, 510, 30, 24, "left", "center", t["text"], t["panel"])
    b += wid("epg_now_t2", 1325, 695, 510, 26, 22, "left", "center", t["text"], t["panel"])
    b += wid("epg_now_d1", 1325, 722, 510, 24, 19, "left", "center", t["dim"], t["panel"])
    b += wid("epg_now_d2", 1325, 745, 510, 24, 19, "left", "center", t["dim"], t["panel"])
    b += lbl("À suivre", 1325, 776, 170, 26, 21, t["dim"], t["panel"], "left")
    b += wid("epg_next_time", 1495, 776, 340, 26, 19, "right", "center", t["dim"], t["panel"])
    b += wid("epg_next_t1", 1325, 804, 510, 28, 22, "left", "center", t["dim"], t["panel"])
    b += wid("epg_next_t2", 1325, 832, 510, 24, 20, "left", "center", t["dim"], t["panel"])
    # barre du bas
    b += themes.lab(0, 890, 1920, 190, t["head"], -1) + themes.lab(0, 890, 1920, 2, t["line"], 0)
    b += lbl("Canal :", 60, 910, 90, 35, 24, t["accent"], t["head"], "left")
    b += wid("status", 150, 910, 1700, 35, 24, "left", "center", "#ffffff", t["head"])
    # 4 touches de couleur, meme taille
    b += keys()
    return themes.frame(t, b)

class LiveTV(Base):
    skin = live_skin()

    def __init__(self, session, api):
        global _LAST_OLD
        self.skin = live_skin()
        Base.__init__(self, session, {
            "ok": self.ok, "cancel": self.cancel, "red": self.exit_live, "green": self.retour,
            "yellow": self.toggle_favorite, "blue": self.search,
            "left": self.left, "right": self.right, "up": self.up, "down": self.down,
            "nextBouquet": lambda: self.page(-1), "prevBouquet": lambda: self.page(1)}, "Live TV")
        self.api = api
        self.focus = "bouquets"
        self.bouquets = []
        self.cats = []
        self.channels = []
        self.all_channels = None
        self.all_cat = None
        self.query = ""
        self.channels_seq = 0
        self.old = session.nav.getCurrentlyPlayingServiceReference()
        if not core.is_own(session):
            _LAST_OLD = self.old
        # liste rouverte pendant une lecture WOE2 : on garde la chaine en cours
        self.resume_ch = _LAST_CH if _LAST_CH is not None and core.is_own(session) else None
        self.preview_ref = None
        self.preview_ch = None
        self.preview_seq = 0
        self.keep = False
        self.video = None
        self.info_ch = None
        self.info_seq = 0
        self.preview_timer = eTimer()
        infobar.on_tick(self.preview_timer, self.preview)
        self.info_timer = eTimer()
        infobar.on_tick(self.info_timer, self.request_info)
        self.refresh_timer = eTimer()
        infobar.on_tick(self.refresh_timer, self.auto_refresh)
        self["bouquets_title"] = Label(s(tr("bouquets")))
        self["channels_title"] = Label(s(tr("chlist")))
        self.colors("Exit", "Retour", "Favoris", "chercher")
        for key in ("preview_name", "preview_name2", "epg_now_time", "epg_now_t1", "epg_now_t2",
                    "epg_now_d1", "epg_now_d2", "epg_next_time", "epg_next_t1", "epg_next_t2"):
            self[key] = Label("")
        self["preview_picon"] = Pixmap()
        self["status"] = Label("")
        self["bouquets"] = MenuList([])
        self["channels"] = MenuList([])
        self.onLayoutFinish.append(self.init_video)
        self.onLayoutFinish.append(self.start_info)
        self.onLayoutFinish.append(self.load_bouquets)
        self.onClose.append(self.dead)

    def start_info(self):
        try:
            self["preview_picon"].hide()
        except Exception:
            pass
        self.refresh_timer.start(30000, False)

    def init_video(self):
        # petit ecran d'apercu : le widget video de la box affiche le flux en cours
        try:
            self.video = eVideoWidget(self.instance)
            self.video.setBackgroundColor(gRGB(0xFF000000))
            self.video.setDecoder(0)
            self.video.setFBSize(getDesktop(0).size())
            self.video.move(ePoint(1335, 200))
            self.video.resize(eSize(490, 280))
            self.video.hide()
        except Exception as e:
            self.video = None
            print("[WOE2] preview:", e)

    def dead(self):
        self.info_seq += 1
        for timer in (self.preview_timer, self.info_timer, self.refresh_timer):
            try:
                timer.stop()
            except Exception:
                pass
        try:
            if self.video is not None:
                self.video.hide()
        except Exception:
            pass
        if self.keep:
            return
        self.preview_seq += 1
        if self.preview_ref is not None:
            pr = self.preview_ref
            self.preview_ref = None
            try:
                # l'apercu etait deja la chaine en cours : rien a couper
                if self.old and pr.toString() == self.old.toString():
                    return
            except Exception:
                pass
            try:
                self.session.nav.stopService()
            except Exception:
                pass
            try:
                if self.old:
                    self.session.nav.playService(self.old)
            except Exception:
                pass

    def msg(self, text):
        self.session.open(MessageBox, s(text), MessageBox.TYPE_INFO, timeout=8)

    def _run(self, func, done, *args):
        # reseau hors du thread de l'interface
        def ok(result):
            if self.alive:
                try:
                    done(result)
                except Exception as e:
                    self.msg("%s: %s" % (tr("error"), e))
        def fail(failure):
            if self.alive:
                self.msg("%s: %s" % (tr("error"), failure.getErrorMessage()))
        threads.deferToThread(func, *args).addCallbacks(ok, fail)

    def favs(self):
        try:
            items = conf["fav"] or []
        except KeyError:
            items = []
            conf["fav"] = items
        out = []
        for item in items:
            try:
                out.append((item[0], item[1]))
            except Exception:
                pass
        return out

    def set_status(self, message):
        self["status"].setText(s(message))

    def update_status(self):
        if self.query:
            self.set_status("%s: %s" % (tr("search"), self.query))
        else:
            self.set_status("")

    def left(self):
        if self.focus == "channels":
            self.focus = "bouquets"
            self.update_status()
        else:
            self["bouquets"].up()

    def right(self):
        if self.focus == "bouquets":
            self.focus = "channels"
            self.update_status()
            if not self.channels:
                self.load_channels()
        elif self.channels:
            self["channels"].down()
            self.update_preview()

    def up(self):
        if self.focus == "bouquets":
            self["bouquets"].up()
            self.load_channels()
        else:
            self["channels"].up()
            self.update_preview()

    def down(self):
        if self.focus == "bouquets":
            self["bouquets"].down()
            self.load_channels()
        else:
            self["channels"].down()
            self.update_preview()

    def page(self, step):
        # P+ / P- : page suivante / precedente dans la liste qui a le focus
        if self.focus == "bouquets":
            if step > 0:
                self["bouquets"].pageDown()
            else:
                self["bouquets"].pageUp()
            self.load_channels()
        else:
            if step > 0:
                self["channels"].pageDown()
            else:
                self["channels"].pageUp()
            self.update_preview()

    def ok(self):
        # bouton Open / OK : ouvre le bouquet ou lance la chaine
        if self.focus == "bouquets":
            self.focus = "channels"
            self.load_channels()
            self.update_status()
        else:
            self.play()

    def cancel(self):
        # sortie de la liste : remonte a l'ecran de choix Live TV / Films / Series
        leave_playback(self.session)
        self.close()

    def exit_live(self):
        # touche rouge : retour a l'interface ServerType
        if getattr(self, "sub_open", False):
            infobar.sub_close(self)
            return
        self.cancel()

    def retour(self):
        # touche verte : retour a la liste des bouquets
        if getattr(self, "sub_open", False):
            infobar.sub_close(self)
            return
        self.focus = "bouquets"
        self.update_status()

    def build_bouquets(self, keep=None):
        items = [(tr("all"), "*")]
        if self.favs():
            items.append((tr("favorites"), FAV))
        items += list(self.cats or [])
        self.bouquets = items
        self["bouquets"].setList([s(n) for n, v in self.bouquets] or ["-"])
        if keep is not None:
            for i, (n, v) in enumerate(self.bouquets):
                if v == keep:
                    for _ in range(i):
                        self["bouquets"].down()
                    break

    def load_bouquets(self):
        current = self.current_bouquet()
        keep = current[1] if current else None
        self.set_status(tr("wait"))
        def done(cats):
            self.cats = list(cats or [])
            self.build_bouquets(keep)
            self.load_channels()
        self._run(self.api.categories, done, "live")

    def current_bouquet(self):
        try:
            i = self["bouquets"].getSelectedIndex() or 0
        except Exception:
            i = 0
        if 0 <= i < len(self.bouquets):
            return self.bouquets[i]
        return self.bouquets[0] if self.bouquets else None

    def apply_filter(self):
        if self.all_channels is None:
            self.channels = []
        elif self.query:
            q = self.query.lower()
            self.channels = [item for item in self.all_channels if q in item[0].lower()]
        else:
            self.channels = list(self.all_channels)
        self["channels"].setList([s(n) for n, v in self.channels] or ["-"])
        self.update_preview()

    def load_channels(self):
        bq = self.current_bouquet()
        if not bq:
            self.all_channels = None
            self.all_cat = None
            self.channels = []
            self["channels"].setList(["-"])
            self.update_preview()
            return
        name, cat = bq
        if cat == FAV:
            self.all_channels = self.favs()
            self.all_cat = FAV
            self.apply_filter()
            return
        self.channels_seq += 1
        seq = self.channels_seq
        self["channels"].setList([s(tr("wait"))])
        self.set_status("%s: %s" % (tr("wait"), name))
        def done(items):
            if seq != self.channels_seq:
                return
            self.all_channels = items or []
            self.all_cat = cat
            self.apply_filter()
            self.set_status(self.channels[0][0] if self.channels else "")
            if self.resume_ch is not None:
                self.select_resume()
        self._run(self.api.channels, done, "live", cat)

    def select_resume(self):
        # selectionne la chaine deja en lecture et evite de relancer l'apercu
        ch = self.resume_ch
        self.resume_ch = None
        for i, item in enumerate(self.channels):
            if item[0] == ch[0] and item[1] == ch[1]:
                for _ in range(i):
                    self["channels"].down()
                self.preview_ch = ch
                self.preview_ref = self.old
                if self.video is not None:
                    self.video.show()
                self.update_preview()
                return

    def current_channel(self):
        try:
            i = self["channels"].getSelectedIndex() or 0
        except Exception:
            i = 0
        if 0 <= i < len(self.channels):
            return self.channels[i]
        return self.channels[0] if self.channels else None

    def update_preview(self):
        info_keys = ("epg_now_time", "epg_now_t1", "epg_now_t2", "epg_now_d1", "epg_now_d2",
                     "epg_next_time", "epg_next_t1", "epg_next_t2")
        ch = self.current_channel()
        if not ch:
            for key in ("preview_name", "preview_name2") + info_keys:
                self[key].setText("")
            try:
                self["preview_picon"].hide()
            except Exception:
                pass
            self.set_status("")
            return
        a, b = wrap2(ch[0], 22, 24)
        self.lcd_title = ch[0]
        self.lcd_sub = tr("channel")
        self["preview_name"].setText(s(a))
        self["preview_name2"].setText(s(b))
        self.set_status(ch[0])
        try:
            self.preview_timer.start(350, True)
        except Exception as e:
            print("[WOE2] preview timer:", e)
        if self.info_ch != ch:
            self.info_ch = ch
            self.info_seq += 1
            try:
                self["preview_picon"].hide()
            except Exception:
                pass
            for key in info_keys:
                self[key].setText("")
            self["epg_now_time"].setText(s(tr("now")))
            self["epg_now_t1"].setText(s(tr("wait")))
            try:
                self.info_timer.start(500, True)
            except Exception as e:
                print("[WOE2] info timer:", e)

    def auto_refresh(self):
        if self.alive and self.current_channel():
            self.request_info()

    def request_info(self):
        # picon + EPG de la chaine selectionnee (reseau hors de l'interface)
        ch = self.current_channel()
        if not ch or not self.alive:
            return
        name = ch[0]
        self.info_seq += 1
        seq = self.info_seq
        def done(result):
            if seq != self.info_seq or not self.alive:
                return
            try:
                self.show_info(*result)
            except Exception as e:
                print("[WOE2] info:", e)
        def fail(failure):
            if seq == self.info_seq and self.alive:
                self.show_info("", None, None)
        threads.deferToThread(self.info_worker, name).addCallbacks(done, fail)

    def info_worker(self, name):
        logo = ""
        try:
            url = self.api.logo(name) or ""
        except Exception:
            url = ""
        if url:
            try:
                logo = core.logo_file(url)
            except Exception:
                logo = ""
        try:
            epg = self.api.epg(name) or []
        except Exception:
            epg = []
        cur, nxt = now_next(epg)
        return logo, cur, nxt

    def show_info(self, logo, cur, nxt):
        try:
            if logo:
                self["preview_picon"].instance.setPixmapFromFile(s(logo))
                self["preview_picon"].show()
            else:
                self["preview_picon"].hide()
        except Exception:
            pass
        if cur:
            a, b = wrap2(cur[2], 34, 40)
            c, d = wrap2(cur[3], 46, 48)
            self["epg_now_time"].setText(s("%s  %s - %s" % (tr("now"), hm(cur[0]), hm(cur[1]))))
            self["epg_now_t1"].setText(s(a))
            self["epg_now_t2"].setText(s(b))
            self["epg_now_d1"].setText(s(c))
            self["epg_now_d2"].setText(s(d))
        else:
            self["epg_now_time"].setText(s(tr("now")))
            self["epg_now_t1"].setText(s(tr("no_epg")))
            self["epg_now_t2"].setText("")
            self["epg_now_d1"].setText("")
            self["epg_now_d2"].setText("")
        if nxt:
            a, b = wrap2(nxt[2], 34, 40)
            self["epg_next_time"].setText(s("%s  %s - %s" % (tr("next"), hm(nxt[0]), hm(nxt[1]))))
            self["epg_next_t1"].setText(s(a))
            self["epg_next_t2"].setText(s(b))
        else:
            self["epg_next_time"].setText(s(tr("next")))
            self["epg_next_t1"].setText("")
            self["epg_next_t2"].setText("")

    def preview(self):
        # lance la chaine selectionnee en arriere-plan : elle s'affiche dans le petit ecran
        ch = self.current_channel()
        if not ch or not self.alive:
            return
        name, cmd = ch
        if self.preview_ch == (name, cmd) and self.preview_ref is not None:
            return
        self.preview_seq += 1
        seq = self.preview_seq
        def start(url):
            if seq != self.preview_seq or not self.alive:
                return
            try:
                ref = eServiceReference(int(conf["player"]), 0, s(url))
                ref.setName(s(name))
                self.session.nav.playService(ref)
                self.preview_ref = ref
                self.preview_ch = (name, cmd)
                if self.video is not None:
                    self.video.show()
            except Exception as e:
                print("[WOE2] preview:", e)
        def fail(failure):
            print("[WOE2] preview:", failure.getErrorMessage())
        threads.deferToThread(self.api.resolve, cmd).addCallbacks(start, fail)

    def toggle_favorite(self):
        ch = self.current_channel()
        if not ch:
            return
        name, cmd = ch[0], ch[1]
        items = self.favs()
        key_cmd = list(cmd) if isinstance(cmd, (list, tuple)) else cmd
        found = -1
        for i, (n, c) in enumerate(items):
            c2 = list(c) if isinstance(c, (list, tuple)) else c
            if n == name and c2 == key_cmd:
                found = i
                break
        if found >= 0:
            del items[found]
            text = "%s: %s" % (tr("fav_del"), name)
        else:
            items.append((name, cmd))
            text = "%s: %s" % (tr("fav_add"), name)
        conf["fav"] = [[n, list(c) if isinstance(c, (list, tuple)) else c] for n, c in items]
        core.save()
        bq = self.current_bouquet()
        keep = bq[1] if bq else None
        self.build_bouquets(keep)
        if self.all_cat == FAV:
            self.all_channels = self.favs()
            self.apply_filter()
        self.set_status(text)

    def search(self):
        def entered(value):
            self.query = (value or "").strip()
            self.focus = "channels"
            bq = self.current_bouquet()
            if bq and self.all_cat == bq[1] and self.all_channels is not None:
                self.apply_filter()
            else:
                self.load_channels()
            self.update_status()
        self.session.openWithCallback(entered, VirtualKeyBoard, title=s(tr("search")), text=s(self.query))

    def open_bar(self, name):
        # infobar WOE2 en plein ecran, ouverte par-dessus la liste (mise en pause par Enigma2)
        self.session.openWithCallback(self.bar_closed, LiveInfo, self.api, name)

    def bar_closed(self, back=False):
        # l'infobar vient de se fermer et la liste est revenue au premier plan.
        # EXIT (back=True) : on quitte la lecture et on ferme aussi la liste -> Live / VOD / Series
        if not back:
            return
        leave_playback(self.session)
        self.keep = True
        self.close()

    def play_ref(self, name, cmd):
        self.keep = True
        def start(url):
            global _LAST_CH
            try:
                ref = eServiceReference(int(conf["player"]), 0, s(url))
                ref.setName(s(name))
                self.session.nav.playService(ref)
                _LAST_CH = (name, cmd)
                core.play_own(self.session, ref)
                self.open_bar(name)
            except Exception as e:
                self.keep = False
                self.msg("%s: %s" % (tr("error"), e))
        self._run(self.api.resolve, start, cmd)

    def play(self):
        # OK / Open : la chaine de l'apercu passe en plein ecran
        global _LAST_CH
        ch = self.current_channel()
        if not ch:
            return
        if self.preview_ch == (ch[0], ch[1]) and self.preview_ref is not None:
            self.keep = True
            _LAST_CH = (ch[0], ch[1])
            core.play_own(self.session, self.preview_ref)
            self.open_bar(ch[0])
            return
        self.play_ref(ch[0], ch[1])
