# -*- coding: utf-8 -*-
# ecran Series : carte 1 = liste des series (defilement horizontal), carte 2 = affiche + infos de la serie,
# carte 3 = episodes de la serie (affiche + numero)
from __future__ import print_function
from enigma import ePoint, eTimer
from twisted.internet import threads
from Components.Label import Label
from Components.Pixmap import Pixmap
from Tools.LoadPixmap import LoadPixmap
from . import core, infobar
from .core import tr
from .ui import Base, IMG, s, clip, wrap_lines
from .vod import (vod_skin, poster_label, GENRE_SLOTS, GENRE_X, GENRE_STEP, GENRE_Y, BACKDROP_W, BACKDROP_H,
                  POSTER_SLOTS, POSTER_X, POSTER_Y, POSTER_W, POSTER_H, POSTER_STEP)
from .player import Player

class Series(Base):
    skin = vod_skin()

    def __init__(self, session, api):
        self.skin = vod_skin()
        Base.__init__(self, session, {
            "ok": self.ok, "red": self.close, "blue": self.info, "showEventInfo": self.info,
            "left": self.left, "right": self.right, "up": self.up, "down": self.down,
            "nextBouquet": lambda: self.page(-1), "prevBouquet": lambda: self.page(1)}, "SERIES")
        self.api = api
        self.focus = "shows"
        self.shows = []
        self.show_index = 0
        self.show_offset = 0
        self.show_seq = 0
        self.episodes = []
        self.ep_index = 0
        self.ep_offset = 0
        self.ep_seq = 0
        self.info_seq = 0
        self.poster_seq = 0
        self.poster_url = ""
        self.placeholder = LoadPixmap(IMG + "vod_no_poster.png")
        self["genre_focus"] = Pixmap()
        self["backdrop"] = Pixmap()
        self["poster_focus"] = Pixmap()
        for i in range(GENRE_SLOTS):
            self["genre%d" % i] = Label("")
        for key in ("mv_title", "mv_meta", "plot0", "plot1", "plot2", "plot3", "page", "status"):
            self[key] = Label("")
        for i in range(POSTER_SLOTS):
            self["poster%d" % i] = Pixmap()
            self["ptitle%d" % i] = Label("")
        self["key_red"] = Label(s("Exit"))
        self.timer = eTimer()
        infobar.on_tick(self.timer, self.request_show)
        self.onLayoutFinish.append(self.start)
        self.onClose.append(self.dead)

    def dead(self):
        self.show_seq += 1
        self.ep_seq += 1
        self.info_seq += 1
        self.poster_seq += 1
        try:
            self.timer.stop()
        except Exception:
            pass

    def _alive(self):
        # un ecran ferme perd ses attributs (Screen.__doClose) avant la fin des threads
        return getattr(self, "alive", False)

    def _run(self, func, done, *args):
        def ok(result):
            if self._alive():
                try:
                    done(result)
                except Exception as e:
                    print("[WOE2] series:", e)
        def fail(failure):
            if self._alive():
                try:
                    self["status"].setText(s("%s: %s" % (tr("error"), failure.getErrorMessage())))
                except Exception:
                    pass
        threads.deferToThread(func, *args).addCallbacks(ok, fail)

    def start(self):
        self.render_shows()
        self.clear_episodes()
        self["status"].setText(s(tr("wait")))
        def done(items):
            self.shows = list(items or [])
            self.show_index = 0
            self.show_offset = 0
            self.render_shows()
            if self.shows:
                self["status"].setText("")
                self.schedule_info()
            else:
                self["status"].setText(s(tr("no_series")))
        self._run(self.api.shows, done)

    # ----- carte 1 : liste des series -----
    def render_shows(self):
        n = len(self.shows)
        if not n:
            for i in range(GENRE_SLOTS):
                self["genre%d" % i].setText("")
                self["genre%d" % i].hide()
            self["genre_focus"].hide()
            return
        if self.show_index < self.show_offset:
            self.show_offset = self.show_index
        if self.show_index >= self.show_offset + GENRE_SLOTS:
            self.show_offset = self.show_index - GENRE_SLOTS + 1
        self.show_offset = max(0, min(self.show_offset, max(0, n - GENRE_SLOTS)))
        for i in range(GENRE_SLOTS):
            idx = self.show_offset + i
            widget = self["genre%d" % i]
            if idx < n:
                widget.setText(s(clip(self.shows[idx].get("name"), 16)))
                widget.show()
            else:
                widget.setText("")
                widget.hide()
        x = GENRE_X + (self.show_index - self.show_offset) * GENRE_STEP
        self["genre_focus"].instance.move(ePoint(x, GENRE_Y))
        self["genre_focus"].show()

    # ----- carte 3 : episodes -----
    def clear_episodes(self):
        self.episodes = []
        self.ep_index = 0
        self.ep_offset = 0
        self.ep_seq += 1
        self.poster_seq += 1
        for i in range(POSTER_SLOTS):
            self["poster%d" % i].hide()
            self["ptitle%d" % i].setText("")
            self["ptitle%d" % i].hide()
        self["poster_focus"].hide()
        self["page"].setText("")

    def render_episodes(self):
        n = len(self.episodes)
        if not n:
            self.clear_episodes()
            return
        if self.ep_index < self.ep_offset:
            self.ep_offset = self.ep_index
        if self.ep_index >= self.ep_offset + POSTER_SLOTS:
            self.ep_offset = self.ep_index - POSTER_SLOTS + 1
        self.ep_offset = max(0, min(self.ep_offset, max(0, n - POSTER_SLOTS)))
        for i in range(POSTER_SLOTS):
            idx = self.ep_offset + i
            poster, title = self["poster%d" % i], self["ptitle%d" % i]
            if idx < n:
                poster.instance.setPixmap(self.placeholder)
                poster.show()
                ep = self.episodes[idx]
                title.setText(s(poster_label(ep.get("label") or ep.get("name"))))
                title.show()
            else:
                poster.hide()
                title.setText("")
                title.hide()
        slot = self.ep_index - self.ep_offset
        self["poster_focus"].instance.move(ePoint(POSTER_X + slot * POSTER_STEP - 10, POSTER_Y - 10))
        self["poster_focus"].show()
        pages = (n + POSTER_SLOTS - 1) // POSTER_SLOTS
        self["page"].setText("%d / %d" % (self.ep_index // POSTER_SLOTS + 1, pages) if pages > 1 else "")
        self.load_posters()

    def episode_poster(self, ep, fallback):
        url = ep.get("poster") or fallback or ""
        if not url:
            return ""
        try:
            return core.image_file(url, POSTER_W, POSTER_H, "fit", "vod_posters")
        except Exception:
            return ""

    def load_posters(self):
        start = self.ep_offset
        items = self.episodes[start:start + POSTER_SLOTS]
        if not items:
            return
        self.poster_seq += 1
        seq = self.poster_seq
        fallback = self.poster_url
        def work(items):
            return [self.episode_poster(ep, fallback) for ep in items]
        def done(paths):
            if seq != self.poster_seq or not self._alive():
                return
            for i, path in enumerate(paths):
                if start + i >= len(self.episodes):
                    break
                widget = self["poster%d" % i]
                try:
                    if path:
                        widget.instance.setPixmapFromFile(s(path))
                    else:
                        widget.instance.setPixmap(self.placeholder)
                except Exception:
                    pass
        def fail(failure):
            pass
        threads.deferToThread(work, items).addCallbacks(done, fail)

    # ----- carte 2 : affiche et informations de la serie -----
    def schedule_info(self):
        try:
            self.timer.start(280, True)
        except Exception:
            pass

    def request_show(self):
        if not self._alive() or not self.shows:
            return
        show = self.shows[self.show_index]
        self.show_seq += 1
        seq = self.show_seq
        title = show.get("name") or ""
        self.lcd_title = "SERIES"
        self.lcd_sub = clip(title, 28)
        self["mv_title"].setText(s(clip(title, 46)))
        self["mv_meta"].setText("")
        for k in range(4):
            self["plot%d" % k].setText("")
        self["backdrop"].hide()
        self["status"].setText(s(tr("wait")))
        api = self.api
        def work():
            info = {}
            try:
                info = api.show_info(show) or {}
            except Exception:
                info = {}
            back_url = info.get("backdrop") or show.get("backdrop") or ""
            poster_url = info.get("poster") or show.get("poster") or ""
            path = ""
            try:
                if back_url:
                    path = core.image_file(back_url, BACKDROP_W, BACKDROP_H, "fill", "vod_backdrops")
                elif poster_url:
                    # pas d'image large : l'affiche est centree dans la carte
                    path = core.image_file(poster_url, BACKDROP_W, BACKDROP_H, "fit", "vod_backdrops")
            except Exception:
                path = ""
            return info, poster_url, path
        def done(result):
            if seq != self.show_seq or not self._alive():
                return
            info, poster_url, path = result
            self.poster_url = poster_url
            self.apply_info(show, info, path)
        def fail(failure):
            if seq == self.show_seq and self._alive():
                self.apply_info(show, {}, "")
        threads.deferToThread(work).addCallbacks(done, fail)

    def apply_info(self, show, info, path):
        def pick(key):
            value = info.get(key)
            if value in (None, ""):
                value = show.get(key)
            return u"" if value in (None, "") else u"%s" % (value,)
        title = pick("name")
        self["mv_title"].setText(s(clip(title, 46)))
        bits = []
        year = " ".join(pick("year").split())[:4]
        if year:
            bits.append(year)
        rating = pick("rating").strip()
        if rating and rating not in ("0", "0.0"):
            bits.append(u"%s/10" % rating[:3])
        genre = pick("genre")
        if genre.strip():
            bits.append(clip(genre, 36))
        self["mv_meta"].setText(s(u"  |  ".join(bits)))
        lines = wrap_lines(pick("plot"), 62, 4, True)
        for k in range(4):
            self["plot%d" % k].setText(s(lines[k] if k < len(lines) else u""))
        if path:
            try:
                self["backdrop"].instance.setPixmapFromFile(s(path))
                self["backdrop"].show()
            except Exception:
                self["backdrop"].hide()
        else:
            self["backdrop"].hide()
        self["status"].setText("")
        self.episodes = list(info.get("episodes") or [])
        self.ep_index = 0
        self.ep_offset = 0
        if not self.episodes:
            self.clear_episodes()
            self["status"].setText(s(tr("no_series")))
        else:
            self.render_episodes()

    # ----- navigation -----
    def left(self):
        if self.focus == "shows":
            if self.show_index > 0:
                self.show_index -= 1
                self.select_show()
        elif self.ep_index > 0:
            self.ep_index -= 1
            self.render_episodes()

    def right(self):
        if self.focus == "shows":
            if self.show_index < len(self.shows) - 1:
                self.show_index += 1
                self.select_show()
        elif self.ep_index < len(self.episodes) - 1:
            self.ep_index += 1
            self.render_episodes()

    def up(self):
        if self.focus == "episodes":
            self.focus = "shows"

    def down(self):
        if self.focus == "shows":
            self.focus = "episodes"

    def ok(self):
        if self.focus == "shows":
            self.focus = "episodes"
        else:
            self.play()

    def page(self, step):
        if self.focus == "shows":
            if not self.shows:
                return
            target = max(0, min(self.show_index + step * GENRE_SLOTS, len(self.shows) - 1))
            if target != self.show_index:
                self.show_index = target
                self.select_show()
        else:
            if not self.episodes:
                return
            target = max(0, min(self.ep_index + step * POSTER_SLOTS, len(self.episodes) - 1))
            if target != self.ep_index:
                self.ep_index = target
                self.render_episodes()

    def select_show(self):
        # nouvelle serie : efface les episodes, recharge l'info et les episodes
        self.render_shows()
        self.clear_episodes()
        self.schedule_info()

    def info(self):
        if self.shows:
            self.run(core.tmdb, self.msg, self.shows[self.show_index].get("name") or "")

    def play(self):
        if not self.episodes:
            return
        entries = [(e.get("name") or "", e.get("cmd")) for e in self.episodes]
        self.session.open(Player, self.api, entries, self.ep_index, self.episodes)
