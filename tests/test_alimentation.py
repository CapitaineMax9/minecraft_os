# Auteur : Capitaine_Max
"""Tests de la boîte de dialogue Éteindre / Redémarrer."""
import pytest


@pytest.mark.parametrize("code, attendu", [(10, "poweroff"), (20, "reboot"), (1, None), (252, None)])
def test_choix(tmp_path, executer, code, attendu):
    journal = tmp_path / "systemctl.log"
    journal_yad = tmp_path / "yad.log"
    factices = {
        "yad": f'#!/bin/bash\nprintf "%s\\n" "$@" > "{journal_yad}"\nexit {code}\n',
        "systemctl": f'#!/bin/bash\necho "$*" >> "{journal}"\n',
    }
    resultat = executer("minecraftos-alimentation", path_factice=factices)
    assert resultat.returncode == 0, resultat.stderr
    arguments_yad = journal_yad.read_text().splitlines()
    assert "--button=Éteindre:10" in arguments_yad
    assert "--button=Redémarrer:20" in arguments_yad
    assert "--button=Annuler:1" in arguments_yad
    if attendu is None:
        assert not journal.exists()
    else:
        assert journal.read_text().splitlines() == [attendu]
