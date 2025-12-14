import os
import json
import sqlite3
import requests
from datetime import datetime
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
import io

class DriveSyncManager:
    def __init__(self, config_path='config/drive_sync.json'):
        self.config_path = config_path
        self.config = self.load_config()
        self.db_path = 'db/resumes.db'
        self.creds = None
        self.service = None

    def load_config(self):
        """Load configuration from JSON file"""
        with open(self.config_path, 'r') as f:
            return json.load(f)

    def authenticate(self):
        """Authenticate with Google Drive API"""
        creds = None

        # Check if token file exists
        if os.path.exists(self.config['google_drive']['token_file']):
            creds = Credentials.from_authorized_user_file(
                self.config['google_drive']['token_file'],
                self.config['google_drive']['scopes']
            )

        # If credentials don't exist or are invalid, authenticate
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.config['google_drive']['credentials_file'],
                    self.config['google_drive']['scopes']
                )
                creds = flow.run_local_server(port=0)

            # Save credentials for future use
            with open(self.config['google_drive']['token_file'], 'w') as token:
                token.write(creds.to_json())

        self.creds = creds
        self.service = build('drive', 'v3', credentials=creds)

    def get_drive_files_in_folder(self, folder_id):
        """Get list of files in a Google Drive folder"""
        if not self.service:
            self.authenticate()

        query = f"'{folder_id}' in parents and (mimeType='application/pdf' or mimeType='application/vnd.openxmlformats-officedocument.wordprocessingml.document')"
        results = self.service.files().list(
            q=query,
            pageSize=1000,
            fields="nextPageToken, files(id, name, size, modifiedTime, webViewLink)"
        ).execute()

        return results.get('files', [])

    def is_file_synced(self, drive_id):
        """Check if file has already been synced"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("SELECT id FROM drive_files WHERE drive_id = ?", (drive_id,))
        result = c.fetchone()
        conn.close()
        return result is not None

    def save_file_to_db(self, file_info, folder_name):
        """Save file metadata to database"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()

        # Generate local filename (avoid duplicates)
        base_name = file_info['name']
        counter = 1
        local_filename = base_name
        while os.path.exists(os.path.join(self.config['google_drive']['sync_settings']['download_path'], local_filename)):
            name_parts = os.path.splitext(base_name)
            local_filename = f"{name_parts[0]}_{counter}{name_parts[1]}"
            counter += 1

        # Create drive sharing link
        drive_link = file_info.get('webViewLink', f"https://drive.google.com/file/d/{file_info['id']}/view")

        c.execute('''INSERT OR REPLACE INTO drive_files
                    (id, filename, drive_id, drive_link, folder_name, file_size, modified_time, downloaded)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                  (file_info['id'], local_filename, file_info['id'], drive_link,
                   folder_name, int(file_info.get('size', 0)),
                   file_info['modifiedTime'], False))

        conn.commit()
        conn.close()
        return local_filename

    def download_file(self, file_id, local_filename):
        """Download file from Google Drive"""
        if not self.service:
            self.authenticate()

        download_path = self.config['google_drive']['sync_settings']['download_path']
        os.makedirs(download_path, exist_ok=True)

        full_path = os.path.join(download_path, local_filename)

        try:
            request = self.service.files().get_media(fileId=file_id)
            fh = io.FileIO(full_path, 'wb')
            downloader = MediaIoBaseDownload(fh, request)

            done = False
            while done is False:
                status, done = downloader.next_chunk()
                print(f"Download {int(status.progress() * 100)}%.")

            # Mark as downloaded in database
            conn = sqlite3.connect(self.db_path)
            c = conn.cursor()
            c.execute("UPDATE drive_files SET downloaded = 1 WHERE id = ?", (file_id,))
            conn.commit()
            conn.close()

            print(f"✓ Downloaded: {local_filename}")
            return True

        except Exception as e:
            print(f"✗ Error downloading {local_filename}: {e}")
            return False

    def sync_folder(self, folder_config):
        """Sync a single folder from Google Drive"""
        print(f"\n🔄 Syncing folder: {folder_config['name']}")

        try:
            files = self.get_drive_files_in_folder(folder_config['folder_id'])
            print(f"Found {len(files)} files in folder")

            synced_count = 0
            downloaded_count = 0

            for file_info in files:
                if not self.is_file_synced(file_info['id']):
                    # Save metadata to database
                    local_filename = self.save_file_to_db(file_info, folder_config['name'])

                    # Download the file
                    if self.download_file(file_info['id'], local_filename):
                        downloaded_count += 1

                    synced_count += 1
                else:
                    print(f"⏭️ Already synced: {file_info['name']}")

            print(f"✅ {folder_config['name']}: {synced_count} new files, {downloaded_count} downloaded")

        except Exception as e:
            print(f"✗ Error syncing {folder_config['name']}: {e}")

    def sync_all_folders(self):
        """Sync all configured folders"""
        print("🚀 Starting Google Drive sync...")

        for folder in self.config['google_drive']['sync_folders']:
            # Skip folders with placeholder IDs
            if 'your_' in folder['folder_id']:
                print(f"⏭️ Skipping {folder['name']} (placeholder folder ID)")
                continue

            self.sync_folder(folder)

        print("\n🎉 Google Drive sync completed!")

def setup_credentials():
    """Help user set up Google Drive API credentials"""
    print("🔑 Google Drive API Setup Instructions:")
    print("1. Go to https://console.developers.google.com/")
    print("2. Create a new project or select existing")
    print("3. Enable Google Drive API")
    print("4. Create OAuth 2.0 credentials (Desktop app)")
    print("5. Download client_secret.json and rename to credentials.json")
    print("6. Place credentials.json in project root")
    print("7. Update folder IDs in config/drive_sync.json")
    print("\nRun this script to authenticate for the first time.")

if __name__ == "__main__":
    # Check if config exists
    if not os.path.exists('config/drive_sync.json'):
        print("❌ Config file not found. Please create config/drive_sync.json")
        exit(1)

    # Check if credentials exist
    if not os.path.exists('credentials.json'):
        setup_credentials()
        exit(1)

    # Run sync
    try:
        sync_manager = DriveSyncManager()
        sync_manager.authenticate()
        sync_manager.sync_all_folders()
    except Exception as e:
        print(f"❌ Sync failed: {e}")
        import traceback
        traceback.print_exc()
