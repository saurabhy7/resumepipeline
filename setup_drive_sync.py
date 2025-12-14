#!/usr/bin/env python3
"""
Setup script for Google Drive Resume Sync

This script helps you:
1. Set up Google Drive API credentials
2. Configure your resume folder IDs
3. Test the sync functionality
"""

import os
import json
import webbrowser
from src.drive_sync import DriveSyncManager

def main():
    print("🚀 Google Drive Resume Sync Setup")
    print("=" * 50)

    # Check if config exists
    config_path = 'config/drive_sync.json'
    if not os.path.exists(config_path):
        print("❌ Config file not found. Please create config/drive_sync.json first.")
        return

    # Step 1: Check Google Drive API setup
    print("\n📋 Step 1: Google Drive API Credentials")
    if not os.path.exists('credentials.json'):
        print("You need to set up Google Drive API credentials:")
        print("1. Go to https://console.developers.google.com/")
        print("2. Create a new project or select existing")
        print("3. Enable Google Drive API")
        print("4. Create OAuth 2.0 Desktop Application credentials")
        print("5. Download the credentials as 'credentials.json'")
        print("6. Place the file in the project root directory")

        # Try to open the Google Cloud Console
        try:
            webbrowser.open('https://console.developers.google.com/')
            print("Opening Google Cloud Console in your browser...")
        except:
            pass

        input("\nPress Enter after you've downloaded credentials.json...")

    if not os.path.exists('credentials.json'):
        print("❌ credentials.json not found. Please download it first.")
        return

    print("✅ Found credentials.json")

    # Step 2: Authenticate
    print("\n🔐 Step 2: Authentication")
    try:
        sync_manager = DriveSyncManager()
        sync_manager.authenticate()
        print("✅ Successfully authenticated with Google Drive!")
    except Exception as e:
        print(f"❌ Authentication failed: {e}")
        return

    # Step 3: Configure folder IDs
    print("\n📁 Step 3: Configure Resume Folders")

    # Load current config
    with open(config_path, 'r') as f:
        config = json.load(f)

    updated = False
    for folder in config['google_drive']['sync_folders']:
        if 'your_' in folder['folder_id']:
            print(f"\n{folder['name']}:")
            print(f"   Description: {folder['description']}")
            folder_id = input(f"   Enter Google Drive folder ID (leave empty to skip): ").strip()
            if folder_id:
                folder['folder_id'] = folder_id
                updated = True
                print(f"   ✅ Updated folder ID")
            else:
                print(f"   ⏭️ Skipped {folder['name']}")

    if updated:
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        print("\n✅ Configuration saved!")

    # Step 4: Test sync
    print("\n🧪 Step 4: Test Sync")
    try:
        sync_manager.sync_all_folders()
        print("✅ Sync test completed successfully!")
    except Exception as e:
        print(f"❌ Sync test failed: {e}")
        return

    print("\n🎉 Setup complete!")
    print("\nYou can now run:")
    print("  uv run python main.py          # Full pipeline with sync")
    print("  uv run python src/drive_sync.py # Sync only")
    print("  uv run python setup_drive_sync.py # Re-run setup")

if __name__ == "__main__":
    main()
