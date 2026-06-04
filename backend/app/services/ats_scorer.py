"""
ATS Scorer â€” Pipeline 1
Scores a resume against a job description using HuggingFace API.
Returns a 5-category breakdown with missing keywords and suggestions.
"""
import re
import logging
from typing import Dict, List, Any, Tuple
from app.services.huggingface import hf_client

logger = logging.getLogger(__name__)


# Common tech skills and keywords for fallback extraction
COMMON_SKILLS = {
    "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust", "ruby",
    "react", "angular", "vue", "next.js", "node.js", "express", "django", "flask",
    "fastapi", "spring", "docker", "kubernetes", "aws", "azure", "gcp", "terraform",
    "ci/cd", "git", "github", "gitlab", "jenkins", "linux", "sql", "nosql",
    "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "graphql", "rest",
    "api", "microservices", "agile", "scrum", "jira", "figma", "html", "css",
    "sass", "tailwind", "bootstrap", "webpack", "vite", "machine learning", "ai",
    "deep learning", "nlp", "tensorflow", "pytorch", "pandas", "numpy", "scikit-learn",
    "data science", "data engineering", "etl", "spark", "hadoop", "kafka",
    "rabbitmq", "celery", "nginx", "apache", "cloudflare", "vercel", "netlify",
    "heroku", "firebase", "supabase", "prisma", "sqlalchemy", "oauth", "jwt",
    "unit testing", "pytest", "jest", "cypress", "selenium",
}


def extract_keywords_simple(text: str) -> set:
    """Fallback keyword extraction using regex matching against common skills."""
    text_lower = text.lower()
    found = set()
    for skill in COMMON_SKILLS:
        if skill in text_lower:
            found.add(skill)
    # Also extract capitalized terms (potential tools/technologies)
    words = re.findall(r'\b[A-Z][a-zA-Z+#.]+\b', text)
    for word in words:
        if len(word) >= 2:
            found.add(word.lower())
    return found


async def score_resume(resume_text: str, jd_text: str) -> Dict[str, Any]:
    """
    Score a resume against a job description.
    
    Pipeline:
    1. Extract keywords from both resume and JD
    2. Compute semantic similarity
    3. Get detailed analysis from Mistral
    4. Calculate 5-category breakdown
    
    Args:
        resume_text: Extracted text from resume
        jd_text: Job description text
    
    Returns:
        Structured score with breakdown, missing keywords, and suggestions
    """
    # Step 1: Extract keywords from resume and JD
    resume_keywords = extract_keywords_simple(resume_text)
    jd_keywords = extract_keywords_simple(jd_text)

    # Try HuggingFace NER for better extraction
    try:
        resume_entities = await hf_client.extract_keywords(resume_text)
        jd_entities = await hf_client.extract_keywords(jd_text)

        for entity in resume_entities:
            if entity.get("score", 0) > 0.7:
                resume_keywords.add(entity.get("word", "").lower().strip("#"))
        for entity in jd_entities:
            if entity.get("score", 0) > 0.7:
                jd_keywords.add(entity.get("word", "").lower().strip("#"))
    except Exception as e:
        print(f"[WARN] NER extraction failed, using fallback: {e}")

    # Calculate keyword match
    if jd_keywords:
        matched = resume_keywords.intersection(jd_keywords)
        missing = jd_keywords - resume_keywords
        keyword_match_score = min(100, (len(matched) / max(len(jd_keywords), 1)) * 100)
    else:
        matched = set()
        missing = set()
        keyword_match_score = 50.0

    # Step 2: Semantic similarity between resume and JD
    try:
        similarities = await hf_client.compute_similarity(
            source_sentence=jd_text[:500],
            sentences=[resume_text[:500]],
        )
        similarity_score = similarities[0] * 100 if similarities else 50.0
    except Exception as e:
        print(f"[WARN] Similarity computation failed: {e}")
        similarity_score = 50.0

    # Step 3: Detailed analysis from Mistral
    analysis = await _get_mistral_analysis(resume_text, jd_text)

    # Step 4: Calculate 5-category breakdown
    breakdown = _calculate_breakdown(
        keyword_match_score=keyword_match_score,
        similarity_score=similarity_score,
        resume_text=resume_text,
        analysis=analysis,
    )

    # Overall score (weighted average)
    overall = (
        breakdown["keyword_match"] * 0.30
        + breakdown["skills_gap"] * 0.25
        + breakdown["experience_relevance"] * 0.25
        + breakdown["formatting_score"] * 0.10
        + breakdown["impact_language"] * 0.10
    )

    return {
        "overall_score": round(overall, 1),
        "breakdown": {k: round(v, 1) for k, v in breakdown.items()},
        "missing_keywords": sorted(list(missing))[:20],
        "suggestions": analysis.get("suggestions", [
            "Add more relevant keywords from the job description",
            "Quantify your achievements with numbers and metrics",
            "Use strong action verbs at the start of bullet points",
        ]),
        "section_scores": analysis.get("section_scores", {
            "skills": {"score": breakdown["skills_gap"], "feedback": "Review skills section for JD alignment"},
            "experience": {"score": breakdown["experience_relevance"], "feedback": "Tailor experience to match job requirements"},
            "education": {"score": 75.0, "feedback": "Education section is acceptable"},
        }),
    }


async def _get_mistral_analysis(resume_text: str, jd_text: str) -> Dict:
    """Get detailed analysis from Mistral model."""
    prompt = f"""<s>[INST] You are an expert ATS (Applicant Tracking System) analyzer. Analyze this resume against the job description and provide structured feedback.

RESUME:
{resume_text[:2000]}

JOB DESCRIPTION:
{jd_text[:1500]}

Provide your analysis as JSON with these exact fields:
{{
    "suggestions": ["suggestion1", "suggestion2", "suggestion3", "suggestion4", "suggestion5"],
    "section_scores": {{
        "skills": {{"score": 0-100, "feedback": "brief feedback"}},
        "experience": {{"score": 0-100, "feedback": "brief feedback"}},
        "education": {{"score": 0-100, "feedback": "brief feedback"}}
    }},
    "experience_relevance": 0-100,
    "impact_language_score": 0-100
}}
[/INST]"""

    try:
        result = await hf_client.chat_completion_json(prompt)
        if isinstance(result, dict) and "suggestions" in result:
            return result
    except Exception as e:
        print(f"[WARN] Mistral analysis failed: {e}")

    return {}


def _calculate_breakdown(
    keyword_match_score: float,
    similarity_score: float,
    resume_text: str,
    analysis: Dict,
) -> Dict[str, float]:
    """Calculate the 5-category ATS score breakdown."""

    # 1. Keyword match (from direct comparison)
    keyword_match = min(100, keyword_match_score)

    # 2. Skills gap (from similarity + keyword overlap)
    skills_gap = min(100, (keyword_match_score * 0.6 + similarity_score * 0.4))

    # 3. Experience relevance (from Mistral or similarity)
    experience_relevance = analysis.get("experience_relevance", similarity_score)

    # 4. Formatting score (heuristic checks)
    formatting_score = _check_formatting(resume_text)

    # 5. Impact language (action verbs + quantified results)
    impact_score = analysis.get(
        "impact_language_score",
        _check_impact_language(resume_text),
    )

    return {
        "keyword_match": keyword_match,
        "skills_gap": skills_gap,
        "experience_relevance": float(experience_relevance),
        "formatting_score": formatting_score,
        "impact_language": float(impact_score),
    }


def _check_formatting(text: str) -> float:
    """Heuristic check for ATS-friendly formatting."""
    score = 100.0
    lines = text.split("\n")

    # Check for reasonable length
    if len(lines) < 10:
        score -= 20
    if len(lines) > 100:
        score -= 10

    # Check for section headers (common resume sections)
    sections = ["experience", "education", "skills", "summary", "objective", "projects", "certifications"]
    found_sections = sum(1 for s in sections if s in text.lower())
    if found_sections < 3:
        score -= 15
    elif found_sections >= 4:
        score += 0  # Already at baseline

    # Check for contact info patterns
    has_email = bool(re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', text))
    has_phone = bool(re.search(r'[\+]?[(]?[0-9]{3}[)]?[-\s.]?[0-9]{3}[-\s.]?[0-9]{4}', text))
    if not has_email:
        score -= 10
    if not has_phone:
        score -= 5

    return max(0, min(100, score))


def _check_impact_language(text: str) -> float:
    """Check for action verbs and quantified achievements."""
    action_verbs = [
        "achieved", "built", "created", "delivered", "developed", "designed",
        "engineered", "established", "implemented", "improved", "increased",
        "launched", "led", "managed", "optimized", "orchestrated", "reduced",
        "scaled", "spearheaded", "streamlined", "transformed",
    ]

    text_lower = text.lower()
    verb_count = sum(1 for verb in action_verbs if verb in text_lower)

    # Check for numbers/metrics
    number_count = len(re.findall(r'\d+[%$KkMm]|\d+\s*(?:percent|users|clients|projects|years)', text))

    # Score based on findings
    verb_score = min(50, verb_count * 5)
    number_score = min(50, number_count * 10)

    return min(100, verb_score + number_score)

