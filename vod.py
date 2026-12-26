# -*- coding: utf-8 -*-
# ecran VOD : carte genres (defilement horizontal), carte backdrop du film, carte affiches des films
from __future__ import print_function
from enigma import ePoint, eTimer
from twisted.internet import threads
from Components.Label import Label
from Components.Pixmap import Pixmap
from Tools.LoadPixmap import LoadPixmap
from . import core, infobar, themes
from .core import conf, tr
from .ui import Base, IMG, s, png, text, clip, wrap_lines
from .player import Player

GENRE_CARD = (100, 36, 1720, 100)
GENRE_SLOTS, GENRE_X, GENRE_W, GENRE_STEP, GENRE_Y, GENRE_H = 6, 160, 250, 270, 52, 68
BACKDROP_CARD = (100, 164, 1720, 392)
BACKDROP_X, BACKDROP_Y, BACKDROP_W, BACKDROP_H = 130, 180, 640, 360
POSTER_CARD = (100, 584, 1720, 420)
POSTER_SLOTS, POSTER_X, POSTER_W, POSTER_H, POSTER_STEP, POSTER_Y = 6, 250, 200, 300, 244, 606

def poster_label(name):
    # nom sous une affiche : 3 lignes de 17 caracteres pour tenir dans la largeur
    return u"\n".join(wrap_lines(name, 17, 3, True))

def vod_skin():
    t = themes.current(conf)
    # trois cartes plates aux couleurs du theme
    b = ""
    for card, color in ((GENRE_CARD, t["accent"]), (BACKDROP_CARD, t["accent2"]), (POSTER_CARD, t["accent"])):
        x, y, w, h = card
        b += themes.lab(x, y, w, h, t["panel"], 1) + themes.lab(x, y + h - 2, w, 2, color, 2)
    # carte genre : 6 genres visibles qui defilent horizontalement
    b += png("vod_genre_focus.png", GENRE_X, GENRE_Y, GENRE_W, GENRE_H, 3, "genre_focus")
    for i in range(GENRE_SLOTS):
        b += text("genre%d" % i, GENRE_X + i * GENRE_STEP, GENRE_Y, GENRE_W, GENRE_H, 26, "center", t["text"])
    # carte backdrop : image 16:9 + titre, infos et synopsis
    b += png("vod_no_backdrop.png", BACKDROP_X, BACKDROP_Y, BACKDROP_W, BACKDROP_H, 1)
    b += '<widget name="backdrop" position="%d,%d" size="%d,%d" alphatest="blend" zPosition="2"/>' % (
        BACKDROP_X, BACKDROP_Y, BACKDROP_W, BACKDROP_H)
    b += text("mv_title", 800, 196, 970, 72, 48, "left", t["text"], bold=True)
    b += text("mv_meta", 800, 274, 970, 44, 30, "left", t["accent"])
    for i in range(4):
        b += text("plot%d" % i, 800, 336 + i * 42, 970, 40, 26, "left", t["dim"])
    # carte affiches : 6 affiches visibles qui defilent horizontalement
    for i in range(POSTER_SLOTS):
        x = POSTER_X + i * POSTER_STEP
        b += '<widget name="poster%d" position="%d,%d" size="%d,%d" alphatest="blend" zPosition="2"/>' % (
            i, x, POSTER_Y, POSTER_W, POSTER_H)
        # titre sur 3 lignes sous l'affiche, en entier
        b += text("ptitle%d" % i, x, 912, POSTER_W, 84, 18, "center", t["text"])
    b += png("vod_poster_focus.png", POSTER_X - 10, POSTER_Y - 10, POSTER_W + 20, POSTER_H + 20, 3, "poster_focus")
    b += text("status", 100, 760, 1720, 60, 34, "center", t["accent"])
    b += text("page", 700, 1016, 400, 48, 30, "center", t["dim"])
    b += text("key_red", 100, 1016, 400, 48, 30, "left", "#00ff6060")
    b += text("title", 1400, 1016, 420, 48, 30, "right", t["dim"])
    return themes.frame(t, b)

class Vod(Base):
    skin = vod_skin()

    def __init__(self, session, api):
        self.skin = vod_skin()
        Base.__init__(self, session, {
            "ok": self.ok, "red": self.close,
            "left": self.left, "right": self.right, "up": self.up, "down": self.down,
            "nextBouquet": lambda: self.page(-1), "prevBouquet": lambda: self.page(1)}, "VOD")
        self.api = api
        self.focus = "genre"
        self.genres = []
        self.genre_index = 0
        self.genre_offset = 0
        self.movies = []
        self.movie_index = 0
        self.movie_offset = 0
        self.movie_seq = 0
        self.info_seq = 0
        self.poster_seq = 0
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
        infobar.on_tick(self.timer, self.update_info)
        self.onLayoutFinish.append(self.start)
        self.onClose.append(self.dead)

    def dead(self):
        self.movie_seq += 1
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
                    print("[WOE2] vod:", e)
        def fail(failure):
            if self._alive():
                try:
                    self["status"].setText(s("%s: %s" % (tr("error"), failure.getErrorMessage())))
                except Exception:
                    pass
        threads.deferToThread(func, *args).addCallbacks(ok, fail)

    def start(self):
        self.hide_movies()
        self["status"].setText(s(tr("wait")))
        def done(cats):
            cats = list(cats or []) or [(tr("all"), "*")]
            self.genres = cats
            self.genre_index = 0
            self.genre_offset = 0
            self.render_genres()
            self.load_movies()
        self._run(self.api.categories, done, "vod")

    # ----- carte genres -----
    def render_genres(self):
        n = len(self.genres)
        if not n:
            for i in range(GENRE_SLOTS):
                self["genre%d" % i].setText("")
                self["genre%d" % i].hide()
            self["genre_focus"].hide()
            return
        if self.genre_index < self.genre_offset:
            self.genre_offset = self.genre_index
        if self.genre_index >= self.genre_offset + GENRE_SLOTS:
            self.genre_offset = self.genre_index - GENRE_SLOTS + 1
        self.genre_offset = max(0, min(self.genre_offset, max(0, n - GENRE_SLOTS)))
        for i in range(GENRE_SLOTS):
            idx = self.genre_offset + i
            widget = self["genre%d" % i]
            if idx < n:
                widget.setText(s(clip(self.genres[idx][0], 15)))
                widget.show()
            else:
                widget.setText("")
                widget.hide()
        x = GENRE_X + (self.genre_index - self.genre_offset) * GENRE_STEP
        self["genre_focus"].instance.move(ePoint(x, GENRE_Y))
        self["genre_focus"].show()

    # ----- carte affiches -----
    def hide_movies(self):
        for i in range(POSTER_SLOTS):
            self["poster%d" % i].hide()
            self["ptitle%d" % i].setText("")
            self["ptitle%d" % i].hide()
        self["poster_focus"].hide()
        self["page"].setText("")

    def load_movies(self):
        if not self.genres:
            return
        self.movie_seq += 1
        seq = self.movie_seq
        self.info_seq += 1
        self.poster_seq += 1
        try:
            self.timer.stop()
        except Exception:
            pass
        self.movies = []
        self.movie_index = 0
        self.movie_offset = 0
        self.hide_movies()
        self["status"].setText(s(tr("wait")))
        self["mv_title"].setText("")
        self["mv_meta"].setText("")
        for k in range(4):
            self["plot%d" % k].setText("")
        self["backdrop"].hide()
        _, cat = self.genres[self.genre_index]
        def done(items):
            if seq != self.movie_seq:
                return
            self.movies = list(items or [])
            self.movie_index = 0
            self.movie_offset = 0
            self.render_posters()
            if self.movies:
                self["status"].setText("")
                self.schedule_info()
            else:
                self["status"].setText(s(tr("no_vod")))
        self._run(self.api.vod, done, cat)

    def render_posters(self):
        n = len(self.movies)
        if not n:
            self.hide_movies()
            return
        if self.movie_index < self.movie_offset:
            self.movie_offset = self.movie_index
        if self.movie_index >= self.movie_offset + POSTER_SLOTS:
            self.movie_offset = self.movie_index - POSTER_SLOTS + 1
        self.movie_offset = max(0, min(self.movie_offset, max(0, n - POSTER_SLOTS)))
        for i in range(POSTER_SLOTS):
            idx = self.movie_offset + i
            poster, title = self["poster%d" % i], self["ptitle%d" % i]
            if idx < n:
                poster.instance.setPixmap(self.placeholder)
                poster.show()
                title.setText(s(poster_label(self.movies[idx].get("name"))))
                title.show()
            else:
                poster.hide()
                title.setText("")
                title.hide()
        slot = self.movie_index - self.movie_offset
        self["poster_focus"].instance.move(ePoint(POSTER_X + slot * POSTER_STEP - 10, POSTER_Y - 10))
        self["poster_focus"].show()
        pages = (n + POSTER_SLOTS - 1) // POSTER_SLOTS
        self["page"].setText("%d / %d" % (self.movie_index // POSTER_SLOTS + 1, pages) if pages > 1 else "")
        self.load_posters()

    def poster_path(self, item):
        url = item.get("poster") or ""
        if not url:
            return ""
        try:
            return core.image_file(url, POSTER_W, POSTER_H, "fit", "vod_posters")
        except Exception:
            return ""

    def load_posters(self):
        start = self.movie_offset
        items = self.movies[start:start + POSTER_SLOTS]
        if not items:
            return
        self.poster_seq += 1
        seq = self.poster_seq
        def done(paths):
            if seq != self.poster_seq or not self._alive():
                return
            for i, path in enumerate(paths):
                if start + i >= len(self.movies):
                    break
                widget = self["poster%d" % i]
                try:
                    if path:
                        widget.instance.setPixmapFromFile(s(path))
                    else:
                        widget.instance.setPixmap(self.placeholder)
                except Exception:
                    pass
        def work(items):
            return [self.poster_path(item) for item in items]
        def fail(failure):
            pass
        threads.deferToThread(work, items).addCallbacks(done, fail)

    # ----- carte backdrop -----
    def schedule_info(self):
        try:
            self.timer.start(280, True)
        except Exception:
            pass

    def update_info(self):
        if not self._alive() or not self.movies:
            return
        item = self.movies[self.movie_index]
        self.info_seq += 1
        seq = self.info_seq
        self["mv_title"].setText(s(clip(item.get("name"), 46)))
        self["mv_meta"].setText("")
        for k in range(4):
            self["plot%d" % k].setText("")
        self["backdrop"].hide()
        def work(item):
            info = {}
            try:
                info = self.api.vod_info(item) or {}
            except Exception:
                info = {}
            url = info.get("backdrop") or item.get("backdrop") or item.get("poster") or ""
            path = ""
            if url:
                try:
                    path = core.image_file(url, BACKDROP_W, BACKDROP_H, "fill", "vod_backdrops")
                except Exception:
                    path = ""
            return info, path
        def done(result):
            if seq != self.info_seq or not self._alive():
                return
            info, path = result
            self.show_info(item, info, path)
        def fail(failure):
            if seq == self.info_seq and self._alive():
                self.show_info(item, {}, "")
        threads.deferToThread(work, item).addCallbacks(done, fail)

    def show_info(self, item, info, path):
        def pick(key):
            value = info.get(key)
            if value in (None, ""):
                value = item.get(key)
            return u"" if value in (None, "") else u"%s" % (value,)
        title = pick("title") or u"%s" % (item.get("name") or u"",)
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

    # ----- navigation -----
    def left(self):
        if self.focus == "genre":
            if self.genre_index > 0:
                self.genre_index -= 1
                self.render_genres()
                self.load_movies()
        elif self.movie_index > 0:
            self.movie_index -= 1
            self.render_posters()
            self.schedule_info()

    def right(self):
        if self.focus == "genre":
            if self.genre_index < len(self.genres) - 1:
                self.genre_index += 1
                self.render_genres()
                self.load_movies()
        elif self.movie_index < len(self.movies) - 1:
            self.movie_index += 1
            self.render_posters()
            self.schedule_info()

    def up(self):
        if self.focus == "posters":
            self.focus = "genre"

    def down(self):
        if self.focus == "genre":
            self.focus = "posters"

    def ok(self):
        if self.focus == "genre":
            self.focus = "posters"
        else:
            self.play()

    def page(self, step):
        if self.focus != "posters" or not self.movies:
            return
        target = max(0, min(self.movie_index + step * POSTER_SLOTS, len(self.movies) - 1))
        if target != self.movie_index:
            self.movie_index = target
            self.render_posters()
            self.schedule_info()

    def play(self):
        if not self.movies:
            return
        entries = [(m.get("name") or u"", m.get("cmd")) for m in self.movies]
        self.session.open(Player, self.api, entries, self.movie_index, self.movies)
