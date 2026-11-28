
import requests
import re

URL = "https://mcp.youth4work.com/api/v1/public/tools/search_jobs"

SEARCHES = [
    {"query": "Graduate Trainee", "type": "full-time", "page": 1},
    {"query": "Software Engineer", "type": "full-time", "page": 1},
    {"query": "Software Development Intern", "type": "internship", "page": 1},
    {"query": "Python Intern", "type": "internship", "page": 1},
    {"query": "Fresher Software Developer", "type": "full-time", "page": 1},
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
    "chief"
]


def is_fresher_friendly(job):
    title = str(job.get("title", "")).lower()
    experience = str(job.get("experienceYears", "")).lower()

    # Reject senior-level job titles
    if any(word in title for word in BLOCKED_WORDS):
        return False, "Senior-level title"

    # Handle missing experience information
    if not experience or experience in ["none", "null", "not specified"]:
        return True, "Experience not specified - Review required"

    # Extract experience numbers
    numbers = re.findall(r"\d+(?:\.\d+)?", experience)

    if not numbers:
        return True, "Experience unclear - Review required"

    values = [float(number) for number in numbers]

    # Reject jobs requiring more than 2 years
    if max(values) > 2:
        return False, "Requires more than 2 years"

    return True, "Fresher-friendly experience range"


def search_jobs(payload):
    try:
        response = requests.post(
            URL,
            json=payload,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        if isinstance(data, dict):
            return data.get("results", []), data.get("hasMore", False)

        return [], False

    except requests.exceptions.RequestException as error:
        print("API ERROR:", error)
        return [], False

    except ValueError:
        print("Invalid API response")
        return [], False


def main():
    all_jobs = []
    seen_jobs = set()

    for search in SEARCHES:

        print("\n" + "=" * 70)
        print("SEARCHING:", search["query"])
        print("JOB TYPE:", search["type"])
        print("=" * 70)

        jobs, has_more = search_jobs(search)

        print("Total jobs found:", len(jobs))
        print("More results available:", has_more)

        for job in jobs:

            job_id = job.get("id")

            if job_id in seen_jobs:
                continue

            seen_jobs.add(job_id)

            eligible, reason = is_fresher_friendly(job)

            if not eligible:
                print("\nEXCLUDED:", job.get("title"))
                print("Reason:", reason)
                continue

            all_jobs.append(job)

            print("\nCOMPANY:", job.get("company"))
            print("TITLE:", job.get("title"))
            print("CITY:", job.get("city"))
            print("EXPERIENCE:", job.get("experienceYears"))
            print("TYPE:", job.get("type"))
            print("SKILLS:", job.get("skills"))
            print("POSTED:", job.get("posted"))
            print("STATUS:", reason)
            print("APPLY:", job.get("url"))

    print("\n" + "=" * 70)
    print("FINAL SUMMARY")
    print("=" * 70)

    print("Unique fresher-friendly jobs:", len(all_jobs))

    print("\nNote: These are preliminary matches.")
    print("Check each original job description before applying.")


if __name__ == "__main__":
    main()
