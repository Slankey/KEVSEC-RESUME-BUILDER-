"""
KEVSEC Resume Builder — Configuration

Copy .env.example to .env and set values for your environment.
All settings can also be passed as environment variables directly.
"""
import os

# Directory where submission backups are stored (one folder per submission)
# Each folder contains NAME_RESUME.txt and NAME_RESUME.docx
SUBMIT_DIR = os.environ.get('SUBMIT_DIR', os.path.join(os.path.dirname(__file__), 'submissions'))

# Flask server settings
HOST = os.environ.get('HOST', '127.0.0.1')   # 127.0.0.1 = behind nginx; 0.0.0.0 = direct
PORT = int(os.environ.get('PORT', '5558'))

# Max JSON payload size (bytes). Default 512 KB.
MAX_CONTENT_LENGTH = int(os.environ.get('MAX_CONTENT_LENGTH', str(512 * 1024)))
