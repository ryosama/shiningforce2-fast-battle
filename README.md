# Shining Force II — Fast Battle

**Quality of Life · Mega Drive / Genesis · US · Alpha 0.6**

Accélérez les combats de *Shining Force II* en gardant les personnages sur la carte. Les dégâts, les soins, les récompenses et les gains de niveau apparaissent au-dessus des unités. Vous pouvez aussi afficher les barres de vie tout en conservant les animations classiques.

**[Patch BPS v0.6](patches/SF2-Fast-Battle-v0.6.bps)** · [Instructions](#installation) · [Options](#options)

| Barres de vie sur la carte | Menu CONFIG |
| :---: | :---: |
| <img src="docs/screenshots/hp-bars.png" width="384" alt="Gizmo blessé face à Chester, avec les PV restants en jaune et les PV perdus en rouge"> | <img src="docs/screenshots/options.png" width="384" alt="Menu Battle Options avec Fast Battles et HP Bars activés"> |

## Installation

Le dépôt fournit un **patch BPS**. Vous devez disposer de votre propre copie de la ROM américaine d’origine.

| Fichier source | Valeur attendue |
| --- | --- |
| Version | Shining Force II (USA), format binaire `.bin` |
| Taille | 2 097 152 octets |
| CRC32 | `4815E075` |
| SHA-256 | `9adf662d09881f58ec37d174ab01e87a7fcfb24700b5f84b26c0cd4f351509e9` |

1. Faites une copie de vos sauvegardes et conservez la ROM d’origine.
2. Téléchargez [SF2-Fast-Battle-v0.6.bps](patches/SF2-Fast-Battle-v0.6.bps) avec le bouton **Download raw file** de GitHub.
3. Dans [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/), sélectionnez la ROM d’origine dans **ROM file**, puis le fichier BPS dans **Patch file**. Cliquez sur **Apply patch**.
4. Ouvrez le fichier obtenu dans votre émulateur Mega Drive. Pour changer de version du hack, repartez de la ROM d’origine.

## Options

**Les combats rapides et les barres de vie sont désactivés par défaut.** Pour les activer pendant une bataille, utilisez les boutons de la manette Mega Drive.

1. Au début du tour d’un allié, appuyez sur **B** pour libérer le curseur.
2. Placez-le sur une case vide et appuyez sur **C**. Choisissez **CONFIG** à droite, à la place de l’ancien menu SPEED.
3. Utilisez **↑ / ↓** pour sélectionner une ligne et **← / →** pour modifier sa valeur.
4. Validez avec **A** ou **C**, ou annulez avec **B**. Enregistrez ensuite la partie pour conserver vos préférences après extinction.

| Réglage | Par défaut | Effet |
| --- | :---: | --- |
| FAST BATTLES | OFF | Résout les actions des deux camps sur la carte. |
| ATTACK SOUNDS | ON | Joue les bruitages des dégâts et des soins en mode rapide. |
| BOSS SCENES | ON | Conserve la scène classique lorsqu’un boss agit ou figure parmi les cibles. |
| HP BARS | OFF | Affiche les PV des deux camps, en mode rapide comme en mode classique. |

Les réglages d’origine **MESSAGE SPEED** et **BATTLE MESSAGES** restent disponibles. Les préférences sont propres à chaque partie. Charger un état instantané rétablit les réglages de cet état.

### Lire les combats

Les barres affichent les PV restants en jaune et les PV perdus en rouge. Les bulles bleues indiquent les dégâts aux ennemis ou les soins, et les rouges les dégâts aux alliés. L’expérience et l’or apparaissent ensemble dans une bulle jaune. Les gains de niveau et de statistiques ont un fond doré.

## Compatibilité et limites

L’Alpha 0.6 a été essayée avec Kega Fusion et testée sur Genesis Plus GX. Les cartes très chargées peuvent atteindre la limite de sprites de la console et masquer certaines barres. Les effets de zone et les combats spéciaux demandent encore des essais. Certains messages secondaires, comme les objets reçus ou les sorts appris, ne s’affichent pas encore en mode rapide.

Pour signaler un problème, indiquez la bataille, l’action, les réglages et l’émulateur utilisé. Ne joignez pas de ROM.

## Construire le patch

Avec Python 3, placez votre fichier `Shining Force II (U) [!].bin` dans le dossier parent du dépôt. Depuis la racine du dépôt, exécutez les commandes suivantes.

```sh
python build.py
python make_patch.py
```

La ROM modifiée reste dans le dossier local `build/`, ignoré par Git. Le patch reproductible se trouve dans `patches/`. Les [notes de développement](docs/developpement.md) décrivent les tests, qui nécessitent des états de jeu locaux et un cœur d’émulation distinct.

| Contrôle SHA-256 | Empreinte |
| --- | --- |
| Patch BPS | `9e9db883d7f6e684f74f37382371200515f790fcc4ee284f2c794e815c0c1e51` |
| ROM après application | `5eba9c84a789a369b93e63d1cdd64ab90d7abb5e87f18bdb0c29396362661fe2` |

## Crédits

Projet amateur indépendant. Merci à [Shining Force Central et aux contributeurs de SF2DISASM](https://github.com/ShiningForceCentral/SF2DISASM) pour leur documentation du moteur du jeu.
