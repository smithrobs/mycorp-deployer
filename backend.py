"""
Backend Management
==================

Handles Pulumi backend configuration and verification for:
- Pulumi Cloud (managed service)
- Local File (filesystem storage)
- S3 (future implementation)
"""

import os
from pulumi import automation as auto


class BackendConfig:
    """Configuration for different Pulumi backends."""

    PULUMI_CLOUD = "pulumi_cloud"
    LOCAL_FILE = "local_file"
    S3 = "s3"  # For future implementation

    @staticmethod
    def get_backend_url(backend_type, **kwargs):
        """Get the backend URL for a given backend type."""
        if backend_type == BackendConfig.PULUMI_CLOUD:
            return "https://api.pulumi.com"
        elif backend_type == BackendConfig.LOCAL_FILE:
            # Default local backend path
            local_path = kwargs.get('path', '~/.pulumi')
            return f"file://{local_path}"
        elif backend_type == BackendConfig.S3:
            # Future implementation for S3 backend
            bucket = kwargs.get('bucket', 'pulumi-state')
            region = kwargs.get('region', 'us-east-1')
            return f"s3://{bucket}?region={region}"
        else:
            raise ValueError(f"Unknown backend type: {backend_type}")


def check_pulumi_cloud_login():
    """Check if user is logged into Pulumi Cloud."""
    try:
        ws = auto.LocalWorkspace()
        result = ws.who_am_i()

        # Check if the backend URL is Pulumi Cloud
        if result.url and "pulumi.com" in result.url:
            print(f"✓ Logged into Pulumi Cloud as: {result.user}")
            print(f"  Backend URL: {result.url}")
            return True
        else:
            print(f"✗ Not logged into Pulumi Cloud")
            print(f"  Current backend: {result.url}")
            print(f"  User: {result.user}")
            return False
    except Exception as e:
        print(f"✗ Unable to verify Pulumi Cloud login: {e}")
        print("  Please run: pulumi login")
        return False


def check_and_setup_local_backend():
    """Check if local file backend is configured and set it up if needed."""
    try:
        ws = auto.LocalWorkspace()
        result = ws.who_am_i()

        # Check if already using a file:// backend
        if result.url and result.url.startswith("file://"):
            print(f"✓ Using local file backend")
            print(f"  Backend URL: {result.url}")
            print(f"  User: {result.user}")
            return True, result.url
        else:
            # Need to switch to local backend
            print(f"Current backend: {result.url}")
            print("Setting up local file backend...")

            # Login to local backend
            backend_url = BackendConfig.get_backend_url(BackendConfig.LOCAL_FILE)
            ws.login(backend_url)

            # Verify the switch
            result = ws.who_am_i()
            if result.url and result.url.startswith("file://"):
                print(f"✓ Successfully switched to local file backend")
                print(f"  Backend URL: {result.url}")
                return True, result.url
            else:
                print(f"✗ Failed to switch to local backend")
                return False, None

    except Exception as e:
        # If who_am_i fails, try to login to local backend
        print(f"Setting up local file backend...")
        try:
            ws = auto.LocalWorkspace()
            backend_url = BackendConfig.get_backend_url(BackendConfig.LOCAL_FILE)
            ws.login(backend_url)

            result = ws.who_am_i()
            print(f"✓ Successfully configured local file backend")
            print(f"  Backend URL: {result.url}")
            return True, result.url
        except Exception as login_error:
            print(f"✗ Failed to setup local backend: {login_error}")
            return False, None


def setup_backend(use_pulumi_cloud):
    """
    Setup the appropriate backend based on user preference.

    Args:
        use_pulumi_cloud: String indicating if Pulumi Cloud should be used ("Y"/"YES" or other)

    Returns:
        tuple: (success: bool, backend_url: str)
    """
    backend_url = None

    if use_pulumi_cloud.upper() in ["Y", "YES"]:
        print("\nVerifying Pulumi Cloud login...")
        if not check_pulumi_cloud_login():
            print("\nError: Pulumi Cloud was requested but you are not logged in.")
            print("Please run 'pulumi login' and try again.")
            return False, None
        backend_url = BackendConfig.get_backend_url(BackendConfig.PULUMI_CLOUD)
        print()
    else:
        print("\nSetting up local file backend...")
        success, backend_url = check_and_setup_local_backend()
        if not success:
            print("\nError: Failed to setup local file backend.")
            return False, None

        # Check for passphrase environment variable
        if not os.environ.get("PULUMI_CONFIG_PASSPHRASE"):
            print("\nWarning: PULUMI_CONFIG_PASSPHRASE environment variable is not set.")
            print("This is required for encrypting secrets in local backend.")
            print("Set it with: export PULUMI_CONFIG_PASSPHRASE='your-secure-passphrase'")
            print()
        print()

    print(f"Backend: {backend_url}")
    return True, backend_url
