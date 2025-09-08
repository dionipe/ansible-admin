# API Reference

This document provides comprehensive information about Ansible Admin's REST API endpoints.

## Base URL

```
http://localhost:8000
```

## Authentication

Currently, the API does not require authentication. Authentication may be added in future versions.

## Response Format

All API responses are in JSON format:

```json
{
  "success": true,
  "data": {},
  "message": "Operation completed successfully"
}
```

## Error Responses

Error responses follow this format:

```json
{
  "success": false,
  "error": "Error message",
  "code": "ERROR_CODE"
}
```

## Endpoints

### Playbook Management

#### GET /api/list-playbooks

List all available playbooks.

**Response:**
```json
{
  "success": true,
  "data": {
    "playbooks": [
      {
        "name": "nginx-setup.yml",
        "path": "/app/playbooks/nginx-setup.yml",
        "size": 1024,
        "modified": "2023-09-08T10:30:00Z"
      }
    ]
  }
}
```

#### POST /api/save-playbook

Save a playbook to the server.

**Request Body:**
```json
{
  "name": "my-playbook.yml",
  "content": "---\n- hosts: all\n  tasks:\n    - name: Hello World\n      debug:\n        msg: 'Hello World'"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Playbook saved successfully"
}
```

#### POST /api/delete-playbook

Delete a playbook from the server.

**Request Body:**
```json
{
  "name": "my-playbook.yml"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Playbook deleted successfully"
}
```

### Template Management

#### GET /api/list-jinja-templates

List all available Jinja2 templates.

**Response:**
```json
{
  "success": true,
  "data": {
    "templates": [
      {
        "name": "nginx-config.j2",
        "path": "/app/templates/nginx-config.j2",
        "variables": ["server_name", "port"]
      }
    ]
  }
}
```

#### GET /api/get-jinja-template

Get the content of a specific template.

**Parameters:**
- `name` (string): Template name

**Example:**
```
GET /api/get-jinja-template?name=nginx-config.j2
```

**Response:**
```json
{
  "success": true,
  "data": {
    "name": "nginx-config.j2",
    "content": "server {\n    listen {{ port }};\n    server_name {{ server_name }};\n}",
    "variables": ["server_name", "port"]
  }
}
```

### Execution Management

#### POST /execute-playbook

Execute an Ansible playbook.

**Request Body:**
```json
{
  "playbook": "nginx-setup.yml",
  "inventory": "webservers",
  "extra_vars": {
    "version": "1.20",
    "environment": "production"
  },
  "options": {
    "verbose": 2,
    "check": false,
    "diff": true
  }
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "execution_id": "exec_123456789",
    "status": "running"
  }
}
```

#### GET /execution-stream/{execution_id}

Stream execution output in real-time.

**Parameters:**
- `execution_id` (string): Execution identifier

**Response:** Server-Sent Events stream
```
data: {"type": "output", "data": "TASK [Gathering Facts] *************\n"}

data: {"type": "status", "data": {"status": "running", "progress": 25}}

data: {"type": "complete", "data": {"status": "success", "duration": 45.2}}
```

#### POST /cancel-execution

Cancel a running execution.

**Request Body:**
```json
{
  "execution_id": "exec_123456789"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Execution cancelled successfully"
}
```

### History Management

#### GET /get-execution-history

Get execution history with pagination.

**Parameters:**
- `page` (integer, optional): Page number (default: 1)
- `limit` (integer, optional): Items per page (default: 10)
- `status` (string, optional): Filter by status
- `playbook` (string, optional): Filter by playbook name

**Example:**
```
GET /get-execution-history?page=1&limit=20&status=success
```

**Response:**
```json
{
  "success": true,
  "data": {
    "executions": [
      {
        "id": "exec_123456789",
        "playbook": "nginx-setup.yml",
        "status": "success",
        "start_time": "2023-09-08T10:30:00Z",
        "end_time": "2023-09-08T10:31:15Z",
        "duration": 75,
        "target_hosts": ["web1", "web2"],
        "executed_by": "admin"
      }
    ],
    "pagination": {
      "page": 1,
      "limit": 20,
      "total": 150,
      "pages": 8
    }
  }
}
```

#### GET /execution-details/{execution_id}

Get detailed information about a specific execution.

**Parameters:**
- `execution_id` (string): Execution identifier

**Response:**
```json
{
  "success": true,
  "data": {
    "id": "exec_123456789",
    "playbook": "nginx-setup.yml",
    "inventory": "webservers",
    "extra_vars": {"version": "1.20"},
    "output": "TASK [Gathering Facts] *************\nok: [web1]\nok: [web2]\n...",
    "status": "success",
    "start_time": "2023-09-08T10:30:00Z",
    "end_time": "2023-09-08T10:31:15Z",
    "duration": 75,
    "error_message": null
  }
}
```

### Inventory Management

#### GET /api/list-inventory

List all inventory hosts and groups.

**Response:**
```json
{
  "success": true,
  "data": {
    "groups": [
      {
        "name": "webservers",
        "hosts": ["web1", "web2"],
        "variables": {"http_port": 80}
      }
    ],
    "ungrouped": ["db1"]
  }
}
```

#### POST /api/add-host

Add a new host to inventory.

**Request Body:**
```json
{
  "name": "web3",
  "ip": "192.168.1.13",
  "group": "webservers",
  "variables": {
    "ansible_user": "admin",
    "ansible_ssh_private_key_file": "/home/admin/.ssh/id_rsa"
  }
}
```

#### POST /api/update-host

Update an existing host.

**Request Body:**
```json
{
  "name": "web3",
  "ip": "192.168.1.14",
  "variables": {
    "ansible_user": "ubuntu"
  }
}
```

### System Management

#### GET /api/system-status

Get system status and health information.

**Response:**
```json
{
  "success": true,
  "data": {
    "cpu_usage": 45.2,
    "memory_usage": 67.8,
    "disk_usage": 23.1,
    "uptime": "5 days, 3 hours",
    "load_average": [1.2, 1.1, 1.0]
  }
}
```

#### GET /api/logs

Get application logs.

**Parameters:**
- `lines` (integer, optional): Number of lines to return (default: 100)
- `level` (string, optional): Log level filter

**Example:**
```
GET /api/logs?lines=50&level=ERROR
```

**Response:**
```json
{
  "success": true,
  "data": {
    "logs": [
      {
        "timestamp": "2023-09-08T10:30:00Z",
        "level": "INFO",
        "message": "Playbook execution started"
      }
    ]
  }
}
```

## Rate Limiting

- **General limit**: 100 requests per minute per IP
- **Execution endpoints**: 10 concurrent executions
- **Streaming endpoints**: No limit (but monitored)

## Error Codes

| Code | Description |
|------|-------------|
| `INVALID_REQUEST` | Malformed request data |
| `PLAYBOOK_NOT_FOUND` | Specified playbook doesn't exist |
| `EXECUTION_FAILED` | Playbook execution failed |
| `PERMISSION_DENIED` | Insufficient permissions |
| `RATE_LIMIT_EXCEEDED` | Too many requests |
| `INTERNAL_ERROR` | Server internal error |

## SDK Examples

### Python

```python
import requests

class AnsibleAdminClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url

    def list_playbooks(self):
        response = requests.get(f"{self.base_url}/api/list-playbooks")
        return response.json()

    def execute_playbook(self, playbook, inventory, extra_vars=None):
        data = {
            "playbook": playbook,
            "inventory": inventory,
            "extra_vars": extra_vars or {}
        }
        response = requests.post(f"{self.base_url}/execute-playbook", json=data)
        return response.json()
```

### JavaScript

```javascript
class AnsibleAdminAPI {
    constructor(baseURL = 'http://localhost:8000') {
        this.baseURL = baseURL;
    }

    async listPlaybooks() {
        const response = await fetch(`${this.baseURL}/api/list-playbooks`);
        return await response.json();
    }

    async executePlaybook(playbook, inventory, extraVars = {}) {
        const response = await fetch(`${this.baseURL}/execute-playbook`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                playbook,
                inventory,
                extra_vars: extraVars
            })
        });
        return await response.json();
    }
}
```

### cURL Examples

```bash
# List playbooks
curl -X GET http://localhost:8000/api/list-playbooks

# Execute playbook
curl -X POST http://localhost:8000/execute-playbook \
  -H "Content-Type: application/json" \
  -d '{
    "playbook": "nginx-setup.yml",
    "inventory": "webservers",
    "extra_vars": {"version": "1.20"}
  }'

# Get execution history
curl -X GET "http://localhost:8000/get-execution-history?page=1&limit=10"
```

## Webhooks

Configure webhooks for execution events:

```json
{
  "url": "https://your-app.com/webhook",
  "events": ["execution_started", "execution_completed", "execution_failed"],
  "secret": "your-webhook-secret"
}
```

## Versioning

API versioning follows semantic versioning:
- **v1.0.0**: Initial release
- **v2.0.0**: Current version with enhanced features

## Support

For API support:
- Check the [[Troubleshooting|Troubleshooting]] guide
- Review [GitHub Issues](https://github.com/dionipe/ansible-admin/issues) for similar problems
- Create detailed bug reports with request/response examples</content>
<parameter name="filePath">/home/dionipe/ansible-admin/wiki/API-Reference.md
