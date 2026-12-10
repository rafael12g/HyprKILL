# HyprKILL

Environnement Hyprland pour **Fedora Workstation**, avec des fonds en art ASCII,
des bordures graphite et une barre d’état compacte. L’esthétique emprunte aux
terminaux industriels et aux FPS rétro, dont ULTRAKILL.

![Foundry, fond ASCII HyprKILL](common/hyprkill/wallpapers/01-foundry-1080.jpg)

- Six compositions ASCII originales, livrées en 1080p et en 1440p.
- CPU, RAM, température, profil énergétique et signal Wi-Fi visibles dans Waybar.
- Cinq palettes et trois profils énergétiques indépendants.
- Centre de contrôle GTK, installation réversible et thème SDDM facultatif.

## Installation sur Fedora

Depuis une session Hyprland gérée par UWSM, suivre les prérequis, simuler
l’installation puis lancer `hyprkill control`.

```bash
./install-hyprkill.sh doctor
./install-hyprkill.sh install --dry-run
./install-hyprkill.sh install
hyprkill control
```

[Installation et restauration](INSTALL.md) · [Guide français](docs/hyprkill/guide-fr.md) ·
[English guide](docs/hyprkill/guide-en.md) · [Performances](docs/hyprkill/performances-fr.md) ·
[Validation](docs/hyprkill/validation-fr.md)

HyprKILL est basé sur [Hyprixe de pixe71](https://github.com/pixe71/Hyprixe/tree/feature/fedora-profile).
La base partagée fournit notamment la session UWSM, les panneaux natifs et les
transactions d’installation. [Architecture](docs/hyprkill/architecture.md) · [Crédits](CREDITS.md)
