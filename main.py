"""
MyCorp Solution Deployer
========================

This program deploys a simple S3 static website using Pulumi's Automation API.

Backend Architecture:
--------------------
The program supports multiple Pulumi state backends through an extensible design:

1. Pulumi Cloud (default when use_pulumi_cloud = "Y"):
   - Managed state storage at https://api.pulumi.com
   - Requires: pulumi login
   - Features: ESC environments, team collaboration, policy enforcement

2. Local File Backend (when use_pulumi_cloud = "N"):
   - State stored locally in ~/.pulumi
   - Requires: PULUMI_CONFIG_PASSPHRASE environment variable
   - Best for: development, testing, single-user scenarios

3. S3 Backend (future implementation):
   - State stored in AWS S3 bucket
   - Can be added via BackendConfig.get_backend_url(BackendConfig.S3, bucket="...", region="...")

Usage:
------
First run: python main.py
  - Prompts for backend choice, org, and stack name
  - Saves configuration to .mycorp-config.json
  - Deploys infrastructure

Subsequent runs: python main.py
  - Loads saved configuration
  - Deploys using saved backend

Destroy: python main.py destroy
  - Tears down all infrastructure
"""

import sys
import json
import os
from pulumi import automation as auto

# Import our modules
from config import load_config, save_config
from backend import setup_backend
from infrastructure import create_s3_website


def main():
    """Main entry point for the deployer."""
    print("MyCorp Solution Deployer")
    print("========================")

    # Try to load saved configuration
    config = load_config()

    if config:
        print("Using saved configuration:")
        use_pulumi_cloud = config.get("use_pulumi_cloud")
        org_name = config.get("org_name")
        stack_name = config.get("stack_name")
        print(f"  Pulumi Cloud: {use_pulumi_cloud}")
        print(f"  Organization: {org_name}")
        print(f"  Stack: {stack_name}")
    else:
        print("No saved configuration found. Please provide the following information:")
        use_pulumi_cloud = input("Would you like to use Pulumi Cloud? [Y/n]") or "Y"
        org_name = input("Which org would you like to use?") or "mycorp-default"
        stack_name = input("What is the stack name you want to work with?") or "dev"

    # Store original values for saving later
    original_use_pulumi_cloud = use_pulumi_cloud
    original_org_name = org_name
    original_stack_name = stack_name

    # Setup backend based on user preference
    success, backend_url = setup_backend(use_pulumi_cloud)
    if not success:
        sys.exit(1)

    # Check if we should destroy instead of deploy
    destroy = False
    args = sys.argv[1:]
    if len(args) > 0:
        if args[0] == "destroy":
            destroy = True

    # Configure stack
    project_name = "mycorp-solution"
    stack_name = auto.fully_qualified_stack_name(org_name, project_name, stack_name)
    print("stack name:", stack_name)

    # Create or select a stack matching the specified name and project.
    # This will set up a workspace with everything necessary to run our inline program
    stack = auto.create_or_select_stack(
        stack_name=stack_name,
        project_name=project_name,
        program=create_s3_website,
        opts=auto.LocalWorkspaceOptions(
            work_dir=os.getcwd(),
            secrets_provider="passphrase" if not use_pulumi_cloud.upper() in ["Y", "YES"] else None
        )
    )

    print("successfully initialized stack")

    # For inline programs, we must manage plugins ourselves
    print("installing plugins...")
    stack.workspace.install_plugin("aws", "v7.0.0")
    print("plugins installed")

    # Set stack configuration specifying the AWS region to deploy
    print("setting up config")

    # Only use ESC environments if using Pulumi Cloud
    if use_pulumi_cloud.upper() in ["Y", "YES"]:
        try:
            # Check if environment is already added
            existing_envs = stack.list_environments()
            # This assumes the following ESC environment provides short-lived access
            # credentials to AWS (see ESC's aws-login function)
            env_name = "cloud-access/aws-access"

            if env_name in existing_envs:
                print(f"  ESC environment already configured: {env_name}")
            else:
                stack.workspace.add_environments(stack_name, env_name)
                print(f"  ESC environment added: {env_name}")
        except Exception as e:
            print(f"  Warning: Could not add ESC environment: {e}")
            print("  Continuing without ESC environment...")

    stack.set_config("aws:region", auto.ConfigValue(value="us-east-1"))
    print("config set")

    print("refreshing stack...")
    stack.refresh(on_output=print)
    print("refresh complete")

    if destroy:
        print("destroying stack...")
        stack.destroy(on_output=print)
        print("stack destroy complete")
        sys.exit()

    print("updating stack...")
    up_res = stack.up(on_output=print)
    print(f"update summary: \n{json.dumps(up_res.summary.resource_changes, indent=4)}")
    print(f"website url: {up_res.outputs['website_url'].value}")

    # Save configuration after successful update
    save_config(original_use_pulumi_cloud, original_org_name, original_stack_name)


if __name__ == "__main__":
    main()
