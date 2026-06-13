#!/bin/bash

# Configuration
THRESHOLD=90  # Percentage threshold for disk usage
ROOT_PARTITION="/"  # Partition to monitor (root partition by default)
LOG_FILE="/home/ubuntu/disk_monitor.log"

# Function to log messages
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" >> "$LOG_FILE"
}

# Ensure log file exists and is writable
touch "$LOG_FILE" 2>/dev/null || {
    echo "Cannot write to log file. Please run this script with appropriate permissions."
    exit 1
}

# Get disk usage percentage
DISK_USAGE=$(df -h "$ROOT_PARTITION" | grep -v Filesystem | awk '{print $5}' | tr -d '%')

log_message "Current disk usage: ${DISK_USAGE}%"

# Check if disk usage exceeds threshold
if [ "$DISK_USAGE" -ge "$THRESHOLD" ]; then
    log_message "Disk usage exceeded threshold (${THRESHOLD}%). Running cleanup..."
    
    # Run apt autoclean
    apt autoclean
    AUTOCLEAN_EXIT=$?
    
    if [ $AUTOCLEAN_EXIT -eq 0 ]; then
        log_message "apt autoclean completed successfully"
    else
        log_message "ERROR: apt autoclean failed with exit code $AUTOCLEAN_EXIT"
    fi
    
    # Run apt autoremove to remove unused packages (optional)
    apt autoremove -y
    AUTOREMOVE_EXIT=$?
    
    if [ $AUTOREMOVE_EXIT -eq 0 ]; then
        log_message "apt autoremove completed successfully"
    else
        log_message "ERROR: apt autoremove failed with exit code $AUTOREMOVE_EXIT"
    fi
    
    # Get new disk usage percentage
    NEW_DISK_USAGE=$(df -h "$ROOT_PARTITION" | grep -v Filesystem | awk '{print $5}' | tr -d '%')
    log_message "New disk usage after cleanup: ${NEW_DISK_USAGE}%"
    
    # Calculate freed space
    FREED=$((DISK_USAGE - NEW_DISK_USAGE))
    log_message "Freed approximately ${FREED}% disk space"
else
    log_message "Disk usage (${DISK_USAGE}%) is below threshold (${THRESHOLD}%). No action needed."
fi

exit 0