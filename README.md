# WOE2

Plugin Enigma2 : Xtream, M3U et Stalker.

## Mise à jour automatique

À chaque lancement, le plugin lit `version.json` du dépôt en arrière-plan.
Si `versionCode` est plus grand que la version installée, il télécharge le zip
de la branche `main`, remplace les fichiers du plugin, puis redémarre le
récepteur.

- `version.json` : dernière version publiée (`versionCode`, `versionName`, `zipUrl`).
- Les fichiers du plugin sont à la racine du dépôt.
- Le dépôt doit rester public.

Pour publier une nouvelle version : augmenter `VERSION_CODE` (et `VERSION`)
dans `core.py`, puis augmenter `versionCode` dans `version.json`.
