"""
PDF Generator — Creates professional resume PDFs from rewrite data.
Uses Jinja2 for templating and xhtml2pdf for HTML→PDF conversion.
Falls back to WeasyPrint if available.
"""
import io
import re
import logging
from typing import Dict, Any, List
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path

logger = logging.getLogger(__name__)

# Template directory
TEMPLATE_DIR = Path(__file__).parent.parent / "templates"


def _sanitize_text(value: str) -> str:
    """
    Sanitize user-provided text before rendering in HTML template.
    Strips HTML/script tags and normalizes whitespace.
    """
    if not isinstance(value, str):
        return str(value) if value is not None else ""
    # Remove any HTML tags
    value = re.sub(r'<[^>]+>', '', value)
    # Normalize whitespace
    value = ' '.join(value.split())
    return value.strip()


def _sanitize_context(context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Recursively sanitize all string values in the template context.
    Prevents XSS and ensures clean text for PDF rendering.
    """
    sanitized = {}
    for key, value in context.items():
        if isinstance(value, str):
            sanitized[key] = _sanitize_text(value)
        elif isinstance(value, list):
            sanitized[key] = [
                _sanitize_context(item) if isinstance(item, dict)
                else _sanitize_text(item) if isinstance(item, str)
                else item
                for item in value
            ]
        elif isinstance(value, dict):
            sanitized[key] = _sanitize_context(value)
        else:
            sanitized[key] = value
    return sanitized


def generate_resume_html(rewrite_data: Dict[str, Any]) -> str:
    """
    Generate rendered HTML from rewrite data (for preview/debugging).

    Args:
        rewrite_data: Structured rewrite with sections

    Returns:
        Rendered HTML string
    """
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template("resume_template.html")
    context = _prepare_context(rewrite_data)
    context = _sanitize_context(context)
    return template.render(**context)


def generate_resume_pdf(rewrite_data: Dict[str, Any]) -> bytes:
    """
    Generate a professional PDF resume from rewrite data.

    Args:
        rewrite_data: Structured rewrite with sections

    Returns:
        PDF file as bytes

    Raises:
        RuntimeError: If PDF generation fails entirely
    """
    # Render HTML
    html_content = generate_resume_html(rewrite_data)

    # Try xhtml2pdf first (pure Python, works on Windows)
    try:
        from xhtml2pdf import pisa

        result_buffer = io.BytesIO()
        pisa_status = pisa.CreatePDF(
            src=html_content,
            dest=result_buffer,
            encoding="utf-8",
        )

        if not pisa_status.err:
            pdf_bytes = result_buffer.getvalue()
            if pdf_bytes and len(pdf_bytes) > 100:
                logger.info(
                    "PDF generated with xhtml2pdf (%d bytes)", len(pdf_bytes)
                )
                return pdf_bytes
            else:
                logger.warning(
                    "xhtml2pdf produced empty PDF (%d bytes), trying WeasyPrint...",
                    len(pdf_bytes) if pdf_bytes else 0,
                )
        else:
            logger.warning(
                "xhtml2pdf had errors (err=%s), trying WeasyPrint...",
                pisa_status.err,
            )
    except ImportError:
        logger.warning("xhtml2pdf not installed, trying WeasyPrint...")
    except Exception as e:
        logger.warning("xhtml2pdf failed: %s, trying WeasyPrint...", e)

    # Try WeasyPrint as fallback
    try:
        from weasyprint import HTML

        pdf_bytes = HTML(string=html_content).write_pdf()
        logger.info("PDF generated with WeasyPrint (%d bytes)", len(pdf_bytes))
        return pdf_bytes
    except ImportError:
        logger.warning("WeasyPrint not installed either")
    except Exception as e:
        logger.warning("WeasyPrint failed: %s", e)

    # If all PDF engines fail, raise an error instead of returning HTML
    raise RuntimeError(
        "PDF generation failed. Neither xhtml2pdf nor WeasyPrint could produce a valid PDF."
    )


def _prepare_context(rewrite_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Prepare template context from rewrite data.
    Handles both NEW format (pre-structured) and OLD format (before/after diffs).
    """
    context: Dict[str, Any] = {
        "name": rewrite_data.get("name", "Your Name") or "Your Name",
        "tagline": rewrite_data.get("tagline", "") or "",
        "email": rewrite_data.get("email", "") or "",
        "phone": rewrite_data.get("phone", "") or "",
        "links": rewrite_data.get("links", []) or [],
        "summary": "",
        "skills": [],
        "skills_categories": [],
        "education_items": [],
        "experience_items": [],
        "project_items": [],
        "certifications": [],
        "interests": rewrite_data.get("interests", []) or [],
        "leadership": rewrite_data.get("leadership", []) or [],
        "achievements": rewrite_data.get("achievements", []) or [],
        "objective": rewrite_data.get("objective", "") or "",
    }

    # Parse contact string into email/phone if not already set
    contact = rewrite_data.get("contact", "")
    if contact and not context["email"]:
        _parse_contact(context, contact)

    # ---- NEW FORMAT: Pre-structured data from the ATS rewrite ----
    # Check if the new format fields exist (education_items, experience_items, etc.)
    has_new_format = bool(
        rewrite_data.get("education_items")
        or rewrite_data.get("experience_items")
        or rewrite_data.get("project_items")
    )

    if has_new_format:
        # Education — already structured
        edu_items = rewrite_data.get("education_items", [])
        if isinstance(edu_items, list):
            context["education_items"] = [
                _normalize_edu_item(item) for item in edu_items if isinstance(item, dict)
            ]

        # Experience — already structured
        exp_items = rewrite_data.get("experience_items", [])
        if isinstance(exp_items, list):
            context["experience_items"] = [
                _normalize_exp_item(item) for item in exp_items if isinstance(item, dict)
            ]

        # Projects — already structured
        proj_items = rewrite_data.get("project_items", [])
        if isinstance(proj_items, list):
            context["project_items"] = [
                _normalize_proj_item(item) for item in proj_items if isinstance(item, dict)
            ]

        # Skills categories — already structured
        skills_cats = rewrite_data.get("skills_categories", [])
        if isinstance(skills_cats, list) and skills_cats:
            context["skills_categories"] = [
                cat for cat in skills_cats if isinstance(cat, dict) and "label" in cat
            ]

        # Certifications — already a list of strings
        certs = rewrite_data.get("certifications", [])
        if isinstance(certs, list):
            context["certifications"] = [str(c) for c in certs if c]
        elif isinstance(certs, str):
            context["certifications"] = [c.strip() for c in certs.split("\n") if c.strip()]

    else:
        # ---- OLD FORMAT: Before/after diffs — extract and structure ----
        _prepare_old_format(context, rewrite_data)

    # Summary — use rewritten version (both formats store it the same way)
    summary = rewrite_data.get("summary", {})
    if isinstance(summary, dict):
        context["summary"] = summary.get("rewritten", summary.get("original", "")) or ""
    else:
        context["summary"] = str(summary) if summary else ""

    # If skills_categories still empty, try building from skills diff
    if not context["skills_categories"]:
        skills = rewrite_data.get("skills", {})
        if isinstance(skills, dict):
            rewritten = skills.get("rewritten", skills.get("original", []))
            added = skills.get("added", [])
            if isinstance(rewritten, list):
                all_skills = rewritten + [s for s in added if s not in rewritten]
                context["skills"] = all_skills
                context["skills_categories"] = _categorize_skills(all_skills)
            else:
                context["skills"] = str(rewritten).split(", ")
        elif isinstance(skills, list):
            context["skills"] = skills
            context["skills_categories"] = _categorize_skills(skills)

    return context


def _normalize_edu_item(item: Dict) -> Dict[str, Any]:
    """Ensure education item has all required fields with no None values."""
    return {
        "institution": item.get("institution", "") or "",
        "location": item.get("location", "") or "",
        "detail": item.get("detail", "") or "",
        "dates": item.get("dates", "") or "",
    }


def _normalize_exp_item(item: Dict) -> Dict[str, Any]:
    """Ensure experience item has all required fields with no None values."""
    bullets = item.get("bullets", []) or []
    if isinstance(bullets, str):
        bullets = [b.strip() for b in bullets.split("\n") if b.strip()]
    # Cap each bullet to 200 chars to prevent PDF overflow
    bullets = [b[:200] for b in bullets if b]
    return {
        "organization": item.get("organization", "") or "",
        "location": item.get("location", "") or "",
        "role": item.get("role", "") or "",
        "dates": item.get("dates", "") or "",
        "bullets": bullets,
    }


def _normalize_proj_item(item: Dict) -> Dict[str, Any]:
    """Ensure project item has all required fields with no None values."""
    bullets = item.get("bullets", []) or []
    if isinstance(bullets, str):
        bullets = [b.strip() for b in bullets.split("\n") if b.strip()]
    # Cap each bullet to 200 chars
    bullets = [b[:200] for b in bullets if b]
    return {
        "name": item.get("name", "") or "",
        "dates": item.get("dates", "") or "",
        "tech": item.get("tech", "") or "",
        "bullets": bullets,
        "link": item.get("link", "") or "",
    }


def _prepare_old_format(context: Dict[str, Any], rewrite_data: Dict[str, Any]):
    """Handle the old before/after diff format for backward compatibility."""

    # Experience — build structured items from text blocks
    experience = rewrite_data.get("experience", [])
    if isinstance(experience, list):
        for item in experience:
            if isinstance(item, dict):
                text = item.get("rewritten", item.get("original", ""))
                exp_parsed = _parse_experience_block(text)
                context["experience_items"].append(exp_parsed)
            elif isinstance(item, str):
                exp_parsed = _parse_experience_block(item)
                context["experience_items"].append(exp_parsed)

    # Education — build structured items from text
    education = rewrite_data.get("education", {})
    if isinstance(education, dict):
        edu_text = education.get("rewritten", education.get("original", ""))
    else:
        edu_text = str(education)
    if edu_text:
        context["education_items"] = _parse_education_block(edu_text)

    # Projects — build structured items
    projects = rewrite_data.get("projects", "")
    if isinstance(projects, list):
        for proj in projects:
            if isinstance(proj, dict):
                context["project_items"].append(proj)
            elif isinstance(proj, str):
                context["project_items"].append(_parse_project_block(proj))
    elif isinstance(projects, str) and projects:
        context["project_items"] = [_parse_project_block(projects)]

    # Certifications
    certs = rewrite_data.get("certifications", [])
    if isinstance(certs, str):
        context["certifications"] = [c.strip() for c in certs.split("\n") if c.strip()]
    elif isinstance(certs, list):
        context["certifications"] = certs


def _parse_contact(context: Dict[str, Any], contact: str):
    """Extract email and phone from contact string."""
    email_match = re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', contact)
    if email_match:
        context["email"] = email_match.group()

    phone_match = re.search(r'[\+]?[\d\s\-\(\)]{10,}', contact)
    if phone_match:
        context["phone"] = phone_match.group().strip()


def _categorize_skills(skills: list) -> list:
    """Group skills into categories (Languages, Tools, Libraries)."""
    if not skills or len(skills) < 3:
        return []

    languages = []
    tools = []
    libraries = []
    other = []

    lang_keywords = {"python", "java", "javascript", "typescript", "c", "c++", "c#", "go",
                     "rust", "ruby", "php", "swift", "kotlin", "scala", "r", "matlab",
                     "sql", "html", "css", "bash", "shell", "perl"}
    tool_keywords = {"docker", "kubernetes", "git", "jenkins", "aws", "azure", "gcp",
                     "terraform", "ansible", "nginx", "apache", "linux", "ubuntu",
                     "vscode", "vim", "postman", "jira", "confluence", "blender",
                     "unity", "figma", "vercel", "netlify", "heroku", "ci/cd"}
    lib_keywords = {"react", "angular", "vue", "next", "express", "django", "flask",
                    "fastapi", "spring", "pytorch", "tensorflow", "keras", "pandas",
                    "numpy", "scikit", "langchain", "arduino", "node", "mongodb",
                    "postgresql", "mysql", "redis", "elasticsearch"}

    for skill in skills:
        skill_lower = skill.lower().strip()
        if any(kw in skill_lower for kw in lang_keywords):
            languages.append(skill)
        elif any(kw in skill_lower for kw in tool_keywords):
            tools.append(skill)
        elif any(kw in skill_lower for kw in lib_keywords):
            libraries.append(skill)
        else:
            other.append(skill)

    categories = []
    if languages:
        categories.append({"label": "Languages", "items": ", ".join(languages)})
    if tools:
        categories.append({"label": "Tools Familiar in", "items": ", ".join(tools)})
    if libraries:
        categories.append({"label": "Library Familiar in", "items": ", ".join(libraries)})
    if other:
        categories.append({"label": "Other Skills", "items": ", ".join(other)})

    return categories


def _parse_experience_block(text: str) -> Dict[str, Any]:
    """Parse an experience text block into structured data."""
    lines = [l.strip() for l in text.strip().split("\n") if l.strip()]
    result = {
        "organization": "",
        "location": "",
        "role": "",
        "dates": "",
        "bullets": [],
    }

    if not lines:
        return result

    # First line is usually the org/title
    result["organization"] = lines[0]

    for line in lines[1:]:
        if line.startswith(("-", "*", ">")):
            result["bullets"].append(line.lstrip("-*> ").strip())
        elif not result["role"]:
            result["role"] = line
        else:
            result["bullets"].append(line)

    return result


def _parse_education_block(text: str) -> list:
    """Parse education text into structured items."""
    items = []
    lines = [l.strip() for l in text.strip().split("\n") if l.strip()]

    current = None
    for line in lines:
        if line and not line.startswith(("-", "*", ">")):
            if current:
                items.append(current)
            current = {
                "institution": line,
                "location": "",
                "detail": "",
                "dates": "",
            }
        elif current and line.startswith(("-", "*")):
            detail = line.lstrip("-* ").strip()
            if not current["detail"]:
                current["detail"] = detail
            else:
                current["detail"] += "; " + detail

    if current:
        items.append(current)

    # If no structured items found, create one from the whole text
    if not items:
        items.append({
            "institution": text.split("\n")[0] if text else "Education",
            "location": "",
            "detail": text,
            "dates": "",
        })

    return items


def _parse_project_block(text: str) -> Dict[str, Any]:
    """Parse a project text block into structured data."""
    lines = [l.strip() for l in text.strip().split("\n") if l.strip()]
    result = {
        "name": "",
        "dates": "",
        "tech": "",
        "bullets": [],
    }

    if not lines:
        return result

    result["name"] = lines[0]

    for line in lines[1:]:
        if line.startswith(("-", "*", ">")):
            result["bullets"].append(line.lstrip("-*> ").strip())
        elif not result["tech"]:
            result["tech"] = line
        else:
            result["bullets"].append(line)

    return result
