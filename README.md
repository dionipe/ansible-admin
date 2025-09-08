# Ansible Admin Dashboard

A modern web-based interface for managing and executing Ansible playbooks with real-time monitoring and live execution output.

## Features

### 🎯 Core Functionality
- **Playbook Management**: Create, edit, and organize Ansible playbooks
- **Template System**: Built-in templates and Jinja2 template support
- **Inventory Management**: Dynamic host and group management
- **Real-time Execution**: Live monitoring of playbook execution with streaming output
- **Execution History**: Track and review past playbook runs

### 🎨 Enhanced Output Display
- **Unixy Callback Integration**: Uses Ansible's `community.general.unixy` callback for condensed, readable output
- **Color-Coded Output**: Syntax highlighting for different Ansible output types:
  - 🟢 **OK/Success**: Green highlighting
  - 🟡 **Changed**: Yellow highlighting
  - 🔴 **Failed**: Red highlighting with background
  - 🔵 **Info**: Blue for informational messages
  - 🟣 **Headers**: Purple for PLAY/TASK headers
  - ⚪ **Skipped**: Gray for skipped tasks
- **Responsive Design**: Optimized for both desktop and mobile viewing

### 🔧 Technical Features
- **Server-Sent Events**: Real-time output streaming during execution
- **Background Processing**: Non-blocking playbook execution
- **Error Handling**: Comprehensive error reporting and recovery
- **CORS Support**: Cross-origin resource sharing enabled
- **RESTful API**: Clean API endpoints for all operations

## Screenshots

### Dashboard
![Dashboard](screenshoot/Dashboard.png)

### Playbook Execution
![Playbook Execution](screenshoot/execute.png)

### Live Execution Output
![Live Execution Output](screenshoot/Live%20Execution%20Output.png)

### About Modal
![About Modal](screenshoot/about.png)

## Installation

### Prerequisites
- Python 3.8+
- Ansible 2.9+
- `community.general` collection (automatically installed)

### Setup
1. Clone the repository:
```bash
git clone <repository-url>
cd ansible-admin
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Install Ansible collections:
```bash
ansible-galaxy collection install -r requirements.yml
```

4. Start the server:
```bash
python3 server.py
```

5. Open your browser to `http://localhost:8000`

## Configuration

### Ansible Configuration
The application uses a custom `ansible.cfg` file with the following settings:

```ini
[defaults]
stdout_callback = community.general.unixy
display_ok_hosts = true
display_skipped_hosts = true
show_task_path_on_failure = true
force_color = true
```

### Unixy Callback Features
The unixy callback provides:
- **Condensed Output**: More compact than default Ansible output
- **Color Coding**: Visual distinction between different output types
- **Timing Information**: Execution time for each task
- **Host Status**: Clear indication of success/failure per host
- **Check Mode Support**: Visual markers for dry-run mode

## Usage

### Running Playbooks
1. Navigate to the **Execute** page
2. Select a playbook from the dropdown or enter a custom path
3. Configure inventory and target hosts
4. Add any additional Ansible options
5. Click **Execute** to start the playbook
6. Monitor progress in real-time with color-coded output

### Managing Templates
- **Built-in Templates**: Pre-configured playbooks for common tasks
- **Jinja2 Templates**: Dynamic templates with variable substitution
- **Custom Templates**: Save and reuse your own templates

### Monitoring Execution
- **Live Output**: Real-time streaming of Ansible execution
- **Status Indicators**: Visual status badges (Running, Completed, Failed)
- **Execution Timer**: Track total execution time
- **Auto-scroll**: Automatically scroll to latest output
- **Download Logs**: Export execution logs for analysis

## API Endpoints

### Playbook Management
- `GET /api/list-playbooks` - List available playbooks
- `POST /api/save-playbook` - Save a playbook
- `POST /api/delete-playbook` - Delete a playbook

### Template Management
- `GET /api/list-jinja-templates` - List Jinja2 templates
- `GET /api/get-jinja-template?name=<name>` - Get template content

### Execution
- `POST /execute-playbook` - Start playbook execution
- `GET /execution-stream/<execution_id>` - Stream execution output
- `POST /cancel-execution` - Cancel running execution

### History
- `GET /get-execution-history` - Get execution history
- `GET /execution-details/<execution_id>` - Get detailed execution info

## Development

### Project Structure
```
ansible-admin/
├── server.py              # Main HTTP server
├── ansible.cfg           # Ansible configuration with unixy callback
├── requirements.yml      # Ansible collection requirements
├── execute.html          # Playbook execution interface
├── playbooks/            # Ansible playbooks directory
├── templates/            # Jinja2 templates directory
├── datastore/            # Data storage (JSON files)
└── static/               # Static web assets
```

### Adding New Features
1. **Backend**: Add new endpoints in `server.py`
2. **Frontend**: Update HTML/JavaScript files
3. **Styling**: Modify CSS for new UI elements
4. **Configuration**: Update `ansible.cfg` for new Ansible settings

## Troubleshooting

### Common Issues

**Unixy callback not working:**
- Ensure `community.general` collection is installed
- Check that `ansible.cfg` is in the project root
- Verify ANSIBLE_CONFIG environment variable is set

**Output not streaming:**
- Check browser console for JavaScript errors
- Verify Server-Sent Events are supported
- Check server logs for connection issues

**Color output not displaying:**
- Ensure `force_color = true` in ansible.cfg
- Check terminal/browser color support

### Debug Mode
Enable verbose output by adding `-vvv` to Ansible options for detailed debugging.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## Other Projects by Dionipe

Explore more projects from the same developer:

### Infrastructure & DevOps
- **[Bootstrap-Kubernetes-on-Proxmox-with-Qemu](https://github.com/dionipe/Bootstrap-Kubernetes-on-Proxmox-with-Qemu)** - Proxmox Ceph Cluster + Kubernetes + Debian setup (9 ⭐)
- **[ansible-proxmox](https://github.com/dionipe/ansible-proxmox)** - Ansible playbooks for Proxmox management (2 ⭐)
- **[pimox7](https://github.com/dionipe/pimox7)** - Proxmox V7 for Raspberry Pi
- **[pve-iso-2-pxe](https://github.com/dionipe/pve-iso-2-pxe)** - Create PXE bootable Proxmox installation

### Networking & DNS
- **[dnsrpz](https://github.com/dionipe/dnsrpz)** - Domain Name Service Response Policy Zones (7 ⭐)
- **[dnssehat](https://github.com/dionipe/dnssehat)** - DNS health monitoring for dionipe.id

### Mikrotik & Network Management
- **[Mikrotik_API](https://github.com/dionipe/Mikrotik_API)** - Mikrotik Dashboard (PHP)
- **[MikrotikAPI-Laravel8](https://github.com/dionipe/MikrotikAPI-Laravel8)** - Mikrotik monitoring admin panel
- **[mikrotik-hotspot-monitor](https://github.com/dionipe/mikrotik-hotspot-monitor)** - Hotspot monitor for Mikrotik devices
- **[TeamsACS](https://github.com/dionipe/TeamsACS)** - Mikrotik's TR069 ACS server

### macOS & Hackintosh
- **[Catalina-Acer-Nitro5-AN515-52](https://github.com/dionipe/Catalina-Acer-Nitro5-AN515-52)** - macOS Catalina on Acer Nitro5 (3 ⭐)
- **[Catalina-Ryzen2600](https://github.com/dionipe/Catalina-Ryzen2600)** - macOS Catalina for AMD Ryzen 2600
- **[MOJAVE-AMD-Ryzen-2600-B450](https://github.com/dionipe/MOJAVE-AMD-Ryzen-2600-B450)** - macOS Mojave on AMD Ryzen (2 ⭐)
- **[Ventura13.0-RX6600-R5-2600-2022](https://github.com/dionipe/Ventura13.0-RX6600-R5-2600-2022)** - macOS Ventura 13.0 for AMD Ryzen 5 2600
- **[Monterey12.6-RX6600-R5-2600-2022-](https://github.com/dionipe/Monterey12.6-RX6600-R5-2600-2022-)** - EFI for AMD 2600 RX6600 Monterey 12.6
- **[Ryzentosh-ryzen5](https://github.com/dionipe/Ryzentosh-ryzen5)** - OpenCore EFI for AMD Ryzen 5
- **[Dell-7275-OSX](https://github.com/dionipe/Dell-7275-OSX)** - macOS Mojave on Dell 7275

### Web Development & Tools
- **[IPTVM](https://github.com/dionipe/IPTVM)** - IPTV Content Management System
- **[laravel-mager](https://github.com/dionipe/laravel-mager)** - Laravel package for application generation
- **[ngxinstall](https://github.com/dionipe/ngxinstall)** - Nginx with WordPress installation script

### Monitoring & Security
- **[odin](https://github.com/dionipe/odin)** - Domain monitoring tool (Uptime Robot + SSL Labs)
- **[sudo_inject](https://github.com/dionipe/sudo_inject)** - Linux privilege escalation techniques (1 ⭐)

### Other Projects
- **[akvorado](https://github.com/dionipe/akvorado)** - Flow collector, enricher and visualizer
- **[jitsi-meet-spot](https://github.com/dionipe/jitsi-meet-spot)** - Physical meeting rooms reimagined
- **[a-shell](https://github.com/dionipe/a-shell)** - Terminal for iOS with multiple windows
- **[homebrew-virt-manager](https://github.com/dionipe/homebrew-virt-manager)** - Homebrew formulae for virt-manager on macOS
- **[RaspberryPiPkg](https://github.com/dionipe/RaspberryPiPkg)** - 64-bit Tiano Core UEFI for Raspberry Pi 3
- **[rpi3winstuff](https://github.com/dionipe/rpi3winstuff)** - Windows 10 on Raspberry Pi 3
- **[test-cicd](https://github.com/dionipe/test-cicd)** - CI/CD testing repository
- **[klim](https://github.com/dionipe/klim)** - Project repository

### View All Projects
👉 **[Complete Repository List](https://github.com/dionipe?tab=repositories)** - Explore all 39+ repositories on GitHub

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- [Ansible](https://ansible.com) - Automation framework
- [community.general.unixy](https://docs.ansible.com/ansible/latest/collections/community/general/unixy_callback.html) - Condensed output callback
- [Bootstrap](https://getbootstrap.com) - UI framework
- [Server-Sent Events](https://developer.mozilla.org/en-US/docs/Web/API/Server-sent_events) - Real-time communication
