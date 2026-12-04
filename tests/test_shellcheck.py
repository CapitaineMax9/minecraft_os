# Auteur : Capitaine_Max
"""Analyse statique de tous les scripts bash du projet."""
import subprocess

from conftest import BIN, RACINE


def _scripts():
    fichiers = sorted(p for p in BIN.glob("*") if p.is_file())
    fichiers += sorted((RACINE / "ci").glob("*.sh"))
    postinst = RACINE / "mkosi.postinst.chroot"
    if postinst.exists():
        fichiers.append(postinst)
    return fichiers


def test_il_y_a_des_scripts():
    assert _scripts(), "aucun script trouvé"


def test_shellcheck_tous_les_scripts():
    resultat = subprocess.run(
        ["shellcheck", "-s", "bash", *map(str, _scripts())], capture_output=True, text=True
    )
    assert resultat.returncode == 0, resultat.stdout + resultat.stderr
