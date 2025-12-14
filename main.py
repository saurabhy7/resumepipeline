import sys
sys.path.append('src')
from parser import process_resumes
from summarizer import summarize_resumes
from drive_sync import DriveSyncManager

def main():
    print("🚀 Welcome to Resume Pipeline!")

    # Step 1: Sync resumes from Google Drive
    print("Step 1: Syncing resumes from Google Drive...")
    try:
        sync_manager = DriveSyncManager()
        sync_manager.sync_all_folders()
    except Exception as e:
        print(f"⚠️ Drive sync failed or not configured: {e}")

    print("\n" + "="*50)
    print("Step 2: Processing resumes with docling...")
    process_resumes()

    print("\n" + "="*50)
    print("Step 3: Generating AI-powered structured summaries...")
    summarize_resumes()

    print("\n" + "="*50)
    print("🎉 Resume processing pipeline complete!")


if __name__ == "__main__":
    main()
