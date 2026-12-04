# Auteur : Capitaine_Max
"""Tests de la boucle qui lance et relance Prism Launcher."""


def _factices(journal):
    return {
        "prismlauncher": f'#!/bin/bash\necho prism >> "{journal}"\n',
        "minecraftos-config-prism": f'#!/bin/bash\necho config >> "{journal}"\n',
        "sleep": f'#!/bin/bash\necho "sleep $*" >> "{journal}"\n',
    }


def test_relance_prism(tmp_path, executer):
    journal = tmp_path / "journal.log"
    resultat = executer(
        "minecraftos-session",
        env={"MINECRAFTOS_MAX_RELANCES": "3", "MINECRAFTOS_PAUSE": "0"},
        path_factice=_factices(journal),
    )
    assert resultat.returncode == 0, resultat.stderr
    lignes = [l for l in journal.read_text().splitlines() if not l.startswith("sleep")]
    assert lignes == ["config", "prism", "prism", "prism"]


def test_pause_entre_relances(tmp_path, executer):
    journal = tmp_path / "journal.log"
    resultat = executer(
        "minecraftos-session",
        env={"MINECRAFTOS_MAX_RELANCES": "2", "MINECRAFTOS_PAUSE": "7"},
        path_factice=_factices(journal),
    )
    assert resultat.returncode == 0, resultat.stderr
    assert "sleep 7" in journal.read_text().splitlines()
