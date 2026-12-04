#!/usr/bin/env python3
# Auteur : Capitaine_Max
"""MinecraftOS — vérifie qu'une capture d'écran QEMU (PPM P6) montre une fenêtre.

Usage : analyser-capture.py <capture.ppm> [--png <sortie.png>]
Compte les pixels qui ne sont ni noirs ni de la couleur du fond de MinecraftOS (#1d2b1f) ;
code 1 si leur part est inférieure à 20 % (la barre du bas seule en fait moins de 5 %,
la fenêtre maximisée de Prism environ 40 %, mesuré en CI).
Avec --png, enregistre aussi la capture en PNG (lisible directement sur GitHub).
"""
import struct
import sys
import zlib

SEUIL_POURCENT = 20
COULEURS_VIDES = ((0x00, 0x00, 0x00), (0x1D, 0x2B, 0x1F))  # noir, fond de MinecraftOS
TOLERANCE = 16


def lire_ppm(chemin):
    donnees = open(chemin, "rb").read()
    champs, position = [], 0
    while len(champs) < 4:
        # Ignorer les espaces et les commentaires de l'en-tête.
        while donnees[position:position + 1].isspace():
            position += 1
        if donnees[position:position + 1] == b"#":
            position = donnees.index(b"\n", position) + 1
            continue
        debut = position
        while not donnees[position:position + 1].isspace():
            position += 1
        champs.append(donnees[debut:position])
    if champs[0] != b"P6":
        raise ValueError("format PPM P6 attendu")
    largeur, hauteur = int(champs[1]), int(champs[2])
    pixels = donnees[position + 1:position + 1 + largeur * hauteur * 3]
    return largeur, hauteur, pixels


def est_vide(r, v, b):
    return any(abs(r - cr) <= TOLERANCE and abs(v - cv) <= TOLERANCE and abs(b - cb) <= TOLERANCE
               for cr, cv, cb in COULEURS_VIDES)


def pourcentage_contenu(pixels):
    total = len(pixels) // 3
    contenu = sum(1 for i in range(0, total * 3, 3) if not est_vide(pixels[i], pixels[i + 1], pixels[i + 2]))
    return 100 * contenu // max(total, 1)


def ecrire_png(chemin, largeur, hauteur, pixels):
    def bloc(type_bloc, contenu):
        return struct.pack(">I", len(contenu)) + type_bloc + contenu + struct.pack(
            ">I", zlib.crc32(type_bloc + contenu) & 0xFFFFFFFF
        )

    lignes = b"".join(b"\x00" + pixels[y * largeur * 3:(y + 1) * largeur * 3] for y in range(hauteur))
    with open(chemin, "wb") as sortie:
        sortie.write(b"\x89PNG\r\n\x1a\n")
        sortie.write(bloc(b"IHDR", struct.pack(">IIBBBBB", largeur, hauteur, 8, 2, 0, 0, 0)))
        sortie.write(bloc(b"IDAT", zlib.compress(lignes, 9)))
        sortie.write(bloc(b"IEND", b""))


def main(arguments):
    largeur, hauteur, pixels = lire_ppm(arguments[0])
    if len(arguments) == 3 and arguments[1] == "--png":
        ecrire_png(arguments[2], largeur, hauteur, pixels)
    pourcent = pourcentage_contenu(pixels)
    print(f"pixels hors fond : {pourcent} %")
    return 0 if pourcent >= SEUIL_POURCENT else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
