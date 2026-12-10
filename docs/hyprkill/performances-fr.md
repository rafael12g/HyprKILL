# Mesures de performances

Mesures exploratoires réalisées le 10 décembre 2026 sur un Lenovo LOQ 15IAX9I,
Core i5-12450HX, 23 Gio visibles par Linux, SSD de 476,9 Gio. Fedora 45,
Hyprland 0.57.2, écran interne 1920 × 1080 à l’échelle 1,5, aucun autre
écran connecté. La batterie annonçait une capacité pleine mesurée de
54,46 Wh. Les trois séries étaient en décharge.

| Série | Heure locale | Écran | Puissance moyenne | CPU occupé | RAM utilisée médiane | Température CPU |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Hyprixe avant installation | 14 h 25 | 144 Hz | 48,66 W | 12,58 % | 5 170 Mio | 51–52 °C |
| HyprKILL BALANCED | 14 h 41 | 144 Hz | 40,01 W | 2,53 % | 5 198 Mio | 45–48 °C |
| HyprKILL ECO | 14 h 43 | 60 Hz | 39,65 W | 6,76 % | 5 212 Mio | 44–48 °C |

Chaque série couvre 30 secondes avec sept points espacés de cinq secondes.
La puissance provient de `power_now` lorsque disponible. La RAM est
`MemTotal − MemAvailable`. La charge CPU est calculée sur la différence
des compteurs de `/proc/stat`. Les charges de fond et l’état de charge
diffèrent entre les séries. En BALANCED, le profil Fedora avait été rétabli
à `power-saver` comme avant les essais. L’écart mesuré de 0,36 W entre
BALANCED et ECO ne permet pas de quantifier un gain reproductible.

La division de la capacité pleine par la puissance instantanée moyenne donne
environ 1,12 h, 1,36 h et 1,37 h pour les trois séries respectives. Ces
extrapolations décrivent ces courtes fenêtres. La capacité restante, les
variations de charge et la gestion énergétique changent le résultat sur une
décharge complète.

## Démarrage

Dix exécutions consécutives par série après l’échantillon de puissance.

| Commande | Hyprixe | HyprKILL |
| --- | ---: | ---: |
| `zsh -i -c exit`, médiane | 312,1 ms | 102,4 ms |
| `kitty --version`, médiane | 2,9 ms | 2,6 ms |

Zsh est lancé sans pseudo-terminal. Le temps couvre les fichiers
d’initialisation et le lancement du processus. `kitty --version` mesure
le lancement minimal du binaire. Les caches et les conditions de charge
diffèrent. Ces chiffres ne mesurent ni la première image de la fenêtre
Kitty ni un gain causal du thème.

Un second essai a alterné cinq fenêtres Kitty par configuration sur le
même compositeur, avec `sleep 5` comme application et un sondage
`hyprctl -j clients` toutes les 15 ms environ. Le délai médian entre le
lancement et le premier état mappé a été de **244,1 ms** pour la
configuration Kitty sauvegardée de Hyprixe et **263,1 ms** pour HyprKILL.
Cette mesure inclut le coût du sondage IPC. Deux essais ont dépassé 430 ms.
Elle ne suffit pas à isoler la contribution du thème au délai.

[Échantillons et valeurs brutes](benchmarks.json)

## Affichage et GPU

Les deux contrôleurs PCI utilisaient `i915`. L’écran interne est rattaché
au GPU intégré via `card1-eDP-1` et le second périphérique est l’Arc A530M.
La mémoire vidéo dédiée annoncée pour ce modèle n’a pas été mesurée.
L’Arc est apparu `active` dans les échantillons, même lorsque son contrôle
runtime PM était à `auto`. La cadence native et la gestion de l’Arc
dépendent des applications qui utilisent le GPU, de la topologie des
connecteurs et de la politique Fedora. HyprKILL a laissé le choix du moteur
de rendu au compositeur et la gestion PCI à Fedora. Le compteur
`gpu_busy_percent` n’était pas exposé par ces cartes et le moteur de rendu
utilisé par chaque application n’a pas été confirmé.

Les changements réels de mode ont donné ECO à 60,001 Hz, PERFORMANCE et
BALANCED à 144,001 Hz. L’API système a renvoyé respectivement `power-saver`,
`performance` et `balanced`. Le profil Fedora initial a été rétabli après
les mesures.

## Protocole comparatif à reproduire

1. Utiliser une luminosité fixe, le même réseau, les mêmes applications
   ouvertes, une plage de charge similaire et un délai de stabilisation de
   cinq minutes. Pour les watts batterie, vérifier la décharge dans sysfs.
2. Alterner Hyprixe, BALANCED et ECO. Répéter chaque scénario au moins trois
   fois avec cinq minutes d’échantillonnage et un intervalle de cinq secondes.
3. Mesurer le bureau au repos, une fenêtre Kitty, des onglets Brave déterminés,
   la même vidéo locale, un dossier Dolphin contenant les mêmes fichiers et
   une compilation identique. Refaire la série avec un écran externe si
   disponible. Mesurer à part le délai jusqu’à l’apparition des fenêtres.
4. Si les compteurs existent, relever les moteurs et la mémoire GPU via DRM
   fdinfo, et les réveils avec `powertop` ou un outil autorisé. Les
   changements de contexte enregistrés par le script ne sont pas des réveils.
   Vérifier l’accélération vidéo dans le navigateur ou avec un test VA-API.

```bash
python3 -B tools/measure-hyprkill.py eco-repos --seconds 300 --step 5 --startup > eco-repos.json
```

Le script garde les mesures sur le poste. Les profils Brave, la lecture vidéo,
Dolphin, la compilation, les réveils CPU et l’écran externe nécessitent
encore des séries comparables.

## Affinage ECO

Sur secteur, deux séries de 25 secondes ont donné 6,95 % puis 1,23 % de
CPU occupé et 5 287 puis 5 425 Mio de RAM système médiane. Les charges de
fond variaient. Ces essais ne mesurent pas un gain causal ni la décharge.
La luminosité a été réduite de 81 % à 50 % sur l’écran interne, déjà à 60 Hz.

Une lecture PSS instantanée a attribué environ 2 094 Mio à Brave et 124 Mio
au compositeur. Les compteurs DRM du processus Hyprland montrent une
activité de rendu sur le GPU intégré. Brave et d’autres applications
avaient encore des descripteurs ouverts sur l’Arc. Pour attribuer un gain
de décharge, répéter le protocole sur batterie avec les mêmes applications
ouvertes et une luminosité fixe.
