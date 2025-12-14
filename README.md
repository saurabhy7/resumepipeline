# Resume Pipeline

An automated resume processing pipeline that syncs resumes from Google Drive, extracts structured data using AI, and provides searchable insights.

## Features

- 🔄 **Google Drive Sync**: Automatically sync resumes from multiple Google Drive folders
- 📄 **Document Processing**: Parse PDFs and Word documents using Docling
- 🤖 **AI-Powered Summaries**: Generate structured candidate profiles using AI
- 🗃️ **Database Storage**: SQLite database for structured resume data
- 📊 **Resume Tracking**: Track all synced files with metadata and links

## Quick Start

### 1. Install Dependencies

```bash
uv sync
```

### 2. Set Up Google Drive Sync

Run the interactive setup script:

```bash
uv run python setup_drive_sync.py
```

This will guide you through:
- Setting up Google Drive API credentials
- Configuring your resume folder IDs
- Testing the sync functionality

### 3. Run the Pipeline

```bash
uv run python main.py
```

This will:
1. Sync new resumes from your configured Google Drive folders
2. Process and parse resume documents
3. Generate AI-powered structured summaries

## Configuration

### Google Drive Setup

1. **Create Google Cloud Project**:
   - Go to [Google Cloud Console](https://console.developers.google.com/)
   - Create a new project or select existing

2. **Enable Drive API**:
   - Go to "APIs & Services" > "Library"
   - Search for and enable "Google Drive API"

3. **Create Credentials**:
   - Go to "APIs & Services" > "Credentials"
   - Create "OAuth 2.0 Client IDs" (Desktop Application)
   - Download as `credentials.json` to project root

4. **Configure Folders**:
   - Get folder IDs from your Google Drive URLs
   - Update `config/drive_sync.json` with your folder IDs

### Database

The system uses SQLite with two main tables:

- `resumes`: Processed resume data and AI summaries
- `drive_files`: Synced file metadata and tracking

Database location: `db/resumes.db`

## Usage

### Full Pipeline
```bash
uv run python main.py
```

### Sync Only
```bash
uv run python src/drive_sync.py
```

### Setup/Reconfigure
```bash
uv run python setup_drive_sync.py
```

## Project Structure

```
resumepipeline/
├── config/
│   └── drive_sync.json        # Google Drive sync configuration
├── src/
│   ├── parser.py              # Resume document parsing
│   ├── summarizer.py          # AI-powered summarization
│   └── drive_sync.py          # Google Drive integration
├── db/
│   └── resumes.db             # SQLite database
├── resumes/                   # Downloaded resume files
├── credentials.json           # Google API credentials (not committed)
├── token.json                 # OAuth token (auto-generated)
├── main.py                    # Main pipeline script
├── setup_drive_sync.py        # Setup script
└── pyproject.toml             # Dependencies
```

## Google Drive Folder Configuration

Edit `config/drive_sync.json` to configure multiple resume folders:

```json
{
  "google_drive": {
    "sync_folders": [
      {
        "name": "Naukri Resumes",
        "folder_id": "1A2B3C4D5E6F7G8H9I0J",
        "description": "Resumes from Naukri job portal"
      }
    ]
  }
}
```

To get folder IDs:
1. Open your Google Drive folder
2. Copy the ID from the URL: `https://drive.google.com/drive/folders/FOLDER_ID`

## Environment Variables

Set up your `.env` file (already configured):

```
OPENROUTER_API_KEY=your_api_key_here
OPENROUTER_MODEL_NAME=google/gemma-3-27b-it:free
```

## Dependencies

- **docling**: Document parsing (PDF, Word)
- **google-api-python-client**: Google Drive API
- **python-dotenv**: Environment variables
- **sqlite3**: Database (built-in)

## Security

- `credentials.json`: Contains Google API credentials - **DO NOT COMMIT**
- `token.json`: OAuth tokens - **DO NOT COMMIT**
- `.env`: API keys - already in .gitignore

Add these to your `.gitignore`:

```
credentials.json
token.json
*.db
```

## Troubleshooting

### Google Drive Sync Issues

1. **"credentials.json not found"**: Run setup script again
2. **Authentication errors**: Delete `token.json` and re-authenticate
3. **Folder access denied**: Check folder sharing permissions

### Processing Errors

1. **PDF parsing fails**: Check file isn't corrupted
2. **AI API errors**: Verify API key in `.env` file

## Contributing

1. Create a feature branch
2. Make your changes
3. Test thoroughly
4. Submit a pull request

## License

MIT License - see LICENSE file for details
