# Frequently Asked Questions

This page addresses the most common questions about Ansible Admin.

## General Questions

### What is Ansible Admin?

Ansible Admin is a modern web-based interface for managing and executing Ansible playbooks. It provides:

- **Web Interface**: Easy-to-use graphical interface
- **Real-time Monitoring**: Live execution tracking
- **Template System**: Reusable playbook templates
- **Execution History**: Complete audit trail
- **Multi-user Support**: Role-based access control

### Is it free?

Yes, Ansible Admin is completely free and open source, licensed under the MIT License.

### What are the system requirements?

**Minimum Requirements:**
- Python 3.8+
- Ansible 2.9+
- 2GB RAM
- 10GB disk space
- Modern web browser

**Recommended:**
- Python 3.9+
- Ansible 2.12+
- 4GB RAM
- 20GB disk space
- Chrome/Firefox latest version

## Installation

### How do I install Ansible Admin?

See the [[Installation Guide|Installation]] for detailed instructions.

**Quick installation:**
```bash
git clone https://github.com/dionipe/ansible-admin.git
cd ansible-admin
pip3 install -r requirements.txt
python3 server.py
```

### Can I run it on Windows?

Yes, but it's recommended to use Windows Subsystem for Linux (WSL) for the best experience.

### Can I use Docker?

Yes, a Docker setup is available:

```bash
docker build -t ansible-admin .
docker run -p 8000:8000 ansible-admin
```

## Usage

### How do I create my first playbook?

1. Navigate to the "Playbooks" section
2. Click "New Playbook"
3. Enter a name and description
4. Write your Ansible YAML content
5. Save and execute

**Example playbook:**
```yaml
---
- name: Basic server setup
  hosts: webservers
  become: yes
  tasks:
    - name: Update package cache
      apt:
        update_cache: yes

    - name: Install nginx
      apt:
        name: nginx
        state: present
```

### How do I add hosts to inventory?

1. Go to the "Inventory" section
2. Click "Add Host"
3. Enter hostname/IP address
4. Specify connection details (SSH key, user, etc.)
5. Assign to groups if needed

### Why is my playbook execution failing?

Common reasons:

1. **SSH connection issues**:
   - Check SSH key permissions: `chmod 600 ~/.ssh/id_rsa`
   - Verify host key: `ssh-keyscan host >> ~/.ssh/known_hosts`

2. **Permission problems**:
   - Add `become: yes` for privileged operations
   - Check sudo configuration on target hosts

3. **Syntax errors**:
   - Validate YAML: `ansible-playbook --syntax-check playbook.yml`
   - Check indentation and quotes

4. **Missing dependencies**:
   - Install required Ansible collections
   - Update Python packages

### How do I monitor execution in real-time?

Ansible Admin provides live monitoring:

1. Execute a playbook
2. Watch the real-time output stream
3. Monitor progress indicators
4. View color-coded results
5. Stop execution if needed

### Can I schedule playbook execution?

Currently, scheduling is not built-in, but you can:

1. Use cron jobs to trigger executions
2. Create wrapper scripts
3. Use external scheduling tools like Jenkins or Airflow

## Configuration

### How do I configure Ansible settings?

Edit the `ansible.cfg` file:

```ini
[defaults]
inventory = ./inventory.ini
stdout_callback = community.general.unixy
force_color = true
host_key_checking = false
timeout = 30
```

### How do I change the server port?

Edit `server.py`:

```python
# Change this line
PORT = 8000  # Change to desired port
```

Or use command line:
```bash
python3 server.py --port 8080
```

### How do I enable SSL/HTTPS?

1. Generate SSL certificate:
   ```bash
   openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365
   ```

2. Configure server for SSL in `server.py`

3. Access via `https://localhost:8000`

## Security

### Is Ansible Admin secure?

Security features include:

- **No default credentials**: No built-in authentication
- **SSH key support**: Secure host connections
- **Vault integration**: Encrypt sensitive data
- **Access control**: File system permissions
- **HTTPS support**: SSL/TLS encryption

### How do I secure my installation?

1. **Use strong SSH keys**:
   ```bash
   ssh-keygen -t ed25519 -b 4096
   ```

2. **Enable firewall**:
   ```bash
   sudo ufw enable
   sudo ufw allow 8000
   ```

3. **Use HTTPS** in production

4. **Regular updates**:
   ```bash
   pip install --upgrade -r requirements.txt
   ```

5. **Secure file permissions**:
   ```bash
   chmod 600 ansible.cfg
   chmod 600 ~/.ssh/id_rsa
   ```

### Can I use Ansible Vault?

Yes, Ansible Admin supports Ansible Vault:

```bash
# Create encrypted variable file
ansible-vault create vars/secret.yml

# Edit encrypted file
ansible-vault edit vars/secret.yml

# Use in playbooks
vars_files:
  - vars/secret.yml
```

## Performance

### Why is it slow?

Common performance issues:

1. **Large inventories**: Break into smaller groups
2. **Network latency**: Check connection speeds
3. **Resource constraints**: Increase RAM/CPU
4. **Concurrent executions**: Limit parallel tasks

### How many hosts can it handle?

Depends on your server resources:

- **Small scale**: 10-50 hosts
- **Medium scale**: 50-200 hosts
- **Large scale**: 200+ hosts (with optimizations)

### Can I run multiple executions simultaneously?

Yes, but it's limited by:

- Server resources (CPU, memory)
- Ansible's `forks` setting
- Network bandwidth
- Target host capacity

## Troubleshooting

### The web interface won't load

Check:

1. **Server running**: `ps aux | grep python3`
2. **Port available**: `netstat -tlnp | grep :8000`
3. **Firewall**: `sudo ufw status`
4. **Browser cache**: Hard refresh (Ctrl+F5)

### Ansible commands fail

Common fixes:

1. **Update Ansible**: `pip install --upgrade ansible`
2. **Check Python path**: `ansible -m ping host`
3. **Verify inventory**: `ansible-inventory --list`
4. **Test connection**: `ansible -m ping host -v`

### Database errors

If you see data-related errors:

1. **Check permissions**: `ls -la datastore/`
2. **Repair JSON files**: Look for corrupted files
3. **Reset datastore**: `rm -rf datastore/* && mkdir datastore`
4. **Backup first**: Always backup before resetting

## Development

### How do I contribute?

See the [[Contributing Guide|Contributing]] for detailed information.

**Quick start:**
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

### Can I modify the interface?

Yes, the interface is built with:

- **HTML**: Page structure
- **CSS**: Styling (Bootstrap + custom)
- **JavaScript**: Interactivity
- **Python**: Backend logic

### Where are the logs stored?

Logs are stored in:
- **Application logs**: `ansible-admin.log`
- **Ansible logs**: `/var/log/ansible.log`
- **System logs**: `/var/log/syslog`

## Advanced Features

### Can I use custom Ansible modules?

Yes, place custom modules in the `library/` directory:

```python
#!/usr/bin/python3
# library/custom_module.py

from ansible.module_utils.basic import AnsibleModule

def main():
    module = AnsibleModule(
        argument_spec=dict(
            name=dict(type='str', required=True),
            state=dict(type='str', default='present')
        )
    )

    # Module logic here
    module.exit_json(changed=True, result="Success")

if __name__ == '__main__':
    main()
```

### How do I integrate with CI/CD?

Ansible Admin can be integrated with CI/CD pipelines:

```yaml
# .github/workflows/deploy.yml
name: Deploy
on: [push]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Execute playbook
        run: |
          curl -X POST http://your-server:8000/execute-playbook \
            -H "Content-Type: application/json" \
            -d '{"playbook": "deploy.yml", "inventory": "production"}'
```

### Can I use it with Kubernetes?

Yes, you can manage Kubernetes clusters:

1. **Install kubectl** on target hosts
2. **Use k8s modules**:
   ```yaml
   - name: Deploy to Kubernetes
     community.kubernetes.k8s:
       state: present
       definition: "{{ lookup('file', 'deployment.yml') }}"
   ```

3. **Use helm**:
   ```yaml
   - name: Deploy helm chart
     community.kubernetes.helm:
       name: myapp
       chart_ref: ./charts/myapp
       release_namespace: default
   ```

## Support

### Where can I get help?

- **Documentation**: This wiki and README
- **Issues**: [GitHub Issues](https://github.com/dionipe/ansible-admin/issues)
- **Discussions**: [GitHub Discussions](https://github.com/dionipe/ansible-admin/discussions)
- **Community**: Check existing issues and discussions first

### How do I report a bug?

When reporting bugs, include:

1. **Steps to reproduce**
2. **Expected vs actual behavior**
3. **Environment details** (OS, Python, Ansible versions)
4. **Error messages and logs**
5. **Screenshots** if applicable

### Can I request features?

Yes! Feature requests are welcome:

1. Check if the feature already exists
2. Search existing issues
3. Create a new issue with:
   - Clear description
   - Use case
   - Proposed solution
   - Any mockups or examples

## Updates and Maintenance

### How do I update Ansible Admin?

```bash
# Pull latest changes
git pull origin main

# Update dependencies
pip install -r requirements.txt --upgrade

# Restart server
sudo systemctl restart ansible-admin
```

### What's the release cycle?

- **Major releases**: Every 6 months with new features
- **Minor releases**: Monthly with bug fixes and improvements
- **Patch releases**: As needed for critical fixes

### How do I stay updated?

- **Watch the repository** on GitHub
- **Follow releases** for update notifications
- **Check changelog** for detailed changes
- **Join discussions** for community updates

## License and Legal

### What license is Ansible Admin under?

Ansible Admin is licensed under the MIT License, which allows:

- ✅ Commercial use
- ✅ Modification
- ✅ Distribution
- ✅ Private use
- ⚠️ Must include copyright notice

### Can I use it in production?

Yes, but:

1. **Security review**: Conduct your own security assessment
2. **Backup strategy**: Implement regular backups
3. **Monitoring**: Set up monitoring and alerting
4. **Support**: Consider commercial support options

### Are there any restrictions?

The MIT License has minimal restrictions:

- Include the original copyright notice
- Don't use the authors' names for endorsement
- No warranty or liability from the authors

## Getting Started

If you're new to Ansible Admin:

1. **Read the [[Installation Guide|Installation]]**
2. **Follow the [[Basic Usage Guide|Basic-Usage]]**
3. **Explore the [[Dashboard|Dashboard]]**
4. **Try the [[API Reference|API-Reference]]**

## Still Need Help?

If your question isn't answered here:

- [[Search existing issues|https://github.com/dionipe/ansible-admin/issues]]
- [[Create a new discussion|https://github.com/dionipe/ansible-admin/discussions]]
- [[Check the troubleshooting guide|Troubleshooting]]

We're here to help! 🚀</content>
<parameter name="filePath">/home/dionipe/ansible-admin/wiki/FAQ.md
