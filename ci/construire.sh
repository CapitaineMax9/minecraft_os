#!/usr/bin/env bash
# Auteur : Capitaine_Max
# MinecraftOS — fabrique l'image disque. À lancer dans un conteneur « archlinux:latest » privilégié :
#   docker run --privileged --rm -v "$PWD":/src -w /src archlinux:latest bash ci/construire.sh
set -euo pipefail

pacman -Syu --noconfirm --needed \
    mkosi dosfstools e2fsprogs mtools grub systemd-ukify python-pefile cpio zstd kmod bubblewrap util-linux
mkosi --version
mkdir -p mkosi.output
mkosi -f build

image=$(readlink -f mkosi.output/minecraftos.raw)
echo "== Image : $image"
ls -la mkosi.output/
du -h --apparent-size "$image"
du -h "$image"

echo "== Partitions"
sfdisk -l "$image"

echo "== Contenu de la partition EFI"
debut=$(partx -g -o START -n 1 "$image" | tr -d ' ')
decalage=$(( debut * 512 ))
mdir -/ -i "$image@@$decalage" ::/ || true
echo "== grub.cfg (adapté : 1 s caché + entrée graphique de secours)"
mtype -i "$image@@$decalage" ::/grub/grub.cfg > /tmp/grub.cfg
python3 ci/adapter-grub.py /tmp/grub.cfg
mcopy -o -i "$image@@$decalage" /tmp/grub.cfg ::/grub/grub.cfg
mtype -i "$image@@$decalage" ::/grub/grub.cfg

echo "== Partition MBR protectrice active (vieux BIOS)"
python3 ci/activer-pmbr.py "$image"

# Rendre les fichiers produits lisibles par l'utilisateur du runner GitHub.
chmod -R a+rX mkosi.output
