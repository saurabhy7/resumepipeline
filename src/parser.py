import os
import re
import sqlite3
from docling.document_converter import DocumentConverter

RESUMES_DIR = 'resumes'
DB_PATH = 'db/resumes.db'

def get_resume_files():
    """Get list of resume files to process"""
    files = []
    for fname in os.listdir(RESUMES_DIR):
        if fname.endswith(('.pdf', '.docx')) and not fname.endswith(':Zone.Identifier'):
            files.append(fname)
    return files

def extract_name(markdown):
    """Extract candidate name from markdown"""
    lines = markdown.split('\n')[:20]  # First 20 lines
    for line in lines:
        line = line.strip()
        if line.startswith('## ') :
            header = line[3:].strip()
            # Skip section headers
            if not any(word in header.upper() for word in ['CONTACT', 'PROFILE', 'SUMMARY', 'SKILLS', 'EXPERIENCE', 'EDUCATION']):
                return header.replace('|', '').strip()
    return "Unknown"

def extract_email(markdown):
    """Extract email from markdown"""
    email_pattern = r'\b[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+\b'
    emails = re.findall(email_pattern, markdown)
    if emails:
        return emails[0].lower()
    return ""

def extract_phone(markdown):
    """Extract and normalize phone number"""
    phone_patterns = [
        r'\b\d{10}\b',      # 10-digit Indian
        r'\+\d{12}',        # +91 format
        r'\d{12}'           # 12-digit
    ]

    for pattern in phone_patterns:
        phones = re.findall(pattern, markdown)
        if phones:
            phone = phones[0]
            # Normalize 10-digit to +91
            if len(phone) == 10 and phone.isdigit():
                return '+91' + phone
            return phone
    return ""

def parse_resume_file(file_path):
    """Parse resume using Docling and extract basic info"""
    converter = DocumentConverter()
    result = converter.convert(file_path)
    markdown = result.document.export_to_markdown()

    return {
        'name': extract_name(markdown),
        'email': extract_email(markdown),
        'phone': extract_phone(markdown),
        'markdown': markdown
    }

def init_db():
    """Initialize database tables"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Existing resumes table
    c.execute('''CREATE TABLE IF NOT EXISTS resumes (
                id TEXT PRIMARY KEY,
                filename TEXT,
                name TEXT,
                email TEXT,
                phone TEXT,
                markdown TEXT,
                parsed_at DATETIME,
                structured_summary TEXT,
                summary_generated_at DATETIME
            )''')

    # New drive_files table for tracking synced files
    c.execute('''CREATE TABLE IF NOT EXISTS drive_files (
                id TEXT PRIMARY KEY,
                filename TEXT,
                drive_id TEXT,
                drive_link TEXT,
                folder_name TEXT,
                file_size INTEGER,
                modified_time TEXT,
                synced_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                downloaded BOOLEAN DEFAULT 0
            )''')

    conn.commit()
    conn.close()

def save_to_db(resume_id, filename, data):
    """Save basic resume data to database"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('INSERT OR REPLACE INTO resumes VALUES (?, ?, ?, ?, ?, ?, datetime("now"), NULL, NULL)',
              (resume_id, filename, data['name'], data['email'], data['phone'], data['markdown']))
    conn.commit()
    conn.close()

def process_resumes():
    """Process all resume files and save to database"""
    init_db()
    resumes = get_resume_files()
    processed_count = 0

    for fname in resumes:
        full_path = os.path.join(RESUMES_DIR, fname)
        resume_id = os.path.splitext(fname)[0]

        try:
            print(f"Processing: {fname}")
            data = parse_resume_file(full_path)
            save_to_db(resume_id, fname, data)
            processed_count += 1
            print(f"✓ Processed: {fname}")

        except Exception as e:
            print(f"✗ Error processing {fname}: {e}")

    print(f"\nCompleted! Processed {processed_count} resumes.")
