# WOE2

Plugin Enigma2 : Xtream, M3U et Stalker.

## Version compilée

La branche `main` contient seulement la version compilée du plugin :

- `arm/` : modules `.so` pour processeur arm 32 bits (VU+ / armv7l), Python 3.
- `aarch64/` : modules `.so` pour processeur arm 64 bits (Dreambox OE2.6 / aarch64), Python 2.7.
- fichiers communs : `plugin.py`, `__init__.py`, images et `version.json`.

Au chargement, `plugin.py` lit l'architecture du récepteur et copie les `.so`
du bon dossier (`arm/` ou `aarch64/`) dans le dossier du plugin.

## Installation

Télécharger le paquet de la dernière version (fichiers de la release) :

- IPK (OpenATV, OpenPLi, ...) :
  `opkg install enigma2-plugin-extensions-woe2_0.0.1_all.ipk`
- DEB (Dreambox OE2.5 / OE2.6) :
  `dpkg -i enigma2-plugin-extensions-woe2_0.0.1_all.deb`

Puis redémarrer Enigma2 ou le récepteur.

## Mise à jour automatique

À chaque lancement, le plugin lit `version.json` du dépôt en arrière-plan.
Si `versionCode` est plus grand que la version installée, il télécharge le zip
de la branche `main`, remplace les fichiers du plugin, puis redémarre le
récepteur.

- `version.json` : dernière version publiée (`versionCode`, `versionName`, `zipUrl`).
- Les fichiers du plugin sont à la racine du dépôt.
- Le dépôt doit rester public.
