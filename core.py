# -*- coding: utf-8 -*-
# WOE2 core: configuration, activation, Xtream / M3U / Stalker, web. Python 2.7 + 3
from __future__ import print_function
import calendar, io, json, os, re, ssl, hashlib, hmac, socket, threading, binascii, time, base64
try:
    from urllib.request import Request, urlopen
    from urllib.parse import urlencode, quote, parse_qs, urlsplit
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from html import escape
except ImportError:
    from urllib2 import Request, urlopen
    from urllib import urlencode, quote
    from urlparse import parse_qs, urlsplit
    from BaseHTTPServer import BaseHTTPRequestHandler, HTTPServer
    from cgi import escape

CFG = "/etc/enigma2/woe2.json"
SERVERS_FILE = "/etc/enigma2/Servers/servers.txt"
VERSION = "0.0.13"
VERSION_CODE = 13
UPDATE_REPO = "MABROUR02/WOE2"
UPDATE_JSON = "https://raw.githubusercontent.com/%s/main/version.json" % UPDATE_REPO
UPDATE_ZIP = "https://github.com/%s/archive/refs/heads/main.zip" % UPDATE_REPO
KEYS = "name|link|user|password|mac|type|active"
PORT = 6363
SECRET = b"6274"     # identique dans keygen.py
UA = "Mozilla/5.0 (QtEmbedded; U; Linux; C) AppleWebKit/533.3 MAG200 stbapp"
def detect_players():
    # 4097 (GStreamer) existe partout ; 5001/5002 seulement si le lecteur externe est installe
    out = [("4097", "GStreamer (4097)")]
    if os.path.exists("/usr/bin/exteplayer3"):
        out += [("5001", "ExtEplayer3 (5001)"), ("5002", "ExtEplayer3 (5002)")]
    elif os.path.exists("/usr/bin/gstplayer"):
        out += [("5001", "GstPlayer (5001)")]
    return out

PLAYERS = detect_players()
LANGS = [("en", "English"), ("fr", "Français"), ("es", "Español"), ("de", "Deutsch"), ("ar", "العربية")]
TMDB_LANGS = {"en": "en-US", "fr": "fr-FR", "es": "es-ES", "de": "de-DE", "ar": "ar-SA"}

# cle: en | fr | es | de | ar
T = {k: v.split("|") for k, v in {
 "user": "User|Utilisateur|Usuario|Benutzer|المستخدم",
 "settings": "Settings|Réglages|Ajustes|Einstellungen|الإعدادات",
 "servers": "Servers|Serveurs|Servidores|Server|الخوادم",
 "theme": "Theme|Thème|Tema|Design|السمة",
 "lang": "Language|Langue|Idioma|Sprache|اللغة",
 "player": "Player|Lecteur|Reproductor|Player|المشغل",
 "web": "Web interface|Interface web|Interfaz web|Weboberfläche|واجهة الويب",
 "city": "City (weather)|Ville (météo)|Ciudad (tiempo)|Stadt (Wetter)|المدينة (الطقس)",
 "key": "TMDB API key|Clé API TMDB|Clave API TMDB|TMDB-API-Schlüssel|مفتاح TMDB",
 "tlang": "TMDB language|Langue TMDB|Idioma TMDB|TMDB-Sprache|لغة TMDB",
 "code": "Activation code|Code d'activation|Código de activación|Aktivierungscode|رمز التفعيل",
 
 "on": "Activated|Activé|Activado|Aktiviert|مفعّل",
 "off": "Not activated|Non activé|No activado|Nicht aktiviert|غير مفعّل",
 "add": "Add|Ajouter|Añadir|Hinzufügen|إضافة",
 "del": "Delete|Supprimer|Eliminar|Löschen|حذف",
 "save": "Save|Enregistrer|Guardar|Speichern|حفظ",
 "edit": "Edit|Editer|Editar|Bearbeiten|تعديل",
 "activate": "Activate|Activer|Activar|Aktivieren|تفعيل",
 "manual": "Manual|Manuel|Manual|Manuell|يدوي",
 "empty": "No server: press the green button|Aucun serveur : bouton vert pour ajouter|Sin servidores: botón verde para añadir|Kein Server: grüne Taste drücken|لا يوجد خادم: اضغط الزر الأخضر",
 "channels": "channels|chaînes|canales|Sender|قناة",
 "movies": "movies|films|películas|Filme|فيلم",
 "shows": "series|séries|series|Serien|مسلسل",
 "qr": "QR code|Code QR|Código QR|QR-Code|رمز QR",
 "f_type": "Type|Type|Tipo|Typ|النوع",
 "f_name": "Name|Nom|Nombre|Name|الاسم",
 "f_url": "URL|URL|URL|URL|الرابط",
 "f_user": "User|Utilisateur|Usuario|Benutzer|المستخدم",
 "f_pass": "Password|Mot de passe|Contraseña|Passwort|كلمة المرور",
 "f_mac": "MAC|MAC|MAC|MAC|MAC",
 "plan": "Plan|Formule|Plan|Tarif|الخطة",
 "since": "Activated on|Activé le|Activado el|Aktiviert am|مفعّل منذ",
 "expires": "Expires on|Expire le|Caduca el|Läuft ab am|ينتهي في",
 "lifetime": "Lifetime|À vie|De por vida|Lebenslang|مدى الحياة",
 "expired": "Expired|Expiré|Caducado|Abgelaufen|منتهي",
 "p_test1": "Test 1 (1 week)|Test 1 (1 semaine)|Test 1 (1 semana)|Test 1 (1 Woche)|تجربة 1 (أسبوع)",
 "p_testp": "Test Premium (1 month)|Test Premium (1 mois)|Test Premium (1 mes)|Test Premium (1 Monat)|تجربة بريميوم (شهر)",
 "p_p3": "Premium 3 (3 months)|Premium 3 (3 mois)|Premium 3 (3 meses)|Premium 3 (3 Monate)|بريميوم 3 (3 أشهر)",
 "p_p6": "Premium 6 (6 months)|Premium 6 (6 mois)|Premium 6 (6 meses)|Premium 6 (6 Monate)|بريميوم 6 (6 أشهر)",
 "p_p12": "Premium 12 (12 months)|Premium 12 (12 mois)|Premium 12 (12 meses)|Premium 12 (12 Monate)|بريميوم 12 (12 شهر)",
 "p_su": "SuPremium (lifetime)|SuPremium (à vie)|SuPremium (de por vida)|SuPremium (lebenslang)|سوبريميوم (مدى الحياة)",
 "scan": "Scan with your phone (same network)|Scannez avec le téléphone (même réseau)|Escanee con el móvil (misma red)|Mit dem Handy scannen (gleiches Netz)|امسح بالهاتف (نفس الشبكة)",
 "wait": "Loading...|Chargement...|Cargando...|Laden...|جار التحميل...",
 "error": "Error|Erreur|Error|Fehler|خطأ",
 "all": "All|Tout|Todos|Alle|الكل",
 "bouquets": "Bouquets|Bouquets|Paquetes|Bouquets|الباقات",
 "chlist": "Channels|Chaînes|Canales|Sender|القنوات",
 "open": "Open|Ouvrir|Abrir|Öffnen|فتح",
 "back": "Back|Retour|Volver|Zurück|رجوع",
 "favorite": "Favorite|Favori|Favorito|Favorit|المفضلة",
 "search": "Search|Rechercher|Buscar|Suchen|بحث",
 "favorites": "Favorites|Favoris|Favoritos|Favoriten|المفضلة",
 "channel": "Channel|Chaîne|Canal|Sender|قناة",
 "fav_add": "Favorite added|Favori ajouté|Favorito añadido|Favorit hinzugefügt|تمت إضافة المفضلة",
 "fav_del": "Favorite removed|Favori retiré|Favorito quitado|Favorit entfernt|تمت إزالة المفضلة",
 "now": "Now|En cours|Ahora|Jetzt|الآن",
 "next": "Next|À suivre|A continuación|Danach|التالي",
 "no_epg": "No program information|Aucune information sur le programme|Sin información del programa|Keine Programminformation|لا توجد معلومات عن البرنامج",
 "no_vod": "No movie|Aucun film|Sin películas|Keine Filme|لا يوجد فيلم",
 "no_series": "No series|Aucune série|Sin series|Keine Serien|لا يوجد مسلسل",
 "subtitles": "Subtitles|Sous-titres|Subtítulos|Untertitel|الترجمة",
 "sub_off": "Off|Désactivés|Desactivados|Aus|إيقاف",
 "sub_none": "No subtitle for this video|Aucun sous-titre pour cette vidéo|Sin subtítulos para este vídeo|Keine Untertitel für dieses Video|لا توجد ترجمة لهذا الفيديو",
 "sub_hint": "OK: select   EXIT: close|OK : choisir   EXIT : fermer|OK: elegir   EXIT: cerrar|OK: wählen   EXIT: schließen|OK: اختيار   EXIT: إغلاق",
 "sub_color": "DVB subtitle color|Couleur des sous-titres DVB|Color de subtítulos DVB|DVB-Untertitelfarbe|لون ترجمة DVB",
 "c_orig": "Original|Original|Original|Original|أصلي",
 "c_yellow": "Yellow|Jaune|Amarillo|Gelb|أصفر",
 "c_green": "Green|Vert|Verde|Grün|أخضر",
 "c_cyan": "Cyan|Cyan|Cian|Cyan|سماوي",
 "c_magenta": "Magenta|Magenta|Magenta|Magenta|أرجواني",
}.items()}

def load():
    from . import themes
    d = {"lang": "fr", "player": "4097", "web": False, "city": "", "tmdb_key": "",
         "tmdb_lang": "fr", "sub_color": "0", "theme": themes.DEFAULT, "code": "", "plan": "", "since": 0, "until": 0,
         "servers": [], "token": ""}
    try:
        with open(CFG) as f:
            d.update(json.load(f))
    except (IOError, OSError, ValueError):
        pass
    if d.get("theme") not in themes.ids():
        d["theme"] = themes.DEFAULT
    if not d["token"]:
        d["token"] = binascii.hexlify(os.urandom(8)).decode()
    if d["player"] not in [code for code, name in PLAYERS]:
        d["player"] = PLAYERS[0][0]
    return d

conf = load()
lock = threading.Lock()

extra_lines = []   # commentaires et lignes non reconnues : conservés tels quels

def parse_server(text):
    d = {}
    for part in re.split(r"\s*;\s*(?=(?:%s)\s*=)" % KEYS, text.strip()):
        key, sep, value = part.partition("=")
        if sep:
            d[key.strip().lower()] = value.strip()
    url = d.get("link", "")
    kind = d.get("type", "").lower() or ("stalker" if d.get("mac") else "xtream" if d.get("user") else "m3u")
    user, password = d.get("user", ""), d.get("password", "")
    if kind == "xtream" and "get.php" in url:
        parts = urlsplit(url)
        query = parse_qs(str(parts.query))
        user = user or query.get("username", [""])[0]
        password = password or query.get("password", [""])[0]
        url = "%s://%s" % (parts.scheme, parts.netloc)
    if not url or kind not in ("xtream", "m3u", "stalker"):
        return None
    return {"type": kind, "name": d.get("name") or kind.upper(), "url": url, "user": user,
            "password": password, "mac": d.get("mac", ""), "active": d.get("active") == "yes"}

def format_server(s):
    fields = [("name", s["name"]), ("link", s["url"])]
    if s["type"] == "xtream":
        fields += [("user", s["user"]), ("password", s["password"])]
    if s["type"] == "stalker":
        fields.append(("mac", s["mac"]))
    fields.append(("type", s["type"]))
    if s.get("active"):
        fields.append(("active", "yes"))
    return u" ; ".join(u"%s = %s" % f for f in fields)

def load_servers():
    with lock:
        try:
            with io.open(SERVERS_FILE, encoding="utf-8-sig", errors="replace") as f:
                lines = f.read().splitlines()
        except (IOError, OSError):
            return
        servers, del_extra = [], []
        for line in lines:
            if line.strip().startswith("#"):
                del_extra.append(line)
                continue
            # accepte aussi deux serveurs collés sur la même ligne
            for chunk in re.split(r"(?<![\w&?])(?=name\s*=)", line):
                if chunk.strip():
                    server = parse_server(chunk)
                    if server:
                        servers.append(server)
                    else:
                        del_extra.append(chunk)
        conf["servers"] = servers
        extra_lines[:] = del_extra

def write_file(path, text):
    with io.open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.chmod(path + ".tmp", 0o600)
    os.rename(path + ".tmp", path)

def save_servers():
    lines = extra_lines + [format_server(s) for s in conf["servers"]]
    write_file(SERVERS_FILE, u"".join(line + u"\n" for line in lines))

def save():
    with lock:
        data = json.dumps(dict((k, v) for k, v in conf.items() if k != "servers"), indent=1)
        write_file(CFG, data if isinstance(data, type(u"")) else data.decode("utf-8"))
        save_servers()

def init_servers():
    # premier démarrage : crée le dossier et le fichier (reprend les anciens serveurs du .json)
    try:
        folder = os.path.dirname(SERVERS_FILE)
        if not os.path.isdir(folder):
            os.makedirs(folder)
        if not os.path.exists(SERVERS_FILE):
            extra_lines[:] = [u"# name = ... ; link = ... ; type = m3u | xtream | stalker"]
            save()
        load_servers()
    except (IOError, OSError, KeyError) as e:
        print("[WOE2] servers.txt:", e)

def tr(key):
    codes = [c for c, n in LANGS]
    return T[key][codes.index(conf["lang"]) if conf["lang"] in codes else 0]

# ---------- lecture WOE2 : l'infobar de la box reste masquee ----------
OWN_REF = None

def is_own(session):
    # vrai si la box joue le flux lance par WOE2 (chaine ou film)
    if not OWN_REF:
        return False
    try:
        cur = session.nav.getCurrentlyPlayingServiceReference()
        return cur is not None and cur.toString() == OWN_REF
    except Exception:
        return False

def play_own(session, ref):
    # retient le flux WOE2 en cours, bloque l'infobar de la box et masque celle qui est affichee
    global OWN_REF
    OWN_REF = ref.toString()
    infobar = getattr(session, "infobar", None)
    if infobar is None:
        return
    def guard(original):
        def run(*args, **kwargs):
            return None if is_own(session) else original(*args, **kwargs)
        run.woe2 = True
        return run
    for name in ("doShow", "show"):
        original = getattr(infobar, name, None)
        if callable(original) and not getattr(original, "woe2", False):
            setattr(infobar, name, guard(original))
    infobar.hide()

def stop_own():
    global OWN_REF
    OWN_REF = None

# ---------- activation ----------
def box_mac():
    for dev in ("eth0", "wlan0", "eth1"):
        try:
            with open("/sys/class/net/%s/address" % dev) as f:
                return f.read().strip().upper()
        except IOError:
            pass
    return "00:00:00:00:00:00"

def make_code(mac):
    h = hmac.new(SECRET, mac.upper().encode(), hashlib.sha256).hexdigest()[:12].upper()
    return "-".join((h[:4], h[4:8], h[8:]))

# plans d'activation : (id, prefixe du code, jours, mois) ; 0 jour et 0 mois = a vie
PLANS = (("test1", "TEST1", 7, 0), ("testp", "TESTP", 0, 1), ("p3", "PREM3", 0, 3),
         ("p6", "PREM6", 0, 6), ("p12", "PREM12", 0, 12), ("su", "SUPREM", 0, 0))

def plan_prefix(plan):
    for pid, prefix, days, months in PLANS:
        if pid == plan:
            return prefix
    return PLANS[-1][1]

def plan_until(plan, since):
    # date de fin (timestamp) a partir de l'activation ; 0 = a vie
    for pid, prefix, days, months in PLANS:
        if pid == plan:
            if days:
                return since + days * 86400
            if months:
                t = time.localtime(since)
                y, m = t.tm_year, t.tm_mon + months
                y += (m - 1) // 12
                m = (m - 1) % 12 + 1
                d = min(t.tm_mday, calendar.monthrange(y, m)[1])
                return time.mktime((y, m, d, t.tm_hour, t.tm_min, t.tm_sec, 0, 0, -1))
            return 0
    return 0

def verify_code(mac, rest):
    # code unique : 8 hex aleatoires + 4 hex de signature HMAC(mac:nonce)
    h = rest.replace("-", "")
    if len(h) != 12:
        return False
    nonce, sig = h[:8], h[8:]
    want = hmac.new(SECRET, ("%s:%s" % (mac.upper(), nonce)).encode(), hashlib.sha256).hexdigest()[:4].upper()
    return sig == want

def parse_code(code):
    # code -> id du plan, ou None ; accepte les anciens codes (HMAC de la MAC seule)
    c = (code or "").strip().upper()
    mac = box_mac()
    mac_code = make_code(mac)
    if c == mac_code:
        return "su"
    prefix, sep, rest = c.partition("-")
    if not sep:
        return None
    plan = None
    for pid, pfx, days, months in PLANS:
        if pfx == prefix:
            plan = pid
            break
    if plan is None:
        return None
    if rest == mac_code or verify_code(mac, rest):
        return plan
    return None

def activation_info():
    # (plan, debut, fin, actif) ; plan None si code invalide
    plan = parse_code(conf["code"])
    since = int(conf.get("since", 0) or 0)
    until = int(conf.get("until", 0) or 0)
    if plan == "su":
        return plan, since, 0, True
    active = plan is not None and bool(until) and time.time() < until
    return plan, since, until, active

def is_active():
    return activation_info()[3]

def date_text(ts):
    return time.strftime("%d.%m.%Y", time.localtime(ts)) if ts else "-"

def activate(code):
    code = (code or "").strip().upper()
    plan = parse_code(code)
    if not plan:
        return False
    now = int(time.time())
    conf["code"], conf["plan"], conf["since"] = code, plan, now
    conf["until"] = plan_until(plan, now)
    save()
    return True

# ---------- network ----------
def fetch(url, headers=None):
    req = Request(url, headers=dict({"User-Agent": UA}, **(headers or {})))
    # beaucoup de serveurs IPTV ont un certificat invalide
    r = urlopen(req, timeout=20, context=ssl._create_unverified_context())
    return r.read().decode("utf-8", "replace")

def get_json(url, headers=None):
    return json.loads(fetch(url, headers))

def download(url, path):
    # telechargement binaire vers un fichier (logos, XMLTV)
    # essai avec plusieurs User-Agent (certains hebergeurs bloquent le UA STB)
    uas = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        UA,
        "Mozilla/5.0",
    )
    last_err = None
    for ua in uas:
        for attempt in range(2):
            try:
                req = Request(url, headers={"User-Agent": ua, "Accept": "image/*,*/*;q=0.8"})
                try:
                    r = urlopen(req, timeout=60, context=ssl._create_unverified_context())
                except TypeError:
                    r = urlopen(req, timeout=60)
                with open(path, "wb") as f:
                    while True:
                        chunk = r.read(65536)
                        if not chunk:
                            break
                        f.write(chunk)
                if os.path.getsize(path) > 0:
                    return
                last_err = RuntimeError("empty response")
            except Exception as e:
                last_err = e
                try:
                    if os.path.exists(path):
                        os.remove(path)
                except Exception:
                    pass
                time.sleep(1)
    raise last_err if last_err else RuntimeError("download failed")

# ---------- mise a jour automatique ----------
def update_check():
    # retourne le fichier de version du depot si une version plus recente existe
    try:
        data = get_json("%s?t=%d" % (UPDATE_JSON, int(time.time())))
        if int(data.get("versionCode", 0)) > VERSION_CODE:
            return data
    except Exception as e:
        print("[WOE2] update check:", e)
    return None

def _copy_update_tree(src, dst):
    import shutil
    if not os.path.isdir(dst):
        os.makedirs(dst)
    for name in os.listdir(src):
        s, d = os.path.join(src, name), os.path.join(dst, name)
        if os.path.isdir(s):
            _copy_update_tree(s, d)
        else:
            shutil.copy2(s, d)

def update_install(data=None):
    # telecharge le zip du depot, remplace les fichiers du plugin, redemarre la box
    import shutil
    import zipfile
    folder = os.path.dirname(os.path.abspath(__file__))
    data = data or update_check()
    if not data:
        return False
    zip_url = data.get("zipUrl") or UPDATE_ZIP
    tmp = "/tmp/woe2_update"
    try:
        shutil.rmtree(tmp)
    except Exception:
        pass
    try:
        os.makedirs(tmp)
        archive = tmp + "/update.zip"
        download(zip_url, archive)
        with zipfile.ZipFile(archive) as z:
            z.extractall(tmp)
        root = None
        for name in os.listdir(tmp):
            path = os.path.join(tmp, name)
            if os.path.isdir(path) and (os.path.exists(os.path.join(path, "plugin.py")) or os.path.exists(os.path.join(path, "plugin.so"))):
                root = path
                break
        if root is None:
            raise RuntimeError("plugin.py/plugin.so absent du zip")
        for name in os.listdir(root):
            if name in ("Servers", ".freebuff", "__pycache__") or name.endswith((".pyc", ".md", ".bak")):
                continue
            src, dst = os.path.join(root, name), os.path.join(folder, name)
            if os.path.isdir(src):
                _copy_update_tree(src, dst)
            else:
                shutil.copy2(src, dst)
        for name in os.listdir(folder):
            if name.endswith((".pyc", ".so")):
                try:
                    os.remove(os.path.join(folder, name))
                except Exception:
                    pass
        with open("/tmp/woe2_update.log", "w") as f:
            f.write("updated to %s (code %s)\n" % (data.get("versionName"), data.get("versionCode")))
    except Exception as e:
        print("[WOE2] update install:", e)
        try:
            with open("/tmp/woe2_update.log", "w") as f:
                f.write("error=%r\n" % (e,))
        except Exception:
            pass
        return False
    os.system("(sync; sleep 1; reboot) >/dev/null 2>&1 &")
    return True

def b64d(value):
    try:
        return base64.b64decode(value).decode("utf-8", "replace")
    except Exception:
        return value or ""

def logo_file(url, w=120, h=72):
    # telecharge le logo de la chaine et le redimensionne en PNG (cache /tmp)
    if not url or not url.startswith(("http://", "https://")):
        return ""
    raw_url = url.encode("utf-8") if not isinstance(url, bytes) else url
    key = hashlib.md5(raw_url).hexdigest()[:16]
    folder = "/tmp/woe2_logos"
    try:
        os.makedirs(folder)
    except Exception:
        pass
    path = "%s/%s.png" % (folder, key)
    if os.path.exists(path):
        return path
    tmp = "%s/%s.raw" % (folder, key)
    ok = False
    try:
        download(url, tmp)
        from PIL import Image
        im = Image.open(tmp).convert("RGBA")
        im.thumbnail((w, h))
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        canvas.paste(im, ((w - im.size[0]) // 2, (h - im.size[1]) // 2), im)
        canvas.save(path, "PNG")
        ok = True
    except Exception:
        ok = False
    try:
        os.remove(tmp)
    except Exception:
        pass
    return path if ok and os.path.exists(path) else ""

def image_file(url, w, h, mode="fit", folder="vod"):
    # telecharge une image (affiche, backdrop), la redimensionne et la met en cache (/tmp)
    if not url or not url.startswith(("http://", "https://")):
        return ""
    raw_url = url.encode("utf-8") if not isinstance(url, bytes) else url
    key = hashlib.md5(raw_url + ("/%dx%d/%s" % (w, h, mode)).encode()).hexdigest()[:16]
    base = "/tmp/woe2_" + folder
    try:
        os.makedirs(base)
    except Exception:
        pass
    path = "%s/%s.png" % (base, key)
    if os.path.exists(path):
        return path
    tmp = "%s/%s.raw" % (base, key)
    ok = False
    try:
        download(url, tmp)
        try:
            from PIL import Image
        except ImportError:
            import Image
        im = Image.open(tmp).convert("RGBA")
        if mode == "fill":
            target = float(w) / h
            src = float(im.size[0]) / max(1, im.size[1])
            if src > target:
                nw = max(1, int(im.size[1] * target))
                left = (im.size[0] - nw) // 2
                im = im.crop((left, 0, left + nw, im.size[1]))
            else:
                nh = max(1, int(im.size[0] / target))
                top = (im.size[1] - nh) // 2
                im = im.crop((0, top, im.size[0], top + nh))
            im = im.resize((w, h), getattr(Image, "ANTIALIAS", 1))
        else:
            im.thumbnail((w, h))
            canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            canvas.paste(im, ((w - im.size[0]) // 2, (h - im.size[1]) // 2), im)
            im = canvas
        im.save(path, "PNG")
        ok = True
    except Exception:
        ok = False
    try:
        os.remove(tmp)
    except Exception:
        pass
    return path if ok and os.path.exists(path) else ""

def _xmltv_ts(value):
    m = re.match(r"(\d{14})(?:\s*([+-])(\d{2})(\d{2}))?", (value or "").strip())
    if not m:
        return 0
    import calendar
    from datetime import datetime
    try:
        dt = datetime.strptime(m.group(1), "%Y%m%d%H%M%S")
    except ValueError:
        return 0
    ts = calendar.timegm(dt.timetuple())
    if m.group(2):
        off = int(m.group(3)) * 3600 + int(m.group(4)) * 60
        ts -= off if m.group(2) == "+" else -off
    return int(ts)

_epg_lock = threading.Lock()
_epg_mem = {}

def _epg_paths(url):
    raw = url.encode("utf-8") if not isinstance(url, bytes) else url
    key = hashlib.md5(raw).hexdigest()[:16]
    return key, "/tmp/woe2_epg_%s.xml" % key, "/tmp/woe2_epg_%s.json" % key

def _epg_norm(text):
    # "HU- Digi World FHD" -> ("DIGIWORLD", "HU")
    t = (text or "").upper().strip()
    m = re.match(r"^([A-Z]{2,3})\s*[-|:]\s*(.+)$", t)
    country, rest = (m.group(1), m.group(2)) if m else ("", t)
    base = re.sub(r"\b(FHD|UHD|HD|SD|4K|8K)\b", "", rest)
    base = re.sub(r"[^A-Z0-9]+", "", base)
    return base, country

def _parse_xmltv(xml_path):
    # ne garde que les programmes en cours et a venir proches + les noms de chaines
    from xml.etree import ElementTree as ET
    now = time.time()
    lo, hi = now - 7200, now + 172800
    out = {}
    names = {}
    root = None
    for event, elem in ET.iterparse(xml_path, events=("start", "end")):
        if event == "start":
            if root is None:
                root = elem
            continue
        if elem.tag == "channel":
            cid = elem.get("id")
            if cid:
                for dn in elem.findall("display-name"):
                    base, country = _epg_norm(dn.text)
                    if base:
                        names.setdefault(base, {}).setdefault(country or "_", cid)
        elif elem.tag == "programme":
            ch = elem.get("channel")
            st = _xmltv_ts(elem.get("start"))
            sp = _xmltv_ts(elem.get("stop"))
            if ch and st and sp and sp >= lo and st <= hi:
                title = (elem.findtext("title") or "").strip()
                desc = (elem.findtext("desc") or "").strip()
                # les petits remplissages de grille ne sont pas de vrais programmes
                if not title.lower().startswith("filler"):
                    out.setdefault(ch, []).append([st, sp, title, desc])
        if root is not None:
            root.clear()
    return out, names

def _build_epg_index(url, xml_path, idx_path):
    fresh = False
    try:
        fresh = os.path.exists(xml_path) and time.time() - os.path.getmtime(xml_path) < 21600 and os.path.getsize(xml_path) > 10000
    except Exception:
        fresh = False
    if not fresh:
        download(url, xml_path + ".tmp")
        os.rename(xml_path + ".tmp", xml_path)
    prog, names = _parse_xmltv(xml_path)
    tmp = idx_path + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"ts": time.time(), "prog": prog, "names": names}, f)
    os.rename(tmp, idx_path)

def xmltv_programs(url, channel_id=None, name=None):
    # EPG d'un flux M3U : XMLTV du meme serveur, index construit dans un processus separe
    if not url or not (channel_id or name):
        return []
    key, xml_path, idx_path = _epg_paths(url)
    with _epg_lock:
        data = _epg_mem.get(key)
        if data is not None and time.time() - data.get("ts", 0) > 21600:
            data = None
        if data is None:
            ok = False
            try:
                ok = os.path.exists(idx_path) and time.time() - os.path.getmtime(idx_path) < 21600
            except Exception:
                ok = False
            if not ok:
                # hors de enigma2 : pas de gel de l'interface pendant l'analyse du XMLTV
                try:
                    import subprocess, sys
                    exe = sys.executable or "/usr/bin/python"
                    subprocess.call([exe, os.path.abspath(__file__), "epg", url, xml_path, idx_path])
                except Exception:
                    pass
                try:
                    ok = os.path.exists(idx_path) and time.time() - os.path.getmtime(idx_path) < 21600
                except Exception:
                    ok = False
                if not ok:
                    try:
                        _build_epg_index(url, xml_path, idx_path)
                        ok = os.path.exists(idx_path)
                    except Exception:
                        return []
            try:
                with open(idx_path) as f:
                    data = json.load(f)
            except Exception:
                return []
            _epg_mem[key] = data
        prog = data.get("prog", {})
        names = data.get("names", {})
    if not channel_id and name:
        base, country = _epg_norm(name)
        cand = names.get(base) or {}
        channel_id = cand.get(country) or cand.get("_") or (list(cand.values())[0] if cand else "")
    return [tuple(x) for x in (prog.get(channel_id) or [])]

class Xtream(object):
    LISTS = {"live": "get_live_streams", "vod": "get_vod_streams", "series": "get_series"}

    def __init__(self, s):
        self.base = s["url"].rstrip("/")
        self.u, self.p = s["user"], s["password"]
        self.meta = None

    def _live_meta(self):
        # nom -> (stream_id, logo), charge une seule fois
        if self.meta is None:
            self.meta = {}
            try:
                items = self.api(action="get_live_streams")
            except Exception:
                items = []
            for c in items or []:
                try:
                    self.meta[c["name"]] = (c.get("stream_id"), c.get("stream_icon") or "")
                except Exception:
                    pass
        return self.meta

    def logo(self, name):
        m = self._live_meta().get(name)
        return (m[1] if m else "") or ""

    def epg(self, name):
        m = self._live_meta().get(name)
        if not m or not m[0]:
            return []
        js = self.api(action="get_short_epg", stream_id=m[0], limit=3)
        out = []
        for e in (js.get("epg_listings") or []) if isinstance(js, dict) else []:
            try:
                out.append((int(e.get("start_timestamp") or 0), int(e.get("stop_timestamp") or 0),
                            b64d(e.get("title") or ""), b64d(e.get("description") or "")))
            except Exception:
                pass
        return out
    def api(self, **kw):
        q = dict(username=self.u, password=self.p, **kw)
        return get_json("%s/player_api.php?%s" % (self.base, urlencode(q)))

    def counts(self):
        info = self.api()
        if not info.get("user_info", {}).get("auth", 1):
            raise ValueError("auth")
        out = {}
        for kind, action in self.LISTS.items():
            try:
                out[kind] = len(self.api(action=action))
            except Exception:
                out[kind] = None
        return out

    def categories(self, kind):
        action = "get_%s_categories" % kind
        return [(c["category_name"], c["category_id"]) for c in self.api(action=action)]

    def link(self, folder, ident, ext):
        return "%s/%s/%s/%s/%s.%s" % (self.base, folder, quote(self.u, ""), quote(self.p, ""), ident, ext)

    def channels(self, kind, cat):
        # "*" = toutes les categories : certains panneaux ne reconnaissent pas category_id=*
        kw = {} if cat in (None, "", "*") else {"category_id": cat}
        items = self.api(action=self.LISTS[kind], **kw)
        if kind == "series":
            return [(c["name"], c["series_id"]) for c in items]
        if kind == "live":
            return [(c["name"], self.link("live", c["stream_id"], "ts")) for c in items]
        return [(c["name"], self.link("movie", c["stream_id"], c.get("container_extension") or "mp4")) for c in items]

    def vod(self, cat):
        # films d'un genre : nom, lien de lecture, affiche et backdrop
        kw = {} if cat in (None, "", "*") else {"category_id": cat}
        items = self.api(action="get_vod_streams", **kw) or []
        out = []
        for c in items:
            try:
                sid = c.get("stream_id")
                out.append({"name": c.get("name") or u"", "sid": sid,
                            "cmd": self.link("movie", sid, c.get("container_extension") or "mp4"),
                            "poster": c.get("stream_icon") or "",
                            "backdrop": c.get("backdrop_path") or ""})
            except Exception:
                pass
        return out

    def vod_info(self, item):
        # details d'un film (backdrop, synopsis...) : chargés seulement pour le film selectionne
        out = {}
        sid = item.get("sid") if isinstance(item, dict) else None
        if not sid:
            return out
        try:
            info = (self.api(action="get_vod_info", vod_id=sid) or {}).get("info") or {}
            back = info.get("backdrop_path") or info.get("movie_image") or info.get("cover_big") or ""
            if isinstance(back, (list, tuple)):
                back = back[0] if back else ""
            out["backdrop"] = back or ""
            out["poster"] = info.get("movie_image") or info.get("cover_big") or ""
            out["plot"] = info.get("plot") or info.get("description") or ""
            out["year"] = info.get("releaseDate") or info.get("releasedate") or info.get("year") or ""
            out["rating"] = info.get("rating") or ""
            out["genre"] = info.get("genre") or ""
        except Exception:
            pass
        return out

    def episodes(self, ident):
        seasons = self.api(action="get_series_info", series_id=ident).get("episodes") or {}
        if isinstance(seasons, dict):
            seasons = [seasons[k] for k in sorted(seasons, key=lambda k: int(k))]
        return [(e.get("title") or u"E%s" % e.get("episode_num"),
                 self.link("series", e["id"], e.get("container_extension") or "mp4"))
                for season in seasons for e in season]

    def shows(self, cat=None):
        # liste des series : nom, affiche, synopsis, annee, note, genre
        kw = {} if cat in (None, "", "*") else {"category_id": cat}
        items = self.api(action="get_series", **kw) or []
        out = []
        for c in items:
            try:
                back = c.get("backdrop_path") or ""
                if isinstance(back, (list, tuple)):
                    back = back[0] if back else ""
                out.append({"name": c.get("name") or u"", "id": c.get("series_id"),
                            "poster": c.get("cover") or "", "backdrop": back or "",
                            "plot": c.get("plot") or "", "cast": c.get("cast") or "",
                            "year": ("%s" % (c.get("releaseDate") or ""))[:4],
                            "rating": c.get("rating") or "", "genre": c.get("genre") or ""})
            except Exception:
                pass
        return out

    def show_info(self, show):
        # details d'une serie + liste de ses episodes
        out = {}
        sid = show.get("id") if isinstance(show, dict) else None
        if not sid:
            return out
        try:
            js = self.api(action="get_series_info", series_id=sid) or {}
        except Exception:
            return out
        info = js.get("info") or {}
        for key, names in (("plot", ("plot", "description")), ("cast", ("cast",)),
                           ("genre", ("genre",)), ("backdrop", ("backdrop_path", "cover"))):
            for name in names:
                value = info.get(name)
                if isinstance(value, (list, tuple)):
                    value = value[0] if value else ""
                if value:
                    out[key] = value
                    break
        if info.get("releaseDate"):
            out["year"] = ("%s" % info.get("releaseDate"))[:4]
        if info.get("rating"):
            out["rating"] = info.get("rating")
        seasons = js.get("episodes") or {}
        if isinstance(seasons, dict):
            groups = [seasons[k] for k in sorted(seasons, key=lambda k: int(k) if str(k).isdigit() else 0)]
        else:
            groups = list(seasons)
        eps = []
        for season in groups:
            for e in season or []:
                try:
                    einfo = e.get("info") or {}
                    num = e.get("episode_num")
                    season_num = e.get("season")
                    label = (u"S%s E%s" % (season_num, num)) if season_num and num else (e.get("title") or u"E%s" % num)
                    eps.append({"name": e.get("title") or u"E%s" % num, "label": label,
                                "cmd": self.link("series", e["id"], e.get("container_extension") or "mp4"),
                                "poster": einfo.get("movie_image") or ""})
                except Exception:
                    pass
        out["episodes"] = eps
        return out

    def resolve(self, url):
        return url

class M3U(Xtream):
    def __init__(self, s):
        self.url, self.data = s["url"], None
        self.busy = threading.Lock()
        self.ids = {}
        self.logos = {}

    def logo(self, name):
        return self.logos.get(name, "")

    def epg(self, name):
        if "get.php" not in self.url:
            return []
        return xmltv_programs(self.url.replace("get.php", "xmltv.php"), self.ids.get(name), name)

    def load(self):
        with self.busy:
            if self.data is not None:
                return self.data
            if self.url.startswith("/"):
                with open(self.url, "rb") as f:
                    text = f.read().decode("utf-8", "replace")
            else:
                text = fetch(self.url)
            if "#EXTINF" not in text:
                raise ValueError("M3U vide ou invalide")
            data = {"live": {}, "vod": {}, "series": {}}
            name, group = None, "Divers"
            for line in text.splitlines():
                line = line.strip()
                if line.startswith("#EXTINF"):
                    m = re.search(r'group-title="([^"]*)"', line)
                    group = (m.group(1) if m else "") or "Divers"
                    ml = re.search(r'(?i)tvg-logo="([^"]*)"', line)
                    mi = re.search(r'(?i)tvg-id="([^"]*)"', line)
                    name = re.sub(r'[\w-]+="[^"]*"', "", line).split(",", 1)[-1].strip()
                    if ml and ml.group(1):
                        self.logos[name] = ml.group(1)
                    if mi and mi.group(1):
                        self.ids[name] = mi.group(1)
                elif line and not line.startswith("#") and name is not None:
                    path = line.lower().split("?")[0]
                    video = path.endswith((".mp4", ".mkv", ".avi"))
                    episode = re.search(r"(?i)[\s._-]*S\d{1,2}[\s._-]*E\d{1,3}", name)
                    if "/series/" in path or (video and episode):
                        title = name[:episode.start()].strip() if episode else name
                        data["series"].setdefault(group, {}).setdefault(title or name, []).append((name, line))
                    else:
                        kind = "vod" if video or "/movie/" in path else "live"
                        data[kind].setdefault(group, []).append((name, line))
                    name = None
            self.data = data
            return data

    def counts(self):
        return dict((kind, sum(len(v) for v in groups.values())) for kind, groups in self.load().items())

    def categories(self, kind):
        return [(g, g) for g in sorted(self.load()[kind])]

    def channels(self, kind, cat):
        groups = self.load()[kind]
        if kind == "series":
            names = sorted(groups) if cat == "*" else [cat]
            out = []
            for g in names:
                for title in sorted(groups.get(g, {})):
                    out.append((title, groups[g][title]))
            return out
        if cat == "*":
            return [item for g in sorted(groups) for item in groups[g]]
        return groups.get(cat, [])

    def vod(self, cat):
        groups = self.load()["vod"]
        names = sorted(groups) if cat in (None, "", "*") else [cat]
        out = []
        for g in names:
            for name, line in groups.get(g, []):
                out.append({"name": name, "cmd": line, "poster": self.logos.get(name, ""),
                            "backdrop": ""})
        return out

    def vod_info(self, item):
        return {}

    def episodes(self, items):
        return items

    def shows(self, cat=None):
        groups = self.load()["series"]
        names = sorted(groups) if cat in (None, "", "*") else [cat]
        out = []
        for g in names:
            for title in sorted(groups.get(g, {})):
                eps = groups[g][title]
                poster = self.logos.get(title, "")
                if not poster:
                    for ep_name, line in eps:
                        poster = self.logos.get(ep_name, "")
                        if poster:
                            break
                out.append({"name": title, "id": (g, title), "poster": poster, "backdrop": "",
                            "plot": "", "cast": "", "year": "", "rating": "", "genre": g})
        return out

    def show_info(self, show):
        ident = show.get("id") if isinstance(show, dict) else None
        try:
            g, title = ident
            eps = self.load()["series"].get(g, {}).get(title, [])
        except Exception:
            eps = []
        out = []
        for i, (name, line) in enumerate(eps):
            m = re.search(r"(?i)\bS(\d{1,2})[\s._-]*E(\d{1,3})\b", name or "")
            label = u"S%s E%s" % (m.group(1), m.group(2)) if m else u"E%d" % (i + 1)
            out.append({"name": name or label, "label": label, "cmd": line,
                        "poster": self.logos.get(name, "")})
        return {"episodes": out}

class Stalker(Xtream):
    TYPES = {"live": "itv", "vod": "vod", "series": "series"}
    MAX_PAGES = 20

    def __init__(self, s):
        url = s["url"].rstrip("/")
        url = re.sub(r"/c$", "", url)
        self.api_url = url if url.endswith(".php") else url + "/portal.php"
        self.headers = {"Cookie": "mac=%s; stb_lang=en; timezone=Europe/Paris" % quote(str(s["mac"].upper())),
                        "Referer": url + "/c/", "X-User-Agent": "Model: MAG250; Link: WiFi"}
        self.all = None
        self.ch_ids = {}
        self.logos = {}
        self.last_connect = 0
        self.lock = threading.RLock()

    def call(self, **kw):
        kw["JsHttpRequest"] = "1-xml"
        return get_json(self.api_url + "?" + urlencode(kw), self.headers)["js"]

    def connect(self, force=False):
        # une poignée de main a chaque zap fait flooder le portail (beaucoup bloquent la MAC) :
        # on garde la session un moment, et on ne la refait que si create_link echoue
        if not force and self.headers.get("Authorization") and time.time() - self.last_connect < 25:
            return
        self.headers.pop("Authorization", None)
        token = self.call(type="stb", action="handshake", token="")["token"]
        self.headers["Authorization"] = "Bearer " + str(token)
        self.call(type="stb", action="get_profile")
        self.last_connect = time.time()

    def live(self):
        if self.all is None:
            js = self.call(type="itv", action="get_all_channels")
            self.all = (js.get("data") if isinstance(js, dict) else None) or []
            for c in self.all:
                try:
                    n = c.get("name")
                    if n:
                        self.ch_ids[n] = c.get("id")
                        self.logos[n] = c.get("logo") or c.get("logo_big") or ""
                except Exception:
                    pass
        return self.all

    def logo(self, name):
        self.live()
        return self.logos.get(name, "") or ""

    def epg(self, name):
        self.live()
        cid = self.ch_ids.get(name)
        if not cid:
            return []
        self.connect()
        js = self.call(type="itv", action="get_short_epg", ch_id=cid, size=3)
        data = js.get("data") if isinstance(js, dict) else None
        if isinstance(data, dict):
            items = data.get(str(cid)) or []
        else:
            items = data or []
        out = []
        for e in items:
            try:
                out.append((int(e.get("start_timestamp") or 0), int(e.get("stop_timestamp") or 0),
                            e.get("name") or "", e.get("descr") or ""))
            except Exception:
                pass
        return out

    def counts(self):
        self.connect()
        out = {"live": len(self.live())}
        for kind in ("vod", "series"):
            try:
                page = self.call(type=kind, action="get_ordered_list", category="*", p=1)
                out[kind] = int(page.get("total_items", 0)) if isinstance(page, dict) else 0
            except Exception:
                out[kind] = None
        return out

    def categories(self, kind):
        self.connect()
        action = "get_genres" if kind == "live" else "get_categories"
        js = self.call(type=self.TYPES[kind], action=action)
        items = js if isinstance(js, list) else (js.get("data") if isinstance(js, dict) else None) or []
        return [(g["title"], g["id"]) for g in items if isinstance(g, dict) and "title" in g and "id" in g]

    def pages(self, limit=None, **kw):
        out = []
        for page in range(1, (limit or self.MAX_PAGES) + 1):
            js = self.call(action="get_ordered_list", p=page, **kw)
            data = (js.get("data") if isinstance(js, dict) else None) or []
            out += data
            if not data or len(out) >= int(js.get("total_items", 0)):
                break
        return out

    def channels(self, kind, cat):
        if kind == "live":
            return [(c["name"], ("itv", c["cmd"], "")) for c in self.live() if "name" in c and "cmd" in c and str(cat) in ("*", str(c.get("tv_genre_id")))]
        self.connect()
        items = self.pages(type=self.TYPES[kind], category=cat)
        if kind == "series":
            return [(c["name"], c["id"]) for c in items if "name" in c and "id" in c]
        return [(c["name"], ("vod", c["cmd"], "")) for c in items if "name" in c and "cmd" in c]

    def vod(self, cat):
        self.connect()
        category = "*" if cat in (None, "", "*") else cat
        out = []
        # 6 pages max : le portail repond lentement (~1 s par page)
        for c in self.pages(limit=6, type="vod", category=category):
            if "name" in c and "cmd" in c:
                out.append({"name": c["name"], "cmd": ("vod", c["cmd"], ""),
                            "poster": c.get("screenshot_uri") or c.get("cover") or "",
                            "backdrop": c.get("backdrop") or c.get("screenshots") or "",
                            "plot": c.get("description") or "", "year": c.get("year") or "",
                            "rating": c.get("rating_imdb") or c.get("rating_kinopoisk") or "",
                            "genre": c.get("genres_str") or ""})
        return out

    def vod_info(self, item):
        return {}

    def episodes(self, ident):
        self.connect()
        seasons = self.pages(type="series", movie_id=ident, season_id=0, episode_id=0)
        return [(u"%s - E%s" % (season["name"], n), ("vod", season["cmd"], n))
                for season in reversed(seasons) for n in season.get("series", [])]

    def shows(self, cat=None):
        self.connect()
        category = "*" if cat in (None, "", "*") else cat
        out = []
        for c in self.pages(limit=6, type="series", category=category):
            if "name" in c and "id" in c:
                out.append({"name": c["name"], "id": c["id"],
                            "poster": c.get("screenshot_uri") or c.get("cover") or "",
                            "backdrop": c.get("backdrop") or c.get("screenshots") or "",
                            "plot": c.get("description") or "", "cast": c.get("actors") or "",
                            "year": ("%s" % (c.get("year") or ""))[:4],
                            "rating": c.get("rating_imdb") or c.get("rating_kinopoisk") or "",
                            "genre": c.get("genres_str") or ""})
        return out

    def show_info(self, show):
        ident = show.get("id") if isinstance(show, dict) else None
        if not ident:
            return {}
        self.connect()
        poster = show.get("poster") or ""
        try:
            seasons = self.pages(type="series", movie_id=ident, season_id=0, episode_id=0)
        except Exception:
            seasons = []
        eps = []
        for season in reversed(seasons):
            sname = season.get("name") or u""
            m = re.match(r"(?i)season\s*(\d+)", sname)
            img = season.get("screenshot_uri") or poster
            for n in season.get("series", []):
                label = (u"S%s E%s" % (m.group(1), n)) if m else (u"%s E%s" % (sname, n))
                eps.append({"name": u"%s - E%s" % (sname, n), "label": label,
                            "cmd": ("vod", season.get("cmd"), n), "poster": img})
        return {"episodes": eps}

    def _create_link(self, kind, cmd, episode):
        params = {"cmd": cmd, "forced_storage": "0", "disable_ad": "0", "download": "0",
                  "force_ch_link_check": "0", "JsHttpRequest": "1-xml"}
        if episode:
            params["series"] = episode
        elif kind == "itv":
            params["series"] = "0"
        resp = self.call(type=kind, action="create_link", **params)
        link = ""
        if isinstance(resp, dict):
            link = resp.get("cmd", "")
        elif isinstance(resp, str):
            link = resp
        link = str(link).strip()
        if not link:
            raise ValueError("Lien Stalker vide")
        return link.split()[-1].replace("http://http://", "http://")

    def resolve(self, value):
        kind, cmd, episode = value
        with self.lock:
            self.connect()
            try:
                return self._create_link(kind, cmd, episode)
            except Exception:
                # jeton probablement expire : une seule nouvelle poignee de main, puis on abandonne
                self.connect(force=True)
                return self._create_link(kind, cmd, episode)

def client(server):
    return {"xtream": Xtream, "m3u": M3U, "stalker": Stalker}[server["type"]](server)

def add_server(s, index=None):
    def clean(v):
        return (v.decode("utf-8", "replace") if isinstance(v, bytes) else v).strip()
    s = dict((k, clean(s.get(k, ""))) for k in ("type", "name", "url", "user", "password", "mac"))
    ok = s["type"] in ("xtream", "m3u", "stalker") and s["url"].startswith(("http://", "https://", "/"))
    if s["type"] == "xtream":
        ok = ok and s["user"] and s["password"]
    if s["type"] == "stalker":
        ok = ok and re.match(r"^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$", s["mac"])
    if s["type"] != "m3u":
        ok = ok and s["url"].startswith("http")
    # rien qui puisse casser le format du fichier
    ok = ok and not any(re.search(r"[\r\n]|;\s*(%s)\s*=|(?<![\w&?])name\s*=" % KEYS, v) for v in s.values())
    if ok:
        if index is None:
            load_servers()
        s["name"] = s["name"] or s["type"].upper()
        if index is None:
            conf["servers"].append(s)
        else:
            s["active"] = conf["servers"][index].get("active", False)
            conf["servers"][index] = s
        save()
    return bool(ok)

def set_active(index):
    for i, server in enumerate(conf["servers"]):
        server["active"] = i == index
    save()

init_servers()

def weather():
    if not conf["city"]:
        return ""
    g = get_json("https://geocoding-api.open-meteo.com/v1/search?" + urlencode({"name": conf["city"] if isinstance(conf["city"], str) else conf["city"].encode("utf-8"), "count": 1}))["results"][0]
    w = get_json("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&current_weather=true" % (g["latitude"], g["longitude"]))
    return u"%s  %d\u00b0C" % (g["name"], round(w["current_weather"]["temperature"]))

def tmdb(title):
    if not conf["tmdb_key"]:
        return "TMDB : " + tr("key") + " ?"
    title = re.sub(r"^\s*\w{2,3}\s*[|:-]\s*|\(.*?\)|\[.*?\]", "", title).strip()
    q = {"api_key": conf["tmdb_key"], "language": TMDB_LANGS[conf["tmdb_lang"]], "query": title.encode("utf-8")}
    r = get_json("https://api.themoviedb.org/3/search/multi?" + urlencode(q))["results"]
    if not r:
        return title + " : -"
    m = r[0]
    return "%s  (%s/10)\n\n%s" % (m.get("title") or m.get("name"), m.get("vote_average", "-"), m.get("overview", ""))

# ---------- web ----------
def box_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))
        return s.getsockname()[0]
    except socket.error:
        return "127.0.0.1"
    finally:
        s.close()

def web_url():
    save()
    return "http://%s:%d/?t=%s" % (box_ip(), PORT, conf["token"])

PAGE = u"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width">
<style>body{font:17px sans-serif;background:#0a3a84;color:#fff;max-width:420px;margin:auto;padding:16px}
input,select,button{width:100%%;box-sizing:border-box;padding:10px;margin:5px 0;font-size:17px}</style>
<h1>WOE2</h1><p>%s</p><form method=post>
<select name=type><option value=xtream>Xtream<option value=m3u>M3U<option value=stalker>Stalker</select>
<input name=name placeholder="Nom"><input name=url placeholder="URL" required>
<input name=user placeholder="User (Xtream)"><input name=password placeholder="Password (Xtream)">
<input name=mac placeholder="MAC (Stalker)"><button>OK</button></form>"""

class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass

    def reply(self, msg=""):
        if parse_qs(urlsplit(self.path).query).get("t") != [conf["token"]]:
            return self.send_error(403)
        body = (PAGE % escape(msg)).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.reply()

    def do_POST(self):
        if parse_qs(urlsplit(self.path).query).get("t") != [conf["token"]]:
            return self.send_error(403)
        try:
            size = min(int(self.headers.get("Content-Length", 0)), 8192)
        except ValueError:
            size = 0
        data = self.rfile.read(size).decode("ascii", "ignore")
        form = parse_qs(data)
        if not str is bytes:
            values = dict((k, v[0]) for k, v in form.items())
        else:
            values = dict((k, v[0]) for k, v in parse_qs(str(data)).items())
        self.reply("OK" if add_server(values) else "Erreur / Error")

httpd = None

def web_start():
    global httpd
    if httpd is None:
        httpd = HTTPServer(("0.0.0.0", PORT), Handler)
        t = threading.Thread(target=httpd.serve_forever)
        t.daemon = True
        t.start()

def web_stop():
    global httpd
    if httpd is not None:
        httpd.shutdown()
        httpd.server_close()
        httpd = None

if __name__ == "__main__":
    # construction de l'index EPG dans un processus separe
    import sys
    if len(sys.argv) >= 5 and sys.argv[1] == "epg":
        _build_epg_index(sys.argv[2], sys.argv[3], sys.argv[4])
