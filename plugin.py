# -*- coding: utf-8 -*-
# point d'entree du plugin WOE2 (menu Plugins + demarrage automatique de la page web)
from __future__ import print_function
import os
import platform
import shutil
from Plugins.Plugin import PluginDescriptor


def _select_so():
    # copie les modules .so de l'architecture du recepteur vers le dossier du plugin
    folder = os.path.dirname(os.path.abspath(__file__))
    machine = platform.machine().lower()
    if machine in ("aarch64", "arm64"):
        sub = "aarch64"
    else:
        sub = "arm"
    src_dir = os.path.join(folder, sub)
    if not os.path.isdir(src_dir):
        return
    for name in os.listdir(src_dir):
        if not name.endswith(".so"):
            continue
        src = os.path.join(src_dir, name)
        dst = os.path.join(folder, name)
        tmp = dst + ".tmp"
        try:
            shutil.copy2(src, tmp)
            os.rename(tmp, dst)
        except Exception:
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except Exception:
                pass


_select_so()
from . import core
from .core import conf


def main(session, **kwargs):
    from .menu import Main
    session.open(Main)


def autostart(reason, **kwargs):
    if reason == 0 and conf["web"]:
        try:
            core.web_start()
        except EnvironmentError as e:
            print("[WOE2] web:", e)
    elif reason == 1:
        core.web_stop()


def Plugins(**kwargs):
    return [PluginDescriptor(name="WOE2", description="Xtream - M3U - Stalker by Saïd M.S.", where=PluginDescriptor.WHERE_PLUGINMENU,
                             icon="plugin.png", fnc=main),
            PluginDescriptor(where=PluginDescriptor.WHERE_AUTOSTART, fnc=autostart)]
