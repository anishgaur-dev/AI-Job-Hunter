
import re
from pypdf import PdfReader


# Skills to identify in your resume and job descriptions
SKILL_KEYWORDS = {
    "Python": ["python"],
    "Java": ["java"],
    "JavaScript": ["javascript"],
    "HTML": ["html"],
    "CSS": ["css"],
    "Bootstrap": ["bootstrap"],
    "Node.js": ["node.js", "nodejs"],
    "Django": ["django"],
    "React": ["react", "react.js"],
    "MongoDB": ["mongodb"],
    "MySQL": ["mysql"],
    "SQL": ["sql"],
    "REST API": ["rest api", "restful api", "rest apis"],
    "Git": ["git"],
    "GitHub": ["github"],
    "Postman": ["postman"],
    "OOP": ["oop", "object oriented programming"],
    "Data Structures": ["data structures", "data structure"],
    "SDLC": ["sdlc"],
    "Agile": ["agile"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "C++": ["c++"],
    "Machine Learning": ["machine learning"],
    "Spring Boot": ["spring boot"],
    "Flask": ["flask"],
    "API Development": ["api development"],
    "Responsive Web Design": ["responsive web design"]
}


def extract_resume_text(uploaded_file):

    reader = PdfReader(uploaded_file)

    resume_text = ""

    for page in reader.pages:
        resume_text += (page.extract_text() or "") + "\n"

    if not resume_text.strip():
        raise ValueError(
            "No readable text found. Please upload a text-based PDF."
        )

    return resume_text


def find_skills(text):

    text = text.lower()

    found_skills = []

    for skill, keywords in SKILL_KEYWORDS.items():

        for keyword in keywords:

            pattern = (
                r"(?<![a-z0-9])"
                + re.escape(keyword)
                + r"(?![a-z0-9])"
            )

            if re.search(pattern, text):

                found_skills.append(skill)
                break

    return sorted(set(found_skills))


def extract_resume_skills(resume_text):

    return find_skills(resume_text)


def calculate_match(job, resume_skills):

    job_text = (
        str(job.get("Job Title", ""))
        + " "
        + str(job.get("Description", ""))
    )

    job_skills = find_skills(job_text)

    matched_skills = [
        skill for skill in resume_skills
        if skill in job_skills
    ]

    missing_skills = [
        skill for skill in job_skills
        if skill not in resume_skills
    ]

    if resume_skills:

        score = round(
            len(matched_skills) / len(resume_skills) * 100
        )

    else:
        score = 0

    return {
        "Match Score": score,
        "Matched Skills": ", ".join(matched_skills) or "None",
        "Additional Job Skills": ", ".join(missing_skills) or "None"
    }
