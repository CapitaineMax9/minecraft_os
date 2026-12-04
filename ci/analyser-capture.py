#!/usr/bin/env python3
# Auteur : Capitaine_Max
"""MinecraftOS — vérifie qu'une capture d'écran QEMU (PPM P6) n'est pas noire.

Usage : analyser-capture.py <capture.ppm> [--png <sortie.png>]
Affiche le pourcentage de pixels non noirs ; code 1 s'il est inférieur à 5 %.
Avec --png, enregistre aussi la capture en PNG (lisible directement sur GitHub).
"""
import struct
import sys
import zlib

SEUIL_POURCENT = 5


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


def pourcentage_non_noir(pixels):
    total = len(pixels) // 3
    non_noirs = sum(1 for i in range(0, total * 3, 3) if pixels[i] > 16 or pixels[i + 1] > 16 or pixels[i + 2] > 16)
    return 100 * non_noirs // max(total, 1)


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
    pourcent = pourcentage_non_noir(pixels)
    print(f"pixels non noirs : {pourcent} %")
    return 0 if pourcent >= SEUIL_POURCENT else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
