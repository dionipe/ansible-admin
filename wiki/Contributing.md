# Contributing Guide

Welcome! We appreciate your interest in contributing to Ansible Admin. This guide will help you get started.

## Ways to Contribute

### Code Contributions
- **Bug fixes**: Fix issues and improve stability
- **New features**: Add functionality and enhancements
- **Documentation**: Improve docs and examples
- **Tests**: Add test cases and improve coverage

### Non-Code Contributions
- **Bug reports**: Report issues with detailed information
- **Feature requests**: Suggest new functionality
- **Documentation**: Write guides, tutorials, and examples
- **Testing**: Test releases and provide feedback
- **Translation**: Help translate the interface

## Development Setup

### Prerequisites

- Python 3.8+
- Ansible 2.9+
- Git
- Modern web browser

### Local Development

1. **Fork and clone**:
   ```bash
   git clone https://github.com/your-username/ansible-admin.git
   cd ansible-admin
   ```

2. **Create virtual environment**:
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ansible-galaxy collection install -r requirements.yml
   ```

4. **Install development dependencies**:
   ```bash
   pip install -r requirements-dev.txt
   ```

5. **Run tests**:
   ```bash
   python -m pytest
   ```

6. **Start development server**:
   ```bash
   python server.py --debug --reload
   ```

### Project Structure

```
ansible-admin/
├── server.py              # Main HTTP server
├── ansible.cfg           # Ansible configuration
├── requirements.txt      # Python dependencies
├── requirements-dev.txt  # Development dependencies
├── pytest.ini           # Test configuration
├── docs/                # Documentation
├── tests/               # Test files
├── static/              # Static assets (CSS, JS, images)
├── templates/           # Jinja2 templates
├── playbooks/           # Example playbooks
└── *.html              # Web interface files
```

## Development Workflow

### 1. Choose an Issue

- Check [GitHub Issues](https://github.com/dionipe/ansible-admin/issues) for open tasks
- Look for issues labeled `good first issue` or `help wanted`
- Comment on the issue to indicate you're working on it

### 2. Create a Branch

```bash
# Create and switch to new branch
git checkout -b feature/your-feature-name

# Or for bug fixes
git checkout -b fix/issue-number-description
```

### 3. Make Changes

- Follow the existing code style
- Write clear, concise commit messages
- Add tests for new functionality
- Update documentation as needed

### 4. Test Your Changes

```bash
# Run all tests
python -m pytest

# Run specific test file
python -m pytest tests/test_server.py

# Run with coverage
python -m pytest --cov=.

# Test manually
python server.py
# Open browser to http://localhost:8000
```

### 5. Commit Changes

```bash
# Stage your changes
git add .

# Commit with descriptive message
git commit -m "Add feature: brief description

- What was changed
- Why it was changed
- Any breaking changes
"

# For multiple commits, use rebase to clean up
git rebase -i HEAD~n
```

### 6. Push and Create Pull Request

```bash
# Push your branch
git push origin feature/your-feature-name

# Create pull request on GitHub
# - Go to your fork on GitHub
# - Click "Compare & pull request"
# - Fill out the pull request template
# - Link to any related issues
```

## Coding Standards

### Python Code Style

We follow PEP 8 with some modifications:

```python
# Good: Clear variable names
def get_playbook_execution_status(execution_id):
    """Get the status of a playbook execution."""
    pass

# Bad: Unclear abbreviations
def get_pb_exec_stat(eid):
    pass
```

### Key Guidelines

1. **Use type hints**:
   ```python
   def execute_playbook(playbook_path: str, inventory: str) -> dict:
       pass
   ```

2. **Write docstrings**:
   ```python
   def execute_playbook(playbook_path: str, inventory: str) -> dict:
       """Execute an Ansible playbook.

       Args:
           playbook_path: Path to the playbook file
           inventory: Inventory to use for execution

       Returns:
           Dictionary containing execution results

       Raises:
           ExecutionError: If playbook execution fails
       """
   ```

3. **Handle errors gracefully**:
   ```python
   try:
       result = execute_playbook(playbook, inventory)
   except ExecutionError as e:
       logger.error(f"Playbook execution failed: {e}")
       return {"success": False, "error": str(e)}
   except Exception as e:
       logger.exception("Unexpected error during playbook execution")
       return {"success": False, "error": "Internal server error"}
   ```

4. **Use logging**:
   ```python
   import logging

   logger = logging.getLogger(__name__)

   def some_function():
       logger.debug("Starting function execution")
       logger.info("Processing data")
       logger.warning("This is a warning")
       logger.error("This is an error")
       logger.critical("This is critical")
   ```

### HTML/CSS/JavaScript Standards

1. **Use semantic HTML**:
   ```html
   <!-- Good -->
   <nav class="navbar">
     <ul class="nav-list">
       <li><a href="/dashboard">Dashboard</a></li>
     </ul>
   </nav>

   <!-- Bad -->
   <div class="navbar">
     <div class="nav-list">
       <div><a href="/dashboard">Dashboard</a></div>
     </div>
   </div>
   ```

2. **Follow BEM CSS methodology**:
   ```css
   /* Good */
   .button {}
   .button--primary {}
   .button__icon {}

   /* Bad */
   .btnPrimary {}
   .btn-primary-icon {}
   ```

3. **Use modern JavaScript**:
   ```javascript
   // Good: Async/await
   async function loadPlaybooks() {
     try {
       const response = await fetch('/api/playbooks');
       const data = await response.json();
       return data;
     } catch (error) {
       console.error('Failed to load playbooks:', error);
       throw error;
     }
   }

   // Bad: Callbacks
   function loadPlaybooks(callback) {
     fetch('/api/playbooks')
       .then(response => response.json())
       .then(data => callback(null, data))
       .catch(error => callback(error));
   }
   ```

## Testing

### Unit Tests

```python
# tests/test_server.py
import pytest
from server import app

class TestServer:
    def test_home_page(self):
        with app.test_client() as client:
            response = client.get('/')
            assert response.status_code == 200
            assert b'Ansible Admin' in response.data

    def test_api_list_playbooks(self):
        with app.test_client() as client:
            response = client.get('/api/list-playbooks')
            assert response.status_code == 200
            data = response.get_json()
            assert 'success' in data
            assert 'data' in data
```

### Integration Tests

```python
# tests/test_integration.py
import pytest
import tempfile
import os

class TestIntegration:
    def test_full_playbook_execution(self, client):
        # Create temporary playbook
        playbook_content = """
        ---
        - hosts: localhost
          tasks:
            - name: Test task
              debug:
                msg: "Hello World"
        """

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            f.write(playbook_content)
            playbook_path = f.name

        try:
            # Upload playbook
            response = client.post('/api/save-playbook',
                                 json={'name': 'test.yml', 'content': playbook_content})
            assert response.status_code == 200

            # Execute playbook
            response = client.post('/execute-playbook',
                                 json={'playbook': 'test.yml', 'inventory': 'localhost'})
            assert response.status_code == 200

            data = response.get_json()
            assert data['success'] is True
            assert 'execution_id' in data['data']

        finally:
            os.unlink(playbook_path)
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_server.py

# Run tests matching pattern
pytest -k "test_playbook"

# Run tests in verbose mode
pytest -v

# Run tests and stop on first failure
pytest -x
```

## Documentation

### Writing Documentation

1. **Use clear headings**:
   ```markdown
   # Main Title

   ## Section

   ### Subsection

   #### Sub-subsection
   ```

2. **Include code examples**:
   ```python
   # Good example with comments
   def example_function(param):
       """Example function with documentation."""
       return param * 2
   ```

3. **Use tables for structured data**:
   | Feature | Status | Notes |
   |---------|--------|-------|
   | Basic execution | ✅ Complete | Fully functional |
   | Advanced templates | 🚧 In progress | Partial implementation |

4. **Add cross-references**:
   ```markdown
   See [[Installation Guide|Installation]] for setup instructions.
   ```

### Documentation Structure

```
docs/
├── user-guide/
│   ├── getting-started.md
│   ├── dashboard.md
│   └── playbooks.md
├── api/
│   ├── reference.md
│   └── examples.md
├── developer/
│   ├── setup.md
│   ├── testing.md
│   └── deployment.md
└── README.md
```

## Pull Request Process

### Before Submitting

1. **Update documentation** for any new features
2. **Add tests** for new functionality
3. **Ensure all tests pass**:
   ```bash
   pytest
   ```
4. **Check code style**:
   ```bash
   flake8 .
   black --check .
   ```
5. **Update CHANGELOG.md** if needed

### Pull Request Template

```markdown
## Description
Brief description of the changes made.

## Type of Change
- [ ] Bug fix (non-breaking change)
- [ ] New feature (non-breaking change)
- [ ] Breaking change
- [ ] Documentation update
- [ ] Refactoring

## Testing
- [ ] Unit tests added/updated
- [ ] Integration tests added/updated
- [ ] Manual testing completed
- [ ] All tests pass

## Screenshots (if applicable)
Add screenshots of UI changes.

## Checklist
- [ ] Code follows project style guidelines
- [ ] Documentation updated
- [ ] Tests added for new functionality
- [ ] CHANGELOG.md updated
- [ ] Commit messages are clear and descriptive

## Related Issues
Closes #123
```

### Review Process

1. **Automated checks** run first (tests, linting)
2. **Code review** by maintainers
3. **Feedback** and requested changes
4. **Approval** and merge

## Issue Reporting

### Bug Reports

When reporting bugs, please include:

1. **Clear title** describing the issue
2. **Steps to reproduce**:
   ```markdown
   1. Go to '...'
   2. Click on '...'
   3. See error
   ```
3. **Expected behavior**: What should happen
4. **Actual behavior**: What actually happens
5. **Environment**:
   - OS: [e.g., Ubuntu 20.04]
   - Browser: [e.g., Chrome 91]
   - Python version: [e.g., 3.9]
   - Ansible version: [e.g., 2.12]
6. **Screenshots**: If applicable
7. **Additional context**: Any other relevant information

### Feature Requests

For feature requests, please include:

1. **Clear description** of the proposed feature
2. **Use case**: Why is this feature needed?
3. **Proposed solution**: How should it work?
4. **Alternatives considered**: Other approaches?
5. **Additional context**: Screenshots, mockups, etc.

## Community Guidelines

### Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Help newcomers learn and contribute
- Maintain professional communication

### Getting Help

- **Documentation**: Check the wiki first
- **Issues**: Search existing issues before creating new ones
- **Discussions**: Use GitHub Discussions for questions
- **Discord/Slack**: Join our community chat (if available)

## Recognition

Contributors are recognized in several ways:

- **Contributors file**: Listed in CONTRIBUTORS.md
- **Changelog**: Mentioned in release notes
- **GitHub recognition**: GitHub's contributor insights
- **Special mentions**: Featured in release announcements

## License

By contributing to this project, you agree that your contributions will be licensed under the same license as the project (MIT License).

## Questions?

If you have questions about contributing:

- Check the [[FAQ|FAQ]]
- Ask in [GitHub Discussions](https://github.com/dionipe/ansible-admin/discussions)
- Contact the maintainers

Thank you for contributing to Ansible Admin! 🎉</content>
<parameter name="filePath">/home/dionipe/ansible-admin/wiki/Contributing.md
