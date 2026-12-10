# HyprKILL

![HyprKILL Inferno Premium](docs/hyprkill/artwork/inferno-premium.svg)

Inferno Premium introduit une barre d’instrumentation, un centre de réglages GTK
et des commandes rapides, avec des thèmes indépendants du fond d’écran.
[Guide Inferno Premium](docs/hyprkill/inferno-premium.md) ·
[Personnalisation](docs/hyprkill/customization.md)

[English](README.en.md)

Environnement Hyprland pour **Fedora Workstation**, avec des fonds en art ASCII,
des bordures graphite et une barre d’état compacte. L’esthétique emprunte aux
terminaux industriels et aux FPS rétro, dont ULTRAKILL.

![Duel, fond ASCII HyprKILL](common/hyprkill/wallpapers/07-duel-1080.jpg)

- Sept compositions ASCII originales, livrées en 1080p et en 1440p.
- Quatre dispositions Waybar, avec les mesures secondaires dans un tiroir ou en vue technique.
- Neuf palettes et trois profils énergétiques indépendants.
- Centre de contrôle GTK, installation réversible et thème SDDM facultatif.

## Installation sur Fedora

Sur Fedora 45, simuler l’installation du socle et de HyprKILL. L’option
`--with-copr` sélectionne explicitement la source des paquets Hyprland décrite
dans le guide. Sur une installation Hyprixe existante, utiliser `install`.

```bash
./install-hyprkill.sh bootstrap --dry-run --with-copr
./install-hyprkill.sh bootstrap --with-copr
hyprkill control
```

[Installation et restauration](INSTALL.md) · [Guide français](docs/hyprkill/guide-fr.md) ·
[English guide](docs/hyprkill/guide-en.md) · [Performances](docs/hyprkill/performances-fr.md) ·
[Validation](docs/hyprkill/validation-fr.md) ·
[Mesures v0.2.0](docs/hyprkill/benchmarks-v0.2.0.md) · [Changelog](CHANGELOG.md)

HyprKILL est basé sur [Hyprixe de pixe71](https://github.com/pixe71/Hyprixe/tree/feature/fedora-profile).
La base partagée fournit notamment la session UWSM, les panneaux natifs et les
transactions d’installation. [Architecture](docs/hyprkill/architecture.md) · [Crédits](CREDITS.md)
