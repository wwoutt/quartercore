#!/bin/sh
# Lets every user read the CPU energy counters (RAPL), for the "CPU Power" kiosk widget.
# Author: wwoutt (2026-12-23), written by Claude (Anthropic)
# License: GPL-3.0 or later
#
# Since 2020 Linux lets only root read these counters: a program could use them as a
# side channel to guess secrets other programs work with (Platypus, CVE-2020-8694).
# On a computer only you use that risk is small, but it is yours to take. This script
# changes nothing until you run it with sudo, and --remove undoes it.
#
#   sudo ./tools/allow-cpu-power.sh           allow (also after a restart)
#   sudo ./tools/allow-cpu-power.sh --remove  back to root only (after a restart, or now)

set -eu
RULE=/etc/tmpfiles.d/quartercore-cpu-power.conf

if [ "$(id -u)" -ne 0 ]; then
    echo "Run this with sudo: sudo $0 ${1:-}" >&2
    exit 1
fi

if [ "${1:-}" = "--remove" ]; then
    rm -f "$RULE"
    for f in /sys/class/powercap/intel-rapl:*/energy_uj /sys/class/powercap/intel-rapl:*:*/energy_uj; do
        [ -e "$f" ] && chmod 0400 "$f"
    done
    echo "Removed: only root can read the CPU power again."
    exit 0
fi

if ! ls /sys/class/powercap/intel-rapl:*/energy_uj >/dev/null 2>&1; then
    echo "This processor has no RAPL energy counters; the widget can't show its power." >&2
    exit 1
fi

cat > "$RULE" <<'RULES'
# Made by Quartercore's tools/allow-cpu-power.sh: lets users read the CPU energy counters (RAPL).
# Remove this file (or run the script with --remove) to undo.
z /sys/class/powercap/intel-rapl:*/energy_uj 0444 - - -
z /sys/class/powercap/intel-rapl:*:*/energy_uj 0444 - - -
RULES
systemd-tmpfiles --create "$RULE"
echo "Done: the CPU Power widget can read the power now, also after a restart."
