"""
PDF Generator — Creates professional resume PDFs from rewrite data.
Uses Jinja2 for templating and WeasyPrint for HTML→PDF conversion.
"""
import io
from typing import Dict, Any
from jinja2 import Environment, FileSystemLoader, select_autoescape
from pathlib import Path

# Template directory
TEMPLATE_DIR = Path(__file__).parent.parent / "templates"


def generate_resume_pdf(rewrite_data: Dict[str, Any]) -> bytes:
    """
    Generate a professional PDF resume from rewrite data.
    
    Args:
        rewrite_data: Structured rewrite with sections
    
    Returns:
        PDF file as bytes
    """
    # Setup Jinja2
    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template("resume_template.html")

    # Prepare template data
    context = _prepare_context(rewrite_data)

    # Render HTML
    html_content = template.render(**context)

    # Convert to PDF
    try:
        from weasyprint import HTML
        pdf_bytes = HTML(string=html_content).write_pdf()
        return pdf_bytes
    except ImportError:
        print("⚠️ WeasyPrint not installed. Returning HTML instead.")
        return html_content.encode("utf-8")
    except Exception as e:
        print(f"❌ PDF generation error: {e}")
        # Return HTML as fallback
        return html_content.encode("utf-8")


def _prepare_context(rewrite_data: Dict[str, Any]) -> Dict[str, Any]:
    """Prepare template context from rewrite data."""
    context = {
        "name": rewrite_data.get("name", "Your Name"),
        "contact": rewrite_data.get("contact", ""),
        "summary": "",
        "skills": [],
        "experience": [],
        "education": "",
        "certifications": rewrite_data.get("certifications", ""),
        "projects": rewrite_data.get("projects", ""),
    }

    # Summary — use rewritten version
    summary = rewrite_data.get("summary", {})
    if isinstance(summary, dict):
        context["summary"] = summary.get("rewritten", summary.get("original", ""))
    else:
        context["summary"] = str(summary)

    # Skills — use rewritten list
    skills = rewrite_data.get("skills", {})
    if isinstance(skills, dict):
        context["skills"] = skills.get("rewritten", skills.get("original", []))
    elif isinstance(skills, list):
        context["skills"] = skills
    else:
        context["skills"] = str(skills).split(", ")

    # Experience — use rewritten bullets
    experience = rewrite_data.get("experience", [])
    if isinstance(experience, list):
        context["experience"] = [
            item.get("rewritten", item.get("original", ""))
            if isinstance(item, dict) else str(item)
            for item in experience
        ]
    else:
        context["experience"] = [str(experience)]

    # Education — use rewritten
    education = rewrite_data.get("education", {})
    if isinstance(education, dict):
        context["education"] = education.get("rewritten", education.get("original", ""))
    else:
        context["education"] = str(education)

    return context
