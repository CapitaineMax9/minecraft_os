# Auteur : Capitaine_Max
"""Tests du réglage automatique de Prism Launcher."""
import pytest


def _preparer(tmp_path, memtotal_kb, cfg_initial=None):
    meminfo = tmp_path / "meminfo"
    meminfo.write_text(f"MemTotal:       {memtotal_kb} kB\nMemFree:        12345 kB\n")
    prism = tmp_path / "prism"
    if cfg_initial is not None:
        prism.mkdir()
        (prism / "prismlauncher.cfg").write_text(cfg_initial)
    env = {"MINECRAFTOS_MEMINFO": str(meminfo), "MINECRAFTOS_PRISM_DIR": str(prism)}
    return env, prism / "prismlauncher.cfg"


def _lignes(cfg):
    return cfg.read_text().splitlines()


@pytest.mark.parametrize(
    "memtotal_kb, attendu",
    [(1_000_000, 1024), (2_000_000, 1024), (4_000_000, 1792), (8_000_000, 3840), (16_000_000, 4096)],
)
def test_calcul_memoire(tmp_path, executer, memtotal_kb, attendu):
    env, cfg = _preparer(tmp_path, memtotal_kb)
    resultat = executer("minecraftos-config-prism", env)
    assert resultat.returncode == 0, resultat.stderr
    assert f"MaxMemAlloc={attendu}" in _lignes(cfg)


def test_ajoute_langue_et_options(tmp_path, executer):
    env, cfg = _preparer(tmp_path, 8_000_000)
    assert executer("minecraftos-config-prism", env).returncode == 0
    lignes = _lignes(cfg)
    assert "Language=fr" in lignes
    assert "MinMemAlloc=512" in lignes
    assert "LaunchMaximized=true" in lignes


def test_idempotent(tmp_path, executer):
    env, cfg = _preparer(tmp_path, 8_000_000)
    executer("minecraftos-config-prism", env)
    executer("minecraftos-config-prism", env)
    lignes = _lignes(cfg)
    for cle in ("MaxMemAlloc", "MinMemAlloc", "Language", "LaunchMaximized"):
        assert sum(1 for l in lignes if l.startswith(cle + "=")) == 1, cle


def test_preserve_reglages_utilisateur(tmp_path, executer):
    env, cfg = _preparer(tmp_path, 8_000_000, "MaxMemAlloc=6000\nLanguage=en\n")
    assert executer("minecraftos-config-prism", env).returncode == 0
    lignes = _lignes(cfg)
    assert "MaxMemAlloc=6000" in lignes
    assert "Language=en" in lignes
    assert "MaxMemAlloc=3840" not in lignes
    assert "Language=fr" not in lignes
    assert "MinMemAlloc=512" in lignes


def test_memoire_suit_le_pc(tmp_path, executer):
    # La même clé passe d'un PC de 8 Go à un PC de 2 Go : la valeur automatique suit.
    env, cfg = _preparer(tmp_path, 8_000_000)
    executer("minecraftos-config-prism", env)
    assert "MaxMemAlloc=3840" in _lignes(cfg)
    (tmp_path / "meminfo").write_text("MemTotal:       2000000 kB\n")
    executer("minecraftos-config-prism", env)
    lignes = _lignes(cfg)
    assert "MaxMemAlloc=1024" in lignes
    assert sum(1 for l in lignes if l.startswith("MaxMemAlloc=")) == 1


def test_memoire_choisie_par_utilisateur_conservee_sur_autre_pc(tmp_path, executer):
    env, cfg = _preparer(tmp_path, 8_000_000)
    executer("minecraftos-config-prism", env)
    cfg.write_text(cfg.read_text().replace("MaxMemAlloc=3840", "MaxMemAlloc=6000"))
    (tmp_path / "meminfo").write_text("MemTotal:       2000000 kB\n")
    executer("minecraftos-config-prism", env)
    assert "MaxMemAlloc=6000" in _lignes(cfg)
