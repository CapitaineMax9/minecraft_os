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
    assert "exec startx" in texte
    assert "XDG_VTNR" in texte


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
