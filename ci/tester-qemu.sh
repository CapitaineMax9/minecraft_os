#!/usr/bin/env bash
# Auteur : Capitaine_Max
# MinecraftOS — démarre l'image deux fois dans QEMU (comme une clé USB de 16 Go) et vérifie :
#   - que Prism Launcher s'affiche (et que l'écran n'est pas noir) ;
#   - que les fichiers sont gardés d'un démarrage à l'autre ;
#   - que le système s'est agrandi pour occuper la clé.
# Usage : tester-qemu.sh <image.raw> <bios|uefi> [dossier_resultats]
set -euo pipefail

image="$1"
mode="$2"
resultats="${3:-resultats}"
delai_max=600
dossier_ci="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$resultats"

disque="$resultats/disque-$mode.raw"
cp --sparse=always "$image" "$disque"
truncate -s 16G "$disque"

firmware=()
if [[ "$mode" == uefi ]]; then
    # Variables UEFI vierges : comme un PC qui n'a jamais vu la clé (chemin EFI/BOOT/BOOTX64.EFI).
    cp /usr/share/OVMF/OVMF_VARS_4M.fd "$resultats/vars-uefi.fd"
    firmware=(
        -drive "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd"
        -drive "if=pflash,format=raw,file=$resultats/vars-uefi.fd"
        # Diagnostic : en UEFI, systemd-stub ajoute ces options au noyau ; tout le journal
        # du système est alors recopié sur le port série (donc dans le journal de la CI).
        -smbios "type=11,value=io.systemd.stub.kernel-cmdline-extra=systemd.journald.forward_to_console=1"
    )
fi

capture() {
    local moniteur="$1" fichier="$2"
    echo "screendump $fichier" | socat - "UNIX-CONNECT:$moniteur" > /dev/null || true
    sleep 2
}

valeur() {
    grep -a -o "MINECRAFTOS $1=[0-9a-z]*" "$2" | tail -n 1 | cut -d= -f2 || true
}

echec=0
for n in 1 2; do
    journal="$resultats/serie-$mode-$n.log"
    moniteur="$resultats/moniteur-$mode-$n.sock"
    ppm="$resultats/capture-$mode-$n.ppm"
    : > "$journal"
    rm -f "$moniteur"

    reseau=(-nic "user,model=virtio-net-pci")
    if [[ "$mode" == bios && "$n" == 1 ]]; then
        reseau=(-nic none)  # premier démarrage sans réseau : Prism doit quand même s'afficher
    fi

    qemu-system-x86_64 -enable-kvm -cpu host -machine q35 -m 4096 -smp 2 \
        "${firmware[@]}" \
        -drive "file=$disque,format=raw,if=none,id=cle" \
        -device qemu-xhci -device "usb-storage,drive=cle,bootindex=0" \
        -vga std -display none \
        "${reseau[@]}" \
        -smbios "type=11,value=io.systemd.credential:minecraftos.test=1" \
        -serial "file:$journal" \
        -monitor "unix:$moniteur,server,nowait" &
    pid=$!

    capture_faite=0
    for (( t = 0; t < delai_max; t += 5 )); do
        if (( ! capture_faite )) && grep -a -q "MINECRAFTOS capture" "$journal"; then
            capture "$moniteur" "$(readlink -f "$ppm")"
            capture_faite=1
        fi
        if ! kill -0 "$pid" 2> /dev/null; then
            break
        fi
        sleep 5
    done
    if kill -0 "$pid" 2> /dev/null; then
        echo "::warning title=MinecraftOS $mode démarrage $n::délai de $delai_max s dépassé, capture forcée"
        capture "$moniteur" "$(readlink -f "$ppm")"
        kill "$pid" || true
    fi
    wait "$pid" || true

    echo "===== Journal série ($mode, démarrage $n) ====="
    cat -v "$journal"

    demarrage=$(valeur boot "$journal")
    prism=$(valeur prism "$journal")
    racine=$(valeur racine_gio "$journal")
    resume="boot=${demarrage:-?} prism=${prism:-?} racine_gio=${racine:-?}"

    erreurs=()
    [[ "$demarrage" == "$n" ]] || erreurs+=("compteur de démarrages attendu $n")
    [[ "$prism" == ok ]] || erreurs+=("Prism Launcher non lancé")
    if [[ "$n" == 2 ]] && ! (( ${racine:-0} >= 12 )); then
        erreurs+=("système non agrandi (≥ 12 Gio attendus)")
    fi
    if [[ -f "$ppm" ]]; then
        if ! python3 "$dossier_ci/analyser-capture.py" "$ppm" --png "${ppm%.ppm}.png"; then
            erreurs+=("capture d'écran noire")
        fi
    else
        erreurs+=("pas de capture d'écran")
    fi

    if (( ${#erreurs[@]} == 0 )); then
        echo "::notice title=MinecraftOS $mode démarrage $n::OK — $resume"
    else
        echo "::error title=MinecraftOS $mode démarrage $n::$resume — ${erreurs[*]}"
        echec=1
    fi
done

rm -f "$disque"
exit "$echec"
