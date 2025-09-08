# Troubleshooting Guide

This guide helps you diagnose and resolve common issues with Ansible Admin.

## Quick Diagnosis

### System Health Check

Run this command to check system health:

```bash
# Check if server is running
curl -s http://localhost:8000 | head -20

# Check Python version
python3 --version

# Check Ansible version
ansible --version

# Check disk space
df -h

# Check memory usage
free -h
```

### Log Analysis

Check application logs:

```bash
# View recent logs
tail -f ansible-admin.log

# Search for errors
grep "ERROR" ansible-admin.log

# Check Ansible logs
tail -f /var/log/ansible.log
```

## Common Issues and Solutions

### Server Won't Start

**Issue**: Server fails to start on port 8000

**Solutions**:

1. **Port already in use**:
   ```bash
   # Find process using port 8000
   lsof -i :8000

   # Kill the process
   kill -9 <PID>

   # Or use different port
   python3 server.py --port 8080
   ```

2. **Permission denied**:
   ```bash
   # Check file permissions
   ls -la server.py

   # Fix permissions
   chmod +x server.py
   ```

3. **Missing dependencies**:
   ```bash
   # Install missing packages
   pip3 install -r requirements.txt

   # Install Ansible collections
   ansible-galaxy collection install -r requirements.yml
   ```

### Web Interface Not Loading

**Issue**: Browser shows connection error

**Solutions**:

1. **Firewall blocking**:
   ```bash
   # Check firewall status
   sudo ufw status

   # Allow port 8000
   sudo ufw allow 8000
   ```

2. **Wrong host binding**:
   ```python
   # In server.py, change:
   HOST = '127.0.0.1'  # Only localhost
   # To:
   HOST = '0.0.0.0'   # All interfaces
   ```

3. **Browser cache**:
   - Hard refresh: `Ctrl+F5` (Windows/Linux) or `Cmd+Shift+R` (macOS)
   - Clear browser cache
   - Try incognito mode

### Ansible Connection Issues

**Issue**: Playbook execution fails with connection errors

**Solutions**:

1. **SSH key issues**:
   ```bash
   # Test SSH connection
   ssh -v user@host

   # Check SSH key permissions
   ls -la ~/.ssh/
   chmod 600 ~/.ssh/id_rsa
   chmod 644 ~/.ssh/id_rsa.pub
   ```

2. **Host key verification**:
   ```bash
   # Disable host key checking (temporary)
   export ANSIBLE_HOST_KEY_CHECKING=False

   # Or add to ansible.cfg
   [defaults]
   host_key_checking = false
   ```

3. **Python interpreter**:
   ```bash
   # Check Python on target host
   ssh user@host python --version

   # Specify Python path
   ansible_host: 192.168.1.10
   ansible_python_interpreter: /usr/bin/python3
   ```

### Playbook Execution Problems

**Issue**: Playbooks fail to execute properly

**Solutions**:

1. **Syntax errors**:
   ```bash
   # Validate playbook syntax
   ansible-playbook --syntax-check playbook.yml

   # Dry run
   ansible-playbook --check playbook.yml
   ```

2. **Variable issues**:
   ```yaml
   # Check variable definitions
   - debug:
       var: my_variable

   # Use proper quoting
   my_variable: "{{ ansible_hostname }}"
   ```

3. **Privilege escalation**:
   ```yaml
   # Add become
   - name: Install package
     apt:
       name: nginx
       state: present
     become: yes
   ```

### Performance Issues

**Issue**: Slow response times or high resource usage

**Solutions**:

1. **Memory optimization**:
   ```python
   # Reduce memory usage in server.py
   MAX_WORKERS = 4  # Reduce from default
   ```

2. **Ansible optimization**:
   ```ini
   # In ansible.cfg
   [defaults]
   forks = 10  # Reduce parallel processes
   timeout = 30  # Connection timeout
   ```

3. **Database optimization**:
   ```bash
   # Clean up old execution data
   find datastore/ -name "*.json" -mtime +30 -delete
   ```

### File Upload Issues

**Issue**: Cannot upload playbooks or templates

**Solutions**:

1. **File size limits**:
   ```python
   # Increase upload limit in server.py
   MAX_CONTENT_LENGTH = 100 * 1024 * 1024  # 100MB
   ```

2. **Permission issues**:
   ```bash
   # Check directory permissions
   ls -la playbooks/
   chmod 755 playbooks/
   ```

3. **File type restrictions**:
   ```python
   # Allow more file types
   ALLOWED_EXTENSIONS = {'yml', 'yaml', 'j2', 'txt'}
   ```

## Advanced Troubleshooting

### Debug Mode

Enable debug mode for detailed logging:

```python
# In server.py
DEBUG = True
LOG_LEVEL = 'DEBUG'
```

### Network Debugging

```bash
# Test network connectivity
ping host

# Test port connectivity
telnet host 22

# Check DNS resolution
nslookup host
```

### Ansible Debugging

```bash
# Verbose output
ansible-playbook -vvv playbook.yml

# Debug specific task
- name: Debug task
  debug:
    var: ansible_facts

# Check facts
ansible -m setup host
```

### Database Issues

**Issue**: Data corruption or missing files

**Solutions**:

1. **Backup data**:
   ```bash
   # Create backup
   tar -czf backup_$(date +%Y%m%d).tar.gz datastore/
   ```

2. **Repair data**:
   ```python
   # Python script to repair JSON files
   import json
   import os

   def repair_json(file_path):
       try:
           with open(file_path, 'r') as f:
               data = json.load(f)
           print(f"{file_path}: OK")
       except json.JSONDecodeError:
           print(f"{file_path}: CORRUPTED")
           # Attempt repair or recreate
   ```

3. **Reset datastore**:
   ```bash
   # WARNING: This will delete all data
   rm -rf datastore/*
   mkdir -p datastore
   ```

## Monitoring and Alerts

### System Monitoring

Set up monitoring for common issues:

```bash
# Monitor server process
ps aux | grep python3

# Monitor port
netstat -tlnp | grep :8000

# Monitor disk usage
df -h | grep -E "9[0-9]|100"

# Monitor memory
free -h
```

### Log Monitoring

```bash
# Monitor logs in real-time
tail -f ansible-admin.log | grep -E "ERROR|WARNING"

# Set up log rotation
# /etc/logrotate.d/ansible-admin
/var/log/ansible-admin.log {
    daily
    rotate 7
    compress
    missingok
    notifempty
}
```

## Recovery Procedures

### Emergency Recovery

1. **Stop the server**:
   ```bash
   pkill -f server.py
   ```

2. **Backup current state**:
   ```bash
   tar -czf emergency_backup_$(date +%Y%m%d_%H%M%S).tar.gz .
   ```

3. **Reset to clean state**:
   ```bash
   # Remove temporary files
   find . -name "*.pyc" -delete
   find . -name "__pycache__" -type d -exec rm -rf {} +

   # Reset datastore
   rm -rf datastore/*
   mkdir -p datastore
   ```

4. **Restart services**:
   ```bash
   # Start fresh
   python3 server.py
   ```

### Data Recovery

1. **From backup**:
   ```bash
   # Restore from backup
   tar -xzf backup_20230908.tar.gz -C /
   ```

2. **Partial recovery**:
   ```bash
   # Restore specific files
   cp backup/datastore/executions.json datastore/
   ```

## Support Resources

### Getting Help

1. **Check documentation**:
   - [[Installation Guide|Installation]]
   - [[Configuration Guide|Configuration]]
   - [[API Reference|API-Reference]]

2. **Community support**:
   - [GitHub Issues](https://github.com/dionipe/ansible-admin/issues)
   - [GitHub Discussions](https://github.com/dionipe/ansible-admin/discussions)

3. **Debug information**:
   ```bash
   # Collect system information
   uname -a > debug_info.txt
   python3 --version >> debug_info.txt
   ansible --version >> debug_info.txt
   pip3 list >> debug_info.txt
   ```

### Preventive Measures

1. **Regular backups**:
   ```bash
   # Add to crontab
   0 2 * * * tar -czf /backup/ansible-admin-$(date +\%Y\%m\%d).tar.gz /path/to/ansible-admin
   ```

2. **Monitor system resources**:
   ```bash
   # Install monitoring tools
   sudo apt install htop iotop
   ```

3. **Keep dependencies updated**:
   ```bash
   # Update Python packages
   pip3 install --upgrade -r requirements.txt

   # Update Ansible
   sudo apt update && sudo apt upgrade ansible
   ```

## Common Error Messages

| Error Message | Likely Cause | Solution |
|---------------|--------------|----------|
| `Connection refused` | Server not running | Start server with `python3 server.py` |
| `Permission denied` | File permissions | Check and fix with `chmod` |
| `Module not found` | Missing dependency | Install with `pip3 install` |
| `SSH connection failed` | SSH key or config | Check SSH setup and keys |
| `Syntax error` | YAML formatting | Validate with `ansible-playbook --syntax-check` |
| `Timeout` | Network or performance | Increase timeout or check network |

## Performance Tuning

### Server Optimization

```python
# Optimize server settings
MAX_WORKERS = 8
TIMEOUT = 30
MAX_REQUEST_SIZE = 50 * 1024 * 1024  # 50MB
```

### Ansible Optimization

```ini
# ansible.cfg optimization
[defaults]
forks = 20
timeout = 30
poll_interval = 15
gathering = smart
fact_caching = jsonfile
fact_caching_connection = /tmp/ansible_facts
fact_caching_timeout = 86400
```

## Next Steps

If you can't resolve an issue:
- [[Create a detailed bug report|Contributing]]
- [[Check for similar issues|FAQ]]
- [[Contact the maintainers|Support]]</content>
<parameter name="filePath">/home/dionipe/ansible-admin/wiki/Troubleshooting.md
