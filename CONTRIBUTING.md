# Contributing to MyCorp Solution Deployer

Thank you for your interest in contributing! This guide provides everything you need to understand the codebase architecture, development workflow, and how to extend the system.

## 📋 Table of Contents

- [Development Setup](#development-setup)
- [Project Architecture](#project-architecture)
- [Code Organization](#code-organization)
- [How It Works](#how-it-works)
- [Adding New Features](#adding-new-features)
- [Testing](#testing)
- [Code Style](#code-style)
- [Deployment Flow](#deployment-flow)
- [Backend System](#backend-system)

## 🛠️ Development Setup

### Prerequisites

- Python 3.7 or higher
- Git
- Pulumi CLI v3.0.0+
- AWS credentials for testing
- A text editor or IDE (VS Code recommended)

### Initial Setup

1. **Fork and clone the repository**
   ```bash
   git clone https://github.com/yourusername/mycorp-deployer.git
   cd mycorp-deployer
   ```

2. **Create a virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # macOS/Linux
   # or
   venv\Scripts\activate  # Windows
   ```

3. **Install dependencies**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Install development dependencies** (optional)
   ```bash
   pip install black pylint pytest
   ```

5. **Set up pre-commit hooks** (optional but recommended)
   ```bash
   # Install pre-commit
   pip install pre-commit

   # Set up git hooks
   pre-commit install
   ```

### Running in Development Mode

```bash
# With local backend (no Pulumi Cloud needed)
export PULUMI_CONFIG_PASSPHRASE="test-passphrase"
python main.py

# Clean up test resources
python main.py destroy
```

`venv/bin/pyinstaller --noconfirm --onefile --copy-metadata pulumi --collect-data pulumi main.py`

## 🏗️ Project Architecture

### High-Level Overview

```
┌─────────────────────────────────────────────────────────┐
│                        main.py                          │
│                   (Orchestration Layer)                 │
│  • Entry point                                          │
│  • Coordinates all modules                              │
│  • Handles CLI arguments                                │
└─────────────────┬───────────────────────────────────────┘
                  │
        ┌─────────┴─────────┬─────────────┬─────────────┐
        │                   │             │             │
        ▼                   ▼             ▼             ▼
  ┌──────────┐      ┌──────────┐   ┌──────────┐  ┌──────────────┐
  │config.py │      │backend.py│   │infra.py  │  │Pulumi Engine │
  │          │      │          │   │          │  │              │
  │• load    │      │• verify  │   │• define  │  │• State mgmt  │
  │• save    │      │• setup   │   │• deploy  │  │• Resource    │
  │          │      │• switch  │   │• export  │  │  tracking    │
  └──────────┘      └──────────┘   └──────────┘  └──────────────┘
```

### Module Breakdown

#### 1. `main.py` - Orchestration Layer

**Purpose**: Entry point that coordinates all operations

**Key Functions**:
- `main()` - Primary orchestration function

**Responsibilities**:
1. Load/prompt for configuration
2. Setup appropriate backend
3. Create/select Pulumi stack
4. Install AWS plugin
5. Configure stack (region, ESC environments)
6. Execute deployment or destruction
7. Save configuration on success

**Flow**:
```python
main()
  ├─> load_config() or prompt user
  ├─> setup_backend(use_pulumi_cloud)
  ├─> create_or_select_stack()
  ├─> install_plugin("aws")
  ├─> configure_stack()
  ├─> stack.refresh()
  ├─> stack.up() or stack.destroy()
  └─> save_config()
```

#### 2. `config.py` - Configuration Management

**Purpose**: Handle persistent user preferences

**Functions**:
- `load_config()` → `dict | None`
  - Reads `.mycorp-config.json`
  - Returns config dict or None if not found
  - Handles JSON parsing errors gracefully

- `save_config(use_pulumi_cloud, org_name, stack_name)` → `None`
  - Writes configuration to JSON file
  - Creates file if it doesn't exist
  - Handles write errors with warnings

**Configuration Schema**:
```json
{
  "use_pulumi_cloud": "Y" | "N",
  "org_name": "string",
  "stack_name": "string"
}
```

**Extension Points**:
- Add new config fields to schema
- Add validation logic
- Support multiple config files
- Add encryption for sensitive values

#### 3. `backend.py` - Backend Management

**Purpose**: Manage Pulumi state backends

**Classes**:

##### `BackendConfig`
Static class that defines backend types and generates URLs.

**Constants**:
```python
PULUMI_CLOUD = "pulumi_cloud"  # Managed SaaS backend
LOCAL_FILE = "local_file"       # Filesystem backend
S3 = "s3"                       # S3 bucket backend (future)
```

**Methods**:
```python
@staticmethod
get_backend_url(backend_type: str, **kwargs) -> str:
    """
    Generate backend URL based on type and parameters.

    Args:
        backend_type: One of PULUMI_CLOUD, LOCAL_FILE, S3
        **kwargs: Backend-specific parameters

    Returns:
        Formatted backend URL

    Examples:
        get_backend_url(PULUMI_CLOUD)
        → "https://api.pulumi.com"

        get_backend_url(LOCAL_FILE, path="~/.pulumi")
        → "file://~/.pulumi"

        get_backend_url(S3, bucket="my-state", region="us-west-2")
        → "s3://my-state?region=us-west-2"
    """
```

**Functions**:

##### `check_pulumi_cloud_login() -> bool`
Verifies user is logged into Pulumi Cloud.

**Implementation**:
```python
def check_pulumi_cloud_login():
    ws = LocalWorkspace()
    result = ws.who_am_i()  # Calls: pulumi whoami --json

    if "pulumi.com" in result.url:
        return True
    return False
```

**Returns**: `True` if logged into Cloud, `False` otherwise

##### `check_and_setup_local_backend() -> tuple[bool, str | None]`
Sets up local file backend.

**Implementation**:
1. Check if already using `file://` backend
2. If not, call `ws.login("file://~/.pulumi")`
3. Verify the switch succeeded
4. Return success status and backend URL

**Returns**: `(success: bool, backend_url: str | None)`

##### `setup_backend(use_pulumi_cloud: str) -> tuple[bool, str | None]`
Main backend setup orchestration.

**Flow**:
```python
if use_pulumi_cloud in ["Y", "YES"]:
    check_pulumi_cloud_login()
    return (True, "https://api.pulumi.com")
else:
    check_and_setup_local_backend()
    warn_if_no_passphrase()
    return (success, backend_url)
```

#### 4. `infrastructure.py` - Resource Definitions

**Purpose**: Define infrastructure as Pulumi code

**Functions**:

##### `create_s3_website() -> None`
Pulumi program that creates S3 static website.

**Resources Created**:
1. **S3 Bucket** (`s3-website-bucket`)
   - Website hosting enabled
   - Index document: `index.html`

2. **Bucket Object** (`index`)
   - Key: `index.html`
   - Content: HTML with "Hello World" message
   - Content-Type: `text/html; charset=utf-8`

3. **Public Access Block** (`exampleBucketPublicAccessBlock`)
   - Allows public ACLs: `False`
   - Enables public bucket policies

4. **Bucket Policy** (`bucket-policy`)
   - Allows public `s3:GetObject` access
   - Applied to all objects in bucket (`/*`)
   - Depends on public access block

**Exports**:
- `website_url`: S3 website endpoint

**Extension Pattern**:
```python
def create_s3_website():
    # Existing resources...

def create_rds_database():
    """New infrastructure pattern"""
    db = rds.Instance(
        "app-database",
        engine="postgres",
        instance_class="db.t3.micro"
    )
    pulumi.export("db_endpoint", db.endpoint)

def create_full_stack():
    """Composite pattern"""
    create_s3_website()
    create_rds_database()
```

## 🔧 How It Works

### Complete Execution Flow

```
1. START: python main.py
   │
   ├─> Load .mycorp-config.json
   │   ├─> Found → Use saved values
   │   └─> Not found → Prompt user
   │
   ├─> Backend Setup
   │   ├─> Pulumi Cloud?
   │   │   ├─> Yes → Verify login via who_am_i()
   │   │   └─> No → Setup local file backend
   │   │
   │   └─> Set backend_url
   │
   ├─> Parse CLI args (check for 'destroy')
   │
   ├─> Stack Operations
   │   ├─> Qualify stack name: org/project/stack
   │   ├─> Create or select stack
   │   └─> Install AWS plugin v7.0.0
   │
   ├─> Stack Configuration
   │   ├─> Add ESC environments (Cloud only)
   │   └─> Set aws:region = us-east-1
   │
   ├─> Stack Refresh (sync state with cloud)
   │
   ├─> Deploy or Destroy?
   │   ├─> Destroy → stack.destroy() → EXIT
   │   └─> Deploy → stack.up()
   │
   ├─> Display Results
   │   ├─> Resource changes summary
   │   └─> Website URL
   │
   └─> Save configuration → .mycorp-config.json
```

### Pulumi Automation API Calls

**Key API calls made by the program**:

```python
# 1. Backend verification
ws = auto.LocalWorkspace()
result = ws.who_am_i()
# → Executes: pulumi whoami --json
# → Returns: {user: "...", url: "..."}

# 2. Backend login (local only)
ws.login("file://~/.pulumi")
# → Executes: pulumi login file://~/.pulumi

# 3. Stack creation/selection
stack = auto.create_or_select_stack(
    stack_name="org/project/stack",
    project_name="inline-s3-project",
    program=create_s3_website,
    opts=auto.LocalWorkspaceOptions(...)
)
# → Creates stack if doesn't exist
# → Selects if already exists

# 4. Plugin installation
stack.workspace.install_plugin("aws", "v7.0.0")
# → Executes: pulumi plugin install resource aws v7.0.0

# 5. ESC environment (Cloud only)
stack.workspace.add_environments(stack_name, "env-name")
# → Links ESC environment to stack

# 6. Stack configuration
stack.set_config("aws:region", auto.ConfigValue(value="us-east-1"))
# → Sets stack config value

# 7. Refresh
stack.refresh(on_output=print)
# → Syncs state with actual cloud resources

# 8. Update
up_res = stack.up(on_output=print)
# → Executes infrastructure program
# → Creates/updates/deletes resources
# → Returns: UpdateResult with summary and outputs

# 9. Destroy
stack.destroy(on_output=print)
# → Deletes all resources
# → Preserves stack history
```

## 🚀 Adding New Features

### Adding a New Backend (e.g., S3)

1. **Update `backend.py`**:

```python
# Add verification function
def check_and_setup_s3_backend(bucket, region="us-east-1"):
    """Setup S3 backend for state storage."""
    try:
        ws = auto.LocalWorkspace()
        backend_url = BackendConfig.get_backend_url(
            BackendConfig.S3,
            bucket=bucket,
            region=region
        )
        ws.login(backend_url)

        result = ws.who_am_i()
        if result.url.startswith("s3://"):
            print(f"✓ Using S3 backend: {result.url}")
            return True, result.url
        return False, None
    except Exception as e:
        print(f"✗ Failed to setup S3 backend: {e}")
        return False, None

# Update setup_backend() function
def setup_backend(use_pulumi_cloud, backend_type="auto"):
    """
    Enhanced version with S3 support.

    Args:
        use_pulumi_cloud: Legacy "Y"/"N" choice
        backend_type: "cloud", "local", "s3", or "auto"
    """
    if backend_type == "s3":
        bucket = os.environ.get("PULUMI_S3_BUCKET", "pulumi-state")
        return check_and_setup_s3_backend(bucket)
    # ... existing logic
```

2. **Update `config.py` schema**:

```python
def save_config(use_pulumi_cloud, org_name, stack_name, backend_type="auto"):
    config = {
        "use_pulumi_cloud": use_pulumi_cloud,
        "org_name": org_name,
        "stack_name": stack_name,
        "backend_type": backend_type  # NEW
    }
    # ... save logic
```

3. **Update `main.py` prompts**:

```python
if not config:
    print("Backend options:")
    print("1. Pulumi Cloud (managed)")
    print("2. Local File (filesystem)")
    print("3. S3 Bucket (requires AWS)")

    choice = input("Choose backend [1]: ") or "1"
    backend_type = {
        "1": "cloud",
        "2": "local",
        "3": "s3"
    }[choice]
```

### Adding New Infrastructure

1. **Create new function in `infrastructure.py`**:

```python
def create_rds_database():
    """Deploy PostgreSQL RDS instance."""
    from pulumi_aws import rds

    db = rds.Instance(
        "app-db",
        engine="postgres",
        engine_version="13.7",
        instance_class="db.t3.micro",
        allocated_storage=20,
        skip_final_snapshot=True
    )

    pulumi.export("db_endpoint", db.endpoint)
    pulumi.export("db_name", db.name)
```

2. **Update `main.py` to use it**:

```python
from infrastructure import create_s3_website, create_rds_database

# Option 1: Replace program
stack = auto.create_or_select_stack(
    program=create_rds_database,  # Changed
    # ...
)

# Option 2: Composite program
def deploy_all():
    create_s3_website()
    create_rds_database()

stack = auto.create_or_select_stack(
    program=deploy_all,
    # ...
)
```

### Adding Configuration Validation

Add to `config.py`:

```python
def validate_config(config):
    """Validate loaded configuration."""
    required_fields = ["use_pulumi_cloud", "org_name", "stack_name"]

    for field in required_fields:
        if field not in config:
            raise ValueError(f"Missing required field: {field}")

    if config["use_pulumi_cloud"] not in ["Y", "N", "YES", "NO"]:
        raise ValueError("Invalid use_pulumi_cloud value")

    if not config["org_name"]:
        raise ValueError("org_name cannot be empty")

    return True

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                config = json.load(f)
                validate_config(config)  # NEW
                return config
        except ValueError as e:
            print(f"Invalid config: {e}")
            return None
    return None
```

## 🧪 Testing

### Manual Testing Checklist

**First Run (Pulumi Cloud)**:
- [ ] Program prompts for configuration
- [ ] Cloud login verification succeeds
- [ ] Stack is created
- [ ] AWS plugin installs
- [ ] ESC environment loads (if exists)
- [ ] Infrastructure deploys successfully
- [ ] Website URL is displayed
- [ ] Config is saved to `.mycorp-config.json`

**Subsequent Run**:
- [ ] Configuration loads from file
- [ ] No prompts appear
- [ ] Deployment succeeds

**Destroy**:
- [ ] `python main.py destroy` removes all resources
- [ ] No orphaned S3 buckets remain

**Local Backend**:
- [ ] Prompting `N` for Cloud switches to local
- [ ] Passphrase warning appears if not set
- [ ] State files appear in `~/.pulumi/`

### Unit Testing (Future)

Example test structure:

```python
# tests/test_config.py
import unittest
from config import load_config, save_config

class TestConfig(unittest.TestCase):
    def test_save_and_load(self):
        save_config("Y", "test-org", "test-stack")
        config = load_config()
        self.assertEqual(config["org_name"], "test-org")

# tests/test_backend.py
from backend import BackendConfig

class TestBackendConfig(unittest.TestCase):
    def test_cloud_url(self):
        url = BackendConfig.get_backend_url(BackendConfig.PULUMI_CLOUD)
        self.assertEqual(url, "https://api.pulumi.com")
```

Run tests:
```bash
python -m pytest tests/
```

## 📝 Code Style

### Python Style Guide

- **Follow PEP 8**: Use `black` for formatting
- **Type hints**: Add for public functions (Python 3.7+)
- **Docstrings**: Use Google-style docstrings

Example:
```python
def setup_backend(use_pulumi_cloud: str) -> tuple[bool, str | None]:
    """
    Setup the appropriate Pulumi backend.

    Args:
        use_pulumi_cloud: "Y"/"YES" for Cloud, anything else for local

    Returns:
        Tuple of (success: bool, backend_url: str | None)

    Raises:
        None - errors are handled internally
    """
    # Implementation
```

### Code Formatting

```bash
# Format code
black *.py

# Lint code
pylint *.py

# Type checking (optional)
mypy *.py --ignore-missing-imports
```

### Commit Messages

Use conventional commits format:

```
feat: Add S3 backend support
fix: Handle missing passphrase gracefully
docs: Update backend configuration guide
refactor: Extract validation logic to separate function
```

## 📦 Deployment Flow

### State Management

**Pulumi Cloud Backend**:
```
State Location: https://api.pulumi.com
Format: Encrypted JSON
Access: Via Pulumi access tokens
Concurrent Access: Locking handled by service
```

**Local File Backend**:
```
State Location: ~/.pulumi/stacks/<org>/<project>/<stack>.json
Format: Encrypted JSON (via PULUMI_CONFIG_PASSPHRASE)
Access: Filesystem permissions
Concurrent Access: File locks (not suitable for teams)
```

### Resource Lifecycle

1. **Preview** (implicit in `stack.up()`):
   - Compares desired state (code) vs actual state
   - Generates execution plan
   - Shows resources to create/update/delete

2. **Update**:
   - Creates new resources
   - Updates modified resources (if possible)
   - Replaces resources requiring replacement
   - Deletes removed resources

3. **Refresh** (explicit `stack.refresh()`):
   - Reads actual cloud state
   - Updates Pulumi state file
   - Does NOT modify infrastructure

## 🔐 Backend System Deep Dive

### Authentication Flow

**Pulumi Cloud**:
```
1. User runs: pulumi login
2. CLI opens browser → Pulumi Cloud
3. User authenticates
4. Token saved to: ~/.pulumi/credentials.json
5. Automation API reads token automatically
```

**Local Backend**:
```
1. User runs: pulumi login file://~/.pulumi
2. No authentication needed
3. State files written to local filesystem
4. Encryption via PULUMI_CONFIG_PASSPHRASE
```

### Backend Selection Logic

```python
# Decision tree
if use_pulumi_cloud == "Y":
    backend = check_pulumi_cloud_login()
    if not backend:
        ERROR: "Please run: pulumi login"
else:
    backend = check_and_setup_local_backend()
    if not os.environ.get("PULUMI_CONFIG_PASSPHRASE"):
        WARNING: "Passphrase not set"
```

## 🤝 Contributing Guidelines

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/my-feature`
3. **Make your changes**
4. **Test thoroughly** using both Cloud and local backends
5. **Format code**: `black *.py`
6. **Commit**: Use conventional commit messages
7. **Push**: `git push origin feature/my-feature`
8. **Open a Pull Request** with clear description

### Pull Request Checklist

- [ ] Code follows PEP 8 style
- [ ] Docstrings added for new functions
- [ ] Manual testing completed
- [ ] README.md updated if needed
- [ ] No sensitive data (keys, tokens) in code
- [ ] Backward compatible with existing config files

## 📞 Questions?

- Open an issue on GitHub
- Check Pulumi documentation: https://www.pulumi.com/docs/
- Join Pulumi Community Slack

---

**Happy Contributing! 🎉**
