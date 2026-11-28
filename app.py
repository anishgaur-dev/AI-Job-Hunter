
import streamlit as st
import pandas as pd
from datetime import date

from job_finder import search_mca_jobs

from resume_matcher import (
    extract_resume_text,
    extract_resume_skills,
    calculate_match
)

from eligibility_checker import evaluate_eligibility
from job_ranker import rank_jobs
from listing_checker import check_listings

from job_alerts import (
    record_new_jobs,
    load_alert_history,
    get_total_discovered
)

from job_description_analyzer import analyze_job_description

from application_tracker import (
    load_applications,
    add_application,
    update_application,
    delete_application
)


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="AI Job Hunter",
    page_icon="🎯",
    layout="wide"
)

st.title("🎯 AI Job Hunter")
st.subheader("MCA Fresher Job Search Assistant")


# ==================================================
# SESSION STATE
# ==================================================

if "jobs" not in st.session_state:
    st.session_state.jobs = []

if "new_job_alerts" not in st.session_state:
    st.session_state.new_job_alerts = []


# ==================================================
# DAILY APPLICATION GOAL
# ==================================================

DAILY_TARGET = 20

today = date.today()

applications = load_applications()

today_applied = 0
shortlisted_count = 0

if not applications.empty:

    if "Status" in applications.columns:

        if "Application Date" in applications.columns:

            application_dates = pd.to_datetime(
                applications["Application Date"],
                errors="coerce"
            ).dt.date

            today_applied = (
                (
                    applications["Status"].astype(str).str.strip()
                    == "Applied"
                )
                &
                (application_dates == today)
            ).sum()

        shortlisted_count = (
            applications["Status"].astype(str).str.strip()
            == "Shortlisted"
        ).sum()


remaining_applications = max(
    DAILY_TARGET - int(today_applied),
    0
)

daily_progress = min(
    int(today_applied) / DAILY_TARGET,
    1.0
)


# ==================================================
# DASHBOARD METRICS
# ==================================================

col1, col2, col3, col4 = st.columns(4)

col1.metric(
    "Daily Application Target",
    DAILY_TARGET
)

col2.metric(
    "Applied Today",
    int(today_applied)
)

col3.metric(
    "Remaining Today",
    int(remaining_applications)
)

col4.metric(
    "Shortlisted Jobs",
    int(shortlisted_count)
)

st.subheader("🎯 Daily Application Progress")

st.progress(daily_progress)

st.write(
    f"**{int(today_applied)} / {DAILY_TARGET} applications completed today**"
)

if today_applied >= DAILY_TARGET:

    st.success(
        "Congratulations! Your daily application target is complete!"
    )

else:

    st.info(
        f"You have {int(remaining_applications)} applications remaining today."
    )

st.divider()


# ==================================================
# RESUME UPLOAD
# ==================================================

st.header("📄 Upload Your Resume")

uploaded_resume = st.file_uploader(
    "Upload your resume PDF",
    type=["pdf"]
)

resume_skills = []

if uploaded_resume is not None:

    try:

        resume_text = extract_resume_text(uploaded_resume)

        resume_skills = extract_resume_skills(
            resume_text
        )

        st.success("Resume uploaded successfully!")

        st.write("**Your Technical Skills:**")

        if resume_skills:
            st.write(", ".join(resume_skills))
        else:
            st.warning("No recognized technical skills found.")

    except Exception as error:

        st.error(f"Resume reading failed: {error}")

st.divider()


# ==================================================
# JOB SEARCH
# ==================================================

st.header("🔍 Search India-Only Jobs")

if st.button("🔍 Find MCA Jobs", type="primary"):

    with st.spinner("Searching India-only opportunities..."):

        try:

            found_jobs = search_mca_jobs()

            new_jobs = record_new_jobs(found_jobs)

            st.session_state.jobs = found_jobs

            st.session_state.new_job_alerts = new_jobs

            st.success(
                f"Found {len(found_jobs)} jobs! "
                f"New listings: {len(new_jobs)}"
            )

        except Exception as error:

            st.error(
                f"Job search or alert recording failed: {error}"
            )


if st.button("🗑️ Clear Old Job Results"):

    st.session_state.jobs = []

    st.session_state.new_job_alerts = []

    st.rerun()


# ==================================================
# NEW JOB ALERTS
# ==================================================

st.divider()

st.header("🔔 New Job Alerts")

new_alerts = st.session_state.new_job_alerts

if new_alerts:

    st.success(
        f"{len(new_alerts)} newly discovered job(s) "
        "in your latest search!"
    )

    alerts_df = pd.DataFrame(new_alerts)

    alert_columns = [
        column for column in [
            "Company",
            "Job Title",
            "Location",
            "Job Type",
            "Experience",
            "Posted Date",
            "Source",
            "Apply Link"
        ]
        if column in alerts_df.columns
    ]

    st.dataframe(
        alerts_df[alert_columns],
        use_container_width=True,
        hide_index=True,
        column_config={
            "Apply Link": st.column_config.LinkColumn(
                "Application Link",
                display_text="Open Job"
            )
        }
    )

    st.download_button(
        "📥 Download New Job Alerts",
        data=alerts_df.to_csv(index=False),
        file_name="new_job_alerts.csv",
        mime="text/csv"
    )

else:

    st.info(
        "No new listings in the latest search. "
        "Search again later to check for newly discovered jobs."
    )


# ==================================================
# JOB ALERT HISTORY
# ==================================================

with st.expander("📚 View Previously Discovered Job History"):

    try:

        history_df = load_alert_history()

        if not history_df.empty:

            st.write(
                f"Total discovered jobs: {get_total_discovered()}"
            )

            st.dataframe(
                history_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Apply Link": st.column_config.LinkColumn(
                        "Application Link",
                        display_text="Open Job"
                    )
                }
            )

            st.download_button(
                "📥 Download Alert History",
                data=history_df.to_csv(index=False),
                file_name="job_alert_history.csv",
                mime="text/csv"
            )

        else:

            st.info("No job alert history available yet.")

    except Exception as error:

        st.error(
            f"Could not load job alert history: {error}"
        )


# ==================================================
# JOB LISTINGS AND FILTERS
# ==================================================

if st.session_state.jobs:

    st.divider()

    st.header("📋 Available Job Listings")

    df = pd.DataFrame(st.session_state.jobs)

    # ----------------------------------------------
    # LISTING QUALITY CHECK
    # ----------------------------------------------

    st.subheader("🛡️ Listing Quality Check")

    df = check_listings(df)

    total_duplicates = (
        df["Duplicate Listing"] == "Duplicate"
    ).sum()

    stale_jobs = (
        df["Listing Warning"] == "Potentially Stale"
    ).sum()

    missing_links = (
        df["Link Check"] == "Missing Link"
    ).sum()

    q1, q2, q3 = st.columns(3)

    q1.metric("Duplicate Listings", int(total_duplicates))

    q2.metric("Potentially Stale", int(stale_jobs))

    q3.metric("Missing Application Links", int(missing_links))

    st.caption(
        "Stale listings are not confirmed expired. "
        "Always verify vacancy status on the employer's website."
    )

    hide_duplicates = st.checkbox(
        "Hide duplicate listings",
        value=True
    )

    if hide_duplicates:

        df = df[
            df["Duplicate Listing"] == "Unique"
        ].copy()

    review_options = sorted(
        df["Listing Review"].dropna().unique().tolist()
    )

    selected_reviews = st.multiselect(
        "Filter by Listing Review",
        options=review_options,
        default=review_options
    )

    df = df[
        df["Listing Review"].isin(selected_reviews)
    ].copy()

    # ----------------------------------------------
    # LOCATION FILTER
    # ----------------------------------------------

    st.subheader("📍 Location Filter")

    df["Location"] = df["Location"].fillna("")

    location_options = [
        "All India",
        "Pune",
        "Remote India",
        "Other Cities"
    ]

    selected_location = st.selectbox(
        "Choose Location",
        location_options
    )

    if selected_location == "Pune":

        filtered = df[
            df["Location"].str.contains(
                "Pune",
                case=False,
                na=False
            )
        ].copy()

    elif selected_location == "Remote India":

        filtered = df[
            df["Location"].str.contains(
                "remote",
                case=False,
                na=False
            )
        ].copy()

    elif selected_location == "Other Cities":

        filtered = df[
            ~df["Location"].str.contains(
                "Pune|remote",
                case=False,
                na=False
            )
        ].copy()

    else:

        filtered = df.copy()

    # ----------------------------------------------
    # POSTING DATE FILTER
    # ----------------------------------------------

    st.subheader("📅 Job Posting Date")

    date_filter = st.selectbox(
        "Show jobs posted",
        [
            "All Jobs",
            "Last 7 Days",
            "Last 30 Days",
            "Older Than 30 Days",
            "Date Unavailable"
        ]
    )

    if "Posted Date" in filtered.columns:

        filtered["_parsed_date"] = pd.to_datetime(
            filtered["Posted Date"],
            errors="coerce",
            utc=True
        ).dt.tz_convert(None).dt.date

        today = date.today()

        if date_filter == "Last 7 Days":

            filtered = filtered[
                filtered["_parsed_date"].apply(
                    lambda d: (
                        pd.notna(d)
                        and 0 <= (today - d).days <= 7
                    )
                )
            ].copy()

        elif date_filter == "Last 30 Days":

            filtered = filtered[
                filtered["_parsed_date"].apply(
                    lambda d: (
                        pd.notna(d)
                        and 0 <= (today - d).days <= 30
                    )
                )
            ].copy()

        elif date_filter == "Older Than 30 Days":

            filtered = filtered[
                filtered["_parsed_date"].apply(
                    lambda d: (
                        pd.notna(d)
                        and (today - d).days > 30
                    )
                )
            ].copy()

        elif date_filter == "Date Unavailable":

            filtered = filtered[
                filtered["_parsed_date"].isna()
            ].copy()

        filtered.drop(
            columns=["_parsed_date"],
            inplace=True,
            errors="ignore"
        )

    # ----------------------------------------------
    # SOURCE FILTER
    # ----------------------------------------------

    st.subheader("🌐 Job Source")

    if "Source" in filtered.columns:

        source_options = sorted(
            filtered["Source"].dropna().unique().tolist()
        )

        selected_sources = st.multiselect(
            "Choose job sources",
            options=source_options,
            default=source_options
        )

        filtered = filtered[
            filtered["Source"].isin(selected_sources)
        ].copy()

    # ----------------------------------------------
    # JOB TYPE FILTER
    # ----------------------------------------------

    st.subheader("💼 Job Type")

    job_type_options = sorted(
        filtered["Job Type"].dropna().unique().tolist()
    )

    job_types = st.multiselect(
        "Filter Job Type",
        options=job_type_options,
        default=job_type_options
    )

    filtered = filtered[
        filtered["Job Type"].isin(job_types)
    ].copy()

    # ----------------------------------------------
    # RESUME MATCHING
    # ----------------------------------------------

    if uploaded_resume is not None and resume_skills:

        if not filtered.empty:

            match_results = filtered.apply(
                lambda row: calculate_match(
                    row.to_dict(),
                    resume_skills
                ),
                axis=1
            )

            match_df = pd.DataFrame(
                match_results.tolist(),
                index=filtered.index
            )

            filtered = pd.concat(
                [filtered, match_df],
                axis=1
            )

    # ----------------------------------------------
    # ELIGIBILITY CHECK
    # ----------------------------------------------

    if not filtered.empty:

        eligibility_results = filtered.apply(
            lambda row: evaluate_eligibility(
                row.to_dict()
            ),
            axis=1
        )

        eligibility_df = pd.DataFrame(
            eligibility_results.tolist(),
            index=filtered.index
        )

        filtered = pd.concat(
            [filtered, eligibility_df],
            axis=1
        )

    # ----------------------------------------------
    # SMART JOB RANKING
    # ----------------------------------------------

    st.divider()

    st.subheader("🧠 Smart Job Ranking")

    if not filtered.empty:

        filtered = rank_jobs(filtered)

        high_priority = (
            filtered["Job Recommendation"] == "High Priority"
        ).sum()

        good_match = (
            filtered["Job Recommendation"] == "Good Match"
        ).sum()

        review_jobs = (
            filtered["Job Recommendation"] == "Review Carefully"
        ).sum()

        r1, r2, r3 = st.columns(3)

        r1.metric("⭐ High Priority", int(high_priority))

        r2.metric("👍 Good Match", int(good_match))

        r3.metric("⚠️ Review Carefully", int(review_jobs))

        st.caption(
            "Ranking is an estimate based on resume match, "
            "eligibility, experience, freshness "
            "and job title relevance."
        )

        priority_options = [
            "High Priority",
            "Good Match",
            "Review Carefully"
        ]

        selected_priorities = st.multiselect(
            "Filter by Job Recommendation",
            options=priority_options,
            default=priority_options
        )

        filtered = filtered[
            filtered["Job Recommendation"].isin(
                selected_priorities
            )
        ].copy()

    # ----------------------------------------------
    # ELIGIBILITY SUMMARY
    # ----------------------------------------------

    st.subheader("🎓 MCA Eligibility Summary")

    if not filtered.empty:

        eligible_count = (
            filtered["Eligibility Status"] == "Eligible"
        ).sum()

        possible_count = (
            filtered["Eligibility Status"] == "Possibly Eligible"
        ).sum()

        review_count = (
            filtered["Eligibility Status"] == "Not Eligible - Review"
        ).sum()

    else:

        eligible_count = 0
        possible_count = 0
        review_count = 0

    c1, c2, c3 = st.columns(3)

    c1.metric("Eligible", int(eligible_count))

    c2.metric("Possibly Eligible", int(possible_count))

    c3.metric("Not Eligible - Review", int(review_count))

    st.caption(
        "Automated screening is an estimate. "
        "Always verify original job requirements."
    )

    # ----------------------------------------------
    # ELIGIBILITY FILTER
    # ----------------------------------------------

    if not filtered.empty:

        eligibility_options = sorted(
            filtered["Eligibility Status"].dropna().unique().tolist()
        )

    else:

        eligibility_options = []

    eligibility_filter = st.multiselect(
        "Filter by Eligibility",
        options=eligibility_options,
        default=eligibility_options
    )

    filtered = filtered[
        filtered["Eligibility Status"].isin(
            eligibility_filter
        )
    ].copy()

    # ----------------------------------------------
    # FINAL JOB RESULTS
    # ----------------------------------------------

    st.divider()

    st.subheader("🔎 Filtered Job Results")

    st.write(f"Showing **{len(filtered)} jobs**")

    if not filtered.empty:

        st.dataframe(
            filtered,
            use_container_width=True,
            hide_index=True,
            column_config={

                "Apply Link": st.column_config.LinkColumn(
                    "Application Link",
                    display_text="Open Job"
                ),

                "Match Score": st.column_config.ProgressColumn(
                    "Resume Match",
                    min_value=0,
                    max_value=100,
                    format="%d%%"
                ),

                "Job Priority Score": st.column_config.ProgressColumn(
                    "Smart Priority",
                    min_value=0,
                    max_value=100,
                    format="%d"
                )
            }
        )

        st.download_button(
            "📥 Download Job List CSV",
            data=filtered.to_csv(index=False),
            file_name="mca_job_list.csv",
            mime="text/csv"
        )

        # ------------------------------------------
        # SHORTLIST JOB
        # ------------------------------------------

        st.divider()

        st.header("⭐ Save Job to Application Tracker")

        selected_job = st.selectbox(
            "Choose a job to shortlist",
            filtered.index.tolist(),
            format_func=lambda i: (
                f"{filtered.loc[i, 'Company']} - "
                f"{filtered.loc[i, 'Job Title']}"
            ),
            key="shortlist_job"
        )

        if st.button("⭐ Add to Application Tracker"):

            job = filtered.loc[selected_job].to_dict()

            success = add_application(job)

            if success:
                st.success("Job saved as Shortlisted!")
            else:
                st.warning(
                    "This job is already in your tracker."
                )

    else:

        st.warning(
            "No jobs match your selected filters. "
            "Try changing the location, posting date, "
            "listing review or eligibility filters."
        )


# ==================================================
# JOB DESCRIPTION ANALYZER
# ==================================================

st.divider()

st.header("🧠 Job Description Analyzer")

st.write(
    "Paste a job description to identify required skills, "
    "experience, education and resume compatibility."
)

job_description = st.text_area(
    "Paste Job Description Here",
    height=250,
    placeholder="Paste the complete job description..."
)

if st.button("🔍 Analyze Job Description"):

    if not job_description.strip():

        st.warning(
            "Please paste a job description first."
        )

    else:

        analysis = analyze_job_description(
            job_description,
            resume_skills
        )

        st.subheader("📋 Job Requirements")

        st.write("**Required Technical Skills:**")

        if analysis["Required Skills"]:

            st.write(
                ", ".join(analysis["Required Skills"])
            )

        else:

            st.warning(
                "No recognized technical skills found."
            )

        st.write(
            "**Experience:**",
            analysis["Experience Requirement"]
        )

        st.write(
            "**Education:**",
            ", ".join(analysis["Education Requirement"])
        )

        st.divider()

        st.subheader("📊 Resume Skill Comparison")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Required Skills",
            analysis["Required Skills Count"]
        )

        col2.metric(
            "Matched Skills",
            analysis["Matched Skills Count"]
        )

        col3.metric(
            "Skill Match",
            f'{analysis["Skill Match Percentage"]}%'
        )

        st.progress(
            analysis["Skill Match Percentage"] / 100
        )

        st.write("**✅ Skills You Already Have:**")

        if analysis["Matched Skills"]:

            st.success(
                ", ".join(analysis["Matched Skills"])
            )

        else:

            st.info("No matching skills found.")

        st.write("**📚 Skills You May Need to Learn:**")

        if analysis["Missing Skills"]:

            st.warning(
                ", ".join(analysis["Missing Skills"])
            )

        else:

            st.success(
                "All recognized required skills are present!"
            )

        if not resume_skills:

            st.info(
                "Upload your resume to get a meaningful "
                "skill comparison."
            )

        st.caption(
            "This is an automated keyword-based analysis. "
            "Review the original job description for complete requirements."
        )


# ==================================================
# APPLICATION TRACKER
# ==================================================

st.divider()

st.header("📊 My Application Tracker")

applications = load_applications()

if applications.empty:

    st.info(
        "No applications tracked yet. "
        "Save a job from the listings above."
    )

else:

    status_counts = applications["Status"].value_counts()

    a, b, c, d, e = st.columns(5)

    a.metric(
        "Shortlisted",
        int(status_counts.get("Shortlisted", 0))
    )

    b.metric(
        "Applied",
        int(status_counts.get("Applied", 0))
    )

    c.metric(
        "Interview",
        int(status_counts.get("Interview", 0))
    )

    d.metric(
        "Rejected",
        int(status_counts.get("Rejected", 0))
    )

    e.metric(
        "Selected",
        int(status_counts.get("Selected", 0))
    )

    st.subheader("Your Saved Applications")

    st.dataframe(
        applications,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Apply Link": st.column_config.LinkColumn(
                "Application Link",
                display_text="Open Job"
            )
        }
    )

    # ----------------------------------------------
    # UPDATE APPLICATION
    # ----------------------------------------------

    st.divider()

    st.subheader("✏️ Update Application Status")

    selected_index = st.selectbox(
        "Select application",
        applications.index.tolist(),
        format_func=lambda i: (
            f"{applications.loc[i, 'Company']} - "
            f"{applications.loc[i, 'Job Title']}"
        ),
        key="tracker_selection"
    )

    selected_application = applications.loc[selected_index]

    status_options = [
        "Shortlisted",
        "Applied",
        "Interview",
        "Rejected",
        "Selected"
    ]

    current_status = selected_application["Status"]

    status_index = (
        status_options.index(current_status)
        if current_status in status_options
        else 0
    )

    new_status = st.selectbox(
        "Application Status",
        status_options,
        index=status_index
    )

    application_date = st.text_input(
        "Application Date (YYYY-MM-DD)",
        value=str(selected_application["Application Date"]),
        placeholder="Example: 2026-11-28"
    )

    notes = st.text_area(
        "Notes",
        value=str(selected_application["Notes"]),
        placeholder="Example: HR interview scheduled"
    )

    if st.button("💾 Save Tracker Changes"):

        success = update_application(
            selected_index,
            new_status,
            application_date,
            notes
        )

        if success:

            st.success(
                "Application updated successfully!"
            )

            st.rerun()

    # ----------------------------------------------
    # DELETE APPLICATION
    # ----------------------------------------------

    st.divider()

    st.subheader("🗑️ Remove Application")

    if st.button("Delete Selected Application"):

        success = delete_application(selected_index)

        if success:

            st.success("Application removed.")

            st.rerun()

    # ----------------------------------------------
    # DOWNLOAD TRACKER
    # ----------------------------------------------

    st.download_button(
        "📥 Download My Application Tracker",
        data=applications.to_csv(index=False),
        file_name="my_applications.csv",
        mime="text/csv"
    )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "AI Job Hunter | Applications are never submitted "
    "without your approval."
)
