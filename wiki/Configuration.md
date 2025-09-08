# Configuration Guide

This guide covers all aspects of configuring Ansible Admin for your environment.

## Application Configuration

### Server Settings

Edit `server.py` to modify basic server settings:

```python
# Server configuration
HOST = '0.0.0.0'  # Listen on all interfaces
PORT = 8000       # Server port
DEBUG = False     # Debug mode
```

### Environment Variables

You can use environment variables to configure the application:

```bash
# Set server port
export ANSIBLE_ADMIN_PORT=8080

# Set host binding
export ANSIBLE_ADMIN_HOST=127.0.0.1

# Enable debug mode
export ANSIBLE_ADMIN_DEBUG=true
```

## Ansible Configuration

### Basic Ansible Setup

The application includes a pre-configured `ansible.cfg` file:

```ini
[defaults]
inventory = ./inventory.ini
stdout_callback = community.general.unixy
display_ok_hosts = true
display_skipped_hosts = true
show_task_path_on_failure = true
force_color = true
host_key_checking = false
```

### Advanced Ansible Settings

#### Callback Configuration
```ini
[defaults]
# Use unixy callback for condensed output
stdout_callback = community.general.unixy

# Enable color output
force_color = true

# Display settings
display_ok_hosts = true
display_skipped_hosts = true
display_failed_hosts = true
```

#### SSH Configuration
```ini
[ssh_connection]
# SSH settings
ssh_args = -o ControlMaster=auto -o ControlPersist=60s -o StrictHostKeyChecking=no
control_path_dir = /tmp/.ansible/cp
pipelining = true
```

## Inventory Configuration

### Static Inventory

Create `inventory.ini` for static host management:

```ini
[webservers]
web1 ansible_host=192.168.1.10
web2 ansible_host=192.168.1.11

[dbservers]
db1 ansible_host=192.168.1.20

[all:vars]
ansible_user=ansible
ansible_ssh_private_key_file=~/.ssh/id_rsa
ansible_python_interpreter=/usr/bin/python3
```

### Dynamic Inventory

For dynamic inventory, create executable scripts:

```bash
# Make script executable
chmod +x dynamic-inventory.py

# Test inventory script
./dynamic-inventory.py --list
```

## Security Configuration

### SSL/TLS Setup

To enable HTTPS:

1. **Generate SSL certificate**:
   ```bash
   openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365
   ```

2. **Configure server for SSL**:
   ```python
   import ssl

   context = ssl.SSLContext(ssl.PROTOCOL_TLSv1_2)
   context.load_cert_chain('cert.pem', 'key.pem')

   # Use HTTPS
   httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
   ```

### Authentication

#### Basic Authentication
```python
# Add to server.py
from http.server import HTTPBasicAuthHandler

class AuthHandler(HTTPBasicAuthHandler):
    def do_AUTHHEAD(self):
        self.send_response(401)
        self.send_header('WWW-Authenticate', 'Basic realm="Ansible Admin"')
        self.end_headers()
```

#### SSH Key Management
```bash
# Generate SSH key pair
ssh-keygen -t rsa -b 4096 -C "ansible-admin"

# Copy public key to managed hosts
ssh-copy-id user@host

# Test connection
ssh -i ~/.ssh/id_rsa user@host
```

## Directory Structure

### Custom Directories

```bash
# Playbooks directory
PLAYBOOKS_DIR = './playbooks'

# Templates directory
TEMPLATES_DIR = './templates'

# Logs directory
LOGS_DIR = './logs'

# Backup directory
BACKUP_DIR = './backup'
```

### File Permissions

```bash
# Set proper permissions
chmod 755 server.py
chmod 644 *.html
chmod 600 ansible.cfg
chmod 600 ~/.ssh/id_rsa
```

## Performance Tuning

### Server Performance

```python
# Increase server performance
import socket

# Set socket options
httpd.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
httpd.socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
```

### Ansible Performance

```ini
[defaults]
# Performance settings
forks = 50
poll_interval = 15
timeout = 30

[ssh_connection]
# SSH performance
control_path_dir = /tmp/.ansible/cp
pipelining = true
```

## Monitoring and Logging

### Application Logging

```python
import logging

# Configure logging
logging.basicConfig(
    filename='ansible-admin.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
```

### Ansible Logging

```ini
[defaults]
log_path = ./ansible.log
```

## Backup Configuration

### Automated Backups

```bash
# Create backup script
#!/bin/bash
BACKUP_DIR="/path/to/backup"
DATE=$(date +%Y%m%d_%H%M%S)

# Backup application data
tar -czf $BACKUP_DIR/app_backup_$DATE.tar.gz \
    datastore/ \
    playbooks/ \
    templates/

# Backup configuration
cp ansible.cfg $BACKUP_DIR/
cp inventory.ini $BACKUP_DIR/
```

### Restore from Backup

```bash
# Restore backup
tar -xzf backup/app_backup_20230908.tar.gz -C /

# Restore configuration
cp backup/ansible.cfg .
cp backup/inventory.ini .
```

## Troubleshooting Configuration

### Common Configuration Issues

**Permission denied errors**:
```bash
# Check file permissions
ls -la
chmod 644 *.html
chmod 755 *.py
```

**Ansible connection failed**:
```bash
# Test SSH connection
ssh -vvv user@host

# Check Ansible configuration
ansible -m ping host
```

**Port binding issues**:
```bash
# Check if port is in use
netstat -tlnp | grep :8000

# Use different port
python3 server.py --port 8080
```

## Advanced Configuration

### Custom Modules

Create custom Ansible modules in the `library/` directory:

```python
#!/usr/bin/python3
# custom_module.py

from ansible.module_utils.basic import AnsibleModule

def main():
    module = AnsibleModule(
        argument_spec=dict(
            name=dict(type='str', required=True),
            state=dict(type='str', default='present', choices=['present', 'absent'])
        )
    )

    # Module logic here
    module.exit_json(changed=True, result="Success")

if __name__ == '__main__':
    main()
```

### Custom Callbacks

Create custom Ansible callbacks in the `callback_plugins/` directory:

```python
# custom_callback.py
from ansible.plugins.callback import CallbackBase

class CallbackModule(CallbackBase):
    def v2_playbook_on_start(self, playbook):
        print("Playbook started!")

    def v2_playbook_on_stats(self, stats):
        print("Playbook completed!")
```

## Next Steps

After configuration:
- [[Test your setup|Basic-Usage]]
- [[Create your first playbook|Playbooks]]
- [[Set up monitoring|Monitoring]]
- [[Review security settings|Security]]</content>
<parameter name="filePath">/home/dionipe/ansible-admin/wiki/Configuration.md
