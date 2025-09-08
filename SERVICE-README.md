# Ansible Admin Service Setup

This directory contains scripts to set up the Ansible Admin Dashboard as a systemd service.

## Files Created

- `ansible-admin.service` - Systemd service configuration file
- `install-service.sh` - Installation script (requires sudo)
- `service-manager.sh` - Easy service management script

## Installation

1. **Install the service** (requires sudo):
   ```bash
   sudo ./install-service.sh
   ```

   Or use the service manager:
   ```bash
   sudo ./service-manager.sh install
   ```

## Service Management

Use the service manager script for easy control:

```bash
# Start the service
./service-manager.sh start

# Stop the service
./service-manager.sh stop

# Restart the service
./service-manager.sh restart

# Check status
./service-manager.sh status

# View logs (follow mode)
./service-manager.sh logs
```

Or use standard systemctl commands:

```bash
# Start
sudo systemctl start ansible-admin

# Stop
sudo systemctl stop ansible-admin

# Restart
sudo systemctl restart ansible-admin

# Status
sudo systemctl status ansible-admin

# Enable on boot
sudo systemctl enable ansible-admin

# Disable on boot
sudo systemctl disable ansible-admin

# View logs
sudo journalctl -u ansible-admin -f
```

## Service Configuration

The service is configured with:
- **User**: dionipe
- **Working Directory**: /home/dionipe/ansible-admin
- **Auto-restart**: Yes (with 5-second delay)
- **Security**: Enhanced security settings
- **Logging**: Systemd journal integration

## Web Interface

Once the service is running, access the web interface at:
**http://localhost:8000**

## Troubleshooting

1. **Service won't start**:
   - Check logs: `sudo journalctl -u ansible-admin -n 50`
   - Verify Python3 is available: `which python3`
   - Check file permissions

2. **Port already in use**:
   - Kill existing process: `pkill -f "python3 server.py"`
   - Wait a few seconds and try again

3. **Permission issues**:
   - Ensure user `dionipe` has access to the directory
   - Check file permissions: `ls -la /home/dionipe/ansible-admin/`

## Manual Control

If you prefer to run manually instead of as a service:

```bash
# Run directly
python3 server.py

# Run in background
python3 server.py &

# Kill manual process
pkill -f "python3 server.py"
```
