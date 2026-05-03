"""
KEVSEC Resume Builder — python-docx generation module.
Produces .docx files matching the KEVIN EARL MASLANKA format.
"""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import io


# ── Helpers ─────────────────────────────────────────────────────────────────

def _font(run, size=11, bold=False, italic=False, name='Calibri'):
    run.font.name  = name
    run.font.size  = Pt(size)
    run.font.bold  = bold
    run.font.italic = italic


def _para(doc, space_before=0, space_after=0, align=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(space_before)
    pf.space_after  = Pt(space_after)
    if align is not None:
        p.alignment = align
    return p


def _bottom_border(para):
    """Add a bottom border rule to a paragraph (used for section headers)."""
    ppr  = para._p.get_or_add_pPr()
    pbdr = OxmlElement('w:pBdr')
    bot  = OxmlElement('w:bottom')
    bot.set(qn('w:val'),   'single')
    bot.set(qn('w:sz'),    '6')
    bot.set(qn('w:space'), '1')
    bot.set(qn('w:color'), '000000')
    pbdr.append(bot)
    ppr.append(pbdr)


def _section_header(doc, text):
    p = _para(doc, space_before=6, space_after=2)
    r = p.add_run(text.upper())
    _font(r, size=13, bold=True)
    _bottom_border(p)
    return p


def _normal(doc, text, bold=False, italic=False, size=11, align=None):
    p = _para(doc, align=align)
    r = p.add_run(text)
    _font(r, size=size, bold=bold, italic=italic)
    return p


def _bullet(doc, text, left_indent_in=0.0):
    p = _para(doc, space_after=1)
    if left_indent_in:
        p.paragraph_format.left_indent = Inches(left_indent_in)
    r = p.add_run('\u2022 ' + text)
    _font(r)
    return p


# ── Main builder ─────────────────────────────────────────────────────────────

def build_resume(data: dict) -> io.BytesIO:
    doc = Document()

    # Page setup — letter, 1" margins
    sec = doc.sections[0]
    sec.page_width      = Inches(8.5)
    sec.page_height     = Inches(11)
    sec.top_margin      = Inches(1.0)
    sec.bottom_margin   = Inches(1.0)
    sec.left_margin     = Inches(1.0)
    sec.right_margin    = Inches(1.0)

    # Default Normal style — Calibri 11, no extra spacing
    ns = doc.styles['Normal']
    ns.font.name  = 'Calibri'
    ns.font.size  = Pt(11)
    ns.paragraph_format.space_after  = Pt(0)
    ns.paragraph_format.space_before = Pt(0)

    # ── HEADER ────────────────────────────────────────────────��───────────
    name = data.get('name', '').strip().upper()
    if name:
        p = _para(doc, space_after=2, align=WD_ALIGN_PARAGRAPH.CENTER)
        r = p.add_run(name)
        _font(r, size=16, bold=True)

    contact_parts = [x for x in [
        data.get('location', '').strip(),
        data.get('phone', '').strip(),
        data.get('email', '').strip(),
    ] if x]
    if contact_parts:
        _normal(doc, ' | '.join(contact_parts), align=WD_ALIGN_PARAGRAPH.CENTER)

    link_parts = []
    if data.get('website'):
        note = data.get('portfolio_note', '').strip()
        link_parts.append(f"Interactive Resume: {data['website'].strip()}"
                          + (f" | Password: {note}" if note else ''))
    if data.get('linkedin'):
        link_parts.append(f"LinkedIn: {data['linkedin'].strip()}")
    if data.get('github'):
        link_parts.append(f"GitHub: {data['github'].strip()}")
    if link_parts:
        _normal(doc, ' | '.join(link_parts), align=WD_ALIGN_PARAGRAPH.CENTER)

    _para(doc, space_after=4)  # spacer

    # ── PROFESSIONAL SUMMARY ──────────────────────────────────────────────
    summary = data.get('summary', '').strip()
    if summary:
        _section_header(doc, 'Professional Summary')
        _normal(doc, summary)

    # ── CORE COMPETENCIES ─────────────────────────────────────────────────
    comps = [c.strip() for c in data.get('competencies', []) if c.strip()]
    if comps:
        _section_header(doc, 'Core Competencies')
        _normal(doc, ' \u2022 '.join(comps))

    # ── TECHNICAL SKILLS ──────────────────────────────────────────────────
    skills = [s for s in data.get('skills', [])
              if s.get('category', '').strip() or s.get('items', '').strip()]
    if skills:
        _section_header(doc, 'Technical Skills')
        for sg in skills:
            cat   = sg.get('category', '').strip()
            items = sg.get('items', '').strip()
            p = _para(doc, space_after=1)
            if cat:
                r = p.add_run('\u2022 ' + cat + ': ')
                _font(r, bold=True)
            if items:
                r = p.add_run(items)
                _font(r)

    # ── SECURITY LAB / CUSTOM SECTION ─────────────────────────────────────
    lab_title   = data.get('lab_title', '').strip()
    lab_bullets = [b.strip() for b in data.get('lab_bullets', []) if b.strip()]
    if lab_bullets:
        _section_header(doc, lab_title or 'Security Lab Environment')
        for b in lab_bullets:
            _bullet(doc, b)

    # ── TECHNICAL PROJECTS ────────────────────────────────────────────────
    projects = [p for p in data.get('projects', [])
                if p.get('title', '').strip() or any(b.strip() for b in p.get('bullets', []))]
    if projects:
        _section_header(doc, 'Technical Projects')
        for proj in projects:
            title   = proj.get('title', '').strip()
            desc    = proj.get('desc', '').strip()
            bullets = [b.strip() for b in proj.get('bullets', []) if b.strip()]
            if title or desc or bullets:
                p = _para(doc, space_after=1)
                if title:
                    r = p.add_run('\u2022 ' + title + ': ')
                    _font(r, bold=True)
                if desc:
                    r = p.add_run(desc)
                    _font(r)
                for b in bullets:
                    _bullet(doc, b, left_indent_in=0.25)

    # ── PROFESSIONAL EXPERIENCE ───────────────────────────────────────────
    experience = [e for e in data.get('experience', [])
                  if e.get('title', '').strip() or e.get('company', '').strip()]
    if experience:
        _section_header(doc, 'Professional Experience')
        for exp in experience:
            title   = exp.get('title', '').strip()
            company = exp.get('company', '').strip()
            start   = exp.get('start', '').strip()
            end     = exp.get('end', 'Present').strip() or 'Present'
            bullets = [b.strip() for b in exp.get('bullets', []) if b.strip()]

            if title or company:
                combined = f"{title} | {company}" if title and company else (title or company)
                _normal(doc, combined, bold=True)
            if start:
                _normal(doc, f"{start} - {end}")
            for b in bullets:
                _bullet(doc, b)
            _para(doc, space_after=3)  # gap between jobs

    # ── EDUCATION ─────────────────────────────────────────────────────────
    educations = [e for e in data.get('education', [])
                  if e.get('school', '').strip() or e.get('field', '').strip()]
    if educations:
        _section_header(doc, 'Education')
        for edu in educations:
            degree = edu.get('degree', '').strip()
            field  = edu.get('field', '').strip()
            school = edu.get('school', '').strip()
            minor  = edu.get('minor', '').strip()
            year   = edu.get('year', '').strip()
            gpa    = edu.get('gpa', '').strip()

            # "Bachelor of Science - Cybersecurity"
            deg_line = ''
            if degree and field:
                deg_line = f"{degree} - {field}"
            elif degree or field:
                deg_line = degree or field
            if deg_line:
                _normal(doc, deg_line, bold=True)
            if school:
                _normal(doc, school)
            if minor:
                _normal(doc, f"Minor: {minor}")
            if year:
                _normal(doc, year)
            if gpa:
                _normal(doc, f"GPA: {gpa}")
            _para(doc, space_after=2)

    # ── CERTIFICATIONS ────────────────────────────────────────────────────
    certs = data.get('certifications', '').strip()
    if certs:
        _section_header(doc, 'Certifications')
        _normal(doc, certs)

    # ── OUTPUT ────────────────────────────────────────────────────────────
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf
