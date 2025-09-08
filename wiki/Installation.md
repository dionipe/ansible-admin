# Installation Guide

This guide will walk you through installing and setting up Ansible Admin on your system.

## Prerequisites

Before installing Ansible Admin, ensure your system meets these requirements:

### System Requirements
- **Operating System**: Linux, macOS, or Windows
- **Python**: Version 3.8 or higher
- **Ansible**: Version 2.9 or higher
- **Web Browser**: Modern browser with JavaScript support

### Required Software
```bash
# Install Python (if not already installed)
# Ubuntu/Debian
sudo apt update
sudo apt install python3 python3-pip

# CentOS/RHEL
sudo yum install python3 python3-pip

# macOS
brew install python3

# Windows - Download from python.org
```

```bash
# Install Ansible
# Ubuntu/Debian
sudo apt install ansible

# CentOS/RHEL
sudo yum install ansible

# macOS
brew install ansible

# Windows - Use WSL or install via pip
pip3 install ansible
```

## Installation Methods

### Method 1: Direct Download (Recommended)

1. **Download the latest release**:
   ```bash
   wget https://github.com/dionipe/ansible-admin/archive/refs/tags/v2.0.0.zip
   unzip v2.0.0.zip
   cd ansible-admin-2.0.0
   ```

2. **Clone from GitHub**:
   ```bash
   git clone https://github.com/dionipe/ansible-admin.git
   cd ansible-admin
   ```

3. **Install Python dependencies**:
   ```bash
   pip3 install -r requirements.txt
   ```

4. **Install Ansible collections**:
   ```bash
   ansible-galaxy collection install -r requirements.yml
   ```

### Method 2: Docker Installation

```bash
# Build Docker image
docker build -t ansible-admin .

# Run container
docker run -p 8000:8000 -v /path/to/playbooks:/app/playbooks ansible-admin
```

## Configuration

### Basic Configuration

1. **Ansible Configuration**:
   The application includes a pre-configured `ansible.cfg` file. You can modify it for your environment:

   ```ini
   [defaults]
   stdout_callback = community.general.unixy
   display_ok_hosts = true
   display_skipped_hosts = true
   show_task_path_on_failure = true
   force_color = true
   ```

2. **Application Settings**:
   Edit `server.py` to configure:
   - Port number (default: 8000)
   - Host binding (default: 0.0.0.0)
   - Debug mode

### Directory Structure

After installation, your directory should look like this:
```
ansible-admin/
├── server.py              # Main application server
├── ansible.cfg           # Ansible configuration
├── requirements.txt      # Python dependencies
├── requirements.yml      # Ansible collections
├── playbooks/            # Your Ansible playbooks
├── templates/            # Jinja2 templates
├── datastore/            # Application data
├── static/               # Static web assets
└── *.html               # Web interface files
```

## Starting the Application

### Development Mode

```bash
# Start the server
python3 server.py

# Or with custom port
python3 server.py --port 8080
```

### Production Mode

1. **Using systemd** (Linux):
   ```bash
   # Copy service file
   sudo cp ansible-admin.service /etc/systemd/system/

   # Enable and start service
   sudo systemctl enable ansible-admin
   sudo systemctl start ansible-admin
   ```

2. **Using the service manager script**:
   ```bash
   # Make script executable
   chmod +x service-manager.sh

   # Start service
   ./service-manager.sh start

   # Check status
   ./service-manager.sh status
   ```

## Verification

1. **Check if the server is running**:
   ```bash
   curl http://localhost:8000
   ```

2. **Open in browser**:
   Navigate to `http://localhost:8000` in your web browser.

3. **Test basic functionality**:
   - Access the dashboard
   - Try uploading a simple playbook
   - Execute a basic command

## Troubleshooting Installation

### Common Issues

**Python version error**:
```bash
python3 --version
# Should show 3.8 or higher
```

**Ansible not found**:
```bash
ansible --version
# Should show version 2.9 or higher
```

**Permission denied**:
```bash
# Make sure you have write permissions
chmod -R 755 ansible-admin/
```

**Port already in use**:
```bash
# Find process using port 8000
lsof -i :8000
# Kill the process or use a different port
```

## Next Steps

Once installed, you can:
- [[Configure your environment|Configuration]]
- [[Create your first playbook|Basic-Usage]]
- [[Set up inventory|Inventory]]
- [[Explore advanced features|Advanced-Features]]

## Support

If you encounter issues during installation:
- Check the [[Troubleshooting|Troubleshooting]] guide
- Search existing [GitHub Issues](https://github.com/dionipe/ansible-admin/issues)
- Create a new issue with detailed error information</content>
<parameter name="filePath">/home/dionipe/ansible-admin/wiki/Installation.md
