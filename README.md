# KEVSEC Resume Builder

A friendly, accessible resume builder web application. Fill out your work history in plain forms, click Generate, and a perfectly formatted Word (.docx) document downloads to your device — ready to send to employers.

Built to be simple enough for anyone: non-technical users, elderly parents, first-time job seekers.

---

## Architecture

```
yourdomain.com (Cloudflare DNS)
        │
        ▼
   nginx (port 443, SSL termination)
        │
        ▼
   Flask app — app.py (port 5558, 127.0.0.1 only)
   ├── resume_builder.py   — .docx generation engine
   ├── config.py           — configuration (reads from .env / env vars)
   ├── templates/index.html — single-page form UI
   └── submissions/         — configurable via SUBMIT_DIR
       └── YYYYMMDD_HHMMSS_NAME/
           ├── NAME_RESUME.txt   — human-readable backup
           └── NAME_RESUME.docx  — copy of generated file
```

### Stack

| Layer | Tech |
|---|---|
| Web server | nginx (reverse proxy, HTTPS) |
| Application | Python 3 / Flask |
| Document generation | python-docx |
| Frontend | Vanilla HTML/CSS/JS (no framework) |
| Fonts | Google Fonts — Inter |
| Process manager | systemd |
| TLS | Cloudflare edge + origin cert |

---

## Quick Start

```bash
# Clone
git clone git@github.com:Slankey/KEVSEC-RESUME-BUILDER-.git
cd KEVSEC-RESUME-BUILDER-

# Create virtualenv
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install flask python-docx

# Configure (copy and edit)
cp .env.example .env
# Edit .env — set SUBMIT_DIR to wherever you want backups saved

# Load config and run
export $(grep -v '^#' .env | xargs)
python app.py
# → http://127.0.0.1:5558
```

---

## Configuration

All settings are read from environment variables (or a `.env` file). Copy `.env.example` to `.env` and adjust:

```env
# Directory where submission backups are saved
# Each submission gets its own YYYYMMDD_HHMMSS_NAME/ subfolder
SUBMIT_DIR=/path/to/your/submissions

# Flask bind address — use 127.0.0.1 when running behind nginx
HOST=127.0.0.1

# Flask port
PORT=5558

# Max request payload in bytes (default 512 KB)
MAX_CONTENT_LENGTH=524288
```

If `SUBMIT_DIR` is not set, submissions default to a `submissions/` folder inside the project directory.

---

## How It Works

### Submission Flow

1. User fills out the multi-section form (Personal Info, Work Experience, Education, Skills, Certifications, Projects)
2. Frontend collects all fields into a JSON payload
3. `POST /generate` receives the JSON
4. **Backup is written first** — before anything else can fail:
   - Creates `SUBMIT_DIR/TIMESTAMP_NAME/`
   - Writes `NAME_RESUME.txt` — plain text record of all submitted data + raw JSON
5. `resume_builder.py` generates the `.docx` using python-docx
6. A copy of the `.docx` is written to the same submission folder
7. The `.docx` is streamed back to the browser as a file download

Every submission is guaranteed to be saved even if document generation fails.

### Document Format (`resume_builder.py`)

- **Paper:** 8.5" × 11", 1" margins all sides
- **Font:** Calibri throughout
- **Name:** 16pt bold, centered
- **Contact line:** 11pt, centered, pipe-separated
- **Section headers:** 13pt bold + bottom border paragraph rule (via `w:pBdr` XML element)
- **Body text:** 11pt
- **Bullet points:** `▸` character, 0.25" indent

Sections generated (all optional except name):
- Contact header (name, title, location, phone, email, links)
- Professional Summary
- Core Competencies (keyword row)
- Technical Skills (grouped categories)
- Work Experience (reverse chronological, bullet points)
- Education
- Certifications & Licenses
- Projects & Achievements

---

## Form Features

- **Dark / Light mode** — user preference saved in localStorage
- **Text size controls** — A− / A+ with 5 levels, saved in localStorage
- **Draft auto-save** — sessionStorage preserves form state on refresh
- **Date picker** — calendar month picker + free-text input (for "Present", "Summer 2021", etc.)
- **Tag input** — comma/Enter to add skill tags
- **Dynamic blocks** — Add/remove job, education, skill category, and project entries
- **iOS friendly** — all inputs ≥16px font-size (prevents Safari auto-zoom)
- **Bullet coaching** — "what did you do there?" guide with action verb examples
- **Tips sidebar** — sticky panel with resume writing guidance (power verbs, ATS tips, summary writing)

---

## Deployment

### systemd service

Create `/etc/systemd/system/resume-builder.service`:

```ini
[Unit]
Description=KEVSEC Resume Builder
After=network.target

[Service]
User=youruser
WorkingDirectory=/opt/resume-builder
EnvironmentFile=/opt/resume-builder/.env
ExecStart=/opt/resume-builder/venv/bin/python app.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable resume-builder
sudo systemctl start resume-builder
sudo systemctl status resume-builder
```

### nginx config

```nginx
server {
    listen 80;
    server_name resume.yourdomain.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name resume.yourdomain.com;

    ssl_certificate /path/to/your/cert.pem;
    ssl_certificate_key /path/to/your/key.pem;

    client_max_body_size 1m;

    # Block common probes
    location ~* \.(php|asp|aspx|jsp|cgi)$ { return 444; }
    location ~ /\.env { return 444; }
    location ~ /\.git { return 444; }

    location / {
        proxy_pass http://127.0.0.1:5558;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_read_timeout 60;
    }
}
```

### Cloudflare

Point your domain to your server IP via Cloudflare proxy. Use a Cloudflare origin certificate (or Let's Encrypt) for SSL on the origin server.

---

## Submissions Storage

Every form submission creates a timestamped folder:

```
/your/submit/dir/
└── 20260502_143022_MARIA_JOHNSON/
    ├── MARIA_JOHNSON_RESUME.txt   ← plain text record
    └── MARIA_JOHNSON_RESUME.docx  ← generated document copy
```

The `.txt` backup includes all submitted fields in human-readable format plus the raw JSON payload at the bottom.

---

## Security Notes

- Flask app binds to `127.0.0.1` only — never exposed directly
- Cloudflare proxy sits in front — real server IP is not exposed
- All file uploads/payloads capped at 512KB (`MAX_CONTENT_LENGTH`)
- Common scanner paths (`.php`, `.env`, `.git`) return 444 (silent drop) at nginx
- No user accounts, no database — stateless form → file pipeline
- Submission filenames sanitized: `re.sub(r'[^A-Z0-9_]', '_', name.upper())`
- `.env` is in `.gitignore` — credentials never committed

---

## Author

Kevin Maslanka — [kevsec.com](https://kevsec.com) · [github.com/Slankey](https://github.com/Slankey)
