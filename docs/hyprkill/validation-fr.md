# Rapport de validation

## Environnement constaté

Fedora Workstation 45 x86_64, Hyprland 0.57.2 et UWSM 0.27.2 en Wayland.
SDDM est le gestionnaire de connexion configuré. Les entrées GNOME, Plasma
et Hyprland/UWSM sont présentes. Le système est en mode SELinux enforcing.
Le clavier actif est français. Waybar et Rofi conservent les exécutables
personnalisés de Hyprixe. Wallust 3.5.1 est installé localement, en dehors
de la base RPM.

Le dépôt Hyprixe de référence était propre à l’audit. Le commit
`b9d7d0219d4bbcc134a5c80ff46451cd64727a48` reste un ancêtre de la branche
`feature/hyprkill`. La sauvegarde initiale a été vérifiée par extraction
isolée de 263 fichiers ordinaires. L’installation utilisateur s’appuie
aussi sur des journaux de restauration persistants sous
`$XDG_STATE_HOME/hyprixe/backups`. La première entrée HyprKILL de cette
machine porte l’identifiant `20261210T132851.799856Z-native-hyprkill`.

## Résultats

| Contrôle | Constat |
| --- | --- |
| Régressions communes et Fedora | 402 tests, 393 réussis, 9 ignorés, zéro échec |
| Régressions Debian héritées sur l’hôte Fedora | 152 tests, 142 réussis, 10 ignorés, zéro échec dans un environnement XDG isolé |
| Audit dans la session UWSM | 72 raccourcis, handles Lua, conflits, API, clavier français, services et fond awww validés |
| Localisation | 762 messages vérifiés. Les descriptions de raccourcis doivent correspondre à un libellé exact d’un catalogue pris en charge |
| Lua | Parseur Hyprland réel, vérification des trois profils et graphe de chargement avec API simulée exécuté via liblua 5.5 |
| Bash, Python, JSON, CSS, SVG et Rasi | Syntaxe et formats vérifiés avec les parseurs disponibles |
| Kitty | Parseur natif et essais de mappage de fenêtres |
| GTK | Centre de contrôle ouvert dans Wayland, capture de sa page française |
| Dolphin et Qt | Identifiant du schéma Dolphin conservé. Fichiers Kvantum analysés comme SVG. Préférences Kitty et kitty.desktop vérifiées |
| Transactions | Installation isolée, relance idempotente, image invalide, retour arrière, restauration et conservation d’une surcharge personnelle |
| Énergie | Transitions réelles 60/144 Hz, réponses du service système, démarrage puis arrêt du minuteur |
| QML | Greeter Qt 6 exécuté cinq secondes en mode test hors écran sans erreur de chargement détectée. SDDM actif inchangé |
| RPM et services | Vérification Fedora du runtime et des catalogues déployés. Waybar, SwayNC, Hypridle, awww et cible UWSM actifs pendant l’audit |

L’audit de localisation a corrigé une comparaison littérale en anglais.
L’audit API a aussi confirmé que Hyprland 0.57.2 envoie certains identifiants
de fenêtres en hexadécimal. Les deux formats de l’API sont couverts par
les tests de sélection de fenêtre. La livraison garde le modèle de
compatibilité provisoire Hyprixe pour les versions en dehors de ses
références historiques. Les tests ignorés couvrent notamment les dépendances
optionnelles de tests Lua/C++ et les vérifications nécessitant un autre
contexte de droits. Le contrôle par touches physiques reste à effectuer.

## Vérifications matérielles et visuelles restantes

- [ ] Confirmer à la prochaine connexion que les applications configurées
  dans `hyprkill-autostart.list` se lancent une seule fois.
- [ ] Tester Alt+Tab dans les deux sens, notamment à partir d’une fenêtre
  plein écran, et vérifier les raccourcis physiques AZERTY et les touches média.
- [ ] Ouvrir Wlogout au clavier, annuler les confirmations de redémarrage
  et d’arrêt, puis tester séparément la déconnexion UWSM et la reconnexion.
- [ ] Verrouiller après avoir sauvegardé son travail, tester un mot de passe
  incorrect, vérifier la disposition, déverrouiller, suspendre puis reprendre.
  Refaire le test avec un écran externe quand il sera disponible.
- [ ] Vérifier le glisser-déposer, les miniatures et les menus Dolphin,
  puis les styles d’applications GTK 4 et les thèmes Brave et éditeur facultatifs.
- [ ] Tester la projection externe aux différents facteurs d’échelle,
  le retour au mode interne et les tiroirs Waybar avec plusieurs applications.
- [ ] Confirmer sur le matériel un changement Wi-Fi avec retour arrière de
  la configuration IP, un périphérique Bluetooth, les autorisations Polkit
  et les sorties, entrées et notifications audio.
- [ ] En prévisualisation SDDM, parcourir utilisateurs et sessions avec
  Tab et les flèches. Vérifier la lisibilité à petite définition et les
  retours d’erreur. Suivre ensuite la procédure séparée d’activation si souhaité.
- [ ] Tester le branchement et le débranchement avec le minuteur actif, puis
  l’arrêter. Les essais réalisés ont vérifié le démarrage et l’arrêt du
  minuteur ainsi que les profils en commande directe.
- [ ] Répéter les scénarios énergie à charge, luminosité et applications
  équivalentes. Les mesures exploratoires documentent le niveau observé,
  avec un gain d’autonomie restant à établir.

[Guide et restauration](guide-fr.md) · [Mesures détaillées](performances-fr.md)
