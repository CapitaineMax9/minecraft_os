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


def test_attend_autre_instance(tmp_path, executer):
    # Une autre instance de Prism tourne (lancée depuis la barre) : on attend qu'elle se ferme
    # au lieu de relancer « prismlauncher », qui la ramènerait au premier plan toutes les 2 s.
    journal = tmp_path / "journal.log"
    compteur = tmp_path / "pgrep.compte"
    factices = _factices(journal)
    factices["pgrep"] = (
        f'#!/bin/bash\nn=$(cat "{compteur}" 2>/dev/null || echo 0); echo $((n+1)) > "{compteur}"\n'
        f'echo "pgrep $*" >> "{journal}"\n[ "$n" -lt 2 ]\n'
    )
    resultat = executer(
        "minecraftos-session",
        env={"MINECRAFTOS_MAX_RELANCES": "1", "MINECRAFTOS_PAUSE": "0"},
        path_factice=factices,
    )
    assert resultat.returncode == 0, resultat.stderr
    lignes = journal.read_text().splitlines()
    assert lignes.index("prism") > max(i for i, l in enumerate(lignes) if l.startswith("pgrep"))
    assert sum(1 for l in lignes if l.startswith("pgrep")) == 3
    assert any(l.startswith("pgrep") and "-x prismlauncher" in l for l in lignes)
