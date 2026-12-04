#!/usr/bin/env python3
# Auteur : Capitaine_Max
"""MinecraftOS — adapte le grub.cfg généré par mkosi (modifié sur place) :
  - menu caché, 1 seconde d'attente (touche Échap pour l'afficher) au lieu de 0 ;
  - entrées renommées « MinecraftOS » ;
  - ajout d'une entrée « MinecraftOS (graphique de secours) » avec nomodeset, pour les cartes
    graphiques mal reconnues. En UEFI, systemd-stub utilise la ligne de commande passée par GRUB
    quand le Secure Boot est désactivé (il doit l'être pour démarrer la clé).
Usage : adapter-grub.py <grub.cfg>
"""
import re
import sys

SECOURS = "MinecraftOS (graphique de secours)"
ENTREE = re.compile(r'menuentry "[^"]*" \{\n(.*?)\n\}', re.DOTALL)


def arguments_noyau(texte):
    trouve = re.search(r"^\s*linux\s+\S+\s+(.*)$", texte, re.MULTILINE)
    if not trouve:
        raise SystemExit("adapter-grub : aucune ligne « linux » trouvée")
    return trouve.group(1).strip()


def adapter(texte):
    if SECOURS in texte:
        return texte
    args = arguments_noyau(texte)
    texte = re.sub(r"^set timeout=\d+$", "set timeout_style=hidden\nset timeout=1", texte, flags=re.MULTILINE)

    def remplacer(entree):
        corps = entree.group(1)
        secours = []
        for ligne in corps.split("\n"):
            mot = ligne.split()[0] if ligne.split() else ""
            if mot == "linux":
                ligne += " nomodeset"
            elif mot == "chainloader":
                ligne += f" {args} nomodeset"
            secours.append(ligne)
        return (f'menuentry "MinecraftOS" {{\n{corps}\n}}\n'
                f'menuentry "{SECOURS}" {{\n' + "\n".join(secours) + "\n}")

    return ENTREE.sub(remplacer, texte)


def main(chemin):
    with open(chemin) as f:
        texte = f.read()
    with open(chemin, "w") as f:
        f.write(adapter(texte))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
