#!/bin/sh
# Desert Matrix boot splash for Plymouth.
#   sudo sh install.sh            copy the theme and select it
#   sudo sh install.sh --remove   remove it and go back to the previous theme
# This never touches your boot loader or initramfs. The remaining steps are printed below.
set -eu
[ "$(id -u)" = 0 ] || { echo "Please run this with sudo."; exit 1; }
HERE=$(cd "$(dirname "$0")" && pwd)
THEME=/usr/share/plymouth/themes/desert-matrix
SAVED=/var/lib/desert-matrix-boot/previous-theme
command -v plymouth-set-default-theme >/dev/null || { echo "Install plymouth first: pacman -S plymouth"; exit 1; }

if [ "${1:-}" = --remove ]; then
    old=$(cat "$SAVED" 2>/dev/null || echo bgrt)
    [ "$old" = desert-matrix ] && old=bgrt
    plymouth-set-default-theme "$old"
    rm -rf "$THEME" "$SAVED"
    echo "Removed, theme is now $old. Rebuild your initramfs: mkinitcpio -P"
    exit 0
fi

now=$(plymouth-set-default-theme 2>/dev/null || true)
mkdir -p "$(dirname "$SAVED")"
[ "$now" = desert-matrix ] || echo "${now:-bgrt}" > "$SAVED"
rm -rf "$THEME"
install -d "$THEME"
install -m 644 "$HERE"/theme/* "$THEME/"
plymouth-set-default-theme desert-matrix
cat <<'TEXT'
Theme installed and selected. What is left depends on your boot setup:
  1. /etc/mkinitcpio.conf: add "plymouth" to HOOKS, after "systemd" or "udev" and before "encrypt"
  2. Kernel command line: add "splash"
  3. Run: mkinitcpio -P   (with GRUB also: grub-mkconfig -o /boot/grub/grub.cfg)
Keep a fallback entry in your boot menu. If something looks wrong, remove "splash" there and boot normally.
TEXT
