# Auteur : Capitaine_Max
# MinecraftOS — démarre la session graphique sur le premier écran (tty1).
[[ -f ~/.bashrc ]] && . ~/.bashrc
if [ -z "${DISPLAY:-}" ] && [ "${XDG_VTNR:-}" = 1 ]; then
    exec startx
fi
