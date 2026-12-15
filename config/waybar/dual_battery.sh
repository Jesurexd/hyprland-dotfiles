#!/bin/bash
cap0=$(cat /sys/class/power_supply/BAT0/capacity 2>/dev/null || echo 0)
cap1=$(cat /sys/class/power_supply/BAT1/capacity 2>/dev/null || echo 0)

status0=$(cat /sys/class/power_supply/BAT0/status 2>/dev/null || echo "Unknown")
status1=$(cat /sys/class/power_supply/BAT1/status 2>/dev/null || echo "Unknown")

total=$(( (cap0 + cap1) / 2 ))

icon=""
# Detectar si alguna está cargando o llena conectada a la corriente
if [ "$status0" = "Charging" ] || [ "$status1" = "Charging" ]; then
    icon="⚡"
elif [ "$status0" = "Full" ] && [ "$status1" = "Full" ]; then
    icon="🔌"
fi

echo "{\"text\": \"$total% $icon\", \"tooltip\": \"Batería Interna (BAT0): $cap0% ($status0)\\nBatería Externa (BAT1): $cap1% ($status1)\", \"percentage\": $total}"
