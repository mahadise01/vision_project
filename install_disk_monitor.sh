#!/bin/bash
# Installer script for disk space monitor service

# Check if running as root
if [ "$(id -u)" -ne 0 ]; then
    echo "This script must be run as root. Please use sudo."
    exit 1
fi

# Copy the monitoring script
echo "Installing disk space monitoring script..."
cp disk_space_monitor.sh /home/ubuntu/
chmod +x /home/ubuntu/disk_space_monitor.sh

# Copy the service and timer files
echo "Installing systemd service and timer..."
cp disk_space_reset.service /etc/systemd/system/
cp disk_space.timer /etc/systemd/system/

# Reload systemd, enable and start the timer
echo "Enabling and starting the service..."
systemctl daemon-reload
systemctl enable disk_space.timer
systemctl start disk_space.timer

echo "Installation complete. The disk space monitor will run every hour and check disk usage."
echo "To check the status: systemctl status disk-space-monitor.timer"
echo "To view logs: journalctl -u disk-space-monitor.service"
echo "Custom logs are available at: /home/ubuntu/disk_monitor.log"

# Run once immediately to verify
echo "Running disk space check now for verification..."
systemctl start disk-space-monitor.service
sleep 2
tail -n 10 /home/ubuntu/disk_monitor.log

exit 0