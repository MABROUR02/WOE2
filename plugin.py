# -*- coding: utf-8 -*-
# point d'entree du plugin WOE2 (menu Plugins + demarrage automatique de la page web)
from __future__ import print_function
from Plugins.Plugin import PluginDescriptor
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
