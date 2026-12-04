#!/usr/bin/env python3
# Auteur : Capitaine_Max
"""MinecraftOS — marque comme « active » la partition MBR protectrice de l'image GPT.

Certains vieux BIOS (HP, Lenovo, cartes Intel) ne démarrent un disque GPT que si sa partition
MBR protectrice (type 0xEE) porte le drapeau « active » (0x80). Usage : activer-pmbr.py <image>
Refuse (code 1) si le premier secteur n'est pas un MBR protecteur.
"""
import sys

POSITION_DRAPEAU = 446  # première entrée de la table de partitions MBR
POSITION_TYPE = 450
TYPE_PROTECTEUR = 0xEE


def main(chemin):
    with open(chemin, "r+b") as image:
        secteur = image.read(512)
        if len(secteur) < 512 or secteur[510:512] != b"\x55\xaa" or secteur[POSITION_TYPE] != TYPE_PROTECTEUR:
            print("activer-pmbr : pas de MBR protecteur GPT dans le premier secteur", file=sys.stderr)
            return 1
        image.seek(POSITION_DRAPEAU)
        image.write(b"\x80")
    print("activer-pmbr : partition MBR protectrice marquée active")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
