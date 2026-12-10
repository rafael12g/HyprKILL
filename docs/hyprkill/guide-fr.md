# Guide HyprKILL

HyprKILL associe des surfaces opaques, une typographie monospace, des angles
droits et des compositions industrielles en caractères ASCII. Inferno utilise le rouge pour le
focus, l’ambre pour la batterie faible ou une température élevée et un
rose pâle pour les alertes critiques. Les fonds statiques réinterprètent des
ambiances mécaniques et des affichages rétro avec des formes originales.

## Installation Fedora

Le profil HyprKILL est une surcouche pour **Fedora Workstation 45 x86_64**
avec **Hyprixe déjà déployé** et une session **Hyprland (uwsm-managed)**.
Sur une machine vierge, installer d’abord le profil Fedora Hyprixe depuis ce
dépôt avec `./install.sh native --build-runtime`, puis ouvrir la session UWSM.
Vérifier les options de l’installateur Fedora et les dépendances avant
d’appliquer la surcouche. [Installation Fedora Hyprixe](../wiki/Fedora-Installation.md)

```bash
./install-hyprkill.sh doctor
./install-hyprkill.sh install --dry-run
./install-hyprkill.sh install --theme inferno
./install-hyprkill.sh update
./install-hyprkill.sh reinstall --dry-run
```

La commande sans `--theme` conserve le thème sélectionné. `--offline`
installe ou restaure les fichiers hors session. L’application initiale
journalise les fichiers remplacés et refuse les changements personnels
en conflit. L’installateur s’appuie sur les composants personnalisés de
Hyprixe et les paquets Fedora existants. La session GNOME, les entrées KDE,
les fichiers réseau et le gestionnaire de connexion restent disponibles.

Conserver le dossier du dépôt sur disque pour les opérations de maintenance
lancées depuis la commande installée ou le centre de contrôle. Les commandes de
thème et d’énergie utilisent les fichiers déployés sous `$XDG_DATA_HOME/hyprkill`.

## Bureau et raccourcis

| Raccourci | Action |
| --- | --- |
| Super + Entrée | Kitty |
| Super + E | Dolphin |
| Super + Espace | Lanceur d’applications |
| Alt + Tab / Alt + Maj + Tab | Fenêtre suivante / précédente |
| Alt + F10 | Sélecteur de fenêtres Rofi |
| Super + Retour arrière / Super + Maj + E | Menu de session |
| Super + L | Verrouillage Hyprlock |
| Super + P | Projection |
| Super + N / B / A | Réseau / Bluetooth / Audio |
| Super + Ctrl + V | Presse-papiers |

La barre regroupe les applications, le tiroir système et les espaces de
travail à gauche, l’horloge au centre, puis les commandes système à droite.
Les indicateurs CPU, RAM, température et profil sont visibles directement.
Le bouton ≡ donne accès à l’inhibition du verrouillage automatique et
regroupe des indicateurs secondaires sur les écrans étroits. Un clic droit sur l’indicateur de notifications
bascule le mode Ne pas déranger. La décharge est affichée lorsque le noyau
expose une puissance ou le courant et la tension sur batterie.
[Liste complète des raccourcis Hyprixe](../wiki/Keybindings.md)

Le centre GTK se lance depuis Rofi en cherchant **HyprKILL** ou depuis
`hyprkill control`. L’onglet Apparence gère le thème, le fond, l’accent,
les bordures, les espacements, l’opacité, les animations et la hauteur de
Waybar. L’onglet Système ouvre les panneaux d’origine et règle le profil et
la fréquence interne en BALANCED. L’onglet Maintenance ouvre les fichiers
personnels de raccourcis et de démarrage dans l’éditeur associé et donne
accès aux diagnostics, à la sauvegarde et à la restauration.

![Centre de contrôle HyprKILL en français](images/controle.png)

## Variantes et personnalisation

| Variante | Palette |
| --- | --- |
| Inferno | Noir, blanc cassé et rouge |
| Monochrome | Noir et blanc cassé |
| Industrial | Anthracite et orange |
| Cold Steel | Gris et bleu froid |
| Dynamic | Accents extraits avec Wallust, surfaces et couleurs d’alerte fixes |

```bash
hyprkill-theme list
hyprkill-theme apply cold-steel
hyprkill-theme wallpaper "$HOME/Images/mon-fond.jpg"
hyprkill-theme accent '#ff4656'
hyprkill-theme accent default
hyprkill-theme status
hyprkill-theme verify
hyprkill-theme default
```

Le choix du fond utilise les sept compositions livrées en 1080p et 1440p.
Le centre de contrôle ouvre par défaut ce dossier. Le moteur génère et
valide les nouvelles couleurs avant de les publier. Les erreurs d’image,
d’extraction et de rechargement préservent la génération précédente.
Les sept compositions sont précalculées en JPEG à partir de caractères ASCII. Le fond Duel utilise une grille de 320 × 120 caractères.
Le fond est statique dans les trois profils.

Le compositeur, Rofi, Waybar, SwayNC, Hyprlock, Wlogout, Kitty et les
panneaux Hyprixe lisent les variantes. Kvantum, le fichier Dolphin,
Powerlevel10k et les thèmes d’applications facultatifs utilisent Inferno
fixe. L’identifiant Dolphin `HyprixeFrostedDolphin`, Kitty et
`kitty.desktop` restent les préférences KDE. Quitter et relancer une
application Qt déjà ouverte pour recharger son style.

- `~/.config/hypr/UserConfigs/hyprkill.lua` est une surcharge Lua personnelle.
- `~/.config/hypr/UserConfigs/user_keybinds.lua` conserve les raccourcis personnels.
- `~/.config/hypr/UserConfigs/hyprkill-autostart.list` accepte un identifiant
  `.desktop` par ligne. Le service UWSM lance ces applications à la prochaine connexion.
- Les fichiers `~/.config/kitty/conf.d/*.conf` surchargent Kitty après les couleurs.
- Pour afficher le message d’accueil, exporter `HYPRKILL_GREETING=1` avant de lancer Kitty.
- Pour un essai GTK isolé, lancer une application avec `GTK_THEME=HyprKILL:dark`.
- Importer `$XDG_DATA_HOME/hyprkill/ui/brave` comme thème non empaqueté dans Brave.
  Fusionner les propriétés de `ui/editors/workbench-colors.json` dans les
  préférences d’un éditeur compatible VS Code. Ces intégrations sont facultatives.
  Si `XDG_DATA_HOME` est absent, utiliser `~/.local/share`.

## Énergie

```bash
hyprkill-power status
hyprkill-power set eco
hyprkill-power set balanced
hyprkill-power set performance
hyprkill-power auto on
hyprkill-power auto off
```

ECO force l’opacité, coupe les animations et les effets et choisit 60 Hz
si l’écran interne annonce un mode correspondant. ECO ralentit le sondage de
la batterie, du réseau et de la température et coupe les transitions des tiroirs
Waybar. Une sonde CPU compatible et une batterie unique avec capteur de
puissance sont lues directement par les modules Waybar, sans relancer Python
à chaque relevé. ECO autorise le scanout direct pour les fenêtres plein écran
compatibles. Le bureau se verrouille après quatre minutes et éteint l’écran
après cinq minutes d’inactivité. BALANCED utilise des
transitions courtes et la fréquence interne disponible choisie dans le centre
de contrôle. PERFORMANCE sélectionne la fréquence interne maximale dans la
résolution active et permet les ombres et le flou avec une opacité adaptée.
Les fréquences des écrans externes se règlent avec la projection Hyprixe ou
le fichier personnel des moniteurs. Les trois profils utilisent l’API système
Power Profiles, fournie par `tuned-ppd` sur la machine testée.

L’automatisation est initialement désactivée. Le minuteur utilisateur vérifie
l’alimentation toutes les 45 secondes environ et sélectionne ECO sur batterie,
BALANCED sur secteur. Elle nécessite une session active, un indicateur secteur
et l’API Power Profiles. Vérifier les transitions physiques avant de la laisser
active. Les politiques PCI, les pilotes, le noyau et le BIOS restent gérés
par Fedora. [Mesures et protocole](performances-fr.md)

## SDDM facultatif

L’archive distribuable fournit un thème préassemblé dans
`extras/sddm/hyprkill`. Pour le régénérer depuis les sources, utiliser un
nouveau dossier de prévisualisation.

```bash
mkdir -p build
python3 -B tools/build-hyprkill-sddm.py build/hyprkill
sddm-greeter-qt6 --test-mode --theme "$PWD/build/hyprkill"
```

Pour empaqueter les traductions, passer `--lrelease` avec le chemin du
binaire Qt 6. Les chaînes sources anglaises restent disponibles autrement.

Après prévisualisation, **si SDDM est déjà votre gestionnaire actif**,
copier le dossier du thème vers `/usr/share/sddm/themes/hyprkill` après
avoir vérifié que cette destination est libre. Appliquer les contextes avec
`sudo restorecon -RF /usr/share/sddm/themes/hyprkill`. Ajouter un fichier
dédié `/etc/sddm.conf.d/95-hyprkill-theme.conf` contenant uniquement
`[Theme]` et `Current=hyprkill`. Vérifier les autres fichiers SDDM et
`/etc/sddm.conf`, qui peuvent prendre la priorité. Appliquer le contexte
SELinux au nouveau fichier. Une déconnexion contrôlée suffit pour constater
le résultat. Conserver une console virtuelle et une session de secours.
Pour revenir au thème précédent, retirer uniquement le fichier dédié
`95-hyprkill-theme.conf`. Aucune activation système n’est exécutée par
l’installateur utilisateur.

## Sauvegarde, restauration et dépannage

```bash
hyprkill doctor
hyprkill backup
hyprkill restore --list
hyprkill restore --dry-run
hyprkill restore
./install-hyprkill.sh uninstall
```

`restore` remonte d’une transaction. `uninstall` remonte toutes les
transactions HyprKILL actives et réapplique la présentation Hyprixe.
Sauvegarder et déplacer les éditions en conflit avant de restaurer.
Le journal d’installation se trouve dans `$XDG_STATE_HOME/hyprixe/backups`.
La commande `backup` crée une archive privée dans
`$XDG_STATE_HOME/hyprkill`. Pour restaurer cet instantané des fichiers
gérés et préférences, passer `restore --snapshot backup-NOM.tar.gz`.
Les fonds externes sélectionnés sont référencés par chemin et restent à
sauvegarder séparément. `XDG_STATE_HOME` vaut `~/.local/state` par défaut.

En cas d’erreur de palette, lancer `hyprkill-theme verify` puis
`hyprkill-theme default`. Vérifier `hyprctl configerrors -j` et
`journalctl --user -b -u waybar.service -u swaync.service` pour la
session active. La restauration hors session est possible depuis GNOME
ou une console avec `./install-hyprkill.sh uninstall --offline`.

[Tests restants](validation-fr.md) · [Licence](../../LICENSE) · [Crédits](../../CREDITS.md)
