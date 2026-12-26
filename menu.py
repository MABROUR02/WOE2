# -*- coding: utf-8 -*-
# menu principal WOE2 (Compte / Reglages / Serveurs) et ecrans de configuration
from __future__ import print_function
from enigma import ePoint
from twisted.internet import threads
from Screens.MessageBox import MessageBox
from Screens.VirtualKeyBoard import VirtualKeyBoard
from Components.ConfigList import ConfigListScreen
from Components.config import ConfigSelection, ConfigText, ConfigYesNo, getConfigListEntry, NoSave
from Components.Label import Label
from Components.Pixmap import Pixmap
from Tools.LoadPixmap import LoadPixmap
from . import core, themes
from .core import conf, tr
from .ui import Base, IMG, s, png, text, keys
from .live import LiveTV
from .vod import Vod
from .series import Series

XS = (260, 749, 1236)
NAMES = ("user", "settings", "servers")

def set_status_color(label, active):
    # vert si le plugin est active, rouge sinon
    try:
        from skin import parseColor
        label.instance.setForegroundColor(parseColor("#0000ff00" if active else "#00ff0000"))
    except Exception:
        pass

def main_skin():
    t = themes.current(conf)
    b = png("1firma1.png", 24, 16, 210, 69, 4) + png("title_woe2.png", 743, 112, 433, 124, 4) + png("subtitle_xtream.png", 670, 248, 579, 59, 4)
    b += "".join(png(n + ".png", XS[i], 375, 412, 412) + text(n, XS[i], 650, 412, 80, 48, "center", t["text"])
                for i, n in enumerate(NAMES))
    b += png("focus.png", 244, 359, 444, 444, 3, "focus") + png("exit.png", 45, 950, 104, 101)
    b += text("title", 1300, 15, 570, 60, 30, "right", t["accent"])
    b += text("status", 660, 880, 600, 60, 32, "center", t["dim"])
    b += text("version", 1680, 1010, 220, 60, 36, "right", t["dim"])
    return themes.frame(t, b)

class Main(Base):
    # menu principal : Compte / Reglages / Serveurs
    skin = main_skin()

    def __init__(self, session):
        self.skin = main_skin()
        self.theme = conf["theme"]
        Base.__init__(self, session, {"ok": self.ok, "left": lambda: self.move(-1), "right": lambda: self.move(1),
                                      "red": self.close})
        self.index = 0
        self._update_checked = False
        self["focus"] = Pixmap()
        self["status"] = Label("")
        self["version"] = Label("v" + core.VERSION)
        for n in NAMES:
            self[n] = Label("")
        self.onShown.append(self.refresh)
        self.onShown.append(self.check_update)

    def check_update(self):
        if self._update_checked:
            return
        self._update_checked = True
        self.run(core.update_check, self.on_update_result)

    def on_update_result(self, data):
        if not data:
            return
        name = data.get("versionName") or "?"
        def cb(ok):
            if not ok:
                return
            self.session.open(MessageBox, s("Mise a jour en cours, veuillez patienter..."), MessageBox.TYPE_INFO)
            self.run(core.update_install, lambda r: None, data)
        self.session.openWithCallback(cb, MessageBox,
            s("Mise a jour %s disponible. Installer ?" % name), MessageBox.TYPE_YESNO)

    def refresh(self):
        for n in NAMES:
            self[n].setText(s(tr(n)))
        active = core.is_active()
        self["status"].setText(s(tr("on" if active else "off")))
        set_status_color(self["status"], active)
        def fail(failure):
            pass
        threads.deferToThread(core.weather).addCallbacks(lambda t: self.alive and self["title"].setText(s(t)), fail)

    def move(self, step):
        self.index = (self.index + step) % 3
        self["focus"].instance.move(ePoint(XS[self.index] - 16, 359))

    def ok(self):
        if self.index == 1:
            self.session.openWithCallback(self.closed, Settings)
        else:
            self.session.open((User, Servers)[0 if self.index == 0 else 1])

    def closed(self, *args):
        # theme change dans Reglages : on ouvre un nouveau menu avec le theme, puis on ferme l'ancien
        if conf["theme"] != self.theme:
            self.session.open(Main)
            self.close()

def user_skin():
    t = themes.current(conf)
    b = text("title", 760, 15, 400, 60, 44, "center", "#ffffff")
    b += themes.lab(260, 160, 1400, 640, t["panel"], 1) + themes.lab(260, 160, 1400, 3, t["accent"], 2)
    b += text("mac", 300, 200, 1320, 70, 42, "center", t["text"])
    b += text("status", 300, 280, 1320, 70, 42, "center", "#ffd500")
    for i, (lname, vname) in enumerate((("l_plan", "plan"), ("l_since", "since"), ("l_expires", "expires"))):
        y = 400 + i * 80
        b += text(lname, 340, y, 520, 70, 38, "right", t["accent"], True)
        b += text(vname, 900, y, 680, 70, 38, "left", t["text"])
    b += text("key_red", 420, 960, 480, 80, 40, "center", "#00ff4040")
    b += text("key_green", 1020, 960, 480, 80, 40, "center", "#0040e060")
    return themes.frame(t, b)

class User(Base):
    skin = user_skin()

    def __init__(self, session):
        self.skin = user_skin()
        Base.__init__(self, session, {"green": self.ask, "red": self.close}, tr("user"))
        self["mac"] = Label("MAC : " + core.box_mac())
        self["status"] = Label("")
        for n in ("l_plan", "l_since", "l_expires", "plan", "since", "expires"):
            self[n] = Label("")
        self["key_red"] = Label(s("Exit"))
        self["key_green"] = Label(s(tr("code")))
        self.onShown.append(self.refresh)

    def refresh(self):
        plan, since, until, active = core.activation_info()
        if plan is None:
            status = tr("off")
        else:
            status = tr("on" if active else "expired")
        self["status"].setText(s(status))
        set_status_color(self["status"], active)
        self["l_plan"].setText(s(tr("plan") + " :"))
        self["l_since"].setText(s(tr("since") + " :"))
        self["l_expires"].setText(s(tr("expires") + " :"))
        self["plan"].setText(s(tr("p_" + plan)) if plan else "-")
        self["since"].setText(s(core.date_text(since)))
        self["expires"].setText(s(tr("lifetime")) if plan == "su" else s(core.date_text(until)))

    def ask(self):
        self.session.openWithCallback(self.entered, VirtualKeyBoard, title=s(tr("code")), text="")

    def entered(self, code):
        if code is not None:
            self.result(core.activate(code))

    def result(self, ok):
        self.refresh()
        self.msg(tr("on" if ok else "off"), not ok)

def form_skin():
    t = themes.current(conf)
    b = text("title", 760, 15, 400, 60, 44, "center", "#ffffff")
    b += ('<widget name="config" position="260,200" size="1400,620" itemHeight="62" backgroundColor="%s" '
          'foregroundColor="%s" foregroundColorSelected="%s" backgroundColorSelected="%s" '
          'scrollbarMode="showOnDemand"/>' % (t["panel"], t["text"], t["sel_fg"], t["sel"]))
    b += text("info", 100, 850, 1720, 100, 30, "center", t["dim"])
    b += text("key_red", 420, 960, 480, 80, 40, "center", "#00ff4040")
    b += text("key_green", 1020, 960, 480, 80, 40, "center", "#0040e060")
    return themes.frame(t, b)

class Form(Base, ConfigListScreen):
    skin = form_skin()

    def __init__(self, session, title, entries, info=""):
        self.skin = form_skin()
        Base.__init__(self, session, {"green": self.apply, "red": self.close, "ok": self.edit}, title)
        ConfigListScreen.__init__(self, entries, session=session)
        self["info"] = Label(s(info))
        self["key_red"] = Label(s("Exit"))
        self["key_green"] = Label(s(tr("save")))

    def edit(self):
        item = self["config"].getCurrent()[1]
        if isinstance(item, ConfigText):
            def done(value):
                if value is not None:
                    item.value = value
                    self["config"].invalidate(self["config"].getCurrent())
            self.session.openWithCallback(done, VirtualKeyBoard, title=self["config"].getCurrent()[0], text=item.value)

def field(value=""):
    return NoSave(ConfigText(default=s(value), fixed_size=False))

def choice(value, choices):
    return NoSave(ConfigSelection(default=value, choices=choices))

SUBCOLORS = (("0", "c_orig"), ("1", "c_yellow"), ("2", "c_green"), ("4", "c_cyan"), ("3", "c_magenta"))

def apply_sub_color():
    # applique la couleur DVB a Enigma2 (setValue declenche le callback Enigma2)
    # et la garde dans /etc/enigma2/settings
    v = int(conf.get("sub_color", "0"))
    try:
        from Components.config import config
        item = config.subtitles.dvb_subtitles_color
        if item.value != v:
            if hasattr(item, "setValue"):
                item.setValue(v)
            else:
                item.value = v
                item.changed()
        from enigma import eSubtitleSettings
        eSubtitleSettings.setDVBSubtitleColor(v)
        with open("/tmp/woe2_subcolor.log", "w") as f:
            f.write("value=%r config=%r\n" % (v, item.value))
    except Exception as e:
        print("[WOE2] subtitle color:", e)
        try:
            with open("/tmp/woe2_subcolor.log", "w") as f:
                f.write("error=%r\n" % (e,))
        except Exception:
            pass
    path, key = "/etc/enigma2/settings", "config.subtitles.dvb_subtitles_color="
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = [l for l in f.read().splitlines() if not l.startswith(key)]
        lines.append(key + str(v))
        with open(path + ".woe2", "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        import os
        os.rename(path + ".woe2", path)
    except Exception as e:
        print("[WOE2] subtitle color save:", e)

class Settings(Form):
    def __init__(self, session):
        self.entries = [
            ("lang", tr("lang"), choice(conf["lang"], core.LANGS)),
            ("theme", tr("theme"), choice(conf["theme"], themes.choices())),
            ("player", tr("player"), choice(conf["player"], core.PLAYERS)),
            ("web", tr("web"), NoSave(ConfigYesNo(default=conf["web"]))),
            ("city", tr("city"), field(conf["city"])),
            ("tmdb_key", tr("key"), field(conf["tmdb_key"])),
            ("tmdb_lang", tr("tlang"), choice(conf["tmdb_lang"], core.LANGS)),
            ("sub_color", tr("sub_color"), choice(conf.get("sub_color", "0"), [(v, tr(k)) for v, k in SUBCOLORS]))]
        Form.__init__(self, session, tr("settings"), [getConfigListEntry(s(n), c) for k, n, c in self.entries],
                      core.web_url() if conf["web"] else "")

    def apply(self):
        for key, name, item in self.entries:
            conf[key] = item.value
        core.save()
        apply_sub_color()
        try:
            core.web_start() if conf["web"] else core.web_stop()
        except EnvironmentError as e:
            return self.msg(str(e), True)
        self.close()

FIELDS = ("type", "name", "url", "user", "password", "mac")
FLABELS = ("f_type", "f_name", "f_url", "f_user", "f_pass", "f_mac")
ROWS = (394, 474, 556, 637, 718, 799)
VALUE_L, VALUE_R = 480, 910
TYPES = ("xtream", "m3u", "stalker")
HINTS = {"url": "http://exemple.org:8080", "mac": "00:1A:79:"}
KEYCOL = {"red": "#ff6060", "green": "#60e080", "yellow": "#ffd500", "blue": "#60b8ff"}

def make_qr(url, path="/tmp/woe2_qr.png"):
    # QR code local (qrcodegen + Pillow), aucune donnee n'est envoyee en ligne
    try:
        from . import qrgen
        from PIL import Image
        qr = qrgen.QrCode.encode_text(url, qrgen.QrCode.Ecc.MEDIUM)
        n, border, box = qr.get_size(), 4, 270
        small = Image.new("RGB", (n + 2 * border, n + 2 * border), "white")
        px = small.load()
        for y in range(n):
            for x in range(n):
                if qr.get_module(x, y):
                    px[x + border, y + border] = (0, 0, 0)
        scale = box // (n + 2 * border)
        size = (n + 2 * border) * scale
        resample = getattr(Image, "Resampling", Image).NEAREST
        img = small.resize((size, size), resample)
        if size < box:
            full = Image.new("RGB", (box, box), "white")
            full.paste(img, ((box - size) // 2, (box - size) // 2))
            img = full
        img.save(path)
    except Exception:
        return None
    return path

def add_skin():
    t = themes.current(conf)
    body = themes.lab(110, 175, 860, 700, t["panel"], 1) + themes.lab(1050, 175, 760, 700, t["panel"], 1)
    body += themes.lab(110, 175, 860, 3, t["accent"], 2) + themes.lab(1050, 175, 760, 3, t["accent"], 2)
    body += text("title", 760, 15, 400, 60, 44, "center", "#ffffff")
    body += text("h1", 150, 190, 780, 60, 38, "left", t["accent"], True)
    body += text("h2", 1090, 190, 680, 60, 38, "center", t["accent"], True)
    body += png("row_focus.png", 130, 361, 820, 66, 3, "focus")
    for i, key in enumerate(FIELDS):
        body += text("l_" + key, 150, ROWS[i] - 30, 300, 60, 32, "left", t["accent"], True)
        body += text("v_" + key, VALUE_L, ROWS[i] - 30, VALUE_R - VALUE_L, 60, 32, "right", t["text"])
    body += '<widget name="qr" position="1295,300" size="270,270" zPosition="4" alphatest="on"/>'
    body += text("url_qr", 1090, 600, 680, 50, 26, "center", t["text"])
    body += text("info", 1090, 660, 680, 60, 26, "center", t["dim"])
    body += text("key_red", 110, 915, 860, 80, 40, "center", KEYCOL["red"])
    body += text("key_green", 1050, 915, 760, 80, 40, "center", KEYCOL["green"])
    return themes.frame(t, body)

class Manual(Base):
    # ajout / modification d'un serveur, avec QR code de la page web
    skin = add_skin()

    def __init__(self, session, index=None):
        self.skin = add_skin()
        Base.__init__(self, session, {"ok": self.edit, "green": self.apply, "red": self.erase,
                                      "up": lambda: self.move(-1), "down": lambda: self.move(1),
                                      "left": lambda: self.cycle(-1), "right": lambda: self.cycle(1)},
                      tr("add" if index is None else "edit"))
        self.index, self.row = index, 0
        old = conf["servers"][index] if index is not None else {}
        self.formdata = dict((k, old.get(k, "")) for k in FIELDS)
        self.formdata["type"] = str(old.get("type", "xtream"))
        for i, key in enumerate(FIELDS):
            self["l_" + key] = Label(s(tr(FLABELS[i])))
            self["v_" + key] = Label("")
        self["h1"] = Label(s((tr("add") if index is None else tr("edit")) + " - " + tr("servers")))
        self["h2"] = Label(s(tr("qr")))
        self["focus"] = Pixmap()
        self["qr"] = Pixmap()
        self["key_red"] = Label(s(tr("del")))
        self["key_green"] = Label(s(tr("save")))
        url, self.path, info = "", None, tr("scan")
        try:
            core.web_start()
            url = core.web_url()
            self.path = make_qr(url)
            if not self.path:
                info = "python-qrcode / qrencode ?"
        except EnvironmentError as e:
            info = "%s : %s" % (tr("error"), e)
        self["url_qr"] = Label(s(url))
        self["info"] = Label(s(info))
        self.onLayoutFinish.append(self.on_layout)
        self.onClose.append(self.stop)

    def on_layout(self):
        if self.path:
            self["qr"].instance.setPixmap(LoadPixmap(self.path, cached=False))
        self.draw()

    def draw(self):
        for key in FIELDS:
            value = self.formdata[key] or HINTS.get(key, "")
            if isinstance(value, bytes):
                value = value.decode("utf-8", "replace")
            if key == "type":
                value = {"xtream": u"<  Xtream  >", "m3u": u"<  M3U  >", "stalker": u"<  Stalker  >"}[value]
            limit = (VALUE_R - VALUE_L) // 17
            self["v_" + key].setText(s(value if len(value) <= limit else value[:limit - 3] + u"..."))
        self["focus"].instance.move(ePoint(130, ROWS[self.row] - 33))

    def move(self, step):
        self.row = (self.row + step) % len(FIELDS)
        self.draw()

    def cycle(self, step):
        if self.row == 0:
            self.formdata["type"] = TYPES[(TYPES.index(self.formdata["type"]) + step) % 3]
            self.draw()

    def edit(self):
        if self.row == 0:
            return self.cycle(1)
        key = FIELDS[self.row]
        def done(value):
            if value is not None:
                self.formdata[key] = value
                self.draw()
        start = self.formdata[key] or {"url": "http://", "mac": "00:1A:79:"}.get(key, "")
        self.session.openWithCallback(done, VirtualKeyBoard, title=key.upper(), text=s(start))

    def erase(self):
        # ajout : vide le formulaire ; edition : supprime le serveur
        if self.index is None:
            self.formdata = dict((k, "") for k in FIELDS)
            self.formdata["type"] = "xtream"
            return self.draw()
        def done(yes):
            if yes:
                del conf["servers"][self.index]
                core.save()
                self.close()
        self.session.openWithCallback(done, MessageBox, s(tr("del") + " ?"))

    def apply(self):
        if core.add_server(dict(self.formdata), self.index):
            self.close()
        else:
            self.msg(tr("error") + " : URL / User / MAC", True)

    def stop(self):
        if not conf["web"]:
            core.web_stop()

COLS, PER_PAGE = 6, 18
BUTTONS = (("green", "add"), ("red", "del"), ("yellow", "edit"), ("blue", "activate"))

def cell(i):
    return 160 + (i % COLS) * 285, 172 + (i // COLS) * 228

def server_skin():
    t = themes.current(conf)
    body = text("title", 760, 15, 400, 60, 44, "center", "#ffffff")
    body += png("halo.png", 145, 157, 240, 240, 2, "halo")
    for i in range(PER_PAGE):
        x, y = cell(i)
        body += png("ball0.png", x, y, 210, 210, 3, "ball%d" % i)
        body += text("name%d" % i, x + 10, y + 52, 190, 50, 30, "center", t["text"])
        body += text("type%d" % i, x + 10, y + 104, 190, 36, 22, "center", t["dim"])
        body += png("dot_off.png", x + 90, y + 156, 30, 30, 5, "dot%d" % i)
    for i, (color, key) in enumerate(BUTTONS):
        body += text("key_" + color, 185 + i * 394, 900, 328, 96, 40, "center", KEYCOL[color])
    body += text("empty", 110, 450, 1700, 90, 38, "center", t["dim"]) + text("page", 1500, 1010, 300, 50, 28, "right", t["dim"])
    return themes.frame(t, body)

class Servers(Base):
    skin = server_skin()

    def __init__(self, session):
        self.skin = server_skin()
        Base.__init__(self, session, {"ok": self.ok, "green": self.add, "red": self.delete, "yellow": self.edit,
                                      "blue": self.activate, "left": lambda: self.move(-1), "right": lambda: self.move(1),
                                      "up": lambda: self.move(-COLS), "down": lambda: self.move(COLS),
                                      "nextBouquet": lambda: self.page(-1), "prevBouquet": lambda: self.page(1)}, tr("servers"))
        self.sel = 0
        core.load_servers()
        self["halo"] = Pixmap()
        self["empty"] = Label(s(tr("empty")))
        self["page"] = Label("")
        for i in range(PER_PAGE):
            self["ball%d" % i] = Pixmap()
            self["dot%d" % i] = Pixmap()
            self["name%d" % i] = Label("")
            self["type%d" % i] = Label("")
        for i, (color, key) in enumerate(BUTTONS):
            self["key_" + color] = Label(s(tr(key)))
        names = ["ball%d.png" % i for i in range(4)] + ["dot_off.png", "dot_on.png"]
        self.pics = dict((n, LoadPixmap(IMG + n)) for n in names)
        self.onShown.append(self.refresh)

    def pic(self, widget, name):
        self[widget].instance.setPixmap(self.pics[name])

    def refresh(self):
        servers = conf["servers"]
        self.sel = max(0, min(self.sel, len(servers) - 1))
        first = self.sel // PER_PAGE * PER_PAGE
        self["title"].show()
        for i, (color, key) in enumerate(BUTTONS):
            self["key_" + color].show()
        for i in range(PER_PAGE):
            widgets = [self[n + str(i)] for n in ("ball", "dot", "name", "type")]
            if first + i < len(servers):
                server = servers[first + i]
                self.pic("ball%d" % i, "ball%d.png" % ((first + i) % 4))
                self.pic("dot%d" % i, "dot_on.png" if server.get("active") else "dot_off.png")
                self["name%d" % i].setText(s(server["name"][:13]))
                self["type%d" % i].setText(s(server["type"].upper()))
                for w in widgets:
                    w.show()
            else:
                for w in widgets:
                    w.hide()
        if servers:
            x, y = cell(self.sel - first)
            self["halo"].instance.move(ePoint(x - 15, y - 15))
            self["halo"].show()
            self["empty"].hide()
        else:
            self["halo"].hide()
            self["empty"].show()
        pages = max(1, (len(servers) + PER_PAGE - 1) // PER_PAGE)
        self["page"].setText("%d / %d" % (self.sel // PER_PAGE + 1, pages) if pages > 1 else "")

    def move(self, step):
        if conf["servers"]:
            self.sel = (self.sel + step) % len(conf["servers"])
            self.refresh()

    def page(self, step):
        self.move(step * PER_PAGE)

    def current(self):
        return self.sel if 0 <= self.sel < len(conf["servers"]) else None

    def add(self):
        self.session.open(Manual)

    def edit(self):
        if self.current() is not None:
            self.session.open(Manual, self.sel)

    def activate(self):
        if self.current() is not None:
            core.set_active(self.sel)
            self.refresh()

    def delete(self):
        i = self.current()
        if i is None:
            return
        def done(yes):
            if yes:
                del conf["servers"][i]
                core.save()
                self.refresh()
        self.session.openWithCallback(done, MessageBox, s(tr("del") + " ?"))

    def ok(self):
        i = self.current()
        if i is None:
            return
        if not core.is_active():
            return self.msg(tr("off"), True)
        self.session.open(ServerType, conf["servers"][i])

TYPE_XS = (463, 960, 1457)
KINDS = (("live", "channels"), ("vod", "movies"), ("series", "shows"))


def type_skin():
    # fond thème + 3 boutons ronds extraits de type_bg.png (type_buttons.png, fond transparent)
    t = themes.current(conf)
    body = png("type_buttons.png", 0, 0, 1920, 1080, 1)
    body += text("title", 100, 80, 1720, 100, 68, "center", t["text"]) + text("kind", 100, 190, 1720, 60, 40, "center", t["accent"])
    body += png("focus.png", TYPE_XS[0] - 222, 404, 444, 444, 3, "focus")
    for i, (kind, word) in enumerate(KINDS):
        body += text("n_" + kind, TYPE_XS[i] - 220, 870, 440, 70, 40, "center", t["accent"])
    return themes.frame(t, body)

class ServerType(Base):
    # choix Live TV / Films / Series pour le serveur actif
    skin = type_skin()

    def __init__(self, session, server):
        self.skin = type_skin()
        Base.__init__(self, session, {"ok": self.ok, "left": lambda: self.move(-1), "right": lambda: self.move(1)},
                      server["name"])
        self.api = core.client(server)
        self.pos = 0
        self["kind"] = Label(s({"xtream": "Xtream", "m3u": "M3U", "stalker": "Stalker"}[server["type"]]))
        self["focus"] = Pixmap()
        for kind, word in KINDS:
            self["n_" + kind] = Label("...")
        self.onLayoutFinish.append(self.start)

    def start(self):
        self.run(self.api.counts, self.fill)

    def fill(self, counts):
        for kind, word in KINDS:
            number = counts.get(kind)
            self["n_" + kind].setText("-" if number is None else "%d %s" % (number, tr(word)))

    def move(self, step):
        self.pos = (self.pos + step) % 3
        try:
            self["focus"].instance.move(ePoint(TYPE_XS[self.pos] - 222, 404))
        except Exception:
            pass

    def ok(self):
        kind = KINDS[self.pos][0]
        try:
            self.session.open({"live": LiveTV, "vod": Vod, "series": Series}[kind], self.api)
        except Exception as e:
            self.msg("%s : %s" % (tr("error"), e), True)
