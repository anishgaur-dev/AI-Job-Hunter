
import re


TECHNICAL_SKILLS = [
    "Python",
    "Java",
    "JavaScript",
    "HTML",
    "CSS",
    "Bootstrap",
    "React",
    "Node.js",
    "Django",
    "Flask",
    "Spring Boot",
    "SQL",
    "MySQL",
    "MongoDB",
    "PostgreSQL",
    "Pandas",
    "NumPy",
    "Machine Learning",
    "Deep Learning",
    "Artificial Intelligence",
    "REST API",
    "Git",
    "GitHub",
    "Docker",
    "AWS",
    "Linux",
    "C++",
    "C",
    "Data Structures",
    "OOP",
    "Postman",
    "PHP",
    "WordPress",
    "TypeScript",
    "Angular",
    "Vue.js",
    "Software Testing",
    "Manual Testing",
    "Automation Testing",
    "Selenium",
    "QA",
    "Chatbot",
    "Generative AI",
    "OpenAI API"
]


def extract_required_skills(job_description):

    if not job_description:
        return []

    description = job_description.lower()

    found_skills = []

    for skill in TECHNICAL_SKILLS:

        pattern = r"(?<![a-z0-9])" + re.escape(skill.lower()) + r"(?![a-z0-9])"

        if re.search(pattern, description):
            found_skills.append(skill)

    return found_skills


def extract_experience_requirement(job_description):

    if not job_description:
        return "Not specified"

    description = job_description.lower()

    patterns = [
        r"\b(\d+(?:\.\d+)?)\s*(?:to|-)\s*(\d+(?:\.\d+)?)\s*(?:years?|yrs?)",
        r"\b(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)\s*(?:of)?\s*experience"
    ]

    for pattern in patterns:

        match = re.search(pattern, description)

        if match:

            if len(match.groups()) == 2:
                return (
                    f"{match.group(1)} to "
                    f"{match.group(2)} years"
                )

            return f"{match.group(1)} years"

    if any(word in description for word in [
        "fresher",
        "freshers",
        "entry level",
        "no experience",
        "internship"
    ]):
        return "Fresher / Entry Level indicated"

    return "Not specified - Manual Review"


def extract_education_requirement(job_description):

    if not job_description:
        return "Not specified"

    description = job_description.lower()

    education = []

    education_keywords = {
        "MCA": ["mca", "master of computer applications"],
        "BCA": ["bca", "bachelor of computer applications"],
        "B.Tech": ["b.tech", "btech", "bachelor of technology"],
        "BE": ["b.e.", "bachelor of engineering"],
        "M.Tech": ["m.tech", "mtech", "master of technology"],
        "Computer Science": ["computer science"],
        "IT": ["information technology"]
    }

    for degree, keywords in education_keywords.items():

        if any(keyword in description for keyword in keywords):
            education.append(degree)

    if education:
        return education

    return ["Not specified - Manual Review"]


def compare_resume_skills(required_skills, resume_skills):

    required = {
        skill.lower(): skill
        for skill in required_skills
    }

    resume = {
        str(skill).lower(): skill
        for skill in resume_skills
    }

    matched = [
        required[skill]
        for skill in required
        if skill in resume
    ]

    missing = [
        required[skill]
        for skill in required
        if skill not in resume
    ]

    if not required:
        match_percentage = 0
    else:
        match_percentage = round(
            len(matched) / len(required) * 100
        )

    return {
        "Matched Skills": matched,
        "Missing Skills": missing,
        "Required Skills Count": len(required),
        "Matched Skills Count": len(matched),
        "Skill Match Percentage": match_percentage
    }


def analyze_job_description(job_description, resume_skills=None):

    if resume_skills is None:
        resume_skills = []

    required_skills = extract_required_skills(
        job_description
    )

    experience = extract_experience_requirement(
        job_description
    )

    education = extract_education_requirement(
        job_description
    )

    comparison = compare_resume_skills(
        required_skills,
        resume_skills
    )

    return {
        "Required Skills": required_skills,
        "Experience Requirement": experience,
        "Education Requirement": education,
        **comparison
    }
