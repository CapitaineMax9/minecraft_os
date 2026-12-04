# Auteur : Capitaine_Max
# MinecraftOS — démarre la session graphique sur le premier écran (tty1).
[[ -f ~/.bashrc ]] && . ~/.bashrc
if [ -z "${DISPLAY:-}" ] && [ "${XDG_VTNR:-}" = 1 ]; then
    debut=$SECONDS
    startx
    if (( SECONDS - debut < ${MINECRAFTOS_DUREE_MIN_X:-10} )); then
        # X s'est arrêté tout de suite : on garde la main au lieu de reboucler sans fin.
        echo
        echo "La session graphique n'a pas pu démarrer (carte graphique non reconnue ?)."
        echo "Redémarre avec : sudo reboot"
        echo "puis appuie sur Échap au démarrage et choisis « MinecraftOS (graphique de secours) »."
        echo "Détails : ~/.local/share/xorg/Xorg.0.log"
        echo
    else
        # Fin normale de la session : la connexion automatique la relance.
        exit 0
    fi
fi
