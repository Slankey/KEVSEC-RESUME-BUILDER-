"""
KEVSEC Resume Creator — Flask app
Configure via .env or environment variables (see config.py / .env.example).
"""
import os
import re
import json
import datetime
from flask import Flask, request, jsonify, render_template, send_file
from resume_builder import build_resume
from config import SUBMIT_DIR, HOST, PORT, MAX_CONTENT_LENGTH

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

os.makedirs(SUBMIT_DIR, exist_ok=True)


def _save_backup(data: dict, docx_buf=None) -> str:
    """Write a human-readable .txt backup (and copy of the .docx) for every submission."""
    name  = data.get('name', 'UNKNOWN').strip()
    ts    = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    safe  = re.sub(r'[^A-Z0-9_]', '_', name.upper())

    # One sub-folder per submission: YYYYMMDD_HHMMSS_NAME/
    folder = os.path.join(SUBMIT_DIR, f"{ts}_{safe}")
    os.makedirs(folder, exist_ok=True)

    fname = f"{safe}_RESUME.txt"
    path  = os.path.join(folder, fname)

    lines = []
    lines.append(f"KEVSEC RESUME BUILDER — BACKUP")
    lines.append(f"Submitted: {datetime.datetime.now().isoformat()}")
    lines.append("=" * 60)

    lines.append(f"\nNAME:           {name}")
    lines.append(f"TITLE:          {data.get('title','')}")
    lines.append(f"LOCATION:       {data.get('location','')}")
    lines.append(f"PHONE:          {data.get('phone','')}")
    lines.append(f"EMAIL:          {data.get('email','')}")
    lines.append(f"WEBSITE:        {data.get('website','')}")
    lines.append(f"LINKEDIN:       {data.get('linkedin','')}")
    lines.append(f"GITHUB:         {data.get('github','')}")
    lines.append(f"PORTFOLIO NOTE: {data.get('portfolio_note','')}")

    lines.append("\n--- PROFESSIONAL SUMMARY ---")
    lines.append(data.get('summary', ''))

    lines.append("\n--- CORE COMPETENCIES ---")
    lines.append(', '.join(data.get('competencies', [])))

    lines.append("\n--- TECHNICAL SKILLS ---")
    for sg in data.get('skills', []):
        lines.append(f"  {sg.get('category','')}: {sg.get('items','')}")

    lines.append("\n--- TECHNICAL PROJECTS ---")
    for p in data.get('projects', []):
        lines.append(f"  • {p.get('title','')}: {p.get('desc','')}")
        for b in p.get('bullets', []):
            lines.append(f"    - {b}")

    lab_title   = data.get('lab_title', 'Security Lab Environment')
    lab_bullets = data.get('lab_bullets', [])
    if lab_bullets:
        lines.append(f"\n--- {lab_title.upper()} ---")
        for b in lab_bullets:
            lines.append(f"  • {b}")

    lines.append("\n--- PROFESSIONAL EXPERIENCE ---")
    for e in data.get('experience', []):
        lines.append(f"  {e.get('title','')} | {e.get('company','')}")
        lines.append(f"  {e.get('start','')} - {e.get('end','Present')}")
        for b in e.get('bullets', []):
            lines.append(f"    • {b}")
        lines.append("")

    lines.append("\n--- EDUCATION ---")
    for e in data.get('education', []):
        lines.append(f"  {e.get('degree','')} - {e.get('field','')}")
        lines.append(f"  {e.get('school','')}")
        if e.get('minor'):  lines.append(f"  Minor: {e['minor']}")
        if e.get('year'):   lines.append(f"  {e['year']}")
        if e.get('gpa'):    lines.append(f"  GPA: {e['gpa']}")
        lines.append("")

    lines.append("\n--- CERTIFICATIONS ---")
    lines.append(data.get('certifications', ''))

    lines.append("\n" + "=" * 60)
    lines.append("RAW JSON:")
    lines.append(json.dumps(data, indent=2))

    with open(path, 'w') as f:
        f.write('\n'.join(lines))

    # Also save a copy of the generated .docx alongside the text backup
    if docx_buf is not None:
        docx_path = os.path.join(folder, f"{safe}_RESUME.docx")
        docx_buf.seek(0)
        with open(docx_path, 'wb') as f:
            f.write(docx_buf.read())
        docx_buf.seek(0)  # reset so send_file can still read it

    return folder


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/generate', methods=['POST'])
def generate():
    data = request.get_json(force=True, silent=True)
    if not data:
        return jsonify({'error': 'Invalid JSON'}), 400

    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': 'Name is required'}), 400

    try:
        buf = build_resume(data)
    except Exception as e:
        app.logger.error('build_resume failed: %s', e)
        return jsonify({'error': 'Resume generation failed'}), 500

    # Save .txt + .docx to submissions folder
    try:
        folder = _save_backup(data, docx_buf=buf)
        app.logger.info('Submission saved: %s', folder)
    except Exception as e:
        app.logger.error('Backup failed: %s', e)

    safe     = re.sub(r'[^A-Z0-9_]', '_', name.upper())
    filename = f"{safe}_RESUME.docx"

    return send_file(
        buf,
        as_attachment=True,
        download_name=filename,
        mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    )


@app.route('/health')
def health():
    return 'OK', 200


if __name__ == '__main__':
    app.run(host=HOST, port=PORT, debug=False)
