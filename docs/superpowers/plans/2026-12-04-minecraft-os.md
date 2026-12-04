# MinecraftOS — Plan d'implémentation

> **Pour les agents :** sous-compétence REQUISE : superpowers:subagent-driven-development (recommandé) ou superpowers:executing-plans pour exécuter ce plan tâche par tâche. Les étapes utilisent des cases à cocher (`- [ ]`).

**Objectif :** produire une image disque Arch Linux à écrire sur une clé USB. Elle démarre en BIOS et en UEFI, ouvre automatiquement Prism Launcher dans une session Openbox légère et garde tout sur la clé.

**Architecture :** l'image est décrite par une configuration **mkosi** (`mkosi.conf`, `mkosi.repart/`, `mkosi.extra/`, `mkosi.postinst.chroot`). Les comportements propres au projet sont dans de petits scripts bash (`/usr/local/bin/minecraftos-*`), testés en local avec pytest et des commandes factices placées dans le PATH. La construction (conteneur `archlinux:latest`) et les tests de démarrage (QEMU en BIOS et UEFI, deux démarrages) tournent sur GitHub Actions.

**Technologies :** Arch Linux, mkosi, systemd-repart, GRUB (BIOS et UEFI), Xorg + Openbox + tint2, NetworkManager, PipeWire, Prism Launcher, Firefox, bash, pytest + shellcheck-py, QEMU + OVMF.

**Spécification :** `docs/superpowers/specs/2026-12-04-minecraft-os-design.md`

## Contraintes globales

- Auteur : **Capitaine_Max** dans le README, la LICENSE (MIT) et tous les en-têtes de script (`# Auteur : Capitaine_Max`).
- Commits : auteur `Capitaine_Max <CapitaineMax9@users.noreply.github.com>`. **Jamais l'e-mail personnel.**
- Tous les textes visibles par l'utilisateur sont en français.
- Le PC cible est en 64 bits (`x86-64`) uniquement.
- Utilisateur `joueur`, UID 1000, sans mot de passe, connexion automatique sur tty1.
- Langue `fr_FR.UTF-8`, clavier `fr` (console **et** X11), fuseau `Europe/Paris`, nom de machine `minecraftos`.
- Mémoire de Minecraft : moitié de la RAM, arrondie vers le bas au multiple de 256 Mio, bornée à **[1024, 4096] Mio**. `MinMemAlloc=512`.
- Pilotes graphiques libres Mesa uniquement (pas de pilote propriétaire NVIDIA).
- Image publiée compressée en **xz** (compatible balenaEtcher et Rufus), d'une taille **< 2 Go**.
- Aucun fichier de Minecraft n'est inclus dans l'image.
- Cet environnement de développement ne peut pas joindre les miroirs Arch : **toute construction d'image se fait en CI**. On lit les résultats de la CI avec `gh api` (annotations des check-runs).

## Points à surveiller en revue

1. **Configuration Prism déjà personnalisée** : si l'utilisateur a changé `MaxMemAlloc`, le script ne doit jamais l'écraser. → Tâche 1, `test_preserve_reglages_utilisateur`.
2. **Prism plante en boucle** : la boucle de relance doit faire une pause entre deux lancements, pour ne pas bloquer un vieux processeur à 100 %. → Tâche 3, `test_pause_entre_relances`.
3. **Premier démarrage sans réseau** : Prism doit quand même s'afficher. → Tâche 5, premier démarrage BIOS avec `-nic none`.
4. **Clavier QWERTY dans X** alors que la console est en AZERTY. → Tâche 3, `test_clavier_azerty_x11`.
5. **UEFI sans entrée de démarrage enregistrée** (un PC qui n'a jamais vu la clé) : il faut le chemin amovible `EFI/BOOT/BOOTX64.EFI`. → Tâche 5, test UEFI avec un fichier `OVMF_VARS` vierge.

---

## Structure des fichiers

```
LICENSE, README.md, .gitignore, requirements-dev.txt
mkosi.conf                                   configuration de l'image
mkosi.repart/00-esp.conf, 05-bios.conf, 10-racine.conf
mkosi.postinst.chroot                        locale, utilisateur, services, patch Openbox
mkosi.extra/                                 fichiers copiés tels quels dans l'image
  etc/systemd/system/getty@tty1.service.d/autologin.conf
  etc/systemd/zram-generator.conf
  etc/systemd/journald.conf.d/10-volatile.conf
  etc/X11/xorg.conf.d/00-clavier.conf
  etc/xdg/openbox/autostart, menu.xml
  etc/xdg/mimeapps.list
  etc/sudoers.d/10-joueur
  etc/skel/.bash_profile, .xinitrc, .config/tint2/tint2rc
  usr/lib/repart.d/50-racine.conf
  usr/lib/systemd/system/minecraftos-agrandir.service, minecraftos-test.service
  usr/local/bin/minecraftos-config-prism, -alimentation, -session, -agrandir, -test
  usr/local/share/applications/minecraftos-alimentation.desktop
ci/construire.sh                             construction (dans le conteneur archlinux)
ci/tester-qemu.sh                            deux démarrages QEMU + rapport
ci/analyser-capture.py                       vérifie que la capture d'écran n'est pas noire
.github/workflows/minecraftos.yml
tests/conftest.py                            outils : PATH factice, chemins des scripts
tests/test_config_prism.py, test_alimentation.py, test_session.py, test_fichiers.py, test_shellcheck.py
```

---

### Tâche 1 : réglage automatique de Prism (`minecraftos-config-prism`) + outillage de test

**Fichiers :**
- Créer : `requirements-dev.txt` (`pytest`, `shellcheck-py`), `.gitignore` (`mkosi.output/`, `mkosi.cache/`, `*.raw`, `*.img*`, `__pycache__/`, `.pytest_cache/`), `LICENSE` (MIT, © 2026 Capitaine_Max)
- Créer : `mkosi.extra/usr/local/bin/minecraftos-config-prism` (exécutable)
- Créer : `tests/conftest.py`, `tests/test_config_prism.py`, `tests/test_shellcheck.py`

**Interfaces :**
- Produit : `minecraftos-config-prism` sans argument. Variables d'environnement :
  `MINECRAFTOS_MEMINFO` (par défaut `/proc/meminfo`) et `MINECRAFTOS_PRISM_DIR` (par défaut `$HOME/.local/share/PrismLauncher`).
  Il crée le dossier si besoin. Dans `prismlauncher.cfg` (format plat `clé=valeur`), il ajoute **seulement les clés absentes** :
  `MaxMemAlloc=<calcul>`, `MinMemAlloc=512`, `Language=fr`, `LaunchMaximized=true`. Code de sortie 0.
- Produit (`conftest.py`) : la fixture `executer(script: str, env: dict, path_factice: dict[str, str] | None) -> subprocess.CompletedProcess`. Elle lance `mkosi.extra/usr/local/bin/<script>` avec bash. `path_factice` associe un nom de commande au contenu d'un script factice, placé dans un dossier temporaire en tête du PATH.

- [ ] **Étape 1 : écrire les tests qui échouent**

```python
# tests/test_config_prism.py
@pytest.mark.parametrize("memtotal_kb, attendu", [
    (1_000_000, 1024), (2_000_000, 1024), (4_000_000, 1792),
    (8_000_000, 3840), (16_000_000, 4096),
])
def test_calcul_memoire(tmp_path, executer, memtotal_kb, attendu):
    # meminfo factice "MemTotal:  <kb> kB" → cfg contient f"MaxMemAlloc={attendu}"

def test_ajoute_langue_et_options(...):
    # cfg contient "Language=fr", "MinMemAlloc=512", "LaunchMaximized=true"

def test_idempotent(...):
    # deux exécutions → chaque clé apparaît exactement une fois

def test_preserve_reglages_utilisateur(...):
    # cfg initial "MaxMemAlloc=6000\nLanguage=en\n" → inchangés, seules les clés manquantes sont ajoutées
```

```python
# tests/test_shellcheck.py
def test_shellcheck_tous_les_scripts():
    # shellcheck -s bash sur chaque fichier de mkosi.extra/usr/local/bin/, ci/*.sh et mkosi.postinst.chroot (s'ils existent) → code 0
```

- [ ] **Étape 2 : vérifier qu'ils échouent**
Lancer : `pip install -r requirements-dev.txt && pytest tests/test_config_prism.py -v`
Résultat attendu : ÉCHEC (le script n'existe pas).

- [ ] **Étape 3 : écrire `minecraftos-config-prism`** (`#!/usr/bin/env bash`, `set -euo pipefail`, en-tête auteur). Le calcul se fait en arithmétique entière bash :
`mio=kb/1024 ; max=(mio/2)/256*256 ; borner à [1024,4096]`.

- [ ] **Étape 4 : vérifier que les tests passent**
Lancer : `pytest tests/ -v`
Résultat attendu : tout PASSE, shellcheck compris.

- [ ] **Étape 5 : commit**
`git add . && git commit -m "feat: réglage automatique de la mémoire et de la langue de Prism"`

---

### Tâche 2 : bouton Éteindre / Redémarrer (`minecraftos-alimentation`)

**Fichiers :**
- Créer : `mkosi.extra/usr/local/bin/minecraftos-alimentation`
- Créer : `mkosi.extra/usr/local/share/applications/minecraftos-alimentation.desktop` (`Name=Éteindre`, `Exec=minecraftos-alimentation`, `Icon=system-shutdown`)
- Créer : `tests/test_alimentation.py`

**Interfaces :**
- Consomme : la fixture `executer` (Tâche 1).
- Produit : `minecraftos-alimentation` lance
  `yad --center --title="MinecraftOS" --text="Que veux-tu faire ?" --button="Éteindre:10" --button="Redémarrer:20" --button="Annuler:1"`.
  Code 10 → `systemctl poweroff`, code 20 → `systemctl reboot`, tout autre code → rien. Sortie toujours 0.

- [ ] **Étape 1 : écrire les tests qui échouent** (`yad` factice qui sort avec `$CODE_YAD`, `systemctl` factice qui écrit ses arguments dans `$JOURNAL`)

```python
@pytest.mark.parametrize("code, attendu", [(10, "poweroff"), (20, "reboot"), (1, None), (252, None)])
def test_choix(..., code, attendu):
    # attendu None → le journal de systemctl est vide ; sinon il contient exactement l'argument attendu
    # code de sortie du script == 0
```

- [ ] **Étape 2 : vérifier l'échec** — `pytest tests/test_alimentation.py -v` → ÉCHEC
- [ ] **Étape 3 : écrire le script** (`set -uo pipefail`, sans `-e`, car `yad` renvoie un code non nul par conception)
- [ ] **Étape 4 : vérifier** — `pytest tests/ -v` → tout PASSE
- [ ] **Étape 5 : commit** — `feat: boîte de dialogue Éteindre / Redémarrer`

---

### Tâche 3 : session graphique (boucle Prism, Openbox, tint2, clavier)

**Fichiers :**
- Créer : `mkosi.extra/usr/local/bin/minecraftos-session`
- Créer : `mkosi.extra/etc/skel/.bash_profile` (`if [ -z "${DISPLAY:-}" ] && [ "${XDG_VTNR:-}" = 1 ]; then exec startx; fi`)
- Créer : `mkosi.extra/etc/skel/.xinitrc` (`exec openbox-session`)
- Créer : `mkosi.extra/etc/xdg/openbox/autostart` : lance en arrière-plan `tint2`, `nm-applet`, `pasystray` et `minecraftos-session`
- Créer : `mkosi.extra/etc/xdg/openbox/menu.xml` : menu du clic droit avec les entrées « Prism Launcher », « Navigateur » (firefox), « Terminal » (xterm), « Éteindre… » (minecraftos-alimentation)
- Créer : `mkosi.extra/etc/skel/.config/tint2/tint2rc` : barre en bas, lanceurs Prism (`/usr/share/applications/org.prismlauncher.PrismLauncher.desktop`), Firefox (`/usr/share/applications/firefox.desktop`), Éteindre (`/usr/local/share/applications/minecraftos-alimentation.desktop`), puis zone de notification (systray) et horloge `%H:%M`
- Créer : `mkosi.extra/etc/X11/xorg.conf.d/00-clavier.conf` (`Section "InputClass"`, `MatchIsKeyboard "on"`, `Option "XkbLayout" "fr"`)
- Créer : `tests/test_session.py`, `tests/test_fichiers.py`

**Interfaces :**
- Consomme : `minecraftos-config-prism` (Tâche 1), le `.desktop` de la Tâche 2.
- Produit : `minecraftos-session` lance `minecraftos-config-prism` une fois, puis répète en boucle `prismlauncher` suivi de `sleep "$MINECRAFTOS_PAUSE"` (2 par défaut). Si `MINECRAFTOS_MAX_RELANCES` est défini (vide par défaut, donc infini), la boucle s'arrête après ce nombre de lancements.
- Produit (Tâche 4) : un patch de `/etc/xdg/openbox/rc.xml` fait dans le script postinst. Les tests de cette tâche ne couvrent que les fichiers listés ci-dessus.

- [ ] **Étape 1 : écrire les tests qui échouent**

```python
# tests/test_session.py   (prismlauncher, minecraftos-config-prism et sleep factices, qui écrivent dans un journal)
def test_relance_prism():           # MAX_RELANCES=3 → 3 lancements de prismlauncher, 1 seul appel à config-prism, et avant le premier lancement
def test_pause_entre_relances():    # MAX_RELANCES=2, PAUSE=7 → le sleep factice reçoit "7" au moins une fois
```

```python
# tests/test_fichiers.py
def test_clavier_azerty_x11():      # 00-clavier.conf contient 'Option "XkbLayout" "fr"'
def test_autostart_openbox():       # chaque ligne attendue (tint2, nm-applet, pasystray, minecraftos-session) se termine par "&"
def test_menu_openbox_xml_valide(): # xml.etree analyse menu.xml sans erreur et trouve les 4 libellés
def test_tint2_lanceurs():          # tint2rc contient les 3 chemins launcher_item_app ci-dessus et "systray"
def test_bash_profile_startx():     # .bash_profile contient "exec startx" et XDG_VTNR
def test_scripts_executables():     # chaque fichier de mkosi.extra/usr/local/bin a le bit exécutable dans git (git ls-files -s → 100755)
```

- [ ] **Étape 2 : vérifier l'échec** — `pytest tests/test_session.py tests/test_fichiers.py -v` → ÉCHEC
- [ ] **Étape 3 : écrire `minecraftos-session` et les fichiers de configuration**
- [ ] **Étape 4 : vérifier** — `pytest tests/ -v` → tout PASSE
- [ ] **Étape 5 : commit** — `feat: session graphique Openbox avec Prism Launcher relancé automatiquement`

---

### Tâche 4 : configuration de l'image mkosi

**Fichiers :**
- Créer : `mkosi.conf`, `mkosi.repart/*.conf`, `mkosi.postinst.chroot`
- Créer : dans `mkosi.extra/`, `autologin.conf`, `zram-generator.conf`, `10-volatile.conf`, `mimeapps.list`, `10-joueur` (sudoers), `50-racine.conf` (repart.d), `minecraftos-agrandir` et son service
- Modifier : `tests/test_fichiers.py` (ajouts)

**Interfaces :**
- Consomme : tout `mkosi.extra/` des Tâches 1 à 3.
- Produit (Tâche 5) : `mkosi -f build` écrit `mkosi.output/minecraftos.raw` (non compressé). La partition racine porte le label GPT `minecraftos-racine`.

- [ ] **Étape 1 : écrire les tests qui échouent** (dans `tests/test_fichiers.py`, avec `configparser` en `strict=False` et les clés multiples gérées en lisant le texte)

```python
def test_mkosi_conf():
    # [Distribution] Distribution=arch, Architecture=x86-64
    # [Output] Format=disk, ImageId=minecraftos, CompressOutput=no
    # [Content] Bootable=yes, Bootloader=grub, BiosBootloader=grub, Locale=fr_FR.UTF-8, Keymap=fr,
    #   Timezone=Europe/Paris, Hostname=minecraftos, WithDocs=no, Ssh=never
    # KernelCommandLine contient "root=PARTLABEL=minecraftos-racine", "rw", "rootflags=noatime", "quiet"
    # Packages contient : prismlauncher firefox firefox-i18n-fr openbox tint2 networkmanager
    #   network-manager-applet pipewire wireplumber yad zram-generator linux linux-firmware grub polkit
def test_repart_bios_et_esp():
    # 05-bios.conf Type=21686148-6449-6e6f-744e-656564454649 ; 00-esp.conf Type=esp Format=vfat
def test_repart_racine():
    # 10-racine.conf Type=root Format=ext4 Label=minecraftos-racine CopyFiles=/ Minimize=guess GrowFileSystem=yes
def test_repart_d_cible():
    # usr/lib/repart.d/50-racine.conf Type=root, sans SizeMaxBytes
def test_autologin_joueur():        # autologin.conf : "ExecStart=" vide puis une ligne avec "--autologin joueur"
def test_journal_volatile():        # Storage=volatile
def test_zram():                    # [zram0] et zram-size = ram / 2
def test_navigateur_par_defaut():   # mimeapps.list : x-scheme-handler/http et https = firefox.desktop
def test_agrandir_service():        # minecraftos-agrandir.service : After=systemd-repart.service, WantedBy=multi-user.target
```

- [ ] **Étape 2 : vérifier l'échec** — `pytest tests/test_fichiers.py -v` → ÉCHEC

- [ ] **Étape 3 : écrire `mkosi.conf`** avec les valeurs testées et cette liste exacte de paquets :
`base linux linux-firmware intel-ucode amd-ucode grub sudo e2fsprogs networkmanager network-manager-applet polkit xorg-server xorg-xinit xf86-input-libinput mesa vulkan-intel vulkan-radeon vulkan-nouveau openbox tint2 xterm yad pipewire pipewire-pulse pipewire-alsa wireplumber pavucontrol pasystray firefox firefox-i18n-fr prismlauncher jre21-openjdk zram-generator xdg-utils noto-fonts ttf-dejavu`.
Ajouter `KernelInitrdModules=default` et le motif `/drivers/usb/storage/`. Le partitionnement est fourni par `mkosi.repart/` : `00-esp.conf` (`SizeMinBytes=512M`, `CopyFiles=/efi:/`), `05-bios.conf` (`SizeMinBytes=1M`), puis `10-racine.conf`.

- [ ] **Étape 4 : écrire `mkosi.postinst.chroot`** (bash, `set -euo pipefail`, exécuté dans l'image) :
  1. Décommenter `fr_FR.UTF-8 UTF-8` et `en_US.UTF-8 UTF-8` dans `/etc/locale.gen`, puis lancer `locale-gen`.
  2. `useradd -m -u 1000 -G wheel -s /bin/bash joueur && passwd -d joueur`. Le contenu de `/etc/skel`, copié depuis `mkosi.extra` avant ce script, arrive ainsi dans le dossier personnel.
  3. `systemctl enable NetworkManager.service systemd-timesyncd.service minecraftos-agrandir.service`.
  4. Dans `/etc/xdg/openbox/rc.xml`, insérer avant `</keyboard>` le raccourci `C-A-t` qui lance `xterm`, et avant `</applications>` la règle `<application class="*rism*"><maximized>yes</maximized></application>`. Arrêter le script (`exit 1`) si l'une des deux balises est introuvable.
  5. `chmod 0440 /etc/sudoers.d/10-joueur`. Le fichier contient `joueur ALL=(ALL) NOPASSWD: ALL`, ce qui permet la maintenance (`pacman -Syu`) depuis Ctrl+Alt+T.

- [ ] **Étape 5 : écrire `minecraftos-agrandir`** : `systemd-repart --dry-run=no`, puis `resize2fs "$(findmnt -no SOURCE /)"`. Ces commandes ne font rien si la partition occupe déjà toute la clé. Le service associé est de `Type=oneshot`.

- [ ] **Étape 6 : vérifier** — `pytest tests/ -v` → tout PASSE (shellcheck inclut `mkosi.postinst.chroot`)
- [ ] **Note sur les manettes** : `game-devices-udev` n'est pas dans les dépôts officiels d'Arch (il est sur AUR). On s'appuie sur les pilotes du noyau (`xpad`, `hid-*`) et sur les ACL de logind pour la session active. C'est un écart à la spécification §7.4 : le noter dans le README.

- [ ] **Étape 7 : commit** — `feat: configuration mkosi de l'image MinecraftOS`

---

### Tâche 5 : construction et tests de démarrage en CI

**Fichiers :**
- Créer : `mkosi.extra/usr/local/bin/minecraftos-test` et `mkosi.extra/usr/lib/systemd/system/minecraftos-test.service`
- Créer : `ci/construire.sh`, `ci/tester-qemu.sh`, `ci/analyser-capture.py`, `.github/workflows/minecraftos.yml`
- Modifier : `mkosi.postinst.chroot` (activer `minecraftos-test.service`), `tests/test_fichiers.py`

**Interfaces :**
- Consomme : `mkosi.output/minecraftos.raw` (Tâche 4).
- Produit : le service de test ne s'active **que** dans QEMU, grâce à `ConditionCredential=minecraftos.test`. QEMU fournit cet identifiant avec `-smbios type=11,value=io.systemd.credential:minecraftos.test=1`. Le script `minecraftos-test` :
  incrémente `/var/lib/minecraftos-test/compteur` ; attend jusqu'à 300 s que `pgrep -u joueur -f prismlauncher` réussisse ;
  écrit sur `/dev/ttyS0` les lignes `MINECRAFTOS boot=<n>`, `MINECRAFTOS prism=ok|absent`, `MINECRAFTOS racine_gio=<taille de / en Gio>` et `MINECRAFTOS capture` ; attend 20 s, puis lance `systemctl poweroff`.
- Produit : `ci/tester-qemu.sh <image.raw> <bios|uefi>` copie l'image, l'agrandit à 16 G (`truncate`) et démarre deux fois avec KVM et 4 Go de RAM (`-serial file:` et `-monitor unix:`). Quand la ligne `MINECRAFTOS capture` apparaît, il fait un `screendump` vers `capture-<mode>-<n>.ppm`. Délai maximal : 600 s par démarrage, avec une capture forcée si le délai est dépassé.
  Premier démarrage BIOS : `-nic none`. Mode UEFI : `OVMF_CODE_4M.fd` et une copie **vierge** de `OVMF_VARS_4M.fd`.
  Il affiche le journal série complet. Il émet `::notice title=<mode> démarrage <n>::<lignes>` ou `::error ...`. Il sort avec 1 si `prism≠ok`, si `boot≠n` ou si `racine_gio < 12` au second démarrage.
- Produit : `ci/analyser-capture.py <fichier.ppm>` lit le format P6 avec la bibliothèque standard et affiche la part de pixels non noirs. Il sort avec 1 si cette part est inférieure à 5 %.

- [ ] **Étape 1 : tests locaux qui échouent** (`tests/test_fichiers.py`)

```python
def test_service_test_conditionne():   # ConditionCredential=minecraftos.test présent
def test_analyser_capture(tmp_path):    # PPM 10x10 noir → code 1 ; PPM moitié blanc → code 0 et affiche "50"
```

- [ ] **Étape 2 : vérifier l'échec, écrire `minecraftos-test`, le service et `analyser-capture.py`, puis vérifier** — `pytest tests/ -v` → tout PASSE

- [ ] **Étape 3 : écrire `ci/construire.sh`** (lancé dans `archlinux:latest`) :
`pacman -Syu --noconfirm --needed mkosi dosfstools e2fsprogs mtools grub systemd-ukify python-pefile cpio zstd kmod bubblewrap`, puis `mkosi --version`, puis `mkosi -f build`. Afficher ensuite la taille de l'image et la liste de l'ESP (`mdir` sur la partition, ou `mkosi` en mode verbeux).

- [ ] **Étape 4 : écrire le workflow `.github/workflows/minecraftos.yml`**
  - Job `tests` (ubuntu-latest) : `pip install -r requirements-dev.txt && pytest -v`.
  - Job `image` (ubuntu-latest, `needs: tests`, `timeout-minutes: 120`) :
    1. Libérer de l'espace : supprimer `/usr/share/dotnet`, `/usr/local/lib/android` et `/opt/ghc`.
    2. Construire : `docker run --privileged --rm -v "$PWD":/src -w /src archlinux:latest bash ci/construire.sh`.
    3. Préparer les tests : activer KVM (règle udev `KERNEL=="kvm", MODE="0666"`), puis `apt-get install -y qemu-system-x86 ovmf socat`.
    4. Tester : `ci/tester-qemu.sh … bios` puis `… uefi`, et lancer `analyser-capture.py` sur chaque capture.
    5. Compresser : `xz -T0 -6` vers `minecraftos-<AAAA-MM-JJ>.img.xz`, puis vérifier que la taille est < 2 Go (`::error` sinon).
    6. Publier : `upload-artifact` de l'image et des captures (y compris en cas d'échec, pour les captures et journaux). Sur un tag `v*`, `gh release create` avec l'image.
  - Déclencheurs : `push`, `pull_request`, `workflow_dispatch`, tags `v*`.

- [ ] **Étape 5 : pousser et suivre la CI**
Lancer : `git push`, puis `gh api repos/CapitaineMax9/minecraft_os/actions/runs?branch=claude/fervent-gauss-dr87fv&per_page=1`, puis lire les annotations : `gh api repos/CapitaineMax9/minecraft_os/check-runs/<id>/annotations`.
Résultat attendu : les jobs `tests` et `image` sont verts, avec 4 notices (bios 1, bios 2, uefi 1, uefi 2) contenant `prism=ok` et une notice `racine_gio>=12` au second démarrage.
**Si un paquet n'existe pas** dans les dépôts Arch, le retirer, ou le remplacer par l'équivalent le plus proche (par exemple `volumeicon` pour `pasystray`), puis l'ajouter à la liste des écarts du README. **Si une option mkosi est refusée**, consulter `mkosi --help` dans la version affichée et ajuster. Corriger avec la méthode de débogage systématique, jamais en désactivant un test.

- [ ] **Étape 5 bis : délai de GRUB** : afficher dans les journaux de la CI le `grub/grub.cfg` généré par mkosi. Si mkosi permet de régler le délai (option ou fichier ajouté à l'ESP), le mettre à 1 s, menu caché (spécification §7.1). Sinon, garder la valeur par défaut et le noter dans les écarts du README.

- [ ] **Étape 6 : commit et poussée finale** — `ci: construction de l'image et tests de démarrage BIOS/UEFI dans QEMU`

---

### Tâche 6 : README en français et publication

**Fichiers :**
- Créer : `README.md` (auteur Capitaine_Max)
- Modifier : `tests/test_fichiers.py`

- [ ] **Étape 1 : test qui échoue** — `test_readme` : le README contient « Capitaine_Max », « balenaEtcher », « Rufus », « 64 bits », « OpenGL 3.2 », « Controlify », « Ctrl+Alt+T ».
- [ ] **Étape 2 : écrire le README** :
  - présentation et capture d'écran (si la CI l'a produite) ;
  - prérequis : 64 bits, OpenGL 3.2 pour la 1.17 et plus, clé de 16 Go minimum (32 Go conseillés) ;
  - téléchargement depuis la page Releases ou les artefacts ;
  - écriture de la clé avec balenaEtcher, ou Rufus en **mode DD** ;
  - démarrage sur la clé (touches F12, F11, F8, Échap selon les marques ; désactiver le Secure Boot) ;
  - premier démarrage (agrandissement automatique) et connexion au compte Microsoft (navigateur ou code sur téléphone) ;
  - Wi-Fi, son, manette (mod Controlify), Éteindre ;
  - terminal de secours Ctrl+Alt+T et mise à jour avec `sudo pacman -Syu` ;
  - limites (pas de pilote NVIDIA propriétaire), comment construire soi-même, licence MIT.
- [ ] **Étape 3 : vérifier** — `pytest tests/ -v` → tout PASSE
- [ ] **Étape 4 : commit et poussée** — `docs: README en français`
