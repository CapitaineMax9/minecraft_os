# MinecraftOS

**Auteur : Capitaine_Max**

MinecraftOS transforme un vieux PC en **console Minecraft**. Tu branches la clé USB, tu allumes le PC, et tu arrives directement dans **Prism Launcher**. Il n'y a pas de bureau, pas d'applications inutiles : toute la puissance du PC va au jeu.

- Le système est basé sur **Arch Linux** et très léger : Openbox, une petite barre en bas de l'écran et de la mémoire compressée (zram).
- La même clé démarre sur les **vieux PC (BIOS)** comme sur les **récents (UEFI)**.
- **Tout est gardé sur la clé** : mondes, compte Microsoft, réglages et réseaux Wi-Fi.
- Les pilotes graphiques libres sont inclus pour **Intel, AMD et NVIDIA**.
- Tu as aussi le Wi-Fi, le son, la manette, un navigateur et un bouton Éteindre.

```
┌──────────────────────────────────────────────────────────────┐
│                                                              │
│                 Prism Launcher (plein écran)                 │
│                                                              │
├──────────────────────────────────────────────────────────────┤
│ [Prism] [Navigateur] [Éteindre]          Wi-Fi  Son   14:32  │
└──────────────────────────────────────────────────────────────┘
```

## Ce qu'il te faut

| | Minimum |
|---|---|
| Processeur | **64 bits** (presque tous les PC depuis 2008). Prism Launcher ne fonctionne pas en 32 bits. |
| Carte graphique | **OpenGL 3.2** pour Minecraft 1.17 et les versions suivantes. Sur une carte plus ancienne, joue en 1.16 ou avant. |
| Mémoire (RAM) | 4 Go conseillés (2 Go au strict minimum). |
| Clé USB | **16 Go minimum, 32 Go conseillés.** Une clé USB 3 rapide fait une vraie différence. |

## Installer MinecraftOS sur une clé USB

1. **Télécharge l'image** `minecraftos-AAAA-MM-JJ.img.xz` :
   - depuis la page **Releases** du dépôt ;
   - ou depuis l'onglet **Actions** → dernier passage réussi → artefact `minecraftos-image`. GitHub l'emballe dans un `.zip` : décompresse-le pour retrouver le `.img.xz`.
2. **Écris l'image sur la clé.** ⚠️ Tout ce qui est sur la clé sera effacé.
   - **balenaEtcher** (Windows, macOS, Linux) : « Flash from file », choisis le `.img.xz`, puis ta clé, puis « Flash ». Tu n'as pas besoin de décompresser le fichier.
   - **Rufus** (Windows) : choisis le fichier, puis « Démarrer ». Si Rufus te le demande, choisis l'écriture en **mode DD**.
3. **Démarre le PC sur la clé** : allume le PC en appuyant sur la touche du menu de démarrage, puis choisis la clé USB. La touche dépend de la marque :

   | Marque | Touche habituelle |
   |---|---|
   | Dell, Lenovo, Acer, Toshiba | F12 |
   | HP | F9 ou Échap |
   | Asus | F8 ou Échap |
   | MSI | F11 |

   **Désactive le Secure Boot** dans les réglages du BIOS/UEFI (touche Suppr ou F2 au démarrage) : MinecraftOS n'est pas signé. Si le Secure Boot est actif, la clé apparaît souvent dans le menu, mais le PC la refuse avec un message comme « Secure Boot Violation » ou revient au menu.

   Sur certains très vieux PC, la clé n'apparaît pas du tout dans le menu de démarrage. Essaie alors un autre port USB (de préférence USB 2, noir) ou le réglage « Legacy / CSM » du BIOS.

## Premier démarrage

- Le système **s'agrandit tout seul** pour utiliser toute la place de la clé. Le premier démarrage est donc un peu plus long.
- Prism Launcher s'ouvre directement, en français. La mémoire de Minecraft est réglée automatiquement selon la RAM du PC : la moitié, entre 1 et 4 Go. Tu peux la changer dans les réglages de Prism.
- **Compte Microsoft** : dans Prism, ouvre « Comptes » puis « Ajouter Microsoft ». Firefox s'ouvre pour te connecter. Tu peux aussi valider le code affiché depuis ton téléphone.
- Prism télécharge lui-même Minecraft et la bonne version de Java. **Il faut une connexion Internet** la première fois.

## Utilisation

| Je veux… | Comment |
|---|---|
| Me connecter au **Wi-Fi** | Clique sur l'icône réseau en bas à droite, choisis ton réseau et tape le mot de passe (il est retenu). Avec un câble Ethernet, la connexion est automatique. |
| Régler le **son** | Molette de la souris sur l'icône du haut-parleur. Clic droit sur le fond d'écran → « Son » pour le mixeur complet. |
| Jouer à la **manette** | La manette est reconnue par le système, mais Minecraft Java ne gère pas les manettes tout seul. Dans Prism, ajoute le mod **Controlify** à ton instance (Fabric ou NeoForge). |
| Ouvrir le **navigateur** | Bouton Firefox dans la barre. |
| **Éteindre / redémarrer** | Bouton Éteindre dans la barre, ou clic droit sur le fond d'écran → « Éteindre… ». |
| **Rouvrir Prism** | Si tu fermes Prism, il se relance tout seul au bout de 2 secondes. |
| Ouvrir le **terminal de secours** | **Ctrl+Alt+T** |
| **Mettre à jour** le système | Dans le terminal de secours : `sudo pacman -Syu`. Tout est mis à jour **sauf le noyau Linux**, bloqué volontairement (`IgnorePkg = linux` dans `/etc/pacman.conf`) : il est démarré depuis la partition EFI, que pacman ne sait pas reconstruire. Pour un nouveau noyau, réécris la clé avec une nouvelle image (sauvegarde tes mondes avant). |

Conseil pour les vieux PC : installe le mod **Sodium** (ou un modpack « optimisation ») dans Prism. Il fait souvent gagner beaucoup de FPS.

## Écran noir ou session graphique qui ne démarre pas

Certaines cartes graphiques (vieilles NVIDIA surtout) sont mal reconnues :

1. Redémarre et appuie sur **Échap** pendant le démarrage (le menu est caché et n'attend qu'une seconde).
2. Choisis **« MinecraftOS (graphique de secours) »**. Il démarre avec l'option `nomodeset` et un pilote graphique simple (VESA) : moins de FPS, mais un écran qui marche.
3. Si la session graphique ne démarre toujours pas, un message s'affiche à l'écran et tu restes dans un terminal. Tu peux aussi ouvrir un autre terminal avec **Ctrl+Alt+F2** (revenir avec Ctrl+Alt+F1).

## Limites connues

- **Pas de pilote propriétaire NVIDIA.** Les cartes NVIDIA utilisent le pilote libre (nouveau), qui fonctionne mais donne moins de FPS. Les cartes AMD et Intel n'ont pas ce problème.
- **Les règles de manettes supplémentaires** (`game-devices-udev`) ne sont pas dans les dépôts officiels d'Arch. On utilise les pilotes du noyau (`xpad`, `hid`), qui reconnaissent les manettes Xbox, PlayStation et la plupart des manettes génériques.
- **Heure sur un PC qui démarre aussi Windows** : MinecraftOS lit l'horloge du PC en heure locale, comme Windows, pour que l'heure reste juste des deux côtés. Sur un PC qui ne servait qu'à Linux, l'heure peut être décalée d'une ou deux heures jusqu'à la première connexion à Internet, qui la corrige.
- La clé s'use plus vite qu'un disque dur. Le journal système est gardé en mémoire et les écritures inutiles sont limitées (`noatime`) pour la ménager.
- **Il n'y a pas de mot de passe** : MinecraftOS est fait pour une console de jeu, pas pour garder des données sensibles.

## Fabriquer l'image soi-même

L'image est fabriquée automatiquement par GitHub Actions (`.github/workflows/minecraftos.yml`) à chaque envoi de code :

1. Les tests des scripts sont lancés (`pytest`).
2. L'image est fabriquée avec **mkosi** dans un conteneur Arch Linux (`ci/construire.sh`).
3. Elle est démarrée **deux fois** dans QEMU, en mode BIOS puis en mode UEFI, comme une clé USB de 16 Go (`ci/tester-qemu.sh`). On vérifie que Prism s'affiche, que les fichiers sont gardés et que le système s'agrandit. Des captures d'écran sont prises.
4. L'image est compressée en `.img.xz`. Sur un tag `v*`, elle est publiée dans une Release.

Pour la fabriquer sur ton PC (Linux avec Docker) :

```bash
docker run --privileged --rm -v "$PWD":/src -w /src archlinux:latest bash ci/construire.sh
```

L'image se trouve ensuite dans `mkosi.output/minecraftos.raw`.

### Organisation du projet

| Chemin | Rôle |
|---|---|
| `mkosi.conf` | Description de l'image : paquets, langue, démarrage |
| `mkosi.repart/` | Partitions de la clé : EFI, BIOS, système |
| `mkosi.postinst.chroot` | Derniers réglages : utilisateur `joueur`, services, Openbox |
| `mkosi.extra/` | Fichiers copiés dans l'image (scripts `minecraftos-*`, configuration) |
| `ci/` | Fabrication et tests de démarrage |
| `tests/` | Tests des scripts et des fichiers de configuration |

## Licence

MIT, © 2026 Capitaine_Max. Minecraft est une marque de Mojang Studios. Ce projet n'est pas affilié à Mojang ni à Microsoft, et l'image ne contient aucun fichier du jeu : Prism Launcher le télécharge depuis les serveurs officiels après la connexion à ton compte.
