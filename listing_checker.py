
import re
import pandas as pd
from urllib.parse import urlsplit, urlunsplit


def normalize_text(value):
    """Normalize text for duplicate comparison."""

    value = str(value or "").lower().strip()
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())


def normalize_link(value):
    """Normalize application URLs for duplicate comparison."""

    value = str(value or "").strip()

    if not value or value.lower() in ["nan", "none"]:
        return ""

    try:
        parts = urlsplit(value)

        return urlunsplit((
            parts.scheme.lower(),
            parts.netloc.lower(),
            parts.path.rstrip("/"),
            "",
            ""
        )).lower()

    except Exception:
        return value.lower().rstrip("/")


def check_listings(df):
    """Check duplicate, stale and missing-link listings."""

    if df.empty:
        return df.copy()

    df = df.copy()

    # ------------------------------------------
    # CHECK DUPLICATES
    # ------------------------------------------

    duplicate_keys = []
    normalized_links = []

    for _, row in df.iterrows():

        company = normalize_text(row.get("Company", ""))
        title = normalize_text(row.get("Job Title", ""))
        location = normalize_text(row.get("Location", ""))

        link = normalize_link(row.get("Apply Link", ""))

        duplicate_keys.append(
            f"{company}|{title}|{location}"
        )

        normalized_links.append(link)

    df["_duplicate_key"] = duplicate_keys
    df["_normalized_link"] = normalized_links

    duplicate_by_details = (
        df["_duplicate_key"].duplicated(keep="first")
    )

    duplicate_by_link = (
        df["_normalized_link"].ne("")
        & df["_normalized_link"].duplicated(keep="first")
    )

    df["Duplicate Listing"] = (
        duplicate_by_details | duplicate_by_link
    ).map({
        True: "Duplicate",
        False: "Unique"
    })

    # ------------------------------------------
    # CHECK APPLICATION LINK
    # ------------------------------------------

    df["Link Check"] = df["_normalized_link"].apply(
        lambda link: (
            "Missing Link"
            if not link
            else "Link Available"
        )
    )

    # ------------------------------------------
    # CHECK POSTING FRESHNESS
    # ------------------------------------------

    today = pd.Timestamp.today().normalize()

    if "Posted Date" in df.columns:

        posted_dates = pd.to_datetime(
            df["Posted Date"],
            errors="coerce",
            utc=True
        ).dt.tz_convert(None).dt.normalize()

        age_days = (today - posted_dates).dt.days

        conditions = [
            posted_dates.isna(),
            age_days < 0,
            age_days > 30
        ]

        choices = [
            "Date Unavailable",
            "Date Needs Review",
            "Potentially Stale"
        ]

        df["Listing Warning"] = pd.Series(
            "Recently Posted",
            index=df.index
        )

        for condition, choice in zip(conditions, choices):
            df.loc[condition, "Listing Warning"] = choice

    else:

        df["Listing Warning"] = "Date Unavailable"

    # ------------------------------------------
    # FINAL REVIEW STATUS
    # ------------------------------------------

    def get_review_status(row):

        if row["Duplicate Listing"] == "Duplicate":
            return "Duplicate - Do Not Shortlist"

        if row["Link Check"] == "Missing Link":
            return "Check Application Link"

        if row["Listing Warning"] == "Potentially Stale":
            return "Verify Vacancy"

        if row["Listing Warning"] == "Date Needs Review":
            return "Verify Posting Date"

        if row["Listing Warning"] == "Date Unavailable":
            return "Check Listing"

        return "Ready for Review"

    df["Listing Review"] = df.apply(
        get_review_status,
        axis=1
    )

    # Remove internal comparison columns
    df.drop(
        columns=[
            "_duplicate_key",
            "_normalized_link"
        ],
        inplace=True,
        errors="ignore"
    )

    return df
