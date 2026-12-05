
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from services.campaign_service import (
    prepare_campaign,
    execute_campaign,
)

from services.template_service import (
    DEFAULT_SUBJECT,
    DEFAULT_BODY,
    get_personalized_email,
)

from services.history_service import (
    get_campaign_history,
    get_campaign_log,
    get_campaign_file,
)


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Personalized Email Campaign",
    page_icon="📧",
    layout="wide",
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


# --------------------------------------------------
# SESSION STATE INITIALIZATION
# --------------------------------------------------

if "campaign" not in st.session_state:
    st.session_state["campaign"] = None

if "campaign_result" not in st.session_state:
    st.session_state["campaign_result"] = None

if "subject_template" not in st.session_state:
    st.session_state["subject_template"] = DEFAULT_SUBJECT

if "body_template" not in st.session_state:
    st.session_state["body_template"] = DEFAULT_BODY


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def read_csv_preview(file_path: Path) -> pd.DataFrame:
    """Read a CSV file for display in Streamlit."""

    if not file_path.exists() or file_path.stat().st_size == 0:
        return pd.DataFrame()

    return pd.read_csv(file_path)


def show_download_button(
    column,
    campaign_dir: Path,
    label: str,
    filename: str,
):
    """Display a download button if the requested file exists."""

    file_path = get_campaign_file(campaign_dir, filename)

    if file_path:
        with file_path.open("rb") as file:
            file_bytes = file.read()

        column.download_button(
            label=f"Download {label}",
            data=file_bytes,
            file_name=filename,
            key=f"{campaign_dir.name}_{filename}",
        )


def display_campaign_metrics(summary: dict):
    """Display campaign statistics."""

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Records",
        summary.get("total_records", 0),
    )

    col2.metric(
        "Valid Recipients",
        summary.get("valid_records", 0),
    )

    col3.metric(
        "Submitted",
        summary.get("submitted", 0),
    )

    col4.metric(
        "Failed / Unconfirmed",
        summary.get("failed", 0),
    )


# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

st.sidebar.title("📧 Email Campaign")

st.sidebar.caption(
    "Personalized Email Campaign Management System"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Create Campaign",
        "Campaign History",
    ],
)


# ==================================================
# PAGE 1: OVERVIEW
# ==================================================

if page == "Overview":

    st.title("📧 Personalized Email Campaign")

    st.write(
        "Manage personalized email campaigns using CSV uploads, "
        "email templates and Gmail SMTP."
    )

    history = get_campaign_history()

    total_campaigns = len(history)

    total_submitted = sum(
        campaign.get("submitted", 0)
        for campaign in history
    )

    total_failed = sum(
        campaign.get("failed", 0)
        for campaign in history
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Campaigns",
        total_campaigns,
    )

    col2.metric(
        "Total Emails Submitted",
        total_submitted,
    )

    col3.metric(
        "Failed / Unconfirmed",
        total_failed,
    )

    st.divider()

    st.subheader("Recent Campaigns")

    if history:

        recent_campaigns = []

        for campaign in history[:5]:

            recent_campaigns.append({
                "Campaign": campaign.get(
                    "run_directory",
                    "Unknown",
                ),
                "Status": campaign.get(
                    "campaign_status",
                    "Unknown",
                ),
                "Total": campaign.get(
                    "total_records",
                    0,
                ),
                "Submitted": campaign.get(
                    "submitted",
                    0,
                ),
                "Failed": campaign.get(
                    "failed",
                    0,
                ),
            })

        st.dataframe(
            pd.DataFrame(recent_campaigns),
            use_container_width=True,
            hide_index=True,
        )

    else:
        st.info("No campaigns have been executed yet.")

    st.divider()

    st.subheader("Application Features")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 📁 CSV Validation")
        st.write(
            "Upload recipient CSV files, validate email addresses "
            "and identify duplicate records."
        )

        st.markdown("### ✉️ Email Templates")
        st.write(
            "Customize email subjects and message bodies "
            "using personalized placeholders."
        )

    with col2:
        st.markdown("### 🚀 Campaign Execution")
        st.write(
            "Send personalized emails using Gmail SMTP "
            "with execution progress tracking."
        )

        st.markdown("### 📊 Campaign History")
        st.write(
            "Review previous campaigns and download "
            "their execution reports."
        )


# ==================================================
# PAGE 2: CREATE CAMPAIGN
# ==================================================

elif page == "Create Campaign":

    st.title("🚀 Create Email Campaign")

    st.write(
        "Upload your recipient CSV, validate the records, "
        "customize your email and start your campaign."
    )

    # ----------------------------------------------
    # CSV UPLOAD
    # ----------------------------------------------

    st.subheader("1. Upload Recipients")

    uploaded_file = st.file_uploader(
        "Choose a CSV file",
        type=["csv"],
        help="Your CSV must contain Name and Email columns.",
    )

    if uploaded_file:

        st.success(
            f"Uploaded: {uploaded_file.name}"
        )

        if st.button(
            "Validate CSV",
            type="primary",
        ):

            try:

                campaign = prepare_campaign(
                    uploaded_file_name=uploaded_file.name,
                    uploaded_file_bytes=uploaded_file.getvalue(),
                )

                st.session_state["campaign"] = campaign
                st.session_state["campaign_result"] = None

                st.success("CSV validation completed!")

            except Exception as error:

                st.error(
                    f"CSV validation failed: {error}"
                )

    campaign = st.session_state.get("campaign")

    # ----------------------------------------------
    # CAMPAIGN PREVIEW
    # ----------------------------------------------

    if campaign:

        st.divider()

        st.subheader("2. Campaign Preview")

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Total Records",
            campaign["total_records"],
        )

        col2.metric(
            "Valid Recipients",
            campaign["valid_records"],
        )

        col3.metric(
            "Rejected Records",
            campaign["invalid_records"],
        )

        valid_tab, rejected_tab = st.tabs(
            [
                "Valid Recipients",
                "Rejected Recipients",
            ]
        )

        with valid_tab:

            valid_data = read_csv_preview(
                campaign["clean_csv"]
            )

            if not valid_data.empty:

                st.dataframe(
                    valid_data,
                    use_container_width=True,
                    hide_index=True,
                )

            else:
                st.info("No valid recipients found.")

        with rejected_tab:

            rejected_data = read_csv_preview(
                campaign["invalid_csv"]
            )

            if not rejected_data.empty:

                st.dataframe(
                    rejected_data,
                    use_container_width=True,
                    hide_index=True,
                )

            else:
                st.success("No rejected records found.")

        # ------------------------------------------
        # EMAIL TEMPLATE MANAGER
        # ------------------------------------------

        st.divider()

        st.subheader("3. Email Template Manager")

        st.caption(
            "Customize your email before starting the campaign."
        )

        subject_template = st.text_input(
            "Email Subject",
            key="subject_template",
        )

        body_template = st.text_area(
            "Email Body",
            key="body_template",
            height=250,
        )

        st.info(
            "Use placeholders such as {{Name}} to personalize "
            "your emails. You can also use other CSV column names."
        )

        # ------------------------------------------
        # LIVE EMAIL PREVIEW
        # ------------------------------------------

        st.markdown("### Live Email Preview")

        recipients = campaign["recipients"]

        if recipients:

            preview_recipient = recipients[0]

            preview_subject, preview_body = get_personalized_email(
                subject_template,
                body_template,
                preview_recipient,
            )

            st.markdown(
                f"**To:** {preview_recipient.get('Email', '')}"
            )

            st.markdown(
                f"**Subject:** {preview_subject}"
            )

            st.text(preview_body)

        else:

            st.warning(
                "There are no valid recipients to preview."
            )

        # ------------------------------------------
        # CAMPAIGN EXECUTION
        # ------------------------------------------

        st.divider()

        st.subheader("4. Start Campaign")

        if st.session_state.get("campaign_result"):

            st.success(
                "This campaign has already been executed. "
                "Upload and validate another CSV to create a new campaign."
            )

        elif not recipients:

            st.warning(
                "Campaign cannot start because there are no valid recipients."
            )

        else:

            confirmation = st.checkbox(
                f"I confirm sending {len(recipients)} emails "
                "using the selected template.",
                key="campaign_confirmation",
            )

            if st.button(
                "🚀 Start Campaign",
                type="primary",
                disabled=not confirmation,
            ):

                progress_bar = st.progress(0)

                progress_text = st.empty()

                current_status = st.empty()

                # ----------------------------------
                # PROGRESS CALLBACK
                # ----------------------------------

                def update_progress(
                    current,
                    total,
                    recipient_email,
                    status,
                ):

                    progress_bar.progress(
                        min(current / total, 1.0)
                    )

                    progress_text.write(
                        f"Processing {current} of {total} recipients"
                    )

                    current_status.write(
                        f"Recipient: {recipient_email} | Status: {status}"
                    )

                # ----------------------------------
                # EXECUTE CAMPAIGN
                # ----------------------------------

                try:

                    with st.spinner(
                        "Campaign is running. Please wait..."
                    ):

                        result = execute_campaign(
                            campaign,
                            progress_callback=update_progress,
                            subject_template=subject_template,
                            body_template=body_template,
                        )

                    st.session_state["campaign_result"] = result

                    st.success(
                        "Campaign execution completed!"
                    )

                    st.rerun()

                except Exception as error:

                    st.error(
                        f"Campaign execution failed: {error}"
                    )

        # ------------------------------------------
        # CAMPAIGN RESULT
        # ------------------------------------------

        result = st.session_state.get("campaign_result")

        if result:

            st.divider()

            st.subheader("5. Campaign Report")

            summary = result["summary"]

            status = summary.get(
                "campaign_status",
                "UNKNOWN",
            )

            if status == "COMPLETED":
                st.success(f"Campaign Status: {status}")

            elif status == "COMPLETED_WITH_ERRORS":
                st.warning(f"Campaign Status: {status}")

            else:
                st.error(f"Campaign Status: {status}")

            display_campaign_metrics(summary)

            st.write(
                f"**Started:** {summary.get('started_at', 'N/A')}"
            )

            st.write(
                f"**Completed:** {summary.get('completed_at', 'N/A')}"
            )

            st.write(
                f"**Duration:** "
                f"{summary.get('duration_seconds', 'N/A')} seconds"
            )

            if summary.get("error"):

                st.warning(
                    summary["error"]
                )

            # --------------------------------------
            # DELIVERY LOG
            # --------------------------------------

            st.subheader("Email Delivery Log")

            delivery_records = get_campaign_log(
                campaign["run_directory"]
            )

            if delivery_records:

                st.dataframe(
                    pd.DataFrame(delivery_records),
                    use_container_width=True,
                    hide_index=True,
                )

            # --------------------------------------
            # DOWNLOAD REPORTS
            # --------------------------------------

            st.subheader("Download Campaign Reports")

            col1, col2 = st.columns(2)

            show_download_button(
                col1,
                campaign["run_directory"],
                "Delivery Log",
                "email_delivery_log.csv",
            )

            show_download_button(
                col2,
                campaign["run_directory"],
                "Campaign Summary",
                "campaign_summary.json",
            )

            col3, col4 = st.columns(2)

            show_download_button(
                col3,
                campaign["run_directory"],
                "Validated Recipients",
                "validated_recipients.csv",
            )

            show_download_button(
                col4,
                campaign["run_directory"],
                "Rejected Recipients",
                "rejected_recipients.csv",
            )


# ==================================================
# PAGE 3: CAMPAIGN HISTORY
# ==================================================

elif page == "Campaign History":

    st.title("📚 Campaign History")

    st.write(
        "View previous campaigns, inspect delivery results "
        "and download campaign reports."
    )

    campaign_history = get_campaign_history()

    if not campaign_history:

        st.info(
            "No previous campaign reports were found."
        )

    else:

        # ------------------------------------------
        # CAMPAIGN SELECTOR
        # ------------------------------------------

        st.subheader("Previous Campaigns")

        selected_campaign = st.selectbox(
            "Select a campaign",
            options=campaign_history,
            format_func=lambda campaign: (
                f"{campaign.get('run_directory', 'Unknown')} "
                f"| {campaign.get('campaign_status', 'Unknown')}"
            ),
        )

        if selected_campaign:

            campaign_dir = selected_campaign[
                "campaign_directory"
            ]

            st.divider()

            # --------------------------------------
            # CAMPAIGN SUMMARY
            # --------------------------------------

            st.subheader("Campaign Overview")

            display_campaign_metrics(
                selected_campaign
            )

            st.write(
                f"**Status:** "
                f"{selected_campaign.get('campaign_status', 'Unknown')}"
            )

            st.write(
                f"**Input File:** "
                f"{selected_campaign.get('input_file', 'N/A')}"
            )

            st.write(
                f"**Started:** "
                f"{selected_campaign.get('started_at', 'N/A')}"
            )

            st.write(
                f"**Completed:** "
                f"{selected_campaign.get('completed_at', 'N/A')}"
            )

            st.write(
                f"**Duration:** "
                f"{selected_campaign.get('duration_seconds', 'N/A')} seconds"
            )

            if selected_campaign.get("error"):

                st.warning(
                    selected_campaign["error"]
                )

            # --------------------------------------
            # DELIVERY DETAILS
            # --------------------------------------

            st.divider()

            st.subheader("Delivery Details")

            delivery_records = get_campaign_log(
                campaign_dir
            )

            if delivery_records:

                delivery_df = pd.DataFrame(
                    delivery_records
                )

                st.dataframe(
                    delivery_df,
                    use_container_width=True,
                    hide_index=True,
                )

            else:

                st.info(
                    "No delivery log is available."
                )

            # --------------------------------------
            # CAMPAIGN DOWNLOADS
            # --------------------------------------

            st.divider()

            st.subheader("Campaign Files")

            col1, col2 = st.columns(2)

            show_download_button(
                col1,
                campaign_dir,
                "Original Recipients",
                "original_recipients.csv",
            )

            show_download_button(
                col2,
                campaign_dir,
                "Validated Recipients",
                "validated_recipients.csv",
            )

            col3, col4 = st.columns(2)

            show_download_button(
                col3,
                campaign_dir,
                "Rejected Recipients",
                "rejected_recipients.csv",
            )

            show_download_button(
                col4,
                campaign_dir,
                "Email Delivery Log",
                "email_delivery_log.csv",
            )

            col5, _ = st.columns(2)

            show_download_button(
                col5,
                campaign_dir,
                "Campaign Summary",
                "campaign_summary.json",
            )


# ==================================================
# FOOTER
# ==================================================

st.sidebar.divider()

st.sidebar.caption(
    "Personalized Email Campaign | Built with Python and Streamlit"
)
