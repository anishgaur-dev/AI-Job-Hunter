
import re
import pandas as pd


def get_experience_score(experience):
    """Score jobs according to required experience."""

    text = str(experience or "").lower()

    if any(word in text for word in [
        "fresher", "intern", "graduate", "entry level"
    ]):
        return 100

    numbers = re.findall(r"\d+(?:\.\d+)?", text)

    if not numbers:
        return 60

    values = [float(n) for n in numbers]

    if max(values) == 0:
        return 100
    elif max(values) <= 1:
        return 90
    elif max(values) <= 2:
        return 75
    elif max(values) <= 3:
        return 40
    else:
        return 0


def get_eligibility_score(status):
    """Score jobs according to eligibility screening."""

    status = str(status).lower()

    if status == "eligible":
        return 100

    if status == "possibly eligible":
        return 70

    return 20


def get_freshness_score(freshness):
    """Prioritize recently posted jobs."""

    freshness = str(freshness).lower()

    if freshness == "recent":
        return 100

    if freshness == "older than 30 days":
        return 20

    return 50


def get_title_score(title):
    """Prioritize relevant entry-level software roles."""

    title = str(title).lower()

    keywords = [
        "software developer",
        "software engineer",
        "python developer",
        "backend developer",
        "full stack developer",
        "java developer",
        "django developer",
        "web developer",
        "graduate trainee",
        "intern",
        "associate software engineer"
    ]

    if any(word in title for word in keywords):
        return 100

    return 60


def rank_jobs(df):
    """Calculate smart priority scores and sort jobs."""

    if df.empty:
        return df

    df = df.copy()

    scores = []

    for _, row in df.iterrows():

        experience_score = get_experience_score(
            row.get("Experience", "")
        )

        eligibility_score = get_eligibility_score(
            row.get("Eligibility Status", "")
        )

        freshness_score = get_freshness_score(
            row.get("Freshness", "")
        )

        title_score = get_title_score(
            row.get("Job Title", "")
        )

        # Use resume match when available.
        # Otherwise rank using other job-quality factors.
        if "Match Score" in df.columns:
            try:
                resume_score = float(row.get("Match Score", 0))
                resume_score = max(0, min(100, resume_score))

                priority = (
                    resume_score * 0.40
                    + eligibility_score * 0.25
                    + experience_score * 0.20
                    + freshness_score * 0.10
                    + title_score * 0.05
                )

            except (ValueError, TypeError):
                priority = (
                    eligibility_score * 0.40
                    + experience_score * 0.30
                    + freshness_score * 0.20
                    + title_score * 0.10
                )

        else:
            priority = (
                eligibility_score * 0.40
                + experience_score * 0.30
                + freshness_score * 0.20
                + title_score * 0.10
            )

        scores.append(round(priority))

    df["Job Priority Score"] = scores

    def priority_label(score):

        if score >= 80:
            return "High Priority"

        if score >= 60:
            return "Good Match"

        return "Review Carefully"

    df["Job Recommendation"] = df[
        "Job Priority Score"
    ].apply(priority_label)

    df = df.sort_values(
        by="Job Priority Score",
        ascending=False
    )

    return df
