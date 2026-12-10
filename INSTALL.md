# Installer HyprKILL

HyprKILL cible Fedora Workstation 45 x86_64 et Hyprland sous UWSM.
Voir le [guide HyprKILL](docs/hyprkill/guide-fr.md#installation-fedora)
pour les prérequis sur une installation Fedora neuve.

```bash
./install-hyprkill.sh doctor
./install-hyprkill.sh install --dry-run
./install-hyprkill.sh install
hyprkill control
```

La commande est à lancer comme utilisateur du bureau. Pour remonter d’une
transaction, utiliser `hyprkill restore`. Les autres procédures figurent
dans le [guide de sauvegarde et restauration](docs/hyprkill/guide-fr.md#sauvegarde-restauration-et-dépannage).
