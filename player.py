# -*- coding: utf-8 -*-
# lecteur films / episodes : infobar WOE2 transparente, haut / bas pour changer de titre
from __future__ import print_function
import time
from enigma import eServiceReference, eTimer
from twisted.internet import threads
from Components.ActionMap import ActionMap
from . import core, infobar
from .core import conf, tr
from .ui import Base, s

PAGE = 10   # elements sautes par P+ / P-

class Player(Base):
    # skin transparent (infobar.skin) : seul le bandeau est dessine, la video reste en plein ecran
    skin = infobar.skin(True)

    def __init__(self, session, api, items, index, extra=None):
        Base.__init__(self, session, {"up": lambda: self.move(-1), "down": lambda: self.move(1), "ok": self.ok_key,
                                      "left": lambda: self.move(-1), "right": lambda: self.move(1),
                                      "cancel": self.cancel_key,
                                      "nextBouquet": lambda: self.zap(-PAGE), "prevBouquet": lambda: self.zap(PAGE)})
        self["subtitleActions"] = ActionMap(["InfobarSubtitleSelectionActions"],
                                           {"subtitleSelection": self.subtitle}, 1)
        self.api, self.entries, self.index = api, items, index
        self.extra = extra or []
        self.old = session.nav.getCurrentlyPlayingServiceReference()
        self.shown = False
        self.until = 0
        self.detail = {}
        self.detail_seq = 0
        infobar.widgets(self)
        self.timer = eTimer()
        infobar.on_tick(self.timer, self.tick)
        self.onLayoutFinish.append(self.begin)
        self.onClose.append(self.restore)

    def begin(self):
        self.zap(0)

    def banner(self):
        self.shown = True
        self.until = time.time() + 9
        self.render()
        self.load_detail()
        self.timer.start(1000, False)

    def subtitle(self):
        # touche SUBTITLES : panneau de choix par-dessus la video
        infobar.sub_open(self)

    def move(self, step):
        if getattr(self, "sub_open", False):
            infobar.sub_move(self, step)
        else:
            self.zap(step)

    def ok_key(self):
        if getattr(self, "sub_open", False):
            infobar.sub_choose(self)
        else:
            self.banner()

    def cancel_key(self):
        if getattr(self, "sub_open", False):
            infobar.sub_close(self)
        else:
            self.close()

    def tick(self):
        if not getattr(self, "alive", False) or getattr(self, "sub_open", False):
            return
        if time.time() >= self.until:
            self.hide_bar()
            return
        self["info_time"].setText(s(infobar.clock_text()))
        pos = self.position()
        if pos:
            infobar.set_bar(self, pos[0] / float(pos[1]))

    def hide_bar(self):
        self.shown = False
        self.timer.stop()
        infobar.clear(self)

    def position(self):
        try:
            svc = self.session.nav.getCurrentService()
            if svc is not None:
                pos = svc.playbackPosition()
                if pos and pos[1] and pos[1] > 0 and pos[0] is not None and pos[0] >= 0:
                    return pos[0], pos[1]
        except Exception:
            pass
        return None

    def load_detail(self):
        idx = self.index
        if idx in self.detail:
            return
        item = self.extra[idx] if idx < len(self.extra) else None
        self.detail_seq += 1
        seq = self.detail_seq
        api = self.api
        cached = dict(item) if isinstance(item, dict) else {}
        def work():
            data = dict(cached)
            if isinstance(item, dict):
                try:
                    for k, v in (api.vod_info(item) or {}).items():
                        if v and not data.get(k):
                            data[k] = v
                except Exception:
                    pass
            url = data.get("poster") or data.get("backdrop") or ""
            if url:
                try:
                    path = core.logo_file(url, 280, 178)
                except Exception:
                    path = ""
                if path:
                    data["logo"] = path
            return data
        def done(data):
            if seq != self.detail_seq or not getattr(self, "alive", False):
                return
            self.detail[idx] = data
            if idx == self.index and self.shown:
                self.render()
        def fail(failure):
            pass
        threads.deferToThread(work).addCallbacks(done, fail)

    def render(self):
        name = self.entries[self.index][0] if self.entries else ""
        detail = self.detail.get(self.index) or {}
        self["arrow_l"].setText(s("<"))
        self["arrow_r"].setText(s(">"))
        self["now_key"].setText(s(tr("now")))
        self["next_key"].setText(s(tr("next")))
        self["info_num"].setText(s(str(self.index + 1)))
        self["num_bg"].show()
        title = detail.get("title") or name
        self.lcd_title = title
        self["info_name"].setText(s(infobar.clip_text(title, 44)))
        bits = []
        year = " ".join(("%s" % (detail.get("year") or "",)).split())[:4]
        if year:
            bits.append(year)
        rating = ("%s" % (detail.get("rating") or "",)).strip()
        if rating and rating not in ("0", "0.0"):
            bits.append("%s/10" % rating[:3])
        genre = "%s" % (detail.get("genre") or "",)
        if genre.strip():
            bits.append(infobar.clip_text(genre, 28))
        self.lcd_sub = "  |  ".join(bits)
        self["info_meta"].setText(s("  |  ".join(bits)))
        lines = infobar.wrap3(detail.get("plot") or "", 90)
        for i in range(3):
            self["info_d%d" % i].setText(s(lines[i]))
        self["now_t"].setText(s(infobar.clip_text(title, 38)))
        nxt = self.entries[(self.index + 1) % len(self.entries)][0] if len(self.entries) > 1 else ""
        self["next_t"].setText(s(infobar.clip_text(nxt, 40)))
        self["info_time"].setText(s(infobar.clock_text()))
        if detail.get("logo"):
            self["info_logo"].instance.setPixmapFromFile(s(detail["logo"]))
            self["info_logo"].show()
        else:
            self["info_logo"].hide()
        self["bar_bg"].show()
        pos = self.position()
        if pos:
            self["bar_fg"].show()
            infobar.set_bar(self, pos[0] / float(pos[1]))
        else:
            self["bar_fg"].hide()

    def zap(self, step):
        infobar.sub_reset(self)
        self.index = (self.index + step) % len(self.entries)
        name, cmd = self.entries[self.index]
        self.lcd_title = name
        wanted = self.index
        def play(url):
            if wanted == self.index:
                ref = eServiceReference(int(conf["player"]), 0, s(url))
                ref.setName(s(name))
                self.session.nav.playService(ref)
                core.play_own(self.session, ref)
        self.run(self.api.resolve, play, cmd)
        self.banner()

    def restore(self):
        core.stop_own()
        self.timer.stop()
        self.session.nav.stopService()
        if self.old:
            self.session.nav.playService(self.old)
