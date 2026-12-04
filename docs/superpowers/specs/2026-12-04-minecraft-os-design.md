# MinecraftOS — Document de conception

- **Auteur :** Capitaine_Max
- **Date :** 2026-12-04
- **Statut :** validé par Capitaine_Max le 2026-12-04

## 1. Intention

Recycler de vieux PC en « consoles Minecraft ». On branche une clé USB, on allume
le PC, et on arrive directement dans **Prism Launcher**. Il n'y a pas de bureau,
pas d'applications inutiles, et rien qui consomme de la mémoire ou du processeur
pour rien. Le but est de garder le maximum de performances pour le jeu.

La même clé doit fonctionner sur plusieurs PC différents, dont on ne connaît pas
la carte graphique à l'avance. Les mondes, le compte Microsoft et les réglages
sont conservés sur la clé d'une session à l'autre.

## 2. Objectifs

1. Démarrer depuis une clé USB de 32 Go ou plus, sur PC **BIOS (ancien) et UEFI (récent)**, en 64 bits.
2. Ouvrir une session automatiquement (sans mot de passe) et lancer Prism Launcher en plein écran.
3. Garder **tout** sur la clé : mondes, instances, compte Microsoft, réglages, Wi-Fi enregistrés.
4. Prendre en charge toutes les cartes graphiques avec les pilotes libres Mesa : Intel, AMD, NVIDIA (nouveau).
5. Proposer en plus de Prism Launcher :
   - la configuration du **Wi-Fi** ;
   - un bouton **Éteindre / Redémarrer** ;
   - le **son** (PipeWire) et la **manette** (côté système) ;
   - un **navigateur** pour la connexion au compte Microsoft.
6. Rester léger pour un vieux PC : peu de services, et de la mémoire compressée (zram) pour économiser la RAM.
7. Configurer le système en **français** : clavier AZERTY, langue `fr_FR.UTF-8`, fuseau horaire `Europe/Paris`.
8. Fabriquer l'image **automatiquement sur GitHub Actions**. On télécharge un fichier et on l'écrit sur la clé avec balenaEtcher ou Rufus.

## 3. Hors du périmètre (non-objectifs)

- Les PC 32 bits : Prism Launcher et Java récent ne fonctionnent pas dessus.
- Le pilote propriétaire NVIDIA dans la v1. Ses paquets pour les anciennes cartes ne sont
  plus dans les dépôts officiels d'Arch. On utilise nouveau à la place.
- Un installateur vers le disque dur du PC : la clé **est** le système.
- Le contrôle parental ou le verrouillage du système : le besoin est le recyclage, pas la restriction.
- Des instances ou des mods Minecraft préinstallés. Prism télécharge le jeu depuis Mojang
  après la connexion, et on ne redistribue aucun fichier de Minecraft.
- Les mises à jour automatiques. `pacman -Syu` reste possible depuis le terminal de secours.

## 4. Ce qui ferait échouer le projet (anti-objectifs)

- Un système lent ou lourd sur un vieux PC (par exemple un bureau complet comme KDE ou GNOME).
- Perdre ses mondes ou son compte au redémarrage.
- Une clé qui ne démarre que sur certains PC : il faut BIOS et UEFI, et aucun pilote lié à un PC précis.
- Se retrouver bloqué sur un écran noir si Prism Launcher se ferme ou plante.

## 5. Contraintes

- **Processeur 64 bits obligatoire.**
- **OpenGL 3.2 minimum** pour Minecraft 1.17 et les versions suivantes. Une très vieille carte graphique
  devra jouer en 1.16 ou avant. La documentation pour l'utilisateur doit le dire.
- **La manette** est gérée par le système, mais Minecraft Java ne gère pas les manettes
  nativement. Il faut ajouter le mod **Controlify** dans Prism. La documentation doit l'expliquer.
- **La taille de l'image** téléchargée doit rester raisonnable : moins de 2 Go compressée, pour
  respecter la limite de taille d'un fichier dans une Release GitHub.
- **L'image est construite dans un conteneur `archlinux` sur GitHub Actions**, pas sur un vrai PC Arch.

## 6. Les approches envisagées

### 6.1 Distribution de base (choisie par Capitaine_Max : **Arch Linux**)

| Option | Avantages | Inconvénients |
|---|---|---|
| **Arch Linux** ✅ | Prism Launcher est dans les dépôts officiels (`extra/prismlauncher`), Mesa est très récent (de meilleurs FPS sur les vieux GPU) et le système est léger. | Mises à jour en continu : refabriquer l'image plus tard peut changer des paquets. |
| Debian | Très stable, et la persistance live a fait ses preuves. | Pas de paquet Prism officiel, donc Flatpak, ce qui est plus lourd. |
| NixOS | Tout est déclaratif. | Difficile à modifier pour l'utilisateur. |

### 6.2 Format de la clé (choix de Claude, à valider)

| Option | Avantages | Inconvénients |
|---|---|---|
| ISO live (archiso) + persistance | Format classique, et on peut aussi la lancer en machine virtuelle. | Persistance fragile : il faut une partition ajoutée à la main ou Ventoy. Les mises à jour ne survivent pas proprement. |
| **Image disque complète (installation réelle sur la clé)** ✅ | Tout est persistant par nature, `pacman` fonctionne et rien n'est à bricoler. | La clé s'use un peu plus. On l'atténue avec `noatime` et un journal système en RAM. |

**Choix : image disque `.img`** construite avec **mkosi**. Au premier démarrage,
**systemd-repart** agrandit la partition principale pour occuper toute la clé.

### 6.3 Interface (choix de Claude, à valider)

| Option | Avantages | Inconvénients |
|---|---|---|
| Kiosque Wayland (cage) | Le plus minimaliste. | Une seule fenêtre à la fois : pas de place pour le Wi-Fi ni le navigateur. |
| **X11 + Openbox + barre tint2** ✅ | Très léger, compatible avec les vieux GPU et nouveau, et Minecraft tourne nativement sous X11. | X11 est une technologie ancienne, mais c'est sans importance ici. |
| Bureau complet (XFCE…) | Complet. | Trop lourd, et contraire à l'objectif. |

## 7. Conception

### 7.1 Démarrage

```
Allumage → GRUB (BIOS ou UEFI) → Linux → connexion automatique de l'utilisateur « joueur » sur tty1
        → startx → Openbox → barre tint2 + Prism Launcher en plein écran
```

- Bootloader : GRUB pour BIOS (`i386-pc`) et pour UEFI (`x86_64-efi`, installé aussi au
  chemin « amovible » `EFI/BOOT/BOOTX64.EFI` pour être reconnu par tous les PC).
- L'initramfs doit être **générique** : tous les pilotes de stockage, USB et graphiques, sans détection propre à un PC.
- GRUB attend 1 seconde, sans menu visible, pour démarrer vite.

### 7.2 Utilisateur et session

- Utilisateur : `joueur`, sans mot de passe, connexion automatique (getty `--autologin`).
- `~/.bash_profile` lance `startx` sur tty1.
- L'autostart d'Openbox lance la barre tint2, nm-applet (Wi-Fi), l'icône de volume, puis
  Prism Launcher **dans une boucle** : si Prism est fermé ou plante, il se relance. On ne
  se retrouve jamais devant un écran vide.

### 7.3 Ce qu'on voit à l'écran

```
┌──────────────────────────────────────────────────────────────┐
│                                                              │
│                 Prism Launcher (fenêtre maximisée)           │
│                                                              │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│ [🟩 Prism] [🌐 Navigateur]              📶 Wi-Fi  🔊  ⏻ 14:32 │
└──────────────────────────────────────────────────────────────┘
```

- **📶 Wi-Fi** : icône NetworkManager (`nm-applet`). Un clic affiche les réseaux, et le mot de passe est retenu.
- **🔊** : icône de volume. Un clic gauche règle le volume, un clic droit ouvre le mixeur complet.
- **⏻** : une petite fenêtre propose « Éteindre », « Redémarrer » ou « Annuler ».
- **🌐 Navigateur** : Firefox, aussi utilisé par Prism pour la connexion Microsoft. Prism
  propose aussi la connexion par code, à valider depuis un téléphone.
- Quand Minecraft est en plein écran, il passe au-dessus de la barre.
- Raccourci de secours **Ctrl+Alt+T** : un terminal (xterm) pour la maintenance.

### 7.4 Matériel

- Graphique : `mesa`, `vulkan-intel`, `vulkan-radeon`, `vulkan-nouveau`, `xf86-video-*` si utile, et
  `linux-firmware` complet (Wi-Fi et GPU).
- Son : `pipewire`, `pipewire-pulse`, `wireplumber`.
- Manette : modules noyau (xpad, hid) et règles udev de `game-devices-udev`, si le paquet est disponible.
- Réseau : NetworkManager (Ethernet automatique et Wi-Fi).
- Permissions : `polkit`, pour que la session locale active de `joueur` puisse enregistrer un
  Wi-Fi et éteindre ou redémarrer sans mot de passe (comportement par défaut de logind et
  NetworkManager pour une session locale active).
- Java : Prism télécharge lui-même la bonne version de Java. On installe quand même
  `jre21-openjdk` en secours.

### 7.5 Légèreté et usure de la clé

- zram (`zram-generator`) : la moitié de la RAM en swap compressé.
- Partitions montées en `noatime`, et journald en mémoire (`Storage=volatile`).
- Aucun service inutile : pas de serveur SSH, pas de cups, pas d'avahi.
- **Premier démarrage** : un script règle la mémoire maximale de Minecraft dans Prism
  (`MaxMemAlloc`) selon la RAM du PC : environ la moitié, entre 1 et 4 Go.
  Il règle aussi la langue de Prism en français.

### 7.6 Construction et distribution

- Dépôt : configuration `mkosi` (`mkosi.conf` et `mkosi.extra/` pour les fichiers ajoutés).
- GitHub Actions : un workflow lance un conteneur `archlinux:latest`, installe mkosi,
  construit l'image, la compresse (`.img.zst` ou `.img.xz`) et la publie comme artefact.
  Lors d'un tag `v*`, il la publie aussi dans une Release.
- Image de base d'environ 8 Go, agrandie au premier démarrage.
- `README.md` en français : comment télécharger l'image, l'écrire avec balenaEtcher ou Rufus
  (mode DD), choisir la clé au démarrage du PC (F12, F8, Échap…), et les limites (64 bits,
  OpenGL 3.2, manette et Controlify).
- L'auteur est **Capitaine_Max** partout : README, LICENSE et métadonnées.

### 7.7 Tests

- Démarrage de l'image dans **QEMU**, en mode BIOS **et** en mode UEFI (OVMF), dans la CI ou
  en local. On vérifie l'arrivée sur la session graphique et le lancement de Prism avec une
  capture d'écran (QEMU monitor `screendump`).
- Vérification que la partition principale a bien été agrandie au premier démarrage.
- Vérification que les fichiers sont conservés après un redémarrage (fichier témoin dans `~`).

## 8. Laissé au constructeur

- Le choix exact de l'icône de volume (`pasystray`, `volumeicon`…) et de la boîte de dialogue
  Éteindre (`yad` ou `zenity`).
- Le format de compression de l'image (zstd ou xz), selon la taille obtenue.
- Les détails de la configuration mkosi (version, options de partitionnement).
