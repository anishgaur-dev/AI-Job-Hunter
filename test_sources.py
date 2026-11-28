
import requests


# ==========================================
# REMOTIVE API TEST
# ==========================================

print("\n================================")
print("        REMOTIVE API TEST")
print("================================")

try:

    response = requests.get(
        "https://remotive.com/api/remote-jobs",
        params={"limit": 20},
        timeout=30
    )

    print("Status:", response.status_code)

    response.raise_for_status()

    data = response.json()

    jobs = data.get("jobs", [])

    print("Total jobs returned:", len(jobs))

    for job in jobs:

        print("\nTitle:", job.get("title"))
        print("Company:", job.get("company_name"))
        print(
            "Location:",
            job.get("candidate_required_location")
        )

except Exception as error:

    print("Remotive error:", error)


# ==========================================
# JOBICY GENERAL API TEST
# ==========================================

print("\n================================")
print("       JOBICY GENERAL TEST")
print("================================")

try:

    response = requests.get(
        "https://jobicy.com/api/jobs",
        params={"count": 20},
        timeout=30
    )

    print("Status:", response.status_code)

    response.raise_for_status()

    data = response.json()

    jobs = data.get("jobs", [])

    print("Total jobs returned:", len(jobs))

    for job in jobs:

        print("\nTitle:", job.get("jobTitle"))
        print("Company:", job.get("companyName"))
        print("Location:", job.get("jobGeo"))

except Exception as error:

    print("Jobicy general error:", error)


# ==========================================
# JOBICY INDIA SEARCH TEST
# ==========================================

print("\n================================")
print("       JOBICY INDIA SEARCH")
print("================================")

try:

    response = requests.get(
        "https://jobicy.com/api/jobs",
        params={
            "count": 50,
            "geo": "India"
        },
        timeout=30
    )

    print("Status:", response.status_code)

    response.raise_for_status()

    data = response.json()

    jobs = data.get("jobs", [])

    print("India search results:", len(jobs))

    india_jobs = []

    for job in jobs:

        location = str(
            job.get("jobGeo") or ""
        ).strip().lower()

        if location == "india":

            india_jobs.append(job)

            print("\nTitle:", job.get("jobTitle"))
            print("Company:", job.get("companyName"))
            print("Location:", job.get("jobGeo"))
            print("Apply Link:", job.get("url"))

        else:

            print(
                "Excluded:",
                job.get("jobTitle"),
                "|",
                job.get("jobGeo")
            )

    print("\n================================")
    print("CONFIRMED INDIA JOBS:", len(india_jobs))
    print("================================")

except Exception as error:

    print("Jobicy India search error:", error)


print("\nALL API TESTS COMPLETED")
