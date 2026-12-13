# Notes de développement

## Fichiers locaux

Les scripts de test nécessitent des états instantanés précis, absents du dépôt. La création du patch fonctionne sans ces fichiers. Pour reproduire les tests, le dossier `documents/savestates/` doit contenir les états de référence Kega Fusion suivants.

| Fichier | Situation |
| --- | --- |
| `avant attack.gsx` | Début du tour du héros contre Gizmo |
| `apres attack.gsx` | Après les 3 points de dégâts et le gain de 15 EXP |
| `avant attack du paladin.gsx` | Chester cible Gizmo avec 2 PV restants |

`python check_reference.py` compare les deux premiers états. Les replays automatisés ont besoin du cœur Genesis Plus GX sous forme de DLL dans `local/genesis/`. Ils utilisent des séquences de boutons propres à ces états.

## Préférences

Les quatre bits faibles de l’octet `0xFFF70F` codent les options de combat, les sons, les scènes de boss et les barres de vie. Le jeu enregistre cet octet avec la partie. Les valeurs marquées de `0xA0` à `0xAF` sont reconnues. Les autres chargent les valeurs par défaut.

Les barres réutilisent des emplacements de sprites hors écran et les tuiles VRAM F000–F5FF sur la carte. La mini-carte et les scènes originales récupèrent cette mémoire pendant leur affichage.

## Construction et vérification

- Depuis la racine du dépôt, lancer `python build.py`. Le script vérifie la ROM US et reconstruit le fichier .bin avec sa somme de contrôle.
- Exécuter séparément `python test_alpha.py hero`, `python test_alpha.py paladin` et `python test_alpha.py level`. Les scénarios bars et barclassic activent les barres depuis CONFIG et vérifient leur mise à jour après le coup du héros. Les autres scénarios de test_alpha.py sont menu, cancel, classic, boss et quickboss. Les deux derniers remplacent temporairement le type de Gizmo par celui de Kraken Head. Le test trace les commandes audio sans restituer le son. Ces tests utilisent Genesis Plus GX Windows x64 dans local/genesis/ et les états locaux. Le démarrage de local/replay.bin restaure la mémoire du scénario avec le son désactivé. Garder ces fichiers locaux.
- Les tests contrôlent les couleurs sur les images de l’émulateur et la présence des deux récompenses dans la même fenêtre. Le test paladin vérifie la mort de Gizmo, son retrait, l’or et l’expérience, puis les dégâts infligés par un second Gizmo et le soin de Sarah avec son coût en PM. Le test level place le héros à 90 EXP en mémoire et vérifie le passage au niveau 2 avec 5 EXP restantes.
- Repères issus de [SF2DISASM](https://github.com/ShiningForceCentral/SF2DISASM). Le jeu prépare le script via 0x820C. Le prototype intercepte 0x241C8, lit les commandes 0 à 20, applique les effets avec les routines natives et transmet la liste des morts au jeu avant la fin de tour à 0x2420E. Le script utilise la grille temporaire de déplacement à 0xFF4400 pour préserver la carte à 0xFF0000. Les tests vérifient chaque image après le démarrage pour détecter les écrans noirs. Les combats de boss, les actions de zone et les cas spéciaux restent à tester.
