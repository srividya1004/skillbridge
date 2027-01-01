"""Hybrid resume text extraction and structured intelligence parser.
Uses pdfplumber (PDF), python-docx (DOCX), spaCy blank PhraseMatcher, and regex/section rules.
"""
import io
import re
import threading
import zipfile
from app.intelligence.taxonomy import AMBIGUOUS_SHORT_ALIASES, SKILL_TAXONOMY

_NLP = None
_MATCHER = None
_TERM_TO_SKILL = {}
_MATCHER_LOCK = threading.Lock()

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3,5}\)?[\s\-]?)?\d{3,5}[\s\-]?\d{4}")
URL_RE = re.compile(r"https?://[^\s,)>\]\"']+|(?:linkedin\.com|github\.com)/[^\s,)>\]\"']+", re.IGNORECASE)

NEGATION_CUES = {"no", "not", "without", "never", "lack", "lacks", "lacking", "none", "unfamiliar"}

SECTION_HEADERS = {
    "summary": ("summary", "professional summary", "career objective", "objective", "profile"),
    "education": ("education", "academic background", "academics", "qualifications", "education & training"),
    "experience": (
        "experience", "work experience", "professional experience", "employment",
        "employment history", "work history", "internships", "relevant experience",
    ),
    "projects": ("projects", "academic projects", "personal projects", "key projects", "selected projects"),
    "certifications": ("certifications", "certificates", "licenses", "courses", "licenses & certifications"),
    "skills": (
        "skills", "technical skills", "core competencies", "expertise", "tools",
        "technical skills & tools", "skills & competencies", "key skills",
    ),
    "achievements": ("achievements", "awards", "honors", "accomplishments"),
    "languages": ("languages",),
}


def _get_matcher():
    global _NLP, _MATCHER, _TERM_TO_SKILL
    if _MATCHER is not None:
        return _NLP, _MATCHER, _TERM_TO_SKILL

    with _MATCHER_LOCK:
        if _MATCHER is not None:
            return _NLP, _MATCHER, _TERM_TO_SKILL

        import spacy
        from spacy.matcher import PhraseMatcher

        nlp = spacy.blank("en")
        matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
        term_to_skill = {}

        patterns_by_slug = {}
        for skill in SKILL_TAXONOMY:
            slug = skill["slug"]
            terms = [skill["label"]] + [
                a for a in skill["aliases"] if a.lower() not in AMBIGUOUS_SHORT_ALIASES
            ]
            docs = []
            for t in terms:
                term_to_skill[t.lower()] = skill
                docs.append(nlp.make_doc(t))
            patterns_by_slug[slug] = docs

        for slug, docs in patterns_by_slug.items():
            matcher.add(slug, docs)

        _NLP = nlp
        _TERM_TO_SKILL = term_to_skill
        _MATCHER = matcher

    return _NLP, _MATCHER, _TERM_TO_SKILL


def validate_resume_bytes(filename: str, raw_bytes: bytes):
    """Validate extension, magic bytes/structure, and size (<= 2 MB)."""
    if not raw_bytes:
        return False, None, "Uploaded file is empty."
    if len(raw_bytes) > 2 * 1024 * 1024:
        return False, None, "Resume exceeds the 2 MB size limit."

    ext = (filename or "").rsplit(".", 1)[-1].lower() if "." in (filename or "") else ""
    if ext == "pdf":
        if not raw_bytes.startswith(b"%PDF-"):
            return False, None, "File content does not match a valid PDF document."
        return True, "pdf", ""
    if ext == "docx":
        if not raw_bytes.startswith(b"PK\x03\x04"):
            return False, None, "File content does not match a valid DOCX archive."
        try:
            with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                if "word/document.xml" not in zf.namelist():
                    return False, None, "Invalid DOCX structure (missing word/document.xml)."
        except zipfile.BadZipFile:
            return False, None, "Corrupted DOCX archive."
        return True, "docx", ""

    return False, None, "Only English PDF and DOCX resumes are supported."


def extract_text_from_bytes(raw_bytes: bytes, file_type: str):
    """Extract text safely in memory without writing temporary files to disk."""
    warnings = []
    if file_type == "pdf":
        import pdfplumber

        pages_text = []
        with pdfplumber.open(io.BytesIO(raw_bytes)) as pdf:
            page_count = len(pdf.pages)
            for page in pdf.pages[:15]:
                txt = page.extract_text() or ""
                if txt.strip():
                    pages_text.append(txt)
        full_text = "\n".join(pages_text)
    elif file_type == "docx":
        import docx

        document = docx.Document(io.BytesIO(raw_bytes))
        lines = [p.text for p in document.paragraphs if p.text and p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_txt:
                    lines.append(row_txt)
        full_text = "\n".join(lines)
        page_count = max(1, len(lines) // 35)
    else:
        return "", 0, ["Unsupported file type."], "unsupported"

    cleaned = re.sub(r"[ \t]+", " ", full_text)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    alpha_words = re.findall(r"[A-Za-z]{2,}", cleaned)

    if len(cleaned) < 40 or len(alpha_words) < 10:
        warnings.append(
            "No selectable text detected. This document appears to be scanned or empty (OCR is not enabled). Please upload a text-based PDF/DOCX or enter your profile manually."
        )
        return cleaned, page_count, warnings, "unreadable_scanned"

    return cleaned, page_count, warnings, "parsed"


def _is_negated_match(doc, start_idx: int) -> bool:
    """Check left-hand clause window for explicit negation (e.g., 'no experience with Docker or Kubernetes')."""
    window_start = max(0, start_idx - 8)
    left_tokens = [doc[i].text.lower() for i in range(window_start, start_idx)]
    # Stop at sentence/clause boundaries
    for sep in (".", ";", "\n"):
        if sep in left_tokens:
            last_sep = len(left_tokens) - 1 - left_tokens[::-1].index(sep)
            left_tokens = left_tokens[last_sep + 1 :]
    return any(tok in NEGATION_CUES for tok in left_tokens)


def extract_skills_with_evidence(text: str):
    nlp, matcher, _ = _get_matcher()
    doc = nlp(text)
    matches = matcher(doc)

    by_slug = {s["slug"]: s for s in SKILL_TAXONOMY}
    found = {}
    for match_id, start, end in matches:
        if _is_negated_match(doc, start):
            continue
        slug = nlp.vocab.strings[match_id]
        span_text = doc[start:end].text
        if slug not in found:
            skill_meta = by_slug[slug]
            found[slug] = {
                "slug": slug,
                "label": skill_meta["label"],
                "industry": skill_meta["industry"],
                "category": skill_meta["category"],
                "evidence": span_text,
            }
    return list(found.values())


def _match_section_header(line: str):
    """Return (section_name, inline_remainder) if line is a section header."""
    if ":" in line:
        prefix, rest = line.split(":", 1)
        norm_prefix = prefix.strip().lower()
        for sec_name, aliases in SECTION_HEADERS.items():
            if norm_prefix in aliases:
                return sec_name, rest.strip()

    norm = re.sub(r"[:\-–—•*]+$", "", line).strip().lower()
    if len(norm) <= 45:
        for sec_name, aliases in SECTION_HEADERS.items():
            if norm in aliases:
                return sec_name, ""
    return None, ""


def _split_sections(text: str):
    sections = {"header": []}
    current = "header"
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        matched_section, remainder = _match_section_header(line)
        if matched_section:
            current = matched_section
            sections.setdefault(current, [])
            if remainder:
                sections[current].append(remainder)
        else:
            sections.setdefault(current, []).append(line)
    return sections


def parse_resume_intelligence(raw_bytes: bytes, file_type: str):
    text, page_count, warnings, parse_status = extract_text_from_bytes(raw_bytes, file_type)
    if parse_status != "parsed":
        return {
            "parse_status": parse_status,
            "page_count": page_count,
            "warnings": warnings,
            "raw_text": text,
            "draft": {
                "name": "",
                "email": "",
                "phone": "",
                "links": [],
                "skills": [],
                "education": [],
                "experience": [],
                "projects": [],
                "certifications": [],
                "achievements": [],
                "languages": [],
            },
            "sections_detected": [],
        }

    emails = EMAIL_RE.findall(text)
    phones = [p.strip() for p in PHONE_RE.findall(text) if len(re.sub(r"\D", "", p)) >= 10]
    links = list(dict.fromkeys(URL_RE.findall(text)))[:8]

    sections = _split_sections(text)
    header_lines = sections.get("header", [])
    candidate_name = ""
    for hl in header_lines[:3]:
        if not EMAIL_RE.search(hl) and not URL_RE.search(hl) and len(hl) <= 60:
            candidate_name = hl
            break

    skills_found = extract_skills_with_evidence(text)

    draft = {
        "name": candidate_name,
        "email": emails[0] if emails else "",
        "phone": phones[0] if phones else "",
        "links": links,
        "skills": [s["label"] for s in skills_found],
        "skill_details": skills_found,
        "education": sections.get("education", [])[:10],
        "experience": sections.get("experience", [])[:15],
        "projects": sections.get("projects", [])[:12],
        "certifications": sections.get("certifications", [])[:10],
        "achievements": sections.get("achievements", [])[:8],
        "languages": sections.get("languages", [])[:6],
    }

    sections_detected = [k for k in sections.keys() if k not in ("header", "summary") and sections[k]]
    return {
        "parse_status": "parsed",
        "page_count": page_count,
        "warnings": warnings,
        "raw_text": text,
        "draft": draft,
        "sections_detected": sections_detected,
    }
