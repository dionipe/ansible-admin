# Basic Usage Guide

This guide covers the fundamental operations of Ansible Admin.

## Getting Started

### First Login

1. **Start the application**:
   ```bash
   python3 server.py
   ```

2. **Open your browser**:
   Navigate to `http://localhost:8000`

3. **Access the dashboard**:
   The main dashboard provides an overview of your system.

## Dashboard Overview

### System Information

The dashboard displays:
- **Server Status**: Current server health
- **Active Playbooks**: Running playbook executions
- **Recent Activity**: Latest playbook runs
- **System Resources**: CPU, memory, and disk usage

### Navigation

Use the sidebar to navigate between sections:
- **Dashboard**: Main overview
- **Playbooks**: Manage Ansible playbooks
- **Inventory**: Host management
- **Execute**: Run playbooks
- **History**: View execution history
- **OS Updates**: System updates

## Managing Playbooks

### Creating Playbooks

1. **Navigate to Playbooks**:
   Click "Playbooks" in the sidebar.

2. **Create new playbook**:
   - Click "New Playbook"
   - Enter a name and description
   - Write your Ansible YAML content

3. **Example playbook**:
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

       - name: Start nginx service
         service:
           name: nginx
           state: started
           enabled: yes
   ```

### Uploading Playbooks

1. **File upload**:
   - Click "Upload Playbook"
   - Select your YAML file
   - Choose upload location

2. **Directory structure**:
   ```
   playbooks/
   ├── web/
   │   ├── nginx.yml
   │   └── apache.yml
   ├── db/
   │   ├── mysql.yml
   │   └── postgresql.yml
   └── system/
       └── updates.yml
   ```

## Inventory Management

### Adding Hosts

1. **Navigate to Inventory**:
   Click "Inventory" in the sidebar.

2. **Add single host**:
   - Click "Add Host"
   - Enter hostname/IP
   - Specify connection details

3. **Add host group**:
   - Click "Add Group"
   - Enter group name
   - Add hosts to group

### Host Configuration

```yaml
# Host variables
web1:
  ansible_host: 192.168.1.10
  ansible_user: admin
  ansible_ssh_private_key_file: ~/.ssh/id_rsa
  ansible_python_interpreter: /usr/bin/python3

# Group variables
[webservers:vars]
ansible_user=www-data
http_port=8080
```

## Executing Playbooks

### Basic Execution

1. **Navigate to Execute**:
   Click "Execute" in the sidebar.

2. **Select playbook**:
   Choose from dropdown or enter path.

3. **Configure execution**:
   - Select target hosts/groups
   - Add extra variables
   - Set Ansible options

4. **Start execution**:
   Click "Execute" to begin.

### Real-time Monitoring

During execution, you can:
- **View live output**: Real-time streaming
- **Monitor progress**: Task completion status
- **Stop execution**: Cancel running playbooks
- **View results**: Success/failure summary

## Working with Templates

### Using Built-in Templates

1. **Access templates**:
   Click "Templates" section.

2. **Select template**:
   Choose from available templates.

3. **Customize variables**:
   Modify template variables.

### Creating Templates

1. **Template syntax**:
   ```yaml
   ---
   - name: "{{ service_name }} setup"
     hosts: "{{ target_hosts }}"
     become: yes
     vars:
       service_name: "{{ service_name | default('nginx') }}"
       target_hosts: "{{ target_hosts | default('webservers') }}"
     tasks:
       - name: Install {{ service_name }}
         package:
           name: "{{ service_name }}"
           state: present
   ```

2. **Variable files**:
   ```yaml
   # vars.yml
   service_name: apache2
   target_hosts: webservers
   config_file: /etc/apache2/apache2.conf
   ```

## Execution History

### Viewing History

1. **Navigate to History**:
   Click "History" in the sidebar.

2. **Filter results**:
   - By date range
   - By playbook name
   - By execution status
   - By target host

3. **View details**:
   Click on any execution for detailed information.

### Exporting Logs

1. **Select executions**:
   Choose executions to export.

2. **Export format**:
   - JSON format
   - Text format
   - CSV format

3. **Download logs**:
   Click "Export" to download.

## OS Updates

### System Updates

1. **Navigate to OS Updates**:
   Click "OS Updates" in the sidebar.

2. **Select targets**:
   Choose hosts/groups for updates.

3. **Update options**:
   - Security updates only
   - All updates
   - Specific packages

4. **Schedule updates**:
   Set update schedule or run immediately.

## Best Practices

### Playbook Organization

```
playbooks/
├── roles/
│   ├── common/
│   ├── web/
│   └── db/
├── inventory/
│   ├── production
│   └── staging
└── vars/
    ├── main.yml
    └── secrets.yml
```

### Security Considerations

1. **Use vault for secrets**:
   ```bash
   ansible-vault encrypt secrets.yml
   ```

2. **Limit sudo access**:
   ```yaml
   - name: Run with limited privileges
     command: systemctl restart nginx
     become: yes
     become_user: www-data
   ```

3. **Use SSH keys**:
   ```bash
   ssh-keygen -t ed25519 -C "ansible-admin"
   ```

### Performance Optimization

1. **Use forks**:
   ```bash
   ansible-playbook playbook.yml -f 10
   ```

2. **Enable pipelining**:
   ```ini
   [ssh_connection]
   pipelining = true
   ```

3. **Use async tasks**:
   ```yaml
   - name: Long running task
     command: sleep 300
     async: 600
     poll: 10
   ```

## Troubleshooting

### Common Issues

**Connection failed**:
```bash
# Test SSH connection
ssh user@host

# Check Ansible reachability
ansible -m ping host
```

**Permission denied**:
```bash
# Check sudo configuration
sudo -l

# Use become
ansible-playbook playbook.yml --become
```

**Task failed**:
```bash
# Run with verbose output
ansible-playbook playbook.yml -vvv

# Check logs
tail -f /var/log/ansible.log
```

## Next Steps

- [[Learn advanced features|Advanced-Features]]
- [[Set up monitoring|Monitoring]]
- [[Configure backups|Backup]]
- [[Contribute to the project|Contributing]]</content>
<parameter name="filePath">/home/dionipe/ansible-admin/wiki/Basic-Usage.md
