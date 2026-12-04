# Auteur : Capitaine_Max
"""Vérifications statiques des fichiers de configuration de l'image."""
import subprocess
import xml.etree.ElementTree as ET

from conftest import BIN, EXTRA, RACINE

SKEL = EXTRA / "etc" / "skel"


def test_clavier_azerty_x11():
    texte = (EXTRA / "etc/X11/xorg.conf.d/00-clavier.conf").read_text()
    assert 'Option "XkbLayout" "fr"' in texte
    assert 'MatchIsKeyboard "on"' in texte


def test_autostart_openbox():
    lignes = [l.strip() for l in (EXTRA / "etc/xdg/openbox/autostart").read_text().splitlines()]
    for programme in ("tint2", "nm-applet", "pasystray", "minecraftos-session"):
        trouvees = [l for l in lignes if l.split() and l.split()[0] == programme]
        assert trouvees, programme
        assert all(l.endswith("&") for l in trouvees), programme


def test_menu_openbox_xml_valide():
    arbre = ET.parse(EXTRA / "etc/xdg/openbox/menu.xml")
    libelles = {e.get("label") for e in arbre.iter() if e.get("label")}
    for libelle in ("Prism Launcher", "Navigateur", "Terminal", "Éteindre…"):
        assert libelle in libelles, libelle


def test_tint2_lanceurs():
    texte = (SKEL / ".config/tint2/tint2rc").read_text()
    for chemin in (
        "/usr/share/applications/org.prismlauncher.PrismLauncher.desktop",
        "/usr/share/applications/firefox.desktop",
        "/usr/local/share/applications/minecraftos-alimentation.desktop",
    ):
        assert f"launcher_item_app = {chemin}" in texte, chemin
    assert "systray" in texte
    assert "panel_position = bottom" in texte


def test_bash_profile_startx():
    texte = (SKEL / ".bash_profile").read_text()
    assert "startx" in texte
    assert "XDG_VTNR" in texte
    # Pas de « exec » : si X échoue, on garde la main au lieu de boucler sur la connexion automatique.
    assert "exec startx" not in texte


def _profil(tmp_path, duree_startx):
    """Source .bash_profile avec un startx factice qui dure duree_startx secondes."""
    factice = tmp_path / "bin"
    factice.mkdir()
    (factice / "startx").write_text(f"#!/bin/bash\nsleep {duree_startx}\n")
    (factice / "startx").chmod(0o755)
    env = {"PATH": f"{factice}:/usr/bin:/bin", "HOME": str(tmp_path), "XDG_VTNR": "1",
           "MINECRAFTOS_DUREE_MIN_X": "1"}
    return subprocess.run(
        ["bash", "-c", f"source {SKEL / '.bash_profile'}; echo APRES"],
        env=env, capture_output=True, text=True, timeout=30,
    )


def test_bash_profile_x_echoue_message(tmp_path):
    resultat = _profil(tmp_path, 0)
    assert "La session graphique n'a pas pu démarrer" in resultat.stdout
    assert "APRES" in resultat.stdout  # on reste dans le shell


def test_bash_profile_x_ferme_normalement_deconnecte(tmp_path):
    resultat = _profil(tmp_path, 2)
    assert "La session graphique n'a pas pu démarrer" not in resultat.stdout
    assert "APRES" not in resultat.stdout  # déconnexion : la connexion automatique relance la session


def test_xinitrc_openbox():
    assert "exec openbox-session" in (SKEL / ".xinitrc").read_text()


def test_scripts_executables():
    sortie = subprocess.run(
        ["git", "ls-files", "-s", str(BIN.relative_to(RACINE))],
        cwd=RACINE, capture_output=True, text=True, check=True,
    ).stdout.splitlines()
    fichiers = sorted(p.name for p in BIN.iterdir() if p.is_file())
    suivis = {l.split("\t")[1].rsplit("/", 1)[1]: l.split()[0] for l in sortie}
    for nom in fichiers:
        assert suivis.get(nom) == "100755", nom


# ---- Tâche 4 : configuration de l'image ----

def _ini(chemin):
    """Lit un fichier de configuration de style systemd : {section: {clé: [valeurs]}}.

    Les lignes indentées prolongent la valeur précédente (format mkosi)."""
    resultat, section, cle = {}, None, None
    for ligne in chemin.read_text().splitlines():
        if not ligne.strip() or ligne.lstrip().startswith("#"):
            continue
        if ligne.startswith("["):
            section = ligne.strip()[1:-1]
            resultat.setdefault(section, {})
        elif ligne[0].isspace() and cle:
            resultat[section][cle].extend(ligne.split())
        else:
            cle, _, valeur = ligne.partition("=")
            cle = cle.strip()
            resultat[section].setdefault(cle, []).extend(valeur.split())
    return resultat


def test_mkosi_conf():
    conf = _ini(RACINE / "mkosi.conf")
    attendu = {
        ("Distribution", "Distribution"): "arch",
        ("Distribution", "Architecture"): "x86-64",
        ("Output", "Format"): "disk",
        ("Output", "ImageId"): "minecraftos",
        ("Output", "CompressOutput"): "no",
        ("Output", "OutputDirectory"): "mkosi.output",
        ("Content", "Bootable"): "yes",
        ("Content", "Bootloader"): "grub",
        ("Content", "BiosBootloader"): "grub",
        ("Content", "Locale"): "fr_FR.UTF-8",
        ("Content", "Keymap"): "fr",
        ("Content", "Timezone"): "Europe/Paris",
        ("Content", "Hostname"): "minecraftos",
        ("Content", "WithDocs"): "no",
        ("Content", "Ssh"): "never",
    }
    for (section, cle), valeur in attendu.items():
        assert conf[section][cle] == [valeur], (section, cle)
    ligne_noyau = conf["Content"]["KernelCommandLine"]
    for option in ("root=PARTUUID", "rw", "rootflags=noatime", "quiet"):
        assert option in ligne_noyau, option
    paquets = set(conf["Content"]["Packages"])
    for paquet in (
        "prismlauncher", "firefox", "firefox-i18n-fr", "openbox", "tint2", "networkmanager",
        "network-manager-applet", "pipewire", "wireplumber", "yad", "zram-generator", "linux",
        "linux-firmware", "grub", "polkit", "xorg-xsetroot", "pasystray", "pavucontrol", "xterm",
        "xf86-video-vesa", "xf86-video-fbdev",
    ):
        assert paquet in paquets, paquet
    assert "default" in conf["Content"]["KernelInitrdModules"]


def test_repart_bios_et_esp():
    bios = _ini(RACINE / "mkosi.repart/05-bios.conf")["Partition"]
    assert bios["Type"] == ["21686148-6449-6e6f-744e-656564454649"]
    esp = _ini(RACINE / "mkosi.repart/00-esp.conf")["Partition"]
    assert esp["Type"] == ["esp"] and esp["Format"] == ["vfat"]
    # Le noyau (UKI) est rangé par mkosi dans /boot/EFI/Linux, GRUB dans /efi : il faut les deux.
    assert esp["CopyFiles"] == ["/boot:/", "/efi:/"]


def test_repart_racine():
    racine = _ini(RACINE / "mkosi.repart/10-racine.conf")["Partition"]
    assert racine["Type"] == ["root"]
    assert racine["Format"] == ["ext4"]
    assert racine["Label"] == ["minecraftos-racine"]
    assert racine["CopyFiles"] == ["/"]
    assert racine["Minimize"] == ["guess"]
    assert racine["GrowFileSystem"] == ["yes"]


def test_repart_d_cible():
    racine = _ini(EXTRA / "usr/lib/repart.d/50-racine.conf")["Partition"]
    assert racine["Type"] == ["root"]
    assert "SizeMaxBytes" not in racine


def test_autologin_joueur():
    lignes = (EXTRA / "etc/systemd/system/getty@tty1.service.d/autologin.conf").read_text().splitlines()
    execs = [l for l in lignes if l.startswith("ExecStart=")]
    assert execs[0] == "ExecStart="
    assert "--autologin joueur" in execs[1]


def test_journal_volatile():
    conf = _ini(EXTRA / "etc/systemd/journald.conf.d/10-volatile.conf")
    assert conf["Journal"]["Storage"] == ["volatile"]


def test_zram():
    texte = (EXTRA / "etc/systemd/zram-generator.conf").read_text()
    assert "[zram0]" in texte
    assert "zram-size = ram / 2" in texte


def test_navigateur_par_defaut():
    conf = _ini(EXTRA / "etc/xdg/mimeapps.list")["Default Applications"]
    for type_mime in ("x-scheme-handler/http", "x-scheme-handler/https", "text/html"):
        assert conf[type_mime] == ["firefox.desktop"], type_mime


def test_sudoers_joueur():
    assert (EXTRA / "etc/sudoers.d/10-joueur").read_text().strip().endswith("joueur ALL=(ALL) NOPASSWD: ALL")


def test_agrandir_service():
    conf = _ini(EXTRA / "usr/lib/systemd/system/minecraftos-agrandir.service")
    assert conf["Unit"]["After"] == ["systemd-repart.service"]
    assert conf["Service"]["Type"] == ["oneshot"]
    assert conf["Service"]["ExecStart"] == ["/usr/local/bin/minecraftos-agrandir"]
    assert conf["Install"]["WantedBy"] == ["multi-user.target"]


def test_postinst():
    texte = (RACINE / "mkosi.postinst.chroot").read_text()
    for attendu in (
        "locale-gen", "useradd -m -u 1000 -G wheel -s /bin/bash joueur", "passwd -d joueur",
        "</keyboard>", "</applications>",
        "C-A-t", "chmod 0440 /etc/sudoers.d/10-joueur",
        # Le noyau ne peut pas être mis à jour sans reconstruire la partition EFI.
        "IgnorePkg = linux",
        # Un seul bureau virtuel : Prism ne peut pas « disparaître » sur un autre bureau.
        "<number>1</number>",
    ):
        assert attendu in texte, attendu


# ---- Tâche 5 : tests de démarrage ----

def test_service_test_conditionne():
    conf = _ini(EXTRA / "usr/lib/systemd/system/minecraftos-test.service")
    assert conf["Unit"]["ConditionCredential"] == ["minecraftos.test"]
    assert conf["Service"]["ExecStart"] == ["/usr/local/bin/minecraftos-test"]


def _ppm(chemin, largeur, hauteur, pixels):
    chemin.write_bytes(f"P6\n{largeur} {hauteur}\n255\n".encode() + bytes(pixels))


def _analyser(chemin):
    return subprocess.run(
        ["python3", str(RACINE / "ci/analyser-capture.py"), str(chemin)], capture_output=True, text=True
    )


def test_analyser_capture_noire(tmp_path):
    image = tmp_path / "noire.ppm"
    _ppm(image, 10, 10, [0] * 300)
    assert _analyser(image).returncode == 1


def test_analyser_capture_moitie_blanche(tmp_path):
    image = tmp_path / "moitie.ppm"
    _ppm(image, 10, 10, [255] * 150 + [0] * 150)
    resultat = _analyser(image)
    assert resultat.returncode == 0, resultat.stdout + resultat.stderr
    assert "50" in resultat.stdout


def test_analyser_capture_entete_avec_commentaire(tmp_path):
    image = tmp_path / "commentaire.ppm"
    image.write_bytes(b"P6\n# QEMU\n2 1\n255\n" + bytes([255, 255, 255, 0, 0, 0]))
    resultat = _analyser(image)
    assert resultat.returncode == 0, resultat.stdout + resultat.stderr
    assert "50" in resultat.stdout


def test_analyser_capture_export_png(tmp_path):
    import struct
    image, png = tmp_path / "c.ppm", tmp_path / "c.png"
    _ppm(image, 3, 2, [200] * 18)
    resultat = subprocess.run(
        ["python3", str(RACINE / "ci/analyser-capture.py"), str(image), "--png", str(png)],
        capture_output=True, text=True,
    )
    assert resultat.returncode == 0, resultat.stderr
    donnees = png.read_bytes()
    assert donnees[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", donnees[16:24]) == (3, 2)


# ---- Tâche 6 : mode d'emploi ----

def test_readme():
    texte = (RACINE / "README.md").read_text()
    for attendu in (
        "Capitaine_Max", "balenaEtcher", "Rufus", "64 bits", "OpenGL 3.2", "Controlify", "Ctrl+Alt+T",
        "sudo pacman -Syu", "Secure Boot", "IgnorePkg", "nomodeset", "Ctrl+Alt+F2",
    ):
        assert attendu in texte, attendu


def test_presets_services():
    # mkosi applique « systemctl preset-all » APRÈS le script postinst : un simple
    # « systemctl enable » y est annulé. Les services doivent être déclarés ici.
    lignes = [l.split() for l in (EXTRA / "usr/lib/systemd/system-preset/10-minecraftos.preset").read_text().splitlines()
              if l.strip() and not l.startswith("#")]
    regles = {(action, unite) for action, unite in lignes}
    for unite in ("NetworkManager.service", "NetworkManager-dispatcher.service", "systemd-timesyncd.service",
                  "minecraftos-agrandir.service", "minecraftos-test.service", "getty@.service"):
        assert ("enable", unite) in regles, unite
    # systemd-networkd entrerait en conflit avec NetworkManager.
    for unite in ("systemd-networkd*", "systemd-resolved.service", "systemd-homed.service"):
        assert ("disable", unite) in regles, unite
    assert "systemctl enable" not in (RACINE / "mkosi.postinst.chroot").read_text()


# ---- Menu GRUB : 1 s caché + entrée « graphique de secours » ----

GRUB_MKOSI = """set timeout=0
if [ "${grub_platform}" == "efi" ]; then
menuentry "minecraftos-7.3.6-arch1-2" {
    chainloader /EFI/Linux/minecraftos-7.3.6-arch1-2.efi
}
fi
if [ "${grub_platform}" == "pc" ]; then
menuentry "minecraftos-7.3.6-arch1-2" {
    linux /minecraftos/7.3.6-arch1-2/vmlinuz root=PARTUUID=5a33 rootfstype=ext4 rw quiet
    initrd /minecraftos/initrd
}
fi
"""


def _grub(tmp_path):
    entree = tmp_path / "grub.cfg"
    entree.write_text(GRUB_MKOSI)
    resultat = subprocess.run(["python3", str(RACINE / "ci/adapter-grub.py"), str(entree)],
                              capture_output=True, text=True)
    assert resultat.returncode == 0, resultat.stderr
    return entree.read_text()


def test_grub_delai_cache(tmp_path):
    texte = _grub(tmp_path)
    assert "set timeout_style=hidden" in texte
    assert "set timeout=1" in texte
    assert "set timeout=0" not in texte


def test_grub_entree_secours_bios(tmp_path):
    texte = _grub(tmp_path)
    assert texte.index('menuentry "MinecraftOS"') < texte.index('menuentry "MinecraftOS (graphique de secours)"')
    assert "linux /minecraftos/7.3.6-arch1-2/vmlinuz root=PARTUUID=5a33 rootfstype=ext4 rw quiet nomodeset" in texte


def test_grub_entree_secours_uefi(tmp_path):
    texte = _grub(tmp_path)
    assert ("chainloader /EFI/Linux/minecraftos-7.3.6-arch1-2.efi root=PARTUUID=5a33 rootfstype=ext4 rw quiet nomodeset"
            in texte)
    # L'entrée normale reste inchangée et en premier.
    assert "    chainloader /EFI/Linux/minecraftos-7.3.6-arch1-2.efi\n" in texte


def test_grub_idempotent(tmp_path):
    entree = tmp_path / "grub.cfg"
    texte = _grub(tmp_path)
    subprocess.run(["python3", str(RACINE / "ci/adapter-grub.py"), str(entree)], check=True)
    assert entree.read_text() == texte


def test_construire_adapte_grub():
    assert "adapter-grub.py" in (RACINE / "ci/construire.sh").read_text()


def test_workflow_release_existante():
    # La Release peut être créée à la main sur GitHub (ce qui crée le tag) : la CI doit alors
    # seulement y ajouter l'image au lieu d'échouer en essayant de la recréer.
    texte = (RACINE / ".github/workflows/minecraftos.yml").read_text()
    assert "gh release view" in texte
    assert "gh release upload" in texte
    assert "--clobber" in texte
