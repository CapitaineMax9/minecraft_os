# Auteur : Capitaine_Max
# MinecraftOS — la session graphique est Openbox (voir /etc/xdg/openbox/autostart).
# Les scripts de xinitrc.d transmettent DISPLAY au gestionnaire systemd de l'utilisateur.
if [ -d /etc/X11/xinit/xinitrc.d ]; then
    for f in /etc/X11/xinit/xinitrc.d/?*.sh; do
        [ -x "$f" ] && . "$f"
    done
    unset f
fi
exec openbox-session
