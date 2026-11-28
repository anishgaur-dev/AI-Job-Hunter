
import requests
import re
import html
from datetime import datetime, date

# =====================================================
# API SETTINGS
# =====================================================

HIMALAYAS_API = "https://himalayas.app/jobs/api/search"

YOUTH4WORK_API = (
    "https://mcp.youth4work.com/api/v1/public/tools/search_jobs"
)

HEADERS = {
    "User-Agent": "AI-Job-Hunter/1.0",
    "Accept": "application/json"
}

# =====================================================
# SEARCH ROLES
# =====================================================

SEARCH_ROLES = [
    "software developer",
    "software engineer",
    "python developer",
    "full stack developer",
    "backend developer",
    "django developer",
    "java developer",
    "associate software engineer",
    "graduate engineer trainee",
    "web developer",
    "software development intern",
    "software testing intern",
    "AI developer intern",
    "chatbot developer intern"
]

YOUTH4WORK_ROLES = [
    "Python Developer",
    "Software Developer",
    "Software Engineer",
    "Backend Developer",
    "Full Stack Developer",
    "Graduate Trainee",
    "Python Intern",
    "Software Development Intern"
]

BLOCKED_WORDS = [
    "senior",
    "staff",
    "lead",
    "manager",
    "principal",
    "director",
    "architect",
    "head of",
    "vice president",
    "vp ",
    "chief",
    "expert",
    "co-founder",
    "founder"
]

# =====================================================
# TEXT CLEANING
# =====================================================

def clean_text(value):

    if not value:
        return ""

    value = html.unescape(str(value))
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


# =====================================================
# INDIA LOCATION CHECK - HIMALAYAS
# =====================================================

def is_india_only(job):

    restrictions = job.get("locationRestrictions", [])

    if isinstance(restrictions, str):
        restrictions = [restrictions]

    normalized = sorted(
        str(location).strip().lower()
        for location in restrictions
    )

    # Strictly accept India only.
    # Reject worldwide and multiple-country listings.
    return normalized == ["india"]


# =====================================================
# SENIORITY AND EXPERIENCE CHECK
# =====================================================

def is_blocked_title(title):

    title = str(title).lower()

    return any(word in title for word in BLOCKED_WORDS)


def check_fresher_experience(experience):

    experience = str(experience or "").lower().strip()

    if not experience:
        return True, "Experience not specified - Review required"

    if any(word in experience for word in [
        "fresher",
        "entry level",
        "entry-level",
        "intern",
        "graduate"
    ]):
        return True, "Fresher-friendly"

    numbers = re.findall(r"\d+(?:\.\d+)?", experience)

    if not numbers:
        return True, "Experience unclear - Review required"

    values = [float(number) for number in numbers]

    if max(values) > 2:
        return False, "Requires more than 2 years"

    return True, "Fresher-friendly"


# =====================================================
# POSTING DATE CHECK
# =====================================================

def format_posted_date(value):

    if not value:
        return ""

    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value).date().isoformat()

        value = str(value).strip()

        if value.isdigit():
            number = int(value)

            if number > 1000000000:
                return datetime.fromtimestamp(number).date().isoformat()

        return value[:10]

    except (ValueError, TypeError, OSError):
        return str(value)


def get_freshness(posted_date):

    if not posted_date:
        return "Date unavailable"

    try:
        posted = date.fromisoformat(str(posted_date)[:10])
        age = (date.today() - posted).days

        if age < 0:
            return "Date needs review"

        if age <= 30:
            return "Recent"

        return "Older than 30 days"

    except (ValueError, TypeError):
        return "Date unavailable"


# =====================================================
# STANDARD JOB FORMAT
# =====================================================

def create_job(
    company,
    title,
    location,
    experience,
    job_type,
    apply_link,
    description,
    source,
    posted_date=""
):

    return {
        "Company": clean_text(company) or "Not specified",
        "Job Title": clean_text(title),
        "Location": clean_text(location) or "India - Location not specified",
        "Experience": clean_text(experience) or "Not specified",
        "Job Type": clean_text(job_type) or "Not specified",
        "Eligibility": "Fresher - Review job description",
        "Apply Link": apply_link or "",
        "Description": clean_text(description),
        "Source": source,
        "Posted Date": posted_date,
        "Freshness": get_freshness(posted_date)
    }


# =====================================================
# HIMALAYAS SOURCE
# =====================================================

def get_himalayas_jobs(keyword):

    params = {
        "q": keyword,
        "country": "IN",
        "sort": "recent",
        "page": 1
    }

    try:
        response = requests.get(
            HIMALAYAS_API,
            params=params,
            headers=HEADERS,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        if isinstance(data, dict):
            return data.get("jobs", [])

        return []

    except requests.exceptions.RequestException as error:
        print("Himalayas API error:", error)

    except ValueError:
        print("Himalayas returned invalid JSON")

    return []


def search_himalayas():

    results = []

    for role in SEARCH_ROLES:

        jobs = get_himalayas_jobs(role)

        for job in jobs:

            title = job.get("title", "")

            if not title:
                continue

            # Strict India-only check
            if not is_india_only(job):
                continue

            if is_blocked_title(title):
                continue

            experience = (
                job.get("experience")
                or job.get("seniority")
                or "Not specified"
            )

            allowed, reason = check_fresher_experience(experience)

            if not allowed:
                continue

            company = (
                job.get("companyName")
                or job.get("company")
                or "Not specified"
            )

            location = (
                job.get("location")
                or ", ".join(job.get("locations", []))
                or "India"
            )

            job_type = (
                job.get("employmentType")
                or job.get("type")
                or "Not specified"
            )

            apply_link = (
                job.get("applicationLink")
                or job.get("url")
                or ""
            )

            description = job.get("description", "")

            posted_date = format_posted_date(
                job.get("pubDate")
                or job.get("publishedAt")
                or job.get("datePosted")
            )

            results.append(
                create_job(
                    company=company,
                    title=title,
                    location=location,
                    experience=experience,
                    job_type=job_type,
                    apply_link=apply_link,
                    description=description,
                    source="Himalayas",
                    posted_date=posted_date
                )
            )

    return results


# =====================================================
# YOUTH4WORK SOURCE
# =====================================================

def get_youth4work_jobs(keyword, job_type):

    payload = {
        "query": keyword,
        "type": job_type,
        "page": 1
    }

    try:
        response = requests.post(
            YOUTH4WORK_API,
            json=payload,
            headers=HEADERS,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        if isinstance(data, dict):
            return data.get("results", [])

        return []

    except requests.exceptions.RequestException as error:
        print("Youth4work API error:", error)

    except ValueError:
        print("Youth4work returned invalid JSON")

    return []


def search_youth4work():

    results = []

    job_types = [
        "full-time",
        "internship"
    ]

    for role in YOUTH4WORK_ROLES:

        for job_type in job_types:

            jobs = get_youth4work_jobs(role, job_type)

            for job in jobs:

                title = job.get("title", "")

                if not title:
                    continue

                if is_blocked_title(title):
                    continue

                experience = job.get("experienceYears", "")

                allowed, reason = check_fresher_experience(experience)

                if not allowed:
                    continue

                city = job.get("city", "")

                # Youth4work is an India-focused source.
                # Require a listed city rather than accepting
                # an unknown/global location.
                if not city:
                    continue

                company = job.get("company", "Not specified")

                description = (
                    job.get("description")
                    or job.get("skills")
                    or ""
                )

                posted_date = format_posted_date(
                    job.get("posted", "")
                )

                apply_link = job.get("url", "")

                results.append(
                    create_job(
                        company=company,
                        title=title,
                        location=city + ", India",
                        experience=experience,
                        job_type=job.get("type", job_type),
                        apply_link=apply_link,
                        description=description,
                        source="Youth4work",
                        posted_date=posted_date
                    )
                )

    return results


# =====================================================
# DUPLICATE REMOVAL
# =====================================================

def remove_duplicates(jobs):

    unique_jobs = []
    seen = set()

    for job in jobs:

        link = str(job.get("Apply Link", "")).strip().lower()

        if link:
            key = link
        else:
            key = (
                job.get("Company", "").lower(),
                job.get("Job Title", "").lower(),
                job.get("Location", "").lower()
            )

        if key in seen:
            continue

        seen.add(key)
        unique_jobs.append(job)

    return unique_jobs


# =====================================================
# MAIN SEARCH FUNCTION
# =====================================================

def search_mca_jobs(country="IN"):

    # This project currently supports India only.
    if str(country).strip().upper() not in ["IN", "INDIA"]:
        return []

    print("\nStarting India job search...")

    all_jobs = []

    # Source 1: Himalayas
    print("\nSearching Himalayas...")

    try:
        himalayas_jobs = search_himalayas()
        print("Himalayas jobs:", len(himalayas_jobs))
        all_jobs.extend(himalayas_jobs)

    except Exception as error:
        print("Himalayas search failed:", error)

    # Source 2: Youth4work
    print("\nSearching Youth4work...")

    try:
        youth4work_jobs = search_youth4work()
        print("Youth4work jobs:", len(youth4work_jobs))
        all_jobs.extend(youth4work_jobs)

    except Exception as error:
        print("Youth4work search failed:", error)

    # Remove duplicates
    final_jobs = remove_duplicates(all_jobs)

    # Sort recent listings first when dates are available.
    final_jobs.sort(
        key=lambda job: job.get("Posted Date", ""),
        reverse=True
    )

    print("\n================================")
    print("JOB SEARCH COMPLETED")
    print("================================")
    print("Total unique jobs:", len(final_jobs))

    return final_jobs


# =====================================================
# BACKWARD COMPATIBILITY
# =====================================================

def search_remote_jobs(keyword, country="IN"):

    jobs = search_mca_jobs(country)

    keyword = str(keyword).lower().strip()

    if not keyword:
        return jobs

    return [
        job for job in jobs
        if keyword in job.get("Job Title", "").lower()
        or keyword in job.get("Description", "").lower()
    ]
