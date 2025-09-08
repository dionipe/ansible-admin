#!/usr/bin/env python3
"""
Simple HTTP server for Ansible Admin Dashboard
Run this script to serve the dashboard locally
"""

import http.server
import socketserver
import os
import json
import subprocess
import threading
import signal
from urllib.parse import unquote, parse_qs
import re
import shutil
import time
import select
import queue

def strip_ansi_and_format_html(text):
    """
    Strip ANSI color codes and convert to HTML with proper CSS classes
    """
    # ANSI escape code regex
    ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

    # Common ANSI color codes and their corresponding CSS classes
    color_map = {
        '\x1b[0;31m': '<span class="unixy-failed">',      # Red - failed
        '\x1b[0;32m': '<span class="unixy-ok">',          # Green - ok
        '\x1b[0;33m': '<span class="unixy-changed">',     # Yellow - changed
        '\x1b[0;34m': '<span class="unixy-info">',        # Blue - info
        '\x1b[0;35m': '<span class="unixy-warning">',     # Magenta - warning
        '\x1b[0;36m': '<span class="unixy-info">',        # Cyan - info
        '\x1b[0;37m': '<span class="unixy-default">',     # White - default
        '\x1b[1;31m': '<span class="unixy-failed">',      # Bright Red - failed
        '\x1b[1;32m': '<span class="unixy-ok">',          # Bright Green - ok
        '\x1b[1;33m': '<span class="unixy-changed">',     # Bright Yellow - changed
        '\x1b[1;34m': '<span class="unixy-info">',        # Bright Blue - info
        '\x1b[1;35m': '<span class="unixy-warning">',     # Bright Magenta - warning
        '\x1b[1;36m': '<span class="unixy-info">',        # Bright Cyan - info
        '\x1b[1;37m': '<span class="unixy-default">',     # Bright White - default
        '\x1b[0m': '</span>',                             # Reset
        '\x1b[1m': '<span class="unixy-bold">',           # Bold
        '\x1b[4m': '<span class="unixy-underline">',      # Underline
    }

    # Replace ANSI codes with HTML tags
    for ansi_code, html_tag in color_map.items():
        text = text.replace(ansi_code, html_tag)

    # Strip any remaining ANSI codes
    text = ansi_escape.sub('', text)

    # Close any unclosed spans
    open_spans = text.count('<span') - text.count('</span>')
    text += '</span>' * open_spans

    # Convert newlines to <br> tags for HTML display
    text = text.replace('\n', '<br>')

    return text

# Global variable to track running processes
running_processes = {}

# Global variable to track log streaming clients
log_clients = []

# Queue for output streaming
output_queues = {}

# Global variable to track execution history
execution_history = []

def load_execution_history():
    """Load execution history from file"""
    global execution_history
    history_file = os.path.join(os.getcwd(), 'datastore', 'execution_history.json')
    try:
        if os.path.exists(history_file):
            with open(history_file, 'r') as f:
                execution_history = json.load(f)
            print(f"📂 Loaded {len(execution_history)} execution records from history file")
        else:
            print("📂 No existing history file found, starting with empty history")
    except Exception as e:
        print(f"⚠️ Error loading execution history: {e}")
        execution_history = []

def save_execution_history_to_file():
    """Save execution history to file with retention and backup"""
    history_file = os.path.join(os.getcwd(), 'datastore', 'execution_history.json')
    backup_dir = os.path.join(os.getcwd(), 'datastore', 'backups')

    try:
        # Ensure datastore and backup directories exist
        os.makedirs(os.path.dirname(history_file), exist_ok=True)
        os.makedirs(backup_dir, exist_ok=True)

        # Create backup before retention if there are more than 100 entries
        if len(execution_history) > 100:
            timestamp = time.strftime('%Y%m%d_%H%M%S')
            backup_file = os.path.join(backup_dir, f'execution_history_backup_{timestamp}.json')

            # Save all current history as backup
            with open(backup_file, 'w') as f:
                json.dump(execution_history, f, indent=2)
            print(f"📦 Created backup of {len(execution_history)} execution records: {backup_file}")

            # Clean up old backups (keep only last 10)
            backup_files = sorted([f for f in os.listdir(backup_dir) if f.startswith('execution_history_backup_')])
            if len(backup_files) > 10:
                for old_backup in backup_files[:-10]:
                    os.remove(os.path.join(backup_dir, old_backup))
                    print(f"🗑️ Removed old backup: {old_backup}")

        # Keep only the most recent 100 entries for file storage
        history_to_save = execution_history[:100]

        with open(history_file, 'w') as f:
            json.dump(history_to_save, f, indent=2)
        print(f"💾 Saved {len(history_to_save)} execution records to history file (retention: 100)")
    except Exception as e:
        print(f"❌ Error saving execution history to file: {e}")

def save_execution_to_history(execution_id):
    """Save completed execution to history"""
    if execution_id in running_processes:
        execution_data = running_processes[execution_id].copy()
        
        # Create history entry
        history_entry = {
            'id': execution_id,
            'timestamp': time.time(),
            'status': execution_data['status'],
            'command': execution_data.get('command', ''),
            'playbook': execution_data.get('playbook', ''),
            'inventory': execution_data.get('inventory', ''),
            'target_hosts': execution_data.get('target_hosts', ''),
            'output': execution_data.get('output', [])[-1000:],  # Keep last 1000 lines
            'duration': time.time() - execution_data.get('start_time', time.time())
        }
        
        # Add to history (keep last 50 executions)
        execution_history.insert(0, history_entry)
        if len(execution_history) > 50:
            execution_history.pop()
        
        print(f"💾 Saved execution {execution_id} to history")
        
        # Save to file
        save_execution_history_to_file()
running_processes = {}

def load_hosts_data():
    """Load hosts and host groups from datastore/hosts.json file"""
    try:
        hosts_file = 'datastore/hosts.json'
        if os.path.exists(hosts_file):
            with open(hosts_file, 'r') as f:
                return json.load(f)
        else:
            # Return default structure if file doesn't exist
            return {
                "hosts": [],
                "hostGroups": []
            }
    except Exception as e:
        print(f"Error loading hosts data: {e}")
        return {
            "hosts": [],
            "hostGroups": []
        }

def save_hosts_data(data):
    """Save hosts and host groups to datastore/hosts.json file"""
    try:
        hosts_file = 'datastore/hosts.json'
        with open(hosts_file, 'w') as f:
            json.dump(data, f, indent=2)
        return True
    except Exception as e:
        print(f"Error saving hosts data: {e}")
        return False

def generate_inventory_from_hosts(hosts_data):
    """Generate Ansible inventory content from hosts data"""
    inventory_lines = []
    groups = {}

    # Group hosts by their group
    for host in hosts_data.get('hosts', []):
        group_name = host.get('group', 'ungrouped')
        if group_name not in groups:
            groups[group_name] = []
        hostname = host.get('hostname', '')
        ip = host.get('ip', '')
        username = host.get('username', 'root')
        ssh_key = host.get('sshKey', '~/.ssh/id_ed25519')

        host_line = f"{hostname} ansible_host={ip} ansible_user={username} ansible_ssh_private_key_file={ssh_key}"
        groups[group_name].append(host_line)

    # Generate inventory content
    for group_name, hosts_list in groups.items():
        inventory_lines.append(f"[{group_name}]")
        for host_line in hosts_list:
            inventory_lines.append(host_line)
        inventory_lines.append("")  # Empty line between groups

    # Add global variables
    inventory_lines.append("[all:vars]")
    inventory_lines.append("ansible_python_interpreter=/usr/bin/python3")
    inventory_lines.append("ansible_ssh_private_key_file=~/.ssh/id_ed25519")
    inventory_lines.append("ansible_ssh_common_args='-o ServerAliveInterval=5 -o StrictHostKeyChecking=no'")

    return "\n".join(inventory_lines)

def extract_template_variables(content):
    """Extract template variables from content (e.g., $host, $group, etc.)"""
    # Find all variables in format $variable_name
    variables = set(re.findall(r'\$([a-zA-Z_][a-zA-Z0-9_]*)', content))
    return list(variables)

def process_template(content, variables):
    """Replace template variables in content"""
    processed_content = content

    # Replace each variable
    for var_name, var_value in variables.items():
        # Replace $variable with actual value
        processed_content = processed_content.replace(f"${var_name}", str(var_value))

        # Also replace {{ variable }} format for Ansible
        processed_content = processed_content.replace(f"{{{{ {var_name} }}}}", str(var_value))

    return processed_content

def get_hosts_from_inventory(inventory_file, target_hosts):
    """Extract host information from inventory file based on target selection"""
    hosts_info = []

    try:
        with open(inventory_file, 'r') as f:
            content = f.read()

        # Parse inventory file
        current_group = None
        for line in content.split('\n'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            if line.startswith('[') and line.endswith(']'):
                current_group = line[1:-1]
            elif current_group and line:
                # Parse host line: hostname ansible_host=ip ansible_user=user
                parts = line.split()
                if parts:
                    hostname = parts[0].split()[0]  # Get hostname before any ansible_ variables

                    # Check if this host should be included based on target_hosts
                    if target_hosts and target_hosts != 'all':
                        # Remove the -l prefix if present
                        target = target_hosts.lstrip('-l ').strip()

                        # Check if target matches group or hostname
                        if target != current_group and not hostname.startswith(target):
                            continue

                    host_info = {
                        'hostname': hostname,
                        'group': current_group,
                        'ip': 'unknown',
                        'user': 'root'
                    }

                    # Extract additional variables
                    for part in parts[1:]:
                        if '=' in part:
                            key, value = part.split('=', 1)
                            if key == 'ansible_host':
                                host_info['ip'] = value
                            elif key == 'ansible_user':
                                host_info['user'] = value

                    hosts_info.append(host_info)

    except Exception as e:
        print(f"Error parsing inventory: {e}")

    return hosts_info

class CustomHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith('/execution-stream/'):
            self.handle_execution_stream()
        elif self.path == '/system-logs-stream':
            self.handle_system_logs_stream()
        elif self.path.startswith('/execute/'):
            self.handle_execute_status()
        elif self.path == '/logs':
            self.handle_logs()
        elif self.path == '/get-hosts':
            self.handle_get_hosts()
        elif self.path == '/get-inventory':
            self.handle_get_inventory()
        elif self.path == '/get-host-groups':
            self.handle_get_host_groups()
        elif self.path == '/get-dashboard-data':
            self.handle_get_dashboard_data()
        elif self.path == '/get-target-hosts':
            self.handle_get_target_hosts()
        elif self.path.startswith('/get-execution-output/'):
            self.handle_get_execution_output()
        elif self.path.startswith('/get-execution-history'):
            self.handle_get_execution_history()
        elif self.path == '/get-backups':
            self.handle_get_backups()
        elif self.path.startswith('/download-backup/'):
            self.handle_download_backup()
        elif self.path.startswith('/delete-backup/'):
            self.handle_delete_backup()
        elif self.path.startswith('/api/'):
            self.handle_api_request()
        else:
            # Handle file serving with error handling for broken pipes
            try:
                return super().do_GET()
            except BrokenPipeError:
                # Client disconnected, ignore this error
                self.log_message("Client disconnected during file transfer")
                return
            except Exception as e:
                self.log_error("Error serving file %s: %s", self.path, str(e))
                return

    def translate_path(self, path):
        # Handle routing for multi-page application
        if path in ['/', '/dashboard']:
            path = '/dashboard.html'
        elif path == '/playbooks':
            path = '/playbooks.html'
        elif path == '/inventory':
            path = '/inventory.html'
        elif path == '/execute':
            path = '/dashboard.html'  # Redirect /execute to dashboard since it's confusing
        elif path == '/run-playbook':
            path = '/execute.html'
        elif path == '/updateOS':
            path = '/updateOS.html'
        elif path == '/history':
            path = '/history.html'
        elif path == '/usage':
            path = '/usage.html'
        elif path in ['/playbook']:
            path = '/playbooks.html'
        
        # Call the parent's translate_path
        return super().translate_path(path)

    def do_POST(self):
        if self.path == '/execute':
            self.handle_execute()
        elif self.path == '/cancel':
            self.handle_cancel()
        elif self.path == '/save-inventory':
            self.handle_save_inventory()
        elif self.path == '/get-template-vars':
            self.handle_get_template_vars()
        elif self.path == '/test-template':
            self.handle_test_template()
        elif self.path == '/get-execution-history':
            self.handle_get_execution_history()
        elif self.path == '/create-backup':
            self.handle_create_backup()
        elif self.path == '/get-hosts':
            self.handle_get_hosts()
        elif self.path == '/save-hosts':
            self.handle_save_hosts()
        elif self.path == '/sync-inventory':
            self.handle_sync_inventory()
        elif self.path == '/execute-playbook':
            self.handle_execute_playbook()
        elif self.path == '/cancel-execution':
            self.handle_cancel_execution()
        elif self.path.startswith('/api/'):
            self.handle_api_request()
        else:
            self.send_error(404, "Endpoint not found")

    def do_DELETE(self):
        if self.path.startswith('/delete-backup/'):
            self.handle_delete_backup()
        else:
            self.send_error(404, "Endpoint not found")

    def handle_get_hosts(self):
        """Handle getting hosts and host groups data"""
        try:
            hosts_data = load_hosts_data()

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps(hosts_data).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during response
                self.log_message("Client disconnected during get hosts response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during get hosts error response")
                return

    def handle_get_inventory(self):
        """Handle getting inventory data (hosts and groups)"""
        try:
            hosts_data = load_hosts_data()

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps(hosts_data).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during response
                self.log_message("Client disconnected during get inventory response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during get inventory error response")
                return

    def handle_get_host_groups(self):
        """Handle getting host groups data"""
        try:
            hosts_data = load_hosts_data()
            host_groups = hosts_data.get('hostGroups', [])

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'groups': host_groups}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during response
                self.log_message("Client disconnected during get host groups response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during get host groups error response")
                return

    def handle_save_hosts(self):
        """Handle saving hosts and host groups data"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            if save_hosts_data(data):
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps({'status': 'saved', 'message': 'Hosts data saved successfully'}).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    # Client disconnected during response
                    self.log_message("Client disconnected during save hosts response")
                    return
            else:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps({'error': 'Failed to save hosts data'}).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    # Client disconnected during error response
                    self.log_message("Client disconnected during save hosts error response")
                    return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during save hosts error response")
                return

    def handle_get_dashboard_data(self):
        """Handle getting dashboard data"""
        try:
            hosts_data = load_hosts_data()
            execution_count = len(execution_history)

            # Calculate some basic stats
            successful_runs = sum(1 for item in execution_history if item.get('status') == 'success')
            failed_runs = sum(1 for item in execution_history if item.get('status') == 'failed')
            active_jobs = sum(1 for item in running_processes.values() if item.get('status') == 'running')

            dashboard_data = {
                'totalHosts': len(hosts_data.get('hosts', [])),
                'activeJobs': active_jobs,
                'successfulRuns': successful_runs,
                'failedRuns': failed_runs,
                'recentActivity': [
                    {
                        'message': f'System initialized with {len(hosts_data.get("hosts", []))} hosts',
                        'time': 'Just now',
                        'type': 'info',
                        'icon': 'info-circle'
                    }
                ]
            }

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps(dashboard_data).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during response
                self.log_message("Client disconnected during get dashboard data response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during get dashboard data error response")
                return

    def handle_get_target_hosts(self):
        """Handle getting target hosts for execution"""
        try:
            hosts_data = load_hosts_data()
            hosts = hosts_data.get('hosts', [])

            # Format hosts for the execute page
            target_hosts = []
            for host in hosts:
                target_hosts.append({
                    'name': host.get('hostname', ''),
                    'ip': host.get('ip', ''),
                    'group': host.get('group', '')
                })

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'hosts': target_hosts}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during response
                self.log_message("Client disconnected during get target hosts response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during get target hosts error response")
                return

    def handle_get_execution_output(self):
        """Handle getting execution output for a specific execution"""
        try:
            # Extract execution ID from path
            execution_id = self.path.split('/get-execution-output/')[-1]

            # Find the execution in history
            execution = None
            for item in execution_history:
                if item.get('id') == execution_id:
                    execution = item
                    break

            if execution:
                output = execution.get('output', [])
                # Format output as HTML with proper CSS classes
                formatted_output = strip_ansi_and_format_html('\n'.join(output))
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps({'output': formatted_output}).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    # Client disconnected during response
                    self.log_message("Client disconnected during get execution output response")
                    return
            else:
                self.send_response(404)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps({'error': 'Execution not found'}).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    # Client disconnected during error response
                    self.log_message("Client disconnected during get execution output error response")
                    return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during get execution output error response")
                return

    def handle_execution_stream(self):
        """Handle Server-Sent Events for execution output streaming"""
        try:
            # Extract execution ID from path
            execution_id = self.path.split('/execution-stream/')[-1]

            # Set up SSE headers
            self.send_response(200)
            self.send_header('Content-type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Connection', 'keep-alive')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Headers', 'Cache-Control')
            self.end_headers()

            # Send initial connection message
            self._send_sse_message({'type': 'connected', 'message': f'Connected to execution {execution_id}'})

            # Check if execution exists
            if execution_id not in running_processes and execution_id not in output_queues:
                self._send_sse_message({
                    'type': 'error',
                    'message': f'Execution {execution_id} not found'
                })
                return

            # Stream real execution output
            import time
            import json

            # Send any existing output first
            if execution_id in running_processes:
                existing_output = running_processes[execution_id].get('output', [])
                for i, line in enumerate(existing_output):
                    self._send_sse_message({
                        'type': 'output',
                        'output': strip_ansi_and_format_html(line),
                        'line': i + 1
                    })

            # Continue streaming new output from queue
            last_line_count = len(running_processes.get(execution_id, {}).get('output', []))
            
            while True:
                try:
                    # Check if execution is still running
                    if execution_id in running_processes:
                        status = running_processes[execution_id].get('status', 'unknown')
                        
                        # Check for new output in queue
                        if execution_id in output_queues:
                            try:
                                while True:
                                    line = output_queues[execution_id].get_nowait()
                                    last_line_count += 1
                                    self._send_sse_message({
                                        'type': 'output',
                                        'output': strip_ansi_and_format_html(line),
                                        'line': last_line_count
                                    })
                            except queue.Empty:
                                pass
                        
                        # Check if execution completed
                        if status in ['completed', 'failed', 'error', 'timeout']:
                            self._send_sse_message({
                                'type': 'completed',
                                'status': 'success' if status == 'completed' else 'failed',
                                'message': f'Execution {status}'
                            })
                            break
                    
                    # Wait a bit before checking again
                    time.sleep(0.1)
                    
                    # Timeout after 5 minutes if no activity
                    if time.time() - time.time() > 300:  # 5 minutes
                        break
                        
                except Exception as e:
                    print(f"Error in execution stream: {e}")
                    break

        except Exception as e:
            try:
                self._send_sse_message({
                    'type': 'error',
                    'message': f'Execution stream error: {str(e)}'
                })
            except:
                pass  # Connection might be closed

    def handle_system_logs_stream(self):
        """Handle Server-Sent Events for system logs streaming from target hosts during Ansible execution"""
        try:
            # Set up SSE headers
            self.send_response(200)
            self.send_header('Content-type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Connection', 'keep-alive')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Headers', 'Cache-Control')
            self.end_headers()

            # Send initial connection message
            self._send_sse_message({'type': 'connected', 'message': 'Connected to target host activity monitoring'})

            import time
            import datetime
            import subprocess
            import select

            # Monitor systemd journal for SSH and Ansible-related logs
            journal_keywords = [
                'ssh', 'ansible', 'connection', 'authentication', 'accepted',
                'session opened', 'session closed', 'command executed',
                'publickey', 'password', 'host key verification', 'failed password'
            ]

            # Track last seen journal cursor to avoid duplicates
            last_cursor = None

            # Also monitor for SSH processes connecting to target hosts
            self._send_sse_message({
                'type': 'log',
                'log': f'[{datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] 🔍 Monitoring SSH connections and target host activity',
                'timestamp': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })

            # Monitor SSH processes in real-time
            try:
                ssh_process = subprocess.Popen(
                    ['pgrep', '-f', 'ssh.*ansible'],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )

                ssh_output, _ = ssh_process.communicate()
                if ssh_output.strip():
                    ssh_pids = ssh_output.strip().split('\n')
                    self._send_sse_message({
                        'type': 'log',
                        'log': f'[{datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}] � Found {len(ssh_pids)} active SSH connections to target hosts',
                        'timestamp': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    })

            except Exception as e:
                # SSH monitoring failed, continue with journal monitoring
                pass

            while True:
                try:
                    # Use journalctl to get recent SSH and Ansible logs
                    journal_cmd = [
                        'journalctl',
                        '--since', '1 minute ago',
                        '--no-pager',
                        '--output', 'short-iso'
                    ]

                    if last_cursor:
                        journal_cmd.extend(['--after-cursor', last_cursor])

                    try:
                        result = subprocess.run(
                            journal_cmd,
                            capture_output=True,
                            text=True,
                            timeout=10
                        )

                        if result.returncode == 0 and result.stdout.strip():
                            lines = result.stdout.strip().split('\n')
                            for line in lines:
                                if line.strip():
                                    line_lower = line.lower()
                                    # Filter for SSH and Ansible related logs
                                    if any(keyword in line_lower for keyword in journal_keywords):
                                        timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                                        self._send_sse_message({
                                            'type': 'log',
                                            'log': f'[{timestamp}] 🎯 {line.strip()}',
                                            'timestamp': timestamp
                                        })

                            # Update cursor for next iteration (get the last line's cursor)
                            if lines:
                                try:
                                    # Get cursor of the last processed line
                                    cursor_result = subprocess.run(
                                        ['journalctl', '--output', 'export', '--lines', '1'] + journal_cmd[1:],
                                        capture_output=True,
                                        text=True
                                    )
                                    if cursor_result.returncode == 0:
                                        for line in cursor_result.stdout.split('\n'):
                                            if line.startswith('__CURSOR='):
                                                last_cursor = line.split('=', 1)[1]
                                                break
                                except:
                                    pass

                    except subprocess.TimeoutExpired:
                        # Journalctl timed out, continue
                        pass
                    except Exception as e:
                        # Journal monitoring failed, try alternative approach
                        pass

                    # Also monitor for active SSH connections to target hosts
                    try:
                        result = subprocess.run(
                            ['ps', 'aux'],
                            capture_output=True,
                            text=True,
                            timeout=5
                        )

                        ssh_lines = [line for line in result.stdout.split('\n')
                                   if 'ssh' in line.lower() and ('ansible' in line.lower() or '@' in line)]

                        for line in ssh_lines:
                            if line.strip():
                                timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                                self._send_sse_message({
                                    'type': 'log',
                                    'log': f'[{timestamp}] 🔗 Active SSH: {line.strip()}',
                                    'timestamp': timestamp
                                })

                    except Exception as e:
                        # SSH monitoring failed, continue
                        pass

                    time.sleep(2)  # Check every 2 seconds

                except (BrokenPipeError, ConnectionResetError):
                    print("Client disconnected during target host activity monitoring")
                    return
                except Exception as e:
                    print(f"Error in target host activity monitoring: {e}")
                    return

        except Exception as e:
            try:
                self._send_sse_message({
                    'type': 'error',
                    'message': f'Target host activity monitoring error: {str(e)}'
                })
            except:
                pass  # Connection might be closed

    def _send_sse_message(self, data):
        """Send a Server-Sent Events message"""
        try:
            message = f"data: {json.dumps(data)}\n\n"
            self.wfile.write(message.encode('utf-8'))
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            # Client disconnected, stop sending
            raise

    def handle_execute_playbook(self):
        """Handle executing a playbook"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            playbook = data.get('playbook', '')
            inventory = data.get('inventory', '')
            target_hosts = data.get('targetHosts', '')
            options = data.get('options', '')

            # Generate a unique execution ID
            execution_id = f"exec_{int(time.time())}_{len(execution_history)}"

            # Build the command as expected: ansible-playbook -i inventory.ini -l $host playbooks/updateOS.yml
            full_command = f"ansible-playbook -i {inventory or 'inventory.ini'}"
            if target_hosts and target_hosts != 'all':
                full_command += f" -l {target_hosts}"
            
            # Handle playbook path - avoid double "playbooks/" prefix
            if playbook.startswith('playbooks/'):
                full_command += f" {playbook}"
            else:
                full_command += f" playbooks/{playbook}"
            
            if options:
                full_command += f" {options}"
            else:
                # Remove verbose flag to get cleaner unixy output
                pass

            print(f"🚀 Executing command: {full_command}")

            # Send response with execution ID
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()

            response_data = {
                'executionId': execution_id,
                'status': 'started',
                'message': f'Started execution of {playbook}',
                'command': full_command
            }
            try:
                self.wfile.write(json.dumps(response_data).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during response
                self.log_message("Client disconnected during execute playbook response")
                return

            # Start execution in background thread with unixy callback configuration
            thread = threading.Thread(
                target=self.run_ansible_command,
                args=(full_command, execution_id, f"playbooks/{playbook}", playbook, inventory or 'inventory.ini', target_hosts or 'all')
            )
            thread.daemon = True
            thread.start()

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during execute playbook error response")
                return

    def handle_cancel_execution(self):
        """Handle canceling an execution"""
        try:
            # For now, just return a success response
            # In a real implementation, this would cancel the running process
            response_data = {
                'status': 'cancelled',
                'message': 'Execution cancelled successfully'
            }

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps(response_data).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during response
                self.log_message("Client disconnected during cancel execution response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during cancel execution error response")
                return

    def handle_sync_inventory(self):
        """Handle syncing inventory.ini from hosts.json data"""
        try:
            hosts_data = load_hosts_data()
            inventory_content = generate_inventory_from_hosts(hosts_data)

            # Save to inventory.ini file
            with open('inventory.ini', 'w') as f:
                f.write(inventory_content)

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'synced', 'message': 'Inventory synced from hosts data successfully'}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during response
                self.log_message("Client disconnected during sync inventory response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during sync inventory error response")
                return

    def handle_execute(self):
        """Handle Ansible playbook execution with streaming"""
        try:
            # Get the request body
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            command = data.get('command', '')
            playbook = data.get('playbook', '')
            inventory = data.get('inventory', '')
            target_hosts = data.get('target_hosts', '')
            options = data.get('options', '')
            template_vars = data.get('template_vars', {})

            # Initialize processed content
            processed_content = None

            # Check if playbook file exists and contains template variables (handle both old and new paths)
            playbook_path = os.path.join(os.getcwd(), playbook)
            if not os.path.exists(playbook_path):
                # Try with playbooks/ prefix
                playbook_path = os.path.join(os.getcwd(), 'playbooks', playbook)
            
            # Normalize playbook path to avoid double "playbooks/" prefix
            if playbook.startswith('playbooks/'):
                processed_playbook = playbook  # Already has correct path
            else:
                processed_playbook = f"playbooks/{playbook}"  # Add playbooks/ prefix

            if os.path.exists(playbook_path):
                with open(playbook_path, 'r') as f:
                    playbook_content = f.read()

                # Extract template variables
                template_variables = extract_template_variables(playbook_content)

                if template_variables:
                    print(f"📝 Found template variables in {playbook}: {template_variables}")

                    # Get host information for template processing
                    hosts_info = get_hosts_from_inventory(inventory, target_hosts)

                    # Auto-populate template variables if not provided
                    if not template_vars:
                        template_vars = {}

                        # Auto-populate common variables
                        if 'host' in template_variables and hosts_info:
                            # Use first host as default
                            template_vars['host'] = hosts_info[0]['hostname']

                        if 'hosts' in template_variables and hosts_info:
                            # Create comma-separated list of hostnames
                            template_vars['hosts'] = ','.join([h['hostname'] for h in hosts_info])

                        if 'group' in template_variables:
                            # Determine if target_hosts is a hostname or group name
                            if hosts_info:
                                # If we have specific hosts, use the first host's group
                                template_vars['group'] = hosts_info[0]['group']
                            elif target_hosts and target_hosts != 'all':
                                # If target_hosts looks like a hostname, try to find its group
                                target_clean = target_hosts.lstrip('-l ').strip()
                                if '.' in target_clean or not target_clean.startswith('all'):
                                    # Looks like a hostname, find its group from inventory
                                    found_group = None
                                    try:
                                        with open(inventory, 'r') as f:
                                            content = f.read()
                                        for line in content.split('\n'):
                                            line = line.strip()
                                            if line.startswith('[') and line.endswith(']'):
                                                current_group = line[1:-1]
                                            elif line and not line.startswith('#'):
                                                hostname = line.split()[0]
                                                if hostname == target_clean:
                                                    found_group = current_group
                                                    break
                                        template_vars['group'] = found_group or target_clean
                                    except Exception as e:
                                        print(f"Warning: Could not read inventory file: {e}")
                                        template_vars['group'] = target_clean
                                else:
                                    # Use target as group name
                                    template_vars['group'] = target_clean
                            else:
                                template_vars['group'] = 'all'

                        if 'target' in template_variables:
                            template_vars['target'] = target_hosts if target_hosts else 'all'

                    # Process template
                    print(f"🔄 Processing template with vars: {template_vars}")
                    processed_content = process_template(playbook_content, template_vars)
                    print(f"📄 Processed content preview:\n{processed_content[:200]}...")

                    # Create temporary processed playbook
                    # Extract filename from path for processed file
                    playbook_filename = os.path.basename(playbook)
                    processed_playbook = f"processed_{playbook_filename}"
                    processed_path = os.path.join(os.getcwd(), processed_playbook)

                    with open(processed_path, 'w') as f:
                        f.write(processed_content)

                    print(f"✅ Template processed: {playbook} -> {processed_playbook}")
                    print(f"📁 Processed file location: {processed_path}")
                else:
                    print(f"ℹ️ No template variables found in {playbook}")
            else:
                print(f"⚠️ Playbook file not found: {playbook_path}")
                # If playbook doesn't exist, we'll still try to execute it (let Ansible handle the error)

            # Build the full command with verbose output
            print(f"🔧 Building command: playbook={processed_playbook}, inventory={inventory}, target_hosts={target_hosts}")
            full_command = f"ansible-playbook -i {inventory}"
            if target_hosts:
                full_command += f" -l {target_hosts}"
            full_command += f" {processed_playbook}"
            if options:
                full_command += f" {options}"
            else:
                # Add verbose by default for better output
                full_command += " -v"

            print(f"🚀 Final command: {full_command}")
            print(f"📝 Template vars: {template_vars}")

            # Generate execution ID (ensure it's positive)
            execution_id = str(abs(hash(full_command + str(os.getpid()))))

            # Send response with execution ID
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()

            response_data = {
                'execution_id': execution_id,
                'command': full_command,
                'status': 'starting',
                'template_processed': processed_playbook != playbook,
                'template_vars': template_vars,
                'processed_content': processed_content if processed_playbook != playbook else None
            }
            try:
                self.wfile.write(json.dumps(response_data).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during response
                self.log_message("Client disconnected during execution response")
                return

            # Start execution in background thread
            thread = threading.Thread(
                target=self.run_ansible_command,
                args=(full_command, execution_id, processed_playbook, playbook, inventory, target_hosts)
            )
            thread.daemon = True
            thread.start()

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during execution error response
                self.log_message("Client disconnected during execution error response")
                return

    def run_ansible_command(self, command, execution_id, processed_playbook=None, original_playbook=None, inventory=None, target_hosts=None):
        """Run Ansible command and store output"""
        try:
            print(f"🚀 Starting execution: {execution_id}")
            print(f"📝 Command: {command}")

            # Initialize execution status
            running_processes[execution_id] = {
                'status': 'running',
                'output': [],
                'process': None,
                'queue': queue.Queue(),
                'command': command,
                'playbook': original_playbook or processed_playbook,
                'inventory': inventory,
                'target_hosts': target_hosts,
                'start_time': time.time()
            }

            # Create output queue for this execution
            output_queues[execution_id] = queue.Queue()

            # Run the command with unixy callback configuration
            env = os.environ.copy()
            env['ANSIBLE_CONFIG'] = os.path.join(os.getcwd(), 'ansible.cfg')
            env['ANSIBLE_FORCE_COLOR'] = 'true'
            env['ANSIBLE_STDOUT_CALLBACK'] = 'community.general.unixy'
            env['ANSIBLE_DISPLAY_OK_HOSTS'] = 'false'
            env['ANSIBLE_DISPLAY_SKIPPED_HOSTS'] = 'true'
            env['ANSIBLE_SHOW_TASK_PATH_ON_FAILURE'] = 'true'
            env['ANSIBLE_VERBOSITY'] = '0'  # Disable verbose output for cleaner unixy format
            # Make colors brighter and more prominent
            env['TERM'] = 'xterm-256color'
            env['COLORTERM'] = 'truecolor'

            process = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
                preexec_fn=os.setsid,  # Create new process group for cancellation
                env=env  # Use our custom environment with unixy callback
            )

            running_processes[execution_id]['process'] = process

            # Start output reader thread
            output_thread = threading.Thread(
                target=self._read_process_output,
                args=(process, execution_id)
            )
            output_thread.daemon = True
            output_thread.start()

            # Wait for process to complete with timeout
            timeout_minutes = 30  # 30 minutes timeout
            start_time = time.time()

            while process.poll() is None:
                if time.time() - start_time > (timeout_minutes * 60):
                    print(f"⏰ Execution {execution_id} timed out after {timeout_minutes} minutes")
                    try:
                        os.killpg(os.getpgid(process.pid), signal.SIGTERM)
                        time.sleep(5)  # Give it 5 seconds to terminate gracefully
                        if process.poll() is None:
                            os.killpg(os.getpgid(process.pid), signal.SIGKILL)
                    except Exception as e:
                        print(f"Warning: Could not terminate process: {e}")

                    running_processes[execution_id]['status'] = 'timeout'
                    running_processes[execution_id]['output'].append(f"\n⏰ Execution timed out after {timeout_minutes} minutes")
                    save_execution_to_history(execution_id)
                    break

                time.sleep(1)  # Check every second

            return_code = process.wait()

            print(f"📊 Process completed with return code: {return_code}")

            # Update final status
            if return_code == 0:
                running_processes[execution_id]['status'] = 'completed'
                running_processes[execution_id]['output'].append("\n✅ Playbook execution completed successfully!")
                print(f"✅ Execution {execution_id} completed successfully")
            else:
                running_processes[execution_id]['status'] = 'failed'
                running_processes[execution_id]['output'].append(f"\n❌ Playbook execution failed with return code: {return_code}")
                print(f"❌ Execution {execution_id} failed with code {return_code}")

            # Save execution to history
            save_execution_to_history(execution_id)

            # Clean up processed playbook if it was created
            if processed_playbook and processed_playbook != original_playbook:
                try:
                    processed_path = os.path.join(os.getcwd(), processed_playbook)
                    if os.path.exists(processed_path):
                        os.remove(processed_path)
                        print(f"🗑️ Cleaned up processed playbook: {processed_playbook}")
                except Exception as e:
                    print(f"Warning: Could not clean up {processed_playbook}: {e}")

            # Clean up queue
            if execution_id in output_queues:
                del output_queues[execution_id]

        except Exception as e:
            print(f"❌ Error in run_ansible_command: {e}")
            running_processes[execution_id]['status'] = 'error'
            running_processes[execution_id]['output'].append(f"\n❌ Execution error: {str(e)}")
            save_execution_to_history(execution_id)

    def _read_process_output(self, process, execution_id):
        """Read process output in a separate thread"""
        try:
            while True:
                # Check if process is still running
                if process.poll() is not None:
                    break

                # Try to read a line
                line = process.stdout.readline()
                if line:
                    line = line.rstrip()
                    running_processes[execution_id]['output'].append(line)
                    print(f"📝 [{execution_id}] {line}")

                    # Put in queue for immediate streaming
                    if execution_id in output_queues:
                        output_queues[execution_id].put(line)
                else:
                    # No more output, check if process is done
                    time.sleep(0.1)
                    if process.poll() is not None:
                        break

            # Read any remaining output
            remaining_output = process.stdout.read()
            if remaining_output:
                for line in remaining_output.splitlines():
                    if line.strip():
                        running_processes[execution_id]['output'].append(line)
                        print(f"� [{execution_id}] {line}")
                        if execution_id in output_queues:
                            output_queues[execution_id].put(line)

        except Exception as e:
            print(f"❌ Error reading process output: {e}")

        except Exception as e:
            running_processes[execution_id]['status'] = 'error'
            running_processes[execution_id]['output'].append(f"\n❌ Error: {str(e)}")
            save_execution_to_history(execution_id)

    def handle_execute_status(self):
        """Handle execution status requests with real-time streaming"""
        try:
            execution_id = self.path.split('/execute/')[1]
            print(f"🌐 EventSource connection established for execution: {execution_id}")

            if execution_id in running_processes:
                status_data = running_processes[execution_id].copy()
                process = status_data.pop('process', None)
                output_lines = status_data.get('output', [])

                try:
                    self.send_response(200)
                    self.send_header('Content-type', 'text/event-stream')
                    self.send_header('Cache-Control', 'no-cache')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                except (BrokenPipeError, ConnectionResetError):
                    print("Client disconnected during execution status response setup")
                    return

                # Send all accumulated output first
                for line in output_lines:
                    try:
                        self.wfile.write(f"data: {json.dumps({'type': 'output', 'data': line})}\n\n".encode('utf-8'))
                        print(f"📤 Sent accumulated output: {line[:50]}...")
                    except (BrokenPipeError, ConnectionResetError):
                        print("Client disconnected during accumulated output sending")
                        return

                # Send current status
                try:
                    self.wfile.write(f"data: {json.dumps({'type': 'status', 'data': status_data['status']})}\n\n".encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    print("Client disconnected during initial status sending")
                    return

                # Stream new output in real-time
                last_output_count = len(output_lines)
                while True:
                    try:
                        # Check if execution is still running
                        if execution_id not in running_processes:
                            break

                        current_status = running_processes[execution_id]['status']
                        current_output = running_processes[execution_id]['output']

                        # Send new output lines
                        while last_output_count < len(current_output):
                            line = current_output[last_output_count]
                            try:
                                self.wfile.write(f"data: {json.dumps({'type': 'output', 'data': line})}\n\n".encode('utf-8'))
                                print(f"📤 Sent new output: {line[:50]}...")
                            except (BrokenPipeError, ConnectionResetError):
                                print("Client disconnected during execution output streaming")
                                return
                            last_output_count += 1

                        # Send status updates
                        if current_status != status_data['status']:
                            status_data['status'] = current_status
                            try:
                                self.wfile.write(f"data: {json.dumps({'type': 'status', 'data': current_status})}\n\n".encode('utf-8'))
                            except (BrokenPipeError, ConnectionResetError):
                                print("Client disconnected during execution status streaming")
                                return

                        # Break if execution is complete
                        if current_status in ['completed', 'failed', 'error', 'cancelled']:
                            break

                        # Small delay to prevent excessive CPU usage
                        time.sleep(0.1)

                    except (BrokenPipeError, ConnectionResetError):
                        print("Client disconnected during execution streaming loop")
                        return
                    except Exception as e:
                        print(f"❌ Error in streaming loop: {e}")
                        break

            else:
                try:
                    self.send_response(404)
                    self.send_header('Content-type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    try:
                        self.wfile.write(json.dumps({'error': 'Execution not found'}).encode('utf-8'))
                    except (BrokenPipeError, ConnectionResetError):
                        print("Client disconnected during execution not found response")
                        return
                except (BrokenPipeError, ConnectionResetError):
                    print("Client disconnected during execution not found setup")
                    return

        except (BrokenPipeError, ConnectionResetError):
            print("Client disconnected during execution status error response")
            return
        except Exception as e:
            print(f"❌ Error in handle_execute_status: {e}")
            try:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    print("Client disconnected during execution status error response")
                    return
            except (BrokenPipeError, ConnectionResetError):
                print("Client disconnected during execution status error setup")
                return

    def handle_logs(self):
        """Handle streaming logs from target hosts during Ansible execution"""
        try:
            self.send_response(200)
            self.send_header('Content-type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()

            import time
            import datetime
            import subprocess

            # Focus on logs related to target host connections and activity
            log_files = [
                '/var/log/auth.log',      # SSH authentication logs (shows connections to target hosts)
                '/var/log/syslog',        # System logs that may contain Ansible activity
                '/var/log/secure',        # Security logs (if available)
            ]

            # Send header message
            self._send_sse_message({
                'type': 'log',
                'file': 'system',
                'data': f'🔍 Monitoring target host connections and authentication logs'
            })

            # Keywords to filter for target host related activity
            target_host_keywords = [
                'ansible', 'ssh', 'accepted', 'session opened', 'session closed',
                'connection', 'authentication', 'publickey', 'password',
                'host key verification', 'remote host', 'connecting to'
            ]

            # Send recent relevant logs first
            for log_file in log_files:
                if os.path.exists(log_file):
                    try:
                        with open(log_file, 'r') as f:
                            lines = f.readlines()[-20:]  # Get last 20 lines
                            for line in lines:
                                line_lower = line.lower()
                                # Filter for target host related logs
                                if any(keyword in line_lower for keyword in target_host_keywords):
                                    try:
                                        self.wfile.write(f"data: {json.dumps({'type': 'log', 'file': log_file, 'data': f'🎯 {line.rstrip()}'})}\n\n".encode('utf-8'))
                                    except (BrokenPipeError, ConnectionResetError):
                                        print("Client disconnected during initial target host log sending")
                                        return
                    except (PermissionError, OSError):
                        # Skip files we can't read
                        continue

            # Monitor for new target host related log entries
            last_positions = {}
            for log_file in log_files:
                if os.path.exists(log_file):
                    try:
                        last_positions[log_file] = os.path.getsize(log_file)
                    except OSError:
                        last_positions[log_file] = 0

            while True:
                try:
                    for log_file in log_files:
                        if os.path.exists(log_file):
                            try:
                                current_size = os.path.getsize(log_file)
                                if current_size > last_positions.get(log_file, 0):
                                    with open(log_file, 'r') as f:
                                        f.seek(last_positions.get(log_file, 0))
                                        new_lines = f.readlines()
                                        for line in new_lines:
                                            line_lower = line.lower()
                                            # Only send lines related to target host activity
                                            if any(keyword in line_lower for keyword in target_host_keywords):
                                                try:
                                                    self.wfile.write(f"data: {json.dumps({'type': 'log', 'file': log_file, 'data': f'🎯 {line.rstrip()}'})}\n\n".encode('utf-8'))
                                                except (BrokenPipeError, ConnectionResetError):
                                                    print("Client disconnected during target host log streaming")
                                                    return
                                        last_positions[log_file] = current_size
                            except (PermissionError, OSError):
                                continue

                    # Monitor active SSH connections to target hosts
                    try:
                        result = subprocess.run(
                            ['ps', 'aux'],
                            capture_output=True,
                            text=True,
                            timeout=3
                        )

                        ssh_connections = []
                        for line in result.stdout.split('\n'):
                            if 'ssh' in line.lower() and ('@' in line or 'ansible' in line.lower()):
                                ssh_connections.append(line.strip())

                        # Send updates about active connections
                        if ssh_connections:
                            for connection in ssh_connections:
                                try:
                                    self.wfile.write(f"data: {json.dumps({'type': 'log', 'file': 'ssh_process', 'data': f'🔗 {connection}'})}\n\n".encode('utf-8'))
                                except (BrokenPipeError, ConnectionResetError):
                                    return

                    except Exception as e:
                        # SSH monitoring failed, continue
                        pass

                    time.sleep(1)  # Check for new logs every second

                except (BrokenPipeError, ConnectionResetError):
                    print("Client disconnected during target host log streaming loop")
                    return
                except Exception as e:
                    print(f"Error in target host log streaming loop: {e}")
                    return

        except (BrokenPipeError, ConnectionResetError):
            print("Client disconnected during target host log streaming setup")
            return
        except Exception as e:
            print(f"Target host log streaming error: {e}")
            return

    def handle_cancel(self):
        """Handle execution cancellation"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            execution_id = data.get('execution_id', '')

            if execution_id in running_processes:
                process = running_processes[execution_id].get('process')
                if process:
                    try:
                        os.killpg(os.getpgid(process.pid), signal.SIGTERM)
                        running_processes[execution_id]['status'] = 'cancelled'
                        running_processes[execution_id]['output'].append("\n🛑 Execution cancelled by user")
                        save_execution_to_history(execution_id)
                    except Exception as e:
                        print(f"Warning: Could not cancel process: {e}")

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'cancelled'}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                return

    def handle_save_inventory(self):
        """Handle saving inventory to file"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            inventory_content = data.get('content', '')

            # Save to inventory.ini file
            with open('inventory.ini', 'w') as f:
                f.write(inventory_content)

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'saved', 'message': 'Inventory saved successfully'}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during response
                self.log_message("Client disconnected during save inventory response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during save inventory error response")
                return

    def handle_get_template_vars(self):
        """Handle getting template variables from playbook"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            playbook = data.get('playbook', '')
            inventory = data.get('inventory', '')
            target_hosts = data.get('target_hosts', '')

            variables = []

            # Check if playbook file exists (handle both old and new paths)
            playbook_path = os.path.join(os.getcwd(), playbook)
            if not os.path.exists(playbook_path):
                # Try with playbooks/ prefix
                playbook_path = os.path.join(os.getcwd(), 'playbooks', playbook)
            
            if os.path.exists(playbook_path):
                with open(playbook_path, 'r') as f:
                    playbook_content = f.read()

                # Extract template variables
                template_variables = extract_template_variables(playbook_content)

                # Get host information for suggestions
                hosts_info = get_hosts_from_inventory(inventory, target_hosts)

                # Create variable suggestions
                for var in template_variables:
                    suggestion = ""
                    if var == 'host' and hosts_info:
                        suggestion = hosts_info[0]['hostname']
                    elif var == 'hosts' and hosts_info:
                        suggestion = ','.join([h['hostname'] for h in hosts_info])
                    elif var == 'group' and hosts_info:
                        suggestion = hosts_info[0]['group'] if hosts_info else 'all'
                    elif var == 'target':
                        suggestion = target_hosts if target_hosts else 'all'

                    variables.append({
                        'name': var,
                        'suggestion': suggestion,
                        'description': f"Template variable ${var}"
                    })

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'variables': variables}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during response
                self.log_message("Client disconnected during template vars response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'error': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during template vars error response")
                return

    def handle_test_template(self):
        """Test template variable processing without executing the playbook"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            playbook = data.get('playbook', '')
            inventory = data.get('inventory', '')
            target_hosts = data.get('target_hosts', '')
            template_vars = data.get('template_vars', {})

            result = {'status': 'error', 'message': 'Unknown error'}

            # Check if playbook file exists (handle both old and new paths)
            playbook_path = os.path.join(os.getcwd(), playbook)
            if not os.path.exists(playbook_path):
                # Try with playbooks/ prefix
                playbook_path = os.path.join(os.getcwd(), 'playbooks', playbook)
            
            if os.path.exists(playbook_path):
                with open(playbook_path, 'r') as f:
                    playbook_content = f.read()

                # Extract template variables
                template_variables = extract_template_variables(playbook_content)

                if template_variables:
                    # Get host information for template processing
                    hosts_info = get_hosts_from_inventory(inventory, target_hosts)

                    # Auto-populate template variables if not provided
                    if not template_vars:
                        template_vars = {}

                        # Auto-populate common variables
                        if 'host' in template_variables and hosts_info:
                            template_vars['host'] = hosts_info[0]['hostname']

                        if 'hosts' in template_variables and hosts_info:
                            template_vars['hosts'] = ','.join([h['hostname'] for h in hosts_info])

                        if 'group' in template_variables:
                            if hosts_info:
                                template_vars['group'] = hosts_info[0]['group']
                            elif target_hosts and target_hosts != 'all':
                                target_clean = target_hosts.lstrip('-l ').strip()
                                if '.' in target_clean or not target_clean.startswith('all'):
                                    found_group = None
                                    try:
                                        with open(inventory, 'r') as f:
                                            content = f.read()
                                        for line in content.split('\n'):
                                            line = line.strip()
                                            if line.startswith('[') and line.endswith(']'):
                                                current_group = line[1:-1]
                                            elif line and not line.startswith('#'):
                                                hostname = line.split()[0]
                                                if hostname == target_clean:
                                                    found_group = current_group
                                                    break
                                        template_vars['group'] = found_group or target_clean
                                    except Exception as e:
                                        print(f"Warning: Could not read inventory file: {e}")
                                        template_vars['group'] = target_clean
                                else:
                                    template_vars['group'] = target_clean
                            else:
                                template_vars['group'] = 'all'

                        if 'target' in template_variables:
                            template_vars['target'] = target_hosts if target_hosts else 'all'

                    # Process template
                    processed_content = process_template(playbook_content, template_vars)

                    result = {
                        'status': 'success',
                        'processed_content': processed_content,
                        'template_vars_used': list(template_vars.keys()),
                        'template_vars': template_vars
                    }
                else:
                    result = {
                        'status': 'success',
                        'message': 'No template variables found in playbook',
                        'processed_content': playbook_content,
                        'template_vars_used': [],
                        'template_vars': {}
                    }
            else:
                result = {
                    'status': 'error',
                    'message': f'Playbook file not found: {playbook}'
                }

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps(result).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during response
                self.log_message("Client disconnected during template test response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during template test error response")
                return

    def handle_get_execution_history(self):
        """Handle requests to get execution history with pagination"""
        try:
            # Parse query parameters for pagination
            query = parse_qs(self.path.split('?', 1)[1] if '?' in self.path else '')
            page = int(query.get('page', ['1'])[0])
            limit = int(query.get('limit', ['10'])[0])  # 10 items per page by default

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')
            self.end_headers()

            # Calculate pagination
            total_items = len(execution_history)
            total_pages = (total_items + limit - 1) // limit  # Ceiling division
            start_index = (page - 1) * limit
            end_index = start_index + limit

            # Get paginated history
            paginated_history = execution_history[start_index:end_index]

            # Return execution history with pagination info
            response_data = {
                'status': 'success',
                'history': paginated_history,
                'pagination': {
                    'current_page': page,
                    'total_pages': total_pages,
                    'total_items': total_items,
                    'items_per_page': limit,
                    'has_next': page < total_pages,
                    'has_prev': page > 1
                }
            }

            try:
                self.wfile.write(json.dumps(response_data).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during response
                self.log_message("Client disconnected during execution history response")
                return

        except Exception as e:
            print(f"❌ Error in handle_get_execution_history: {e}")
            try:
                self.send_response(500)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                # Client disconnected during error response
                self.log_message("Client disconnected during execution history error response")
                return

    def handle_get_backups(self):
        """Handle requests to get list of backup files"""
        try:
            backup_dir = os.path.join(os.getcwd(), 'datastore', 'backups')
            backups = []

            if os.path.exists(backup_dir):
                for filename in os.listdir(backup_dir):
                    if filename.startswith('execution_history_backup_'):
                        filepath = os.path.join(backup_dir, filename)
                        stat = os.stat(filepath)

                        # Extract timestamp from filename
                        try:
                            timestamp_str = filename.replace('execution_history_backup_', '').replace('.json', '')
                            timestamp = time.mktime(time.strptime(timestamp_str, '%Y%m%d_%H%M%S'))
                        except:
                            timestamp = stat.st_mtime

                        # Count records in backup
                        try:
                            with open(filepath, 'r') as f:
                                data = json.load(f)
                                records = len(data) if isinstance(data, list) else 0
                        except:
                            records = 0

                        backups.append({
                            'filename': filename,
                            'timestamp': timestamp,
                            'size': stat.st_size,
                            'records': records
                        })

            # Sort backups by timestamp (newest first)
            backups.sort(key=lambda x: x['timestamp'], reverse=True)

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()

            response_data = {
                'status': 'success',
                'backups': backups
            }

            self.wfile.write(json.dumps(response_data).encode('utf-8'))

        except Exception as e:
            print(f"❌ Error in handle_get_backups: {e}")
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))

    def handle_download_backup(self):
        """Handle download of backup files"""
        try:
            filename = self.path.split('/download-backup/')[1]
            backup_dir = os.path.join(os.getcwd(), 'datastore', 'backups')
            filepath = os.path.join(backup_dir, filename)

            if not os.path.exists(filepath) or not filename.startswith('execution_history_backup_'):
                self.send_error(404, "Backup file not found")
                return

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()

            with open(filepath, 'rb') as f:
                self.wfile.write(f.read())

        except Exception as e:
            print(f"❌ Error in handle_download_backup: {e}")
            self.send_error(500, f"Error downloading backup: {str(e)}")

    def handle_delete_backup(self):
        """Handle deletion of backup files"""
        try:
            filename = self.path.split('/delete-backup/')[1]
            backup_dir = os.path.join(os.getcwd(), 'datastore', 'backups')
            filepath = os.path.join(backup_dir, filename)

            if not os.path.exists(filepath) or not filename.startswith('execution_history_backup_'):
                self.send_error(404, "Backup file not found")
                return

            os.remove(filepath)

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()

            self.wfile.write(json.dumps({'status': 'success', 'message': 'Backup deleted'}).encode('utf-8'))

        except Exception as e:
            print(f"❌ Error in handle_delete_backup: {e}")
            self.send_error(500, f"Error deleting backup: {str(e)}")

    def handle_create_backup(self):
        """Handle manual creation of backup"""
        try:
            backup_dir = os.path.join(os.getcwd(), 'datastore', 'backups')
            os.makedirs(backup_dir, exist_ok=True)

            timestamp = time.strftime('%Y%m%d_%H%M%S')
            backup_file = os.path.join(backup_dir, f'execution_history_backup_{timestamp}.json')

            # Save current execution history as backup
            with open(backup_file, 'w') as f:
                json.dump(execution_history, f, indent=2)

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()

            response_data = {
                'status': 'success',
                'backup_file': os.path.basename(backup_file),
                'records': len(execution_history)
            }

            self.wfile.write(json.dumps(response_data).encode('utf-8'))

        except Exception as e:
            print(f"❌ Error in handle_create_backup: {e}")
            self.send_error(500, f"Error creating backup: {str(e)}")

    def handle_api_request(self):
        """Handle API requests for playbook management"""
        try:
            if self.path == '/api/playbooks':
                if self.command == 'GET':
                    self.handle_get_playbooks()
                else:
                    self.send_error(405, "Method not allowed")
            elif self.path.startswith('/api/playbook/'):
                if self.command == 'GET':
                    self.handle_get_playbook()
                else:
                    self.send_error(405, "Method not allowed")
            elif self.path == '/api/save-playbook':
                if self.command == 'POST':
                    self.handle_save_playbook()
                else:
                    self.send_error(405, "Method not allowed")
            elif self.path == '/api/delete-playbook':
                if self.command == 'POST':
                    self.handle_delete_playbook()
                else:
                    self.send_error(405, "Method not allowed")
            elif self.path == '/api/duplicate-playbook':
                if self.command == 'POST':
                    self.handle_duplicate_playbook()
                else:
                    self.send_error(405, "Method not allowed")
            elif self.path == '/api/validate-playbook':
                if self.command == 'POST':
                    self.handle_validate_playbook()
                else:
                    self.send_error(405, "Method not allowed")
            elif self.path == '/api/list-playbooks':
                if self.command == 'GET':
                    self.handle_list_playbooks()
                else:
                    self.send_error(405, "Method not allowed")
            elif self.path.startswith('/api/jinja-template/'):
                if self.command == 'GET':
                    self.handle_get_jinja_template()
                else:
                    self.send_error(405, "Method not allowed")
            else:
                self.send_error(404, "API endpoint not found")
        except Exception as e:
            print(f"❌ Error in API request: {e}")
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during API error response")
                return

    def handle_get_playbooks(self):
        """Get list of all playbooks"""
        try:
            playbooks_dir = os.path.join(os.getcwd(), 'playbooks')
            playbooks = []

            if os.path.exists(playbooks_dir):
                for file in os.listdir(playbooks_dir):
                    if file.endswith('.yml'):
                        filepath = os.path.join(playbooks_dir, file)
                        # Get file stats
                        stat = os.stat(filepath)
                        playbooks.append({
                            'name': file,
                            'path': f'playbooks/{file}',
                            'size': stat.st_size,
                            'modified': stat.st_mtime,
                            'description': self.get_playbook_description(filepath)
                        })

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps(playbooks).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during get playbooks response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during get playbooks error response")
                return

    def get_playbook_description(self, filepath):
        """Extract description from playbook comments"""
        try:
            with open(filepath, 'r') as f:
                content = f.read()
                # Look for description in comments
                lines = content.split('\n')
                for line in lines[:10]:  # Check first 10 lines
                    if line.strip().startswith('#') and ('description' in line.lower() or 'desc' in line.lower()):
                        return line.strip()[1:].strip()
                    elif line.strip().startswith('#') and len(line.strip()) > 5:
                        return line.strip()[1:].strip()
                # Return default descriptions based on filename
                filename = os.path.basename(filepath)
                if 'update' in filename.lower():
                    return 'Update Operating System packages'
                elif 'monitor' in filename.lower():
                    return 'System monitoring and health checks'
                elif 'ceph' in filename.lower():
                    return 'Ceph cluster management'
                else:
                    return 'Ansible playbook'
        except:
            return 'Ansible playbook'

    def handle_get_playbook(self):
        """Get content of a specific playbook"""
        try:
            filename = self.path.split('/api/playbook/')[-1]
            filepath = os.path.join(os.getcwd(), 'playbooks', filename)

            if os.path.exists(filepath):
                with open(filepath, 'r') as f:
                    content = f.read()

                playbook_data = {
                    'name': filename,
                    'content': content,
                    'description': self.get_playbook_description(filepath)
                }

                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps(playbook_data).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    self.log_message("Client disconnected during get playbook response")
                    return
            else:
                self.send_response(404)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps({'status': 'error', 'message': 'Playbook not found'}).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    self.log_message("Client disconnected during playbook not found response")
                    return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during get playbook error response")
                return

    def handle_list_playbooks(self):
        """List all playbooks in the playbooks directory"""
        try:
            playbooks_dir = os.path.join(os.getcwd(), 'playbooks')
            playbooks = []

            if os.path.exists(playbooks_dir):
                for file in os.listdir(playbooks_dir):
                    if file.endswith('.yml'):
                        filepath = os.path.join(playbooks_dir, file)
                        # Get file stats
                        stat = os.stat(filepath)
                        playbooks.append({
                            'name': file,
                            'path': f'playbooks/{file}',
                            'size': stat.st_size,
                            'modified': stat.st_mtime,
                            'description': self.get_playbook_description(filepath)
                        })

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'playbooks': playbooks}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during list playbooks response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during list playbooks error response")
                return

    def handle_save_playbook(self):
        """Save a playbook"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            filename = data.get('filename', '')
            content = data.get('content', '')
            description = data.get('description', '')
            original_file = data.get('originalFile')

            if not filename or not content:
                self.send_response(400)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps({'status': 'error', 'message': 'Filename and content are required'}).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    self.log_message("Client disconnected during save playbook validation response")
                    return
                return

            # Ensure playbooks directory exists
            playbooks_dir = os.path.join(os.getcwd(), 'playbooks')
            os.makedirs(playbooks_dir, exist_ok=True)

            filepath = os.path.join(playbooks_dir, filename)

            # If this is a rename operation, delete the original file
            if original_file and original_file != filename:
                original_path = os.path.join(playbooks_dir, original_file)
                if os.path.exists(original_path):
                    os.remove(original_path)

            # Save the new content
            with open(filepath, 'w') as f:
                f.write(content)

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'success', 'message': 'Playbook saved successfully'}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during save playbook success response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during save playbook error response")
                return

    def handle_delete_playbook(self):
        """Delete a playbook"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            filename = data.get('filename', '')
            filepath = os.path.join(os.getcwd(), 'playbooks', filename)

            if os.path.exists(filepath):
                os.remove(filepath)
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps({'status': 'success', 'message': 'Playbook deleted successfully'}).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    self.log_message("Client disconnected during delete playbook success response")
                    return
            else:
                self.send_response(404)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps({'status': 'error', 'message': 'Playbook not found'}).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    self.log_message("Client disconnected during delete playbook not found response")
                    return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during delete playbook error response")
                return

    def handle_duplicate_playbook(self):
        """Duplicate a playbook"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            original_file = data.get('originalFile', '')
            new_file = data.get('newFile', '')

            original_path = os.path.join(os.getcwd(), 'playbooks', original_file)
            new_path = os.path.join(os.getcwd(), 'playbooks', new_file)

            if os.path.exists(original_path):
                import shutil
                shutil.copy2(original_path, new_path)
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps({'status': 'success', 'message': 'Playbook duplicated successfully'}).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    self.log_message("Client disconnected during duplicate playbook success response")
                    return
            else:
                self.send_response(404)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps({'status': 'error', 'message': 'Original playbook not found'}).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    self.log_message("Client disconnected during duplicate playbook not found response")
                    return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during duplicate playbook error response")
                return

    def handle_validate_playbook(self):
        """Validate playbook syntax"""
        try:
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            data = json.loads(post_data.decode('utf-8'))

            content = data.get('content', '')

            # Create temporary file for validation
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
                f.write(content)
                temp_file = f.name

            try:
                # Run ansible-playbook --syntax-check
                result = subprocess.run(
                    ['ansible-playbook', '--syntax-check', temp_file],
                    capture_output=True,
                    text=True,
                    cwd=os.getcwd()
                )

                # Clean up temp file
                os.unlink(temp_file)

                if result.returncode == 0:
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    try:
                        self.wfile.write(json.dumps({'valid': True, 'message': 'Syntax is valid'}).encode('utf-8'))
                    except (BrokenPipeError, ConnectionResetError):
                        self.log_message("Client disconnected during validate playbook success response")
                        return
                else:
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.send_header('Access-Control-Allow-Origin', '*')
                    self.end_headers()
                    try:
                        self.wfile.write(json.dumps({'valid': False, 'error': result.stderr}).encode('utf-8'))
                    except (BrokenPipeError, ConnectionResetError):
                        self.log_message("Client disconnected during validate playbook error response")
                        return

            except FileNotFoundError:
                os.unlink(temp_file)
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps({'valid': False, 'error': 'ansible-playbook command not found'}).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    self.log_message("Client disconnected during validate playbook ansible not found response")
                    return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during validate playbook error response")
                return

    def handle_list_playbooks(self):
        """List all playbooks (fallback method)"""
        try:
            playbooks_dir = os.path.join(os.getcwd(), 'playbooks')
            playbooks = []

            if os.path.exists(playbooks_dir):
                for file in os.listdir(playbooks_dir):
                    if file.endswith('.yml'):
                        playbooks.append({
                            'name': file,
                            'description': self.get_playbook_description(os.path.join(playbooks_dir, file)),
                            'path': f'playbooks/{file}'
                        })

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'playbooks': playbooks}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during list playbooks response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during list playbooks error response")
                return

    def handle_list_jinja_templates(self):
        """List all Jinja2 templates"""
        try:
            playbooks_dir = os.path.join(os.getcwd(), 'playbooks')
            templates = []

            if os.path.exists(playbooks_dir):
                for file in os.listdir(playbooks_dir):
                    if file.endswith('.j2'):
                        filepath = os.path.join(playbooks_dir, file)
                        # Get file stats
                        stat = os.stat(filepath)
                        templates.append({
                            'name': file,
                            'path': f'playbooks/{file}',
                            'size': stat.st_size,
                            'modified': stat.st_mtime,
                            'description': self.get_template_description(file)
                        })

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps(templates).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during list jinja templates response")
                return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during list jinja templates error response")
                return

    def get_template_description(self, filename):
        """Get description for Jinja2 template"""
        descriptions = {
            'health_report.j2': 'System health report template with hardware and system information',
            'security_report.j2': 'Security audit report template for system security checks'
        }
        return descriptions.get(filename, 'Jinja2 template file')

    def handle_get_jinja_template(self):
        """Get content of a specific Jinja2 template"""
        try:
            filename = self.path.split('/api/jinja-template/')[-1]
            filepath = os.path.join(os.getcwd(), 'playbooks', filename)

            if os.path.exists(filepath) and filename.endswith('.j2'):
                with open(filepath, 'r') as f:
                    content = f.read()

                template_data = {
                    'name': filename,
                    'content': content,
                    'description': self.get_template_description(filename)
                }

                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps(template_data).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    self.log_message("Client disconnected during get jinja template response")
                    return
            else:
                self.send_response(404)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                try:
                    self.wfile.write(json.dumps({'status': 'error', 'message': 'Template not found'}).encode('utf-8'))
                except (BrokenPipeError, ConnectionResetError):
                    self.log_message("Client disconnected during jinja template not found response")
                    return

        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            try:
                self.wfile.write(json.dumps({'status': 'error', 'message': str(e)}).encode('utf-8'))
            except (BrokenPipeError, ConnectionResetError):
                self.log_message("Client disconnected during get jinja template error response")
                return


class CustomTCPServer(socketserver.TCPServer):
    allow_reuse_address = True

def run_server():
    # Load existing execution history from file
    load_execution_history()
    
    # Change to the script directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)
    
    port = 8000  # Contoh port
    try:
        with CustomTCPServer(("0.0.0.0", port), CustomHTTPRequestHandler) as httpd:
            print(f"Serving at port {port}")
            httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 Server stopped.")
    except Exception as e:
        print(f"❌ Server error: {e}")

if __name__ == "__main__":
    run_server()
