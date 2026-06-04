"""
Resume Rewriter — Pipeline 2
Rewrites resume into a fully structured ATS-optimized format using HuggingFace Mistral.
Outputs structured JSON ready for PDF generation, plus before/after diffs.
"""
import json
from typing import Dict, List, Any, Optional
from app.services.huggingface import hf_client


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
{resume_text[:3000]}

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
        print(f"[WARN] Section parsing failed: {e}")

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

    prompt = f"""<s>[INST] You are a professional resume formatter and ATS optimization expert. Rewrite the resume below into a fully structured, ATS-optimized format.

ORIGINAL RESUME TEXT:
{resume_text[:3000]}

TARGET JOB DESCRIPTION:
{jd_text[:1000]}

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
[/INST]"""

    try:
        result = await hf_client.chat_completion_json(prompt, max_tokens=2500)
        if isinstance(result, dict) and ("name" in result or "experience_items" in result):
            return _normalize_full_rewrite(result, sections)
    except Exception as e:
        print(f"[WARN] Full ATS rewrite failed: {e}")

    # Fallback: return originals with basic structure
    return _fallback_rewrite(sections, missing_keywords)


def _normalize_full_rewrite(result: Dict, original_sections: Dict) -> Dict[str, Any]:
    """Ensure the full rewrite result has consistent structure for both PDF and diff view."""
    normalized = {}

    # ---- Identity fields ----
    normalized["name"] = result.get("name", original_sections.get("name", "Your Name"))
    normalized["tagline"] = result.get("tagline", "")
    normalized["email"] = result.get("email", "")
    normalized["phone"] = result.get("phone", "")
    normalized["links"] = result.get("links", [])

    # ---- Contact parsing fallback ----
    contact = original_sections.get("contact", "")
    if contact and not normalized["email"]:
        _parse_contact_string(normalized, contact)

    # ---- Structured sections for PDF template ----
    normalized["education_items"] = result.get("education_items", [])
    normalized["experience_items"] = result.get("experience_items", [])
    normalized["project_items"] = result.get("project_items", [])
    normalized["certifications"] = result.get("certifications", [])
    normalized["skills_categories"] = result.get("skills_categories", [])
    normalized["interests"] = result.get("interests", [])
    normalized["leadership"] = result.get("leadership", [])
    normalized["achievements"] = result.get("achievements", [])
    normalized["objective"] = result.get("objective", "")

    # ---- Before/after diff fields (for frontend diff view) ----

    # Summary
    summary = result.get("summary", {})
    if isinstance(summary, dict):
        normalized["summary"] = {
            "original": summary.get("original", original_sections.get("summary", "")),
            "rewritten": summary.get("rewritten", summary.get("original", "")),
        }
    else:
        normalized["summary"] = {
            "original": original_sections.get("summary", ""),
            "rewritten": str(summary),
        }

    # Skills
    skills = result.get("skills", {})
    if isinstance(skills, dict):
        normalized["skills"] = {
            "original": skills.get("original", []),
            "rewritten": skills.get("rewritten", []),
            "added": skills.get("added", []),
        }
    else:
        orig_skills = original_sections.get("skills", "").split(", ")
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
            "original": original_sections.get("experience", ""),
            "rewritten": str(experience),
        }]

    # Education (diff view)
    education = result.get("education", {})
    if isinstance(education, dict):
        normalized["education"] = {
            "original": education.get("original", original_sections.get("education", "")),
            "rewritten": education.get("rewritten", education.get("original", "")),
        }
    else:
        normalized["education"] = {
            "original": original_sections.get("education", ""),
            "rewritten": str(education),
        }

    # Changes made
    normalized["changes_made"] = result.get("changes_made", [
        "Resume reformatted into ATS-optimized structure",
        "Technical skills organized into categorized groups",
        "Experience bullets optimized with strong action verbs",
    ])

    # Preserve contact for backward compatibility
    normalized["contact"] = original_sections.get("contact", "")

    return normalized


def _parse_contact_string(context: Dict[str, Any], contact: str):
    """Extract email and phone from contact string."""
    import re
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
    name = sections.get("name", "Your Name")
    contact = sections.get("contact", "")
    email = ""
    phone = ""

    import re
    email_match = re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', contact)
    if email_match:
        email = email_match.group()
    phone_match = re.search(r'[\+]?[\d\s\-\(\)]{10,}', contact)
    if phone_match:
        phone = phone_match.group().strip()

    # Parse experience into structured items
    experience_items = []
    exp_text = sections.get("experience", "")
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
    edu_text = sections.get("education", "")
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
    skills_list = [s.strip() for s in sections.get("skills", "").split(",") if s.strip()]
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
        "summary": {
            "original": sections.get("summary", ""),
            "rewritten": sections.get("summary", "") + (f"\nKey skills: {kw_str}" if kw_str else ""),
        },
        "skills": {
            "original": skills_list,
            "rewritten": all_skills,
            "added": missing_keywords[:5],
        },
        "experience": [{
            "original": sections.get("experience", ""),
            "rewritten": sections.get("experience", ""),
        }],
        "education": {
            "original": sections.get("education", ""),
            "rewritten": sections.get("education", ""),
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
