# KEVSEC Resume Builder

**Live at:** [create.kevsec.com](https://create.kevsec.com)

A friendly, accessible resume builder web application. Fill out your work history in plain forms, click Generate, and a perfectly formatted Word (.docx) document downloads to your device — ready to send to employers.

Built to be simple enough for anyone: non-technical users, elderly parents, first-time job seekers.

---

## Architecture

```
create.kevsec.com (Cloudflare DNS)
        │
        ▼
   nginx (port 443, SSL termination via Cloudflare)
        │
        ▼
   Flask app — app.py (port 5558, 127.0.0.1 only)
   ├── resume_builder.py   — .docx generation engine
   ├── templates/index.html — single-page form UI
   └── /home/slankey/resumecreate/submissions/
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
| Process manager | systemd (`kevsec-create.service`) |
| TLS | Cloudflare edge + snakeoil origin cert |

---

## How It Works

### Submission Flow

1. User fills out the multi-section form (Personal Info, Work Experience, Education, Skills, Certifications, Projects)
2. Frontend collects all fields into a JSON payload
3. `POST /generate` receives the JSON
4. **Backup is written first** — before anything else can fail:
   - Creates `/home/slankey/resumecreate/submissions/TIMESTAMP_NAME/`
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

---

## Local Development

```bash
# Clone
git clone git@github.com:Slankey/KEVSEC-RESUME-BUILDER.git
cd KEVSEC-RESUME-BUILDER

# Create virtualenv
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install flask python-docx

# Run
python app.py
# → http://127.0.0.1:5558
```

---

## Deployment (Production)

The production instance runs on the **swizzin VM** (69.30.236.220) as a systemd service.

### systemd service

`/etc/systemd/system/kevsec-create.service`

```ini
[Unit]
Description=KEVSEC Resume Builder
After=network.target

[Service]
User=slankey
WorkingDirectory=/opt/kevsec-create
ExecStart=/opt/kevsec-create/venv/bin/python app.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable kevsec-create
sudo systemctl start kevsec-create
sudo systemctl status kevsec-create
```

### nginx config

`/etc/nginx/sites-enabled/create-kevsec.conf`

```nginx
server {
    listen 80;
    server_name create.kevsec.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name create.kevsec.com;

    ssl_certificate /etc/ssl/certs/ssl-cert-snakeoil.pem;
    ssl_certificate_key /etc/ssl/private/ssl-cert-snakeoil.key;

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

### DNS

`create.kevsec.com` → Cloudflare proxied → 69.30.236.220

---

## Submissions Storage

Every form submission creates a timestamped folder:

```
/home/slankey/resumecreate/submissions/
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

---

## Author

Kevin Maslanka — [kevsec.com](https://kevsec.com) · [github.com/Slankey](https://github.com/Slankey)
