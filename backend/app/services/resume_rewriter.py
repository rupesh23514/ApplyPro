"""
Resume Rewriter â€” Pipeline 2
Rewrites resume sections using HuggingFace Mistral to optimize for ATS.
Provides before/after diff for each section.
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
    Rewrite a resume to better match a job description.
    
    Pipeline:
    1. Parse resume into structured sections via Mistral
    2. Rewrite each section for ATS optimization
    3. Return before/after for each section
    
    Args:
        resume_text: Original resume text
        jd_text: Target job description
        score_result: Optional previous ATS score for context
    
    Returns:
        Structured rewrite with before/after for each section
    """
    # Step 1: Parse resume into sections
    sections = await _parse_into_sections(resume_text)

    # Step 2: Rewrite each section
    rewritten = await _rewrite_sections(sections, jd_text, score_result)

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


async def _rewrite_sections(
    sections: Dict[str, str],
    jd_text: str,
    score_result: Optional[Dict] = None,
) -> Dict[str, Any]:
    """Rewrite each resume section for ATS optimization."""

    missing_keywords = []
    if score_result:
        missing_keywords = score_result.get("missing_keywords", [])

    # Build rewrite prompt
    missing_kw_str = ", ".join(missing_keywords[:15]) if missing_keywords else "N/A"

    prompt = f"""<s>[INST] You are an expert resume writer specializing in ATS optimization. Rewrite this resume to better match the job description.

ORIGINAL RESUME SECTIONS:
- Summary: {sections.get('summary', 'N/A')[:500]}
- Skills: {sections.get('skills', 'N/A')[:500]}
- Experience: {sections.get('experience', 'N/A')[:1000]}
- Education: {sections.get('education', 'N/A')[:300]}

TARGET JOB DESCRIPTION:
{jd_text[:1000]}

MISSING KEYWORDS TO INCORPORATE: {missing_kw_str}

INSTRUCTIONS:
1. Naturally incorporate missing keywords where relevant
2. Use strong action verbs (Engineered, Developed, Optimized, Led, etc.)
3. Add quantified results where possible (e.g., "improved performance by 40%")
4. Keep it professional and truthful
5. Make bullet points concise and impactful

Return JSON:
{{
    "summary": {{
        "original": "original summary text",
        "rewritten": "optimized summary text"
    }},
    "skills": {{
        "original": ["original", "skills"],
        "rewritten": ["optimized", "skills", "list"],
        "added": ["new", "relevant", "skills"]
    }},
    "experience": [
        {{
            "original": "original bullet point",
            "rewritten": "optimized bullet point with action verb and metrics"
        }}
    ],
    "education": {{
        "original": "original education",
        "rewritten": "optimized education"
    }}
}}
[/INST]"""

    try:
        result = await hf_client.chat_completion_json(prompt, max_tokens=2000)
        if isinstance(result, dict) and ("summary" in result or "experience" in result):
            # Ensure all sections have original/rewritten structure
            return _normalize_rewrite(result, sections)
    except Exception as e:
        print(f"[WARN] Rewrite failed: {e}")

    # Fallback: return originals with basic suggestions
    return _fallback_rewrite(sections, missing_keywords)


def _normalize_rewrite(result: Dict, original_sections: Dict) -> Dict[str, Any]:
    """Ensure rewrite result has consistent structure."""
    normalized = {}

    # Summary
    if "summary" in result:
        if isinstance(result["summary"], dict):
            normalized["summary"] = result["summary"]
        else:
            normalized["summary"] = {
                "original": original_sections.get("summary", ""),
                "rewritten": str(result["summary"]),
            }
    else:
        normalized["summary"] = {
            "original": original_sections.get("summary", ""),
            "rewritten": original_sections.get("summary", ""),
        }

    # Skills
    if "skills" in result:
        if isinstance(result["skills"], dict):
            normalized["skills"] = result["skills"]
        else:
            normalized["skills"] = {
                "original": original_sections.get("skills", "").split(", "),
                "rewritten": result["skills"] if isinstance(result["skills"], list) else str(result["skills"]).split(", "),
                "added": [],
            }
    else:
        normalized["skills"] = {
            "original": original_sections.get("skills", "").split(", "),
            "rewritten": original_sections.get("skills", "").split(", "),
            "added": [],
        }

    # Experience
    if "experience" in result:
        if isinstance(result["experience"], list):
            normalized["experience"] = result["experience"]
        else:
            normalized["experience"] = [{
                "original": original_sections.get("experience", ""),
                "rewritten": str(result["experience"]),
            }]
    else:
        normalized["experience"] = [{
            "original": original_sections.get("experience", ""),
            "rewritten": original_sections.get("experience", ""),
        }]

    # Education
    if "education" in result:
        if isinstance(result["education"], dict):
            normalized["education"] = result["education"]
        else:
            normalized["education"] = {
                "original": original_sections.get("education", ""),
                "rewritten": str(result["education"]),
            }
    else:
        normalized["education"] = {
            "original": original_sections.get("education", ""),
            "rewritten": original_sections.get("education", ""),
        }

    # Preserve name and contact
    normalized["name"] = original_sections.get("name", "")
    normalized["contact"] = original_sections.get("contact", "")

    return normalized


def _fallback_rewrite(sections: Dict, missing_keywords: List[str]) -> Dict[str, Any]:
    """Fallback rewrite when Mistral fails."""
    kw_str = ", ".join(missing_keywords[:5])

    return {
        "name": sections.get("name", ""),
        "contact": sections.get("contact", ""),
        "summary": {
            "original": sections.get("summary", ""),
            "rewritten": sections.get("summary", "") + f"\nKey skills: {kw_str}" if kw_str else sections.get("summary", ""),
        },
        "skills": {
            "original": sections.get("skills", "").split(", "),
            "rewritten": sections.get("skills", "").split(", ") + missing_keywords[:5],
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
    }

