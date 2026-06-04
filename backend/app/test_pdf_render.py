"""
Quick test: Render the resume template to HTML and generate a PDF.
Run from the backend directory:  python -m app.test_pdf_render
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.pdf_generator import generate_resume_pdf

# Sample data matching the structured format from resume_rewriter
sample_data = {
    "name": "RUPESH K R",
    "tagline": "B.Tech IT Student | Full Stack Developer | AWS Certified",
    "email": "ramalingamrupesh6@gmail.com",
    "phone": "9361484462",
    "links": [
        {"label": "LinkedIn", "url": "https://www.linkedin.com/in/rupesh-k-r-a6578a347/", "display": "https://linkedin.com/in/rupesh-k-r"},
        {"label": "GitHub", "url": "https://github.com/rupesh23514", "display": "https://github.com/rupesh23514"},
    ],
    "education_items": [
        {
            "institution": "KONGU ENGINEERING COLLEGE",
            "location": "Erode, Tamil Nadu",
            "detail": "Bachelor of Information Technology CGPA: 7.28",
            "dates": "2022 - 2027",
        },
        {
            "institution": "AVP TRUST SCHOOL",
            "location": "Tamil Nadu",
            "detail": "HSC Percentage: 78%",
            "dates": "2020 - 2021",
        },
    ],
    "experience_items": [],
    "project_items": [
        {
            "name": "TicketiFy — Event Ticketing System",
            "dates": "2024",
            "tech": "Node.js, Express, MongoDB, JavaScript",
            "bullets": [
                "Built a modern web platform for event publishing, ticket booking, and attendee management",
                "Implemented real-time seat availability tracking and secure payment integration",
            ],
            "link": "https://github.com/rupesh23514/Event-Ticketing-System",
        },
        {
            "name": "Online Food Ordering & Delivery System",
            "dates": "2024",
            "tech": "Node.js, Express, MongoDB",
            "bullets": [
                "Engineered a full-stack food delivery application with real-time order status and delivery tracking",
            ],
            "link": "",
        },
        {
            "name": "Resume Score Checker",
            "dates": "2024",
            "tech": "Python, NLP, Machine Learning",
            "bullets": [
                "Developed a Python-based tool to analyze and score resumes against job descriptions for ATS compatibility",
            ],
            "link": "https://github.com/rupesh23514/Resume-Score",
        },
        {
            "name": "MediPredict — Patient Report Disease Analyzer",
            "dates": "2024",
            "tech": "Python, Machine Learning, NLP",
            "bullets": [
                "Built a machine learning model to analyze patient medical reports and predict potential diseases including Diabetes, Heart Disease, and Kidney Disorders",
            ],
            "link": "https://github.com/rupesh23514/MediPredict",
        },
    ],
    "certifications": [
        "AWS Certified Cloud Practitioner: Amazon Web Services — Cloud architecture fundamentals, AWS services, security, and pricing",
        "Oracle APEX Cloud Developer Certified: Oracle — Low-code application development on Oracle Cloud",
    ],
    "skills_categories": [
        {"label": "Languages", "items": "Java, Python, SQL"},
        {"label": "Frontend", "items": "HTML, CSS, JavaScript"},
        {"label": "Backend", "items": "Node.js, Express.js"},
        {"label": "Cloud & Database", "items": "AWS, MySQL, MongoDB"},
        {"label": "Tools Familiar in", "items": "Git, GitHub, DevOps, Cybersecurity"},
    ],
    "interests": [
        "Full Stack Development",
        "DevOps & Cloud Computing",
        "Cybersecurity",
    ],
    "leadership": [
        {"text": "Professional: Collaborative working, Adaptability", "dates": ""},
    ],
    "achievements": [],
    "objective": "Seeking a challenging position in a reputed organization where I can learn new skills, expand my knowledge, and leverage my learnings to contribute to organizational growth",
    "summary": {
        "original": "",
        "rewritten": "",
    },
    "skills": {
        "original": ["Java", "Python", "SQL", "HTML", "CSS"],
        "rewritten": ["Java", "Python", "SQL", "HTML", "CSS", "Node.js"],
        "added": ["Node.js"],
    },
}


def main():
    print("Generating PDF from sample data...")
    try:
        pdf_bytes = generate_resume_pdf(sample_data)
        out_path = os.path.join(os.path.dirname(__file__), "test_output.pdf")
        with open(out_path, "wb") as f:
            f.write(pdf_bytes)
        print(f"[OK] PDF saved to: {out_path}  ({len(pdf_bytes)} bytes)")
    except Exception as e:
        print(f"[FAIL] {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
