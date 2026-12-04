# Auteur : Capitaine_Max
"""Outils communs aux tests de MinecraftOS."""
import os
import stat
import subprocess
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parent.parent
EXTRA = RACINE / "mkosi.extra"
BIN = EXTRA / "usr" / "local" / "bin"


@pytest.fixture
def executer(tmp_path):
    """Lance un script de mkosi.extra/usr/local/bin avec bash.

    path_factice associe un nom de commande au contenu d'un script factice,
    placé dans un dossier temporaire en tête du PATH.
    """

    def _executer(script, env=None, path_factice=None):
        dossier = tmp_path / "bin-factice"
        dossier.mkdir(exist_ok=True)
        for nom, contenu in (path_factice or {}).items():
            fichier = dossier / nom
            fichier.write_text(contenu)
            fichier.chmod(fichier.stat().st_mode | stat.S_IXUSR)
        environnement = dict(os.environ)
        environnement["HOME"] = str(tmp_path / "home")
        environnement["PATH"] = f"{dossier}:{environnement['PATH']}"
        environnement.update(env or {})
        return subprocess.run(
            ["bash", str(BIN / script)],
            env=environnement,
            capture_output=True,
            text=True,
            timeout=30,
        )

    return _executer
