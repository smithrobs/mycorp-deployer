"""
Configuration Management
========================

Handles loading and saving user configuration (backend choice, org, stack name)
to a JSON file for persistence across runs.
"""

import json
import os

# Configuration file path
CONFIG_FILE = ".mycorp-config.json"


def load_config():
    """Load configuration from file if it exists."""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Warning: Could not load config file: {e}")
            return None
    return None


def save_config(use_pulumi_cloud, org_name, stack_name):
    """Save configuration to file."""
    try:
        config = {
            "use_pulumi_cloud": use_pulumi_cloud,
            "org_name": org_name,
            "stack_name": stack_name
        }
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=2)
        print(f"Configuration saved to {CONFIG_FILE}")
    except Exception as e:
        print(f"Warning: Could not save config file: {e}")
