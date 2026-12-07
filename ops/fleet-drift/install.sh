#!/bin/bash
# Install fleet-drift on omv (run on the box): script + units + env scaffold.
set -e
install -m 0755 fleet-drift.sh /usr/local/bin/fleet-drift.sh
install -m 0644 fleet-drift.service /etc/systemd/system/fleet-drift.service
install -m 0644 fleet-drift.timer /etc/systemd/system/fleet-drift.timer
[ -f /etc/fleet-drift.env ] || install -m 0600 fleet-drift.env.example /etc/fleet-drift.env
systemctl daemon-reload
systemctl enable --now fleet-drift.timer
echo "installed — opt-out: sudo touch /etc/fleet-drift.disabled"
