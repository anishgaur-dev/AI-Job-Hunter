
import re


EXPECTED_GRADUATION_YEAR = 2027


def check_graduation_year(text, expected_year=EXPECTED_GRADUATION_YEAR):

    text = str(text).lower()

    # Look for graduation or batch-related year restrictions
    keywords = [
        "graduation",
        "graduating",
        "graduate",
        "batch",
        "passout",
        "pass-out",
        "passing year",
        "class of"
    ]

    positions = []

    for keyword in keywords:
        for match in re.finditer(re.escape(keyword), text):
            positions.append(match.start())

    for position in positions:

        # Examine the text around the graduation keyword
        section = text[position:position + 100]

        years = re.findall(r"\b20\d{2}\b", section)

        if not years:
            continue

        years = sorted(set(int(year) for year in years))

        # Check year ranges, for example 2023-2025
        range_match = re.search(
            r"\b(20\d{2})\s*(?:-|to|–|—)\s*(20\d{2})\b",
            section
        )

        if range_match:

            start_year = int(range_match.group(1))
            end_year = int(range_match.group(2))

            if start_year <= expected_year <= end_year:
                return "Compatible"

            return "Mismatch"

        # Check individual graduation years
        if expected_year in years:
            return "Compatible"

        return "Mismatch"

    return "Not Specified"


def check_experience(text):

    text = str(text).lower()

    patterns = [
        r"(\d+)\s*\+\s*(?:years?|yrs?)",
        r"minimum\s+of\s+(\d+)\s+(?:years?|yrs?)",
        r"at\s+least\s+(\d+)\s+(?:years?|yrs?)",
        r"(\d+)\s+to\s+\d+\s+(?:years?|yrs?)"
    ]

    for pattern in patterns:

        matches = re.findall(pattern, text)

        if matches:

            required_years = max(
                int(year) for year in matches
            )

            if required_years >= 2:
                return "Experience requirement needs review"

            if required_years == 1:
                return "One year experience mentioned"

    return "No clear experience restriction"


def evaluate_eligibility(job):

    title = str(job.get("Job Title", ""))

    description = str(job.get("Description", ""))

    experience = str(job.get("Experience", ""))

    job_text = (
        title + " " + description + " " + experience
    )

    graduation_result = check_graduation_year(job_text)

    experience_result = check_experience(job_text)

    # Explicit graduation-year mismatch
    if graduation_result == "Mismatch":

        status = "Not Eligible - Review"

        reason = (
            "The listed graduation year does not appear "
            "to include 2027."
        )

    # Explicitly compatible graduation year
    elif graduation_result == "Compatible":

        if "needs review" in experience_result.lower():

            status = "Possibly Eligible"

            reason = (
                "Graduation year matches, but experience "
                "requirements need checking."
            )

        else:

            status = "Eligible"

            reason = (
                "Graduation year matches the expected "
                "2027 batch. Verify other requirements."
            )

    # No graduation-year restriction found
    else:

        status = "Possibly Eligible"

        reason = (
            "Graduation-year requirement is not clearly "
            "mentioned. Check the job description."
        )

        if "needs review" in experience_result.lower():

            reason += " Experience requirement also needs checking."

    return {
        "Eligibility Status": status,
        "Graduation Check": graduation_result,
        "Experience Check": experience_result,
        "Eligibility Reason": reason
    }
