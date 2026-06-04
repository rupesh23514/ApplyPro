"""
Resume Rewriter — Pipeline 2
Rewrites resume into a fully structured ATS-optimized format using HuggingFace Mistral.
Outputs structured JSON ready for PDF generation, plus before/after diffs.
"""
import json
import re
import logging
from typing import Dict, List, Any, Optional
from app.services.huggingface import hf_client

logger = logging.getLogger(__name__)


async def rewrite_resume(
    resume_text: str,
    jd_text: str,
    score_result: Optional[Dict] = None,
) -> Dict[str, Any]:
    """
    Rewrite a resume into ATS-optimized structured format.

    Pipeline:
    1. Parse resume into structured sections via Mistral
    2. Full ATS rewrite — produces complete structured resume
    3. Return structured data ready for PDF template + before/after diffs

    Args:
        resume_text: Original resume text
        jd_text: Target job description
        score_result: Optional previous ATS score for context

    Returns:
        Fully structured rewrite data with all resume sections
    """
    # Step 1: Parse resume into sections (for original reference)
    sections = await _parse_into_sections(resume_text)

    # Step 2: Full ATS rewrite
    rewritten = await _full_ats_rewrite(resume_text, sections, jd_text, score_result)

    return rewritten


async def _parse_into_sections(resume_text: str) -> Dict[str, str]:
    """Parse resume text into structured sections using Mistral."""
    prompt = f"""<s>[INST] You are a resume parser. Extract the following sections from this resume. If a section is not found, use an empty string.

RESUME:
{resume_text[:2500]}

Return JSON with these exact keys:
{{
    "name": "Full Name",
    "contact": "email, phone, linkedin, etc.",
    "summary": "Professional summary or objective",
    "skills": "All skills listed",
    "experience": "All work experience entries",
    "education": "Education entries",
    "certifications": "Any certifications",
    "projects": "Any projects listed"
}}
[/INST]"""

    try:
        result = await hf_client.chat_completion_json(prompt)
        if isinstance(result, dict) and "name" in result:
            return result
    except Exception as e:
        logger.warning("Section parsing failed: %s", e)

    # Fallback: simple heuristic parsing
    return _parse_sections_heuristic(resume_text)


def _parse_sections_heuristic(text: str) -> Dict[str, str]:
    """Fallback section parser using common resume headers."""
    sections = {
        "name": "",
        "contact": "",
        "summary": "",
        "skills": "",
        "experience": "",
        "education": "",
        "certifications": "",
        "projects": "",
    }

    lines = text.split("\n")
    current_section = "name"

    section_headers = {
        "summary": ["summary", "objective", "about", "profile", "overview"],
        "skills": ["skills", "technical skills", "technologies", "competencies", "tools"],
        "experience": ["experience", "work experience", "employment", "work history", "professional experience"],
        "education": ["education", "academic", "qualifications", "degrees"],
        "certifications": ["certifications", "certificates", "licenses", "awards"],
        "projects": ["projects", "portfolio", "personal projects", "key projects"],
    }

    for i, line in enumerate(lines):
        line_lower = line.lower().strip()

        # First non-empty line is likely the name
        if i == 0 and line.strip():
            sections["name"] = line.strip()
            continue

        # Check for section headers
        for section, keywords in section_headers.items():
            if any(kw in line_lower for kw in keywords) and len(line_lower) < 50:
                current_section = section
                break

        # Add content to current section
        if line.strip():
            sections[current_section] += line.strip() + "\n"

    return {k: v.strip() for k, v in sections.items()}


def _safe_str(value: Any, default: str = "") -> str:
    """Safely convert a value to string, replacing None with default."""
    if value is None:
        return default
    return str(value)


def _safe_list(value: Any) -> list:
    """Safely convert a value to list, replacing None with empty list."""
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        return [item.strip() for item in value.split("\n") if item.strip()]
    return []


async def _full_ats_rewrite(
    resume_text: str,
    sections: Dict[str, str],
    jd_text: str,
    score_result: Optional[Dict] = None,
) -> Dict[str, Any]:
    """Perform a complete ATS rewrite of the resume."""

    missing_keywords = []
    if score_result:
        missing_keywords = score_result.get("missing_keywords", [])

    missing_kw_str = ", ".join(missing_keywords[:15]) if missing_keywords else "N/A"

    # Use smarter truncation — prioritize content
    resume_truncated = resume_text[:2500]
    jd_truncated = jd_text[:800]

    prompt = f"""<s>[INST] You are a professional resume formatter and ATS optimization expert. Rewrite the resume below into a fully structured, ATS-optimized format.

ORIGINAL RESUME TEXT:
{resume_truncated}

TARGET JOB DESCRIPTION:
{jd_truncated}

MISSING KEYWORDS TO INCORPORATE: {missing_kw_str}

FORMAT RULES:

Header:
- Name on first line (largest text)
- Title/tagline + Email on second line, email right-aligned
- LinkedIn + Mobile on third line, mobile right-aligned
- GitHub and other links on separate lines below

Section order (only include sections with content):
EDUCATION, EXPERIENCE, PROJECTS, CERTIFICATIONS, TECHNICAL SKILLS, AREA OF INTEREST, LEADERSHIP QUALITY, ACHIEVEMENTS, SKILLS OBJECTIVE

EDUCATION:
- Institution bold, location right-aligned
- Bullet (solid) for degree/percentage/CGPA, dates right-aligned
- Most recent first
- Dates can be just years (2022 - 2027) or Mon Year - Mon Year

EXPERIENCE:
- Company name bold, location right-aligned
- Role title, dates right-aligned
- Hollow circle bullets for each point
- Last bullet: Tech Stack: tool1, tool2
- Start every bullet with a strong action verb

PROJECTS:
- Project name bold (with subtitle after dash if any), date right-aligned
- Second line: comma-separated tech stack (no bullets)
- Max 2 hollow circle bullets per project describing what it does
- If project has a GitHub link, add it as: Link: URL

CERTIFICATIONS:
- Plain bullet per cert
- Format: Cert Name: Platform — one line description

TECHNICAL SKILLS:
- Plain bullet per category
- Format: Category: value1, value2, value3
- Use appropriate category labels from the resume (e.g. Languages, Frontend, Backend, Cloud & Database, Tools Familiar in, Library Familiar in, etc.)
- Preserve the original category groupings if they exist

AREA OF INTEREST / LEADERSHIP QUALITY:
- Plain bullet per item, one line each

SKILLS OBJECTIVE (if resume has an objective/summary):
- Plain bullet, one or two lines describing career objective

REWRITING RULES:
1. DO NOT invent facts, numbers, or experience not in the original
2. Replace weak verbs (worked on, helped, did) with strong action verbs (built, engineered, designed, developed, implemented, led, optimized)
3. Remove filler phrases: "responsible for", "assisted with", "involved in"
4. Keep every bullet to max 2 lines
5. Preserve all technical terms, tool names, links, URLs exactly as written
6. Format dates consistently — use year only (2022 - 2027) or Mon Year - Mon Year
7. If content is very long, trim low-value bullets to keep it clean
8. Naturally incorporate missing keywords where relevant

Return ONLY valid JSON with this exact structure:
{{
    "name": "Full Name from resume",
    "tagline": "B.Tech Student | Full Stack Developer | AWS Certified",
    "email": "email@example.com",
    "phone": "phone number",
    "links": [
        {{"label": "LinkedIn", "url": "https://linkedin.com/in/...", "display": "https://linkedin.com/in/..."}},
        {{"label": "GitHub", "url": "https://github.com/...", "display": "https://github.com/..."}}  
    ],
    "education_items": [
        {{
            "institution": "University Name",
            "location": "City, State",
            "detail": "Bachelor of Information Technology. CGPA: 7.28",
            "dates": "2022 - 2027"
        }}
    ],
    "experience_items": [
        {{
            "organization": "Company Name",
            "location": "City, State",
            "role": "Role Title",
            "dates": "Apr 2025 - Oct 2025",
            "bullets": [
                "Engineered machine learning models for pattern recognition",
                "Tech Stack: Python, TensorFlow, scikit-learn"
            ]
        }}
    ],
    "project_items": [
        {{
            "name": "TicketiFy — Event Ticketing System",
            "dates": "2024",
            "tech": "Node.js, Express, MongoDB, JavaScript",
            "bullets": [
                "Built a modern event ticketing platform handling publishing, ticket booking, and attendee management with real-time seat availability"
            ],
            "link": "https://github.com/user/repo"
        }}
    ],
    "certifications": [
        "AWS Certified Cloud Practitioner: Amazon Web Services — Fundamentals of cloud architecture, AWS services, security, and pricing models"
    ],
    "skills_categories": [
        {{"label": "Languages", "items": "Java, Python, SQL"}},
        {{"label": "Frontend", "items": "HTML, CSS, JavaScript"}},
        {{"label": "Backend", "items": "Node.js, Express.js"}},
        {{"label": "Cloud & Database", "items": "AWS, MySQL, MongoDB"}},
        {{"label": "Tools Familiar in", "items": "Git, GitHub"}}
    ],
    "interests": ["Full Stack Development", "DevOps & Cloud Computing"],
    "leadership": [
        {{"text": "Professional: Collaborative working, Adaptability", "dates": ""}}
    ],
    "achievements": [
        "Achievement description here"
    ],
    "objective": "Seeking a challenging position in a reputed organization where I can learn new skills and contribute to growth",
    "summary": {{
        "original": "original summary text if any",
        "rewritten": "optimized summary text"
    }},
    "skills": {{
        "original": ["original", "skills"],
        "rewritten": ["optimized", "skills"],
        "added": ["new", "relevant", "skills"]
    }},
    "experience": [
        {{
            "original": "original experience text",
            "rewritten": "optimized experience text"
        }}
    ],
    "education": {{
        "original": "original education text",
        "rewritten": "optimized education text"
    }},
    "changes_made": [
        "Specific improvement 1",
        "Specific improvement 2",
        "Specific improvement 3"
    ]
}}

IMPORTANT NOTES:
- Include project_items with a "link" field if the project has a GitHub URL
- Use the EXACT skill category labels from the original resume (Languages, Frontend, Backend, Cloud & Database, etc.) — do NOT force them into Languages/Tools/Library
- Include "objective" field if the resume has a career objective or skills objective section
- The JSON must include BOTH structured resume fields AND before/after diff fields
- Keep changes_made to 3-5 specific improvements
- All string fields must be strings (never null)
- All array fields must be arrays (never null)
[/INST]"""

    try:
        result = await hf_client.chat_completion_json(prompt, max_tokens=2500)
        if isinstance(result, dict) and ("name" in result or "experience_items" in result):
            return _normalize_full_rewrite(result, sections)
    except Exception as e:
        logger.warning("Full ATS rewrite failed: %s", e)

    # Fallback: return originals with basic structure
    return _fallback_rewrite(sections, missing_keywords)


def _normalize_full_rewrite(result: Dict, original_sections: Dict) -> Dict[str, Any]:
    """Ensure the full rewrite result has consistent structure for both PDF and diff view."""
    normalized = {}

    # ---- Identity fields (use _safe_str for None protection) ----
    normalized["name"] = _safe_str(
        result.get("name", original_sections.get("name", "Your Name")),
        "Your Name",
    )
    normalized["tagline"] = _safe_str(result.get("tagline", ""))
    normalized["email"] = _safe_str(result.get("email", ""))
    normalized["phone"] = _safe_str(result.get("phone", ""))
    normalized["links"] = _safe_list(result.get("links", []))

    # ---- Contact parsing fallback ----
    contact = _safe_str(original_sections.get("contact", ""))
    if contact and not normalized["email"]:
        _parse_contact_string(normalized, contact)

    # ---- Structured sections for PDF template ----
    # Normalize each item in lists to ensure no None fields
    edu_items = _safe_list(result.get("education_items", []))
    normalized["education_items"] = [
        _normalize_edu_item(item) for item in edu_items if isinstance(item, dict)
    ]

    exp_items = _safe_list(result.get("experience_items", []))
    normalized["experience_items"] = [
        _normalize_exp_item(item) for item in exp_items if isinstance(item, dict)
    ]

    proj_items = _safe_list(result.get("project_items", []))
    normalized["project_items"] = [
        _normalize_proj_item(item) for item in proj_items if isinstance(item, dict)
    ]

    certs = result.get("certifications", [])
    if isinstance(certs, list):
        normalized["certifications"] = [_safe_str(c) for c in certs if c]
    elif isinstance(certs, str):
        normalized["certifications"] = [c.strip() for c in certs.split("\n") if c.strip()]
    else:
        normalized["certifications"] = []

    skills_cats = _safe_list(result.get("skills_categories", []))
    normalized["skills_categories"] = [
        cat for cat in skills_cats
        if isinstance(cat, dict) and "label" in cat
    ]

    normalized["interests"] = [_safe_str(i) for i in _safe_list(result.get("interests", []))]
    normalized["leadership"] = _safe_list(result.get("leadership", []))
    normalized["achievements"] = [_safe_str(a) for a in _safe_list(result.get("achievements", []))]
    normalized["objective"] = _safe_str(result.get("objective", ""))

    # ---- Before/after diff fields (for frontend diff view) ----

    # Summary
    summary = result.get("summary", {})
    if isinstance(summary, dict):
        normalized["summary"] = {
            "original": _safe_str(summary.get("original", original_sections.get("summary", ""))),
            "rewritten": _safe_str(summary.get("rewritten", summary.get("original", ""))),
        }
    else:
        normalized["summary"] = {
            "original": _safe_str(original_sections.get("summary", "")),
            "rewritten": _safe_str(summary),
        }

    # Skills
    skills = result.get("skills", {})
    if isinstance(skills, dict):
        normalized["skills"] = {
            "original": _safe_list(skills.get("original", [])),
            "rewritten": _safe_list(skills.get("rewritten", [])),
            "added": _safe_list(skills.get("added", [])),
        }
    else:
        orig_skills = _safe_str(original_sections.get("skills", "")).split(", ")
        normalized["skills"] = {
            "original": orig_skills,
            "rewritten": orig_skills,
            "added": [],
        }

    # Experience (diff view)
    experience = result.get("experience", [])
    if isinstance(experience, list):
        normalized["experience"] = experience
    else:
        normalized["experience"] = [{
            "original": _safe_str(original_sections.get("experience", "")),
            "rewritten": _safe_str(experience),
        }]

    # Education (diff view)
    education = result.get("education", {})
    if isinstance(education, dict):
        normalized["education"] = {
            "original": _safe_str(education.get("original", original_sections.get("education", ""))),
            "rewritten": _safe_str(education.get("rewritten", education.get("original", ""))),
        }
    else:
        normalized["education"] = {
            "original": _safe_str(original_sections.get("education", "")),
            "rewritten": _safe_str(education),
        }

    # Changes made
    normalized["changes_made"] = _safe_list(result.get("changes_made")) or [
        "Resume reformatted into ATS-optimized structure",
        "Technical skills organized into categorized groups",
        "Experience bullets optimized with strong action verbs",
    ]

    # Preserve contact for backward compatibility
    normalized["contact"] = _safe_str(original_sections.get("contact", ""))

    return normalized


def _normalize_edu_item(item: Dict) -> Dict[str, Any]:
    """Ensure education item has all required fields with no None values."""
    return {
        "institution": _safe_str(item.get("institution", "")),
        "location": _safe_str(item.get("location", "")),
        "detail": _safe_str(item.get("detail", "")),
        "dates": _safe_str(item.get("dates", "")),
    }


def _normalize_exp_item(item: Dict) -> Dict[str, Any]:
    """Ensure experience item has all required fields with no None values."""
    bullets = item.get("bullets", [])
    if bullets is None:
        bullets = []
    if isinstance(bullets, str):
        bullets = [b.strip() for b in bullets.split("\n") if b.strip()]
    # Cap each bullet to 200 chars
    bullets = [_safe_str(b)[:200] for b in bullets if b]
    return {
        "organization": _safe_str(item.get("organization", "")),
        "location": _safe_str(item.get("location", "")),
        "role": _safe_str(item.get("role", "")),
        "dates": _safe_str(item.get("dates", "")),
        "bullets": bullets,
    }


def _normalize_proj_item(item: Dict) -> Dict[str, Any]:
    """Ensure project item has all required fields with no None values."""
    bullets = item.get("bullets", [])
    if bullets is None:
        bullets = []
    if isinstance(bullets, str):
        bullets = [b.strip() for b in bullets.split("\n") if b.strip()]
    # Cap each bullet to 200 chars
    bullets = [_safe_str(b)[:200] for b in bullets if b]
    return {
        "name": _safe_str(item.get("name", "")),
        "dates": _safe_str(item.get("dates", "")),
        "tech": _safe_str(item.get("tech", "")),
        "bullets": bullets,
        "link": _safe_str(item.get("link", "")),
    }


def _parse_contact_string(context: Dict[str, Any], contact: str):
    """Extract email and phone from contact string."""
    email_match = re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', contact)
    if email_match:
        context["email"] = email_match.group()

    phone_match = re.search(r'[\+]?[\d\s\-\(\)]{10,}', contact)
    if phone_match:
        context["phone"] = phone_match.group().strip()


def _fallback_rewrite(sections: Dict, missing_keywords: List[str]) -> Dict[str, Any]:
    """Fallback rewrite when Mistral fails — returns structured data from heuristic parsing."""
    kw_str = ", ".join(missing_keywords[:5])

    # Build basic structured data from parsed sections
    name = _safe_str(sections.get("name", "Your Name"), "Your Name")
    contact = _safe_str(sections.get("contact", ""))
    email = ""
    phone = ""

    email_match = re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', contact)
    if email_match:
        email = email_match.group()
    phone_match = re.search(r'[\+]?[\d\s\-\(\)]{10,}', contact)
    if phone_match:
        phone = phone_match.group().strip()

    # Parse experience into structured items
    experience_items = []
    exp_text = _safe_str(sections.get("experience", ""))
    if exp_text:
        exp_lines = [l.strip() for l in exp_text.split("\n") if l.strip()]
        current_exp = None
        for line in exp_lines:
            if line and not line.startswith(("-", "*", ">")):
                if current_exp:
                    experience_items.append(current_exp)
                current_exp = {
                    "organization": line,
                    "location": "",
                    "role": "",
                    "dates": "",
                    "bullets": [],
                }
            elif current_exp and line.startswith(("-", "*", ">")):
                current_exp["bullets"].append(line.lstrip("-*> ").strip())
            elif current_exp and not current_exp["role"]:
                current_exp["role"] = line
        if current_exp:
            experience_items.append(current_exp)

    # Parse education into structured items
    education_items = []
    edu_text = _safe_str(sections.get("education", ""))
    if edu_text:
        edu_lines = [l.strip() for l in edu_text.split("\n") if l.strip()]
        current_edu = None
        for line in edu_lines:
            if line and not line.startswith(("-", "*")):
                if current_edu:
                    education_items.append(current_edu)
                current_edu = {
                    "institution": line,
                    "location": "",
                    "detail": "",
                    "dates": "",
                }
            elif current_edu and line.startswith(("-", "*")):
                detail = line.lstrip("-* ").strip()
                current_edu["detail"] = (current_edu["detail"] + "; " + detail).strip("; ")
        if current_edu:
            education_items.append(current_edu)

    # Parse skills into categories
    skills_list = [s.strip() for s in _safe_str(sections.get("skills", "")).split(",") if s.strip()]
    all_skills = skills_list + missing_keywords[:5]

    # Categorize skills
    skills_categories = _categorize_skills_fallback(all_skills)

    return {
        "name": name,
        "tagline": "",
        "email": email,
        "phone": phone,
        "links": [],
        "contact": contact,
        "education_items": education_items,
        "experience_items": experience_items,
        "project_items": [],
        "certifications": [],
        "skills_categories": skills_categories,
        "interests": [],
        "leadership": [],
        "achievements": [],
        "objective": "",
        "summary": {
            "original": _safe_str(sections.get("summary", "")),
            "rewritten": _safe_str(sections.get("summary", "")) + (f"\nKey skills: {kw_str}" if kw_str else ""),
        },
        "skills": {
            "original": skills_list,
            "rewritten": all_skills,
            "added": missing_keywords[:5],
        },
        "experience": [{
            "original": _safe_str(sections.get("experience", "")),
            "rewritten": _safe_str(sections.get("experience", "")),
        }],
        "education": {
            "original": _safe_str(sections.get("education", "")),
            "rewritten": _safe_str(sections.get("education", "")),
        },
        "changes_made": [
            "Resume parsed into structured ATS format",
            f"Added {len(missing_keywords[:5])} missing keywords to skills" if missing_keywords else "No keyword changes needed",
            "Organized content into standard resume sections",
        ],
    }


def _categorize_skills_fallback(skills: list) -> list:
    """Group skills into categories for the PDF template."""
    if not skills:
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
        if not skill_lower:
            continue
        if any(kw in skill_lower for kw in lang_keywords):
            languages.append(skill.strip())
        elif any(kw in skill_lower for kw in tool_keywords):
            tools.append(skill.strip())
        elif any(kw in skill_lower for kw in lib_keywords):
            libraries.append(skill.strip())
        else:
            other.append(skill.strip())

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
