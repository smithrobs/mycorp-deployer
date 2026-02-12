# CAUTION

This is fully experimental despite any other indications or notes. The majority of this was vibe-coded as a proof-of-concept. I have tested the logic paths for Pulumi Cloud usage. The concepts and usages of Pulumi Automation API here are correct and may be used as a starting point to something more/better.

# MyCorp Solution Deployer

A production-ready infrastructure deployment tool built with [Pulumi's Automation API](https://www.pulumi.com/docs/using-pulumi/automation-api/). This tool demonstrates best practices for infrastructure-as-code deployment with support for multiple state backends and persistent configuration.

## 📋 Table of Contents

- [What It Does](#what-it-does)
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Backend Options](#backend-options)
- [Usage Examples](#usage-examples)
- [Command Reference](#command-reference)
- [Troubleshooting](#troubleshooting)
- [Architecture](#architecture)

## 🎯 What It Does

This deployer creates and manages an **AWS S3 static website** with the following infrastructure:

1. **S3 Bucket** - Configured for static website hosting
2. **HTML Content** - A simple "Hello World" index.html page
3. **Public Access Configuration** - Properly configured bucket policies for public web access
4. **Bucket Policy** - Allows public read access to website content

The deployed website is immediately accessible via the S3 website endpoint (e.g., `http://bucket-name.s3-website-us-east-1.amazonaws.com`).

## ✨ Features

- **🔄 Persistent Configuration** - Saves your preferences (backend, org, stack) for future runs
- **🌐 Multi-Backend Support** - Works with Pulumi Cloud or local filesystem state
- **🔌 Extensible Design** - Easy to add new backends (S3, Azure Blob, GCS)
- **🏗️ Modular Architecture** - Clean separation of concerns across modules
- **🔐 Secrets Management** - Supports encrypted secrets via Pulumi Cloud or passphrase
- **🎨 Interactive CLI** - User-friendly prompts for first-time setup
- **♻️ Idempotent Operations** - Safe to run multiple times
- **🗑️ Easy Cleanup** - Single command to destroy all infrastructure

## 📦 Prerequisites

Before using this deployer, ensure you have:

### Required

1. **Python 3.7+** - [Download Python](https://www.python.org/downloads/)
2. **Pulumi CLI v3.0.0+** - [Install Pulumi](https://www.pulumi.com/docs/get-started/install/)
3. **AWS Credentials** - Configured via AWS CLI or environment variables

### For Pulumi Cloud Backend

4. **Pulumi Cloud Account** - [Sign up free](https://app.pulumi.com/signup)
5. **Pulumi Login** - Run `pulumi login` before first use

### For Local Backend

4. **Passphrase Environment Variable** - Set `PULUMI_CONFIG_PASSPHRASE`

### AWS Credentials Setup

```bash
# Option 1: AWS CLI (recommended)
aws configure

# Option 2: Environment variables
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_REGION="us-east-1"
```

## 🚀 Installation

1. **Clone or download this repository**

2. **Create a virtual environment**
   ```bash
   python3 -m venv venv
   ```

3. **Activate the virtual environment**
   ```bash
   # macOS/Linux
   source venv/bin/activate

   # Windows
   venv\Scripts\activate
   ```

4. **Install dependencies**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

## 🎬 Quick Start

### First Run (Pulumi Cloud)

```bash
# Ensure you're logged into Pulumi Cloud
pulumi login

# Run the deployer
python main.py
```

You'll be prompted for:
- **Use Pulumi Cloud?** - Enter `Y` (default)
- **Organization** - Your Pulumi org name (default: `mycorp-default`)
- **Stack name** - Your stack identifier (default: `dev`)

The program will:
1. ✓ Verify your Pulumi Cloud login
2. ✓ Create/select the stack
3. ✓ Install AWS plugin
4. ✓ Deploy infrastructure
5. ✓ Save configuration to `.mycorp-config.json`
6. ✓ Display the website URL

### First Run (Local Backend)

```bash
# Set passphrase for encrypting secrets
export PULUMI_CONFIG_PASSPHRASE="your-secure-passphrase"

# Run the deployer
python main.py
```

When prompted:
- **Use Pulumi Cloud?** - Enter `N`
- **Organization** - Enter your org name
- **Stack name** - Enter your stack name

### Subsequent Runs

After the first successful run, configuration is saved:

```bash
python main.py
```

The program will:
- ✓ Load saved configuration
- ✓ Use saved backend preference
- ✓ Deploy/update infrastructure

## ⚙️ Configuration

Configuration is stored in `.mycorp-config.json`:

```json
{
  "use_pulumi_cloud": "Y",
  "org_name": "mycorp-default",
  "stack_name": "dev"
}
```

**To reset configuration**: Delete `.mycorp-config.json` and run the program again.

**To change backends**: Delete `.mycorp-config.json` and choose a different backend on next run.

## 🗄️ Backend Options

### 1. Pulumi Cloud (Recommended for Teams)

**Advantages**:
- ✓ Managed state storage
- ✓ Team collaboration
- ✓ ESC (Environments, Secrets, Configuration)
- ✓ Policy enforcement
- ✓ Audit logs
- ✓ RBAC

**Setup**:
```bash
pulumi login
python main.py
# Choose "Y" when prompted for Pulumi Cloud
```

**Requirements**:
- Pulumi Cloud account
- Internet connection

### 2. Local File Backend (Best for Development)

**Advantages**:
- ✓ No external dependencies
- ✓ Works offline
- ✓ Fast for single-user scenarios
- ✓ Full control over state files

**Setup**:
```bash
export PULUMI_CONFIG_PASSPHRASE="your-secure-passphrase"
python main.py
# Choose "N" when prompted for Pulumi Cloud
```

**Requirements**:
- `PULUMI_CONFIG_PASSPHRASE` environment variable
- Local disk space (~1MB per stack)

**State Location**: `~/.pulumi/`

### 3. S3 Backend (Future)

The architecture supports S3 backends. See [CONTRIBUTING.md](CONTRIBUTING.md) for implementation guide.

## 📚 Usage Examples

### Deploy Infrastructure

```bash
# First time (interactive prompts)
python main.py

# Subsequent runs (uses saved config)
python main.py
```

**Output**:
```
MyCorp Solution Deployer
========================
Using saved configuration:
  Pulumi Cloud: Y
  Organization: mycorp-default
  Stack: dev

✓ Logged into Pulumi Cloud as: your-username
  Backend URL: https://api.pulumi.com

...

update summary:
{
    "create": 4
}
website url: s3-website-bucket-abc123.s3-website-us-east-1.amazonaws.com

Configuration saved to .mycorp-config.json
```

### Update Infrastructure

Modify `infrastructure.py` and run:

```bash
python main.py
```

Pulumi will automatically detect changes and update only affected resources.

### Destroy Infrastructure

```bash
python main.py destroy
```

This will:
1. Refresh state
2. Destroy all resources (S3 bucket, objects, policies)
3. Preserve stack history (unless you run `pulumi stack rm`)

### Switch Backends

```bash
# 1. Delete saved configuration
rm .mycorp-config.json

# 2. Run program and choose different backend
python main.py
```

## 🔧 Command Reference

### Main Commands

| Command | Description |
|---------|-------------|
| `python main.py` | Deploy/update infrastructure |
| `python main.py destroy` | Destroy all infrastructure |

### Environment Variables

| Variable | Purpose | Required For |
|----------|---------|--------------|
| `PULUMI_CONFIG_PASSPHRASE` | Encrypt secrets | Local backend |
| `AWS_ACCESS_KEY_ID` | AWS authentication | All backends |
| `AWS_SECRET_ACCESS_KEY` | AWS authentication | All backends |
| `AWS_REGION` | Default AWS region | Optional |

### Configuration Files

| File | Purpose |
|------|---------|
| `.mycorp-config.json` | Saved user preferences |
| `~/.pulumi/credentials.json` | Pulumi login tokens |
| `~/.pulumi/stacks/` | Local backend state files |

## 🔍 Troubleshooting

### Error: "Not logged into Pulumi Cloud"

**Solution**:
```bash
pulumi login
```

### Error: "PULUMI_CONFIG_PASSPHRASE not set"

**Solution**:
```bash
export PULUMI_CONFIG_PASSPHRASE="your-passphrase"
```

### Error: "Could not add ESC environment"

**Cause**: ESC environment `cloud-access/aws-access` doesn't exist in your org.

**Solution**: Either:
1. Create the ESC environment in Pulumi Cloud, or
2. The program will continue without it (using local AWS credentials)

### Error: "No valid credential providers found"

**Cause**: AWS credentials not configured.

**Solution**:
```bash
aws configure
# OR
export AWS_ACCESS_KEY_ID="..."
export AWS_SECRET_ACCESS_KEY="..."
```

### Website Returns 403 Forbidden

**Cause**: Bucket policy not yet applied or S3 propagation delay.

**Solution**: Wait 1-2 minutes for AWS to propagate the bucket policy.

### Stack Already Exists

**Cause**: Stack was previously created but config was deleted.

**Solution**: Use the existing stack or delete it:
```bash
pulumi stack rm <org>/<project>/<stack> --force
```

## 🏛️ Architecture

### Module Structure

```
mycorp-deployer/
├── main.py              # Entry point & orchestration
├── config.py            # Configuration persistence
├── backend.py           # Backend setup & verification
├── infrastructure.py    # Pulumi resource definitions
├── requirements.txt     # Python dependencies
├── README.md           # This file
└── CONTRIBUTING.md     # Developer documentation
```

### How It Works

1. **Configuration Loading** (`config.py`)
   - Checks for `.mycorp-config.json`
   - Prompts user if not found
   - Saves after successful deployment

2. **Backend Setup** (`backend.py`)
   - Verifies login status via `who_am_i()`
   - Switches to appropriate backend
   - Configures secrets provider

3. **Stack Management** (`main.py`)
   - Creates/selects Pulumi stack
   - Installs required plugins
   - Configures region and ESC environments

4. **Infrastructure Deployment** (`infrastructure.py`)
   - Defines S3 resources
   - Applies configuration
   - Exports website URL

5. **State Management**
   - Pulumi Cloud: Stores in managed backend
   - Local: Stores in `~/.pulumi/stacks/`

### Extension Points

The codebase is designed for easy extension:

- **Add new backends**: Extend `BackendConfig` in `backend.py`
- **Add new infrastructure**: Create functions in `infrastructure.py`
- **Add new configuration**: Update `config.py` schema
- **Add validation**: Enhance `backend.py` verification functions

See [CONTRIBUTING.md](CONTRIBUTING.md) for detailed development guide.

## 📄 License

This project is provided as-is for demonstration and educational purposes.

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for development setup, architecture details, and contribution guidelines.

## 📞 Support

- **Pulumi Documentation**: https://www.pulumi.com/docs/
- **Pulumi Community**: https://pulumi-community.slack.com/
- **AWS S3 Documentation**: https://docs.aws.amazon.com/s3/

---

**Built with ❤️ using [Pulumi](https://www.pulumi.com)**
