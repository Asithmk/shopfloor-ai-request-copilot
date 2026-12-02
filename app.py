
import streamlit as st
import pandas as pd

from analyzer import analyze_request, find_similar_requests

from storage import (
    init_db,
    save_request,
    list_requests,
    update_request_status,
    get_request,
    save_review,
    get_review_history,
    list_all_review_history,
)


# ==================================================
# CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="ShopFloor AI Request Copilot",
    page_icon="🏭",
    layout="wide",
)

init_db()

st.session_state.setdefault("saved_analyses", {})
st.session_state.setdefault("pending_request", None)
st.session_state.setdefault("last_request_id", None)
st.session_state.setdefault("last_analysis", None)


# ==================================================
# STYLING
# ==================================================

st.markdown("""
<style>
.block-container {
    padding-top: 2rem;
    max-width: 1400px;
}

.hero {
    padding: 1.5rem;
    border-radius: 16px;
    background: linear-gradient(120deg, #10243a, #1b4965);
    color: white;
    margin-bottom: 1rem;
}

.hero p {
    color: #d9e8f2;
    margin-bottom: 0;
}
</style>
""", unsafe_allow_html=True)


# ==================================================
# HEADER
# ==================================================

st.markdown("""
<div class="hero">
    <h1>🏭 ShopFloor AI Request Copilot</h1>
    <p>
        Manufacturing IT request analysis, structuring and routing ·
        Independent portfolio prototype using synthetic data
    </p>
</div>
""", unsafe_allow_html=True)


# ==================================================
# HELPER: ANALYSIS DISPLAY
# ==================================================

def display_analysis(item, result):

    st.markdown("### Request analysis")

    st.caption(
        f"{item['request_id']} · Created {item['created_at']}"
    )

    method = result.get("analysis_method", "Unknown")

    if "Groq LLM" in method:
        st.success(f"Analysis method: {method}")
    elif "fallback" in method.lower():
        st.warning(f"Analysis method: {method}")
    else:
        st.info(f"Analysis method: {method}")

    if result.get("analysis_warning"):
        st.warning(result["analysis_warning"])

    st.caption("Recommendations require human validation.")

    st.divider()

    left, right = st.columns(2)

    with left:

        st.markdown("#### Classification")

        st.write(f"**Category:** {result.get('category', 'Unknown')}")
        st.write(f"**Priority:** {result.get('priority', 'Unknown')}")
        st.write(
            f"**Recommended team:** "
            f"{result.get('assigned_team', 'Not specified')}"
        )
        st.write(f"**Confidence:** {result.get('confidence', 'Unknown')}")

        st.markdown("#### Why this classification?")

        st.info(
            result.get(
                "category_reason",
                "Classification explanation unavailable."
            )
        )

        st.markdown("#### Priority explanation")

        st.info(
            result.get(
                "priority_reason",
                "Priority explanation unavailable."
            )
        )

        st.markdown("#### Confidence explanation")

        st.write(
            result.get(
                "confidence_reason",
                "Confidence explanation unavailable."
            )
        )

        st.markdown("#### Original request")

        st.write(item.get("description", ""))

    with right:

        st.markdown("#### Structured requirements")

        st.write(result.get("summary", "No summary available."))

        for requirement in result.get("requirements", []):
            st.markdown(f"- {requirement}")

        st.markdown("#### Missing information")

        missing = (
            result.get("missing_information")
            or result.get("questions")
            or []
        )

        if missing:
            for question in missing:
                st.warning(question)
        else:
            st.success("No major information gaps detected.")

        st.markdown("#### Suggested next steps")

        for step in result.get("next_steps", []):
            st.markdown(f"- {step}")

    st.markdown("#### Suggested acceptance criteria")

    for criterion in result.get("acceptance_criteria", []):
        st.markdown(f"- [ ] {criterion}")

    st.divider()


# ==================================================
# HELPER: SAVED ANALYSIS FOR OLD REQUESTS
# ==================================================

def get_saved_analysis(item):

    return {
        "category": item.get("category", "General IT Request"),
        "priority": item.get("priority", "Medium"),
        "assigned_team": item.get(
            "assigned_team",
            "Shop Floor IT Service Desk"
        ),
        "confidence": item.get("confidence", "Unknown"),
        "summary": item.get("summary", ""),
        "requirements": item.get("requirements", []),
        "questions": item.get("questions", []),
        "missing_information": item.get("questions", []),
        "next_steps": item.get("next_steps", []),
        "acceptance_criteria": item.get("acceptance_criteria", []),
        "category_reason": (
            "Original classification explanation was not stored."
        ),
        "priority_reason": (
            "Original priority explanation was not stored."
        ),
        "confidence_reason": (
            "Original confidence explanation was not stored."
        ),
        "analysis_method": (
            "Previously saved analysis "
            "(original provider metadata not stored)"
        ),
    }


# ==================================================
# HELPER: ANALYSE AND SAVE
# ==================================================

def analyse_and_save(title, description, area, impact):

    with st.spinner("Analysing request with AI..."):

        result = analyze_request(
            title,
            description,
            area,
            impact,
        )

        request_id = save_request(
            title,
            description,
            area,
            impact,
            result,
        )

    st.session_state["saved_analyses"][request_id] = result
    st.session_state["last_request_id"] = request_id
    st.session_state["last_analysis"] = result
    st.session_state["pending_request"] = None

    st.success(
        f"Request successfully analysed and saved: {request_id}"
    )

    st.rerun()


# ==================================================
# DASHBOARD METRICS
# ==================================================

requests = list_requests()

total = len(requests)

active_count = sum(
    r["status"] not in ("Resolved", "Closed")
    for r in requests
)

high_count = sum(
    r["priority"] in ("High", "Critical")
    for r in requests
)

c1, c2, c3 = st.columns(3)

c1.metric("Total requests", total)
c2.metric("Active requests", active_count)
c3.metric("High-priority requests", high_count)


# ==================================================
# NAVIGATION
# ==================================================

tab_new, tab_board, tab_detail, tab_review, tab_about = st.tabs([
    "＋ New request",
    "Request board",
    "Request details",
    "Human review",
    "About",
])


# ==================================================
# NEW REQUEST
# ==================================================

with tab_new:

    st.subheader("Submit a production IT request")

    with st.form("request_form"):

        title = st.text_input(
            "Short title",
            placeholder="e.g. Barcode scanner failure at packaging station",
        )

        description = st.text_area(
            "Describe the issue or requirement",
            height=160,
            placeholder=(
                "Explain what is happening, where it happens, "
                "business impact, frequency and error messages..."
            ),
        )

        area = st.selectbox(
            "Production area",
            [
                "Assembly",
                "Logistics",
                "Quality",
                "Maintenance",
                "Production planning",
                "Other",
            ],
        )

        impact = st.selectbox(
            "Business impact",
            ["Low", "Medium", "High", "Critical"],
        )

        submitted = st.form_submit_button(
            "Analyse request",
            type="primary",
            width="stretch",
        )

    if submitted:

        if not title.strip() or not description.strip():

            st.error(
                "Please provide both a title and a description."
            )

        else:

            matches = find_similar_requests(
                title,
                description,
                requests,
            )

            pending = {
                "title": title.strip(),
                "description": description.strip(),
                "area": area,
                "impact": impact,
                "matches": matches,
            }

            if matches:

                st.session_state["pending_request"] = pending

            else:

                analyse_and_save(
                    title.strip(),
                    description.strip(),
                    area,
                    impact,
                )

    # Duplicate confirmation

    pending = st.session_state.get("pending_request")

    if pending:

        st.divider()

        st.warning(
            f"Found {len(pending['matches'])} potentially similar "
            "existing request(s)."
        )

        st.markdown("#### Potentially similar requests")

        for match in pending["matches"]:

            st.markdown(
                f"- **{match['request_id']}** — "
                f"{match['title']} "
                f"({match['similarity']}% similarity, "
                f"Status: {match['status']})"
            )

        st.info(
            "This request has not been saved yet. "
            "Choose whether to proceed or cancel."
        )

        col_save, col_cancel = st.columns(2)

        with col_save:

            if st.button(
                "Save anyway",
                type="primary",
                width="stretch",
            ):

                analyse_and_save(
                    pending["title"],
                    pending["description"],
                    pending["area"],
                    pending["impact"],
                )

        with col_cancel:

            if st.button(
                "Cancel submission",
                width="stretch",
            ):

                st.session_state["pending_request"] = None
                st.success("Submission cancelled.")
                st.rerun()

    else:

        last_id = st.session_state.get("last_request_id")
        last_result = st.session_state.get("last_analysis")

        if last_id and last_result:

            last_item = get_request(last_id)

            if last_item:

                st.markdown("### Latest submitted analysis")

                display_analysis(last_item, last_result)


# ==================================================
# REQUEST BOARD
# ==================================================

with tab_board:

    st.subheader("Request overview")

    if requests:

        df = pd.DataFrame(requests)

        display_cols = [
            "request_id",
            "title",
            "category",
            "priority",
            "assigned_team",
            "status",
            "created_at",
        ]

        st.dataframe(
            df[display_cols],
            width="stretch",
            hide_index=True,
        )

        st.markdown("#### Export requests")

        csv_data = (
            df[display_cols]
            .to_csv(index=False)
            .encode("utf-8-sig")
        )

        st.download_button(
            "Download request register (CSV)",
            csv_data,
            file_name="shopfloor_request_register.csv",
            mime="text/csv",
        )

    else:

        st.info("No requests yet.")


# ==================================================
# REQUEST DETAILS
# ==================================================

with tab_detail:

    st.subheader("Request details")

    ids = [r["request_id"] for r in requests]

    default_id = st.session_state.get("last_request_id")

    if ids:

        default_index = (
            ids.index(default_id)
            if default_id in ids
            else 0
        )

        selected = st.selectbox(
            "Select request",
            ids,
            index=default_index,
            format_func=lambda rid: next(
                (
                    f"{r['title']} ({rid})"
                    for r in requests
                    if r["request_id"] == rid
                ),
                rid,
            ),
        )

        item = get_request(selected)

        if item:

            st.markdown(f"## {item['title']}")

            result = st.session_state["saved_analyses"].get(selected)

            if result is None and selected == default_id:
                result = st.session_state.get("last_analysis")

            if result is None:
                result = get_saved_analysis(item)

            display_analysis(item, result)

            st.markdown("### Request status")

            statuses = [
                "New",
                "Triaged",
                "In Progress",
                "Waiting for Information",
                "Resolved",
                "Closed",
            ]

            current_status = item.get("status", "New")

            if current_status not in statuses:
                statuses.append(current_status)

            new_status = st.selectbox(
                "Update request status",
                statuses,
                index=statuses.index(current_status),
            )

            if st.button("Save status", type="primary"):

                update_request_status(selected, new_status)

                st.success("Request status updated.")
                st.rerun()

    else:

        st.info("Submit a request first.")


# ==================================================
# HUMAN REVIEW AND APPROVAL
# ==================================================

with tab_review:

    st.subheader("Human Review & Approval")

    st.write(
        "Review AI-generated recommendations before accepting "
        "them as approved requirements."
    )

    all_requests = list_requests()

    pending_requests = [
        r for r in all_requests
        if r.get("review_status", "Pending") == "Pending"
    ]

    approved_requests = [
        r for r in all_requests
        if r.get("review_status") == "Approved"
    ]

    changes_requests = [
        r for r in all_requests
        if r.get("review_status") == "Changes Requested"
    ]

    m1, m2, m3 = st.columns(3)

    m1.metric("Awaiting review", len(pending_requests))
    m2.metric("Approved", len(approved_requests))
    m3.metric("Changes requested", len(changes_requests))

    # --------------------------------------------------
    # GLOBAL AUDIT HISTORY EXPORT
    # --------------------------------------------------

    st.divider()
    st.markdown("### Audit history export")

    all_history = list_all_review_history()

    if all_history:

        history_df = pd.DataFrame(all_history)

        st.caption(
            f"{len(history_df)} review decision(s) recorded "
            "across all requests."
        )

        export_columns = [
            "history_id",
            "request_id",
            "request_title",
            "production_area",
            "business_impact",
            "reviewer_name",
            "original_category",
            "reviewed_category",
            "original_priority",
            "reviewed_priority",
            "original_team",
            "reviewed_team",
            "reviewer_comment",
            "review_status",
            "reviewed_at",
        ]

        export_df = history_df[export_columns]

        audit_csv = export_df.to_csv(
            index=False
        ).encode("utf-8-sig")

        st.download_button(
            label="Download complete audit history (CSV)",
            data=audit_csv,
            file_name="shopfloor_review_audit_history.csv",
            mime="text/csv",
            type="primary",
            width="stretch",
        )

        with st.expander("Preview complete audit history"):

            st.dataframe(
                export_df,
                width="stretch",
                hide_index=True,
            )

    else:

        st.info(
            "No review decisions have been recorded yet. "
            "The audit export will become available after the "
            "first review is saved."
        )

    st.divider()

    # --------------------------------------------------
    # REVIEW QUEUE
    # --------------------------------------------------

    review_options = {
        "Pending": pending_requests,
        "Approved": approved_requests,
        "Changes Requested": changes_requests,
    }

    selected_filter = st.selectbox(
        "Review queue",
        list(review_options.keys()),
    )

    filtered_requests = review_options[selected_filter]

    if not filtered_requests:

        st.info(f"No requests with status: {selected_filter}")

    else:

        selected_review_id = st.selectbox(
            "Select request to review",
            [r["request_id"] for r in filtered_requests],
            format_func=lambda rid: next(
                (
                    f"{r['title']} ({rid})"
                    for r in filtered_requests
                    if r["request_id"] == rid
                ),
                rid,
            ),
        )

        review_item = get_request(selected_review_id)

        if review_item:

            st.markdown(f"### {review_item['title']}")

            st.caption(
                f"{review_item['request_id']} · "
                f"Production area: {review_item['area']}"
            )

            st.markdown("#### Original request")
            st.write(review_item["description"])

            st.divider()

            st.markdown("#### AI recommendations")

            st.write(
                f"Suggested category: **{review_item['category']}**"
            )

            st.write(
                f"Suggested priority: **{review_item['priority']}**"
            )

            st.write(
                f"Suggested team: **{review_item['assigned_team']}**"
            )

            st.divider()

            st.markdown("#### Reviewer decision")

            categories = [
                "Network & Connectivity",
                "Production Application",
                "Hardware & Workstation",
                "Data & Reporting",
                "Access & Identity",
                "Automation & Integration",
                "General IT Request",
            ]

            priorities = [
                "Low",
                "Medium",
                "High",
                "Critical",
            ]

            teams = [
                "Network Operations",
                "Manufacturing Applications",
                "Workplace / Shop Floor Support",
                "Data & Analytics",
                "Identity & Access Management",
                "IT Automation & Integration",
                "Shop Floor IT Service Desk",
            ]

            current_category = (
                review_item.get("reviewed_category")
                or review_item["category"]
            )

            current_priority = (
                review_item.get("reviewed_priority")
                or review_item["priority"]
            )

            current_team = (
                review_item.get("reviewed_team")
                or review_item["assigned_team"]
            )

            category_index = (
                categories.index(current_category)
                if current_category in categories
                else 0
            )

            priority_index = (
                priorities.index(current_priority)
                if current_priority in priorities
                else 1
            )

            team_index = (
                teams.index(current_team)
                if current_team in teams
                else 0
            )

            with st.form("human_review_form"):

                reviewer_name = st.text_input(
                    "Reviewer name",
                    placeholder="e.g. IT Service Manager",
                )

                reviewed_category = st.selectbox(
                    "Confirmed category",
                    categories,
                    index=category_index,
                )

                reviewed_priority = st.selectbox(
                    "Confirmed priority",
                    priorities,
                    index=priority_index,
                )

                reviewed_team = st.selectbox(
                    "Responsible team",
                    teams,
                    index=team_index,
                )

                reviewer_comment = st.text_area(
                    "Reviewer comments",
                    value=review_item.get("reviewer_comment") or "",
                    placeholder=(
                        "Explain your decision, corrections "
                        "or additional requirements..."
                    ),
                )

                decision = st.radio(
                    "Review decision",
                    [
                        "Approved",
                        "Changes Requested",
                        "Pending",
                    ],
                    horizontal=True,
                )

                submitted_review = st.form_submit_button(
                    "Save review decision",
                    type="primary",
                    width="stretch",
                )

            if submitted_review:

                if not reviewer_name.strip():

                    st.error("Please enter a reviewer name.")

                else:

                    save_review(
                        selected_review_id,
                        reviewed_category,
                        reviewed_priority,
                        reviewed_team,
                        reviewer_comment,
                        decision,
                        reviewer_name.strip(),
                    )

                    st.success(
                        f"Review saved: {decision}"
                    )

                    st.rerun()

            st.divider()

            st.markdown("#### Audit trail")

            history = get_review_history(selected_review_id)

            if history:

                for entry in history:

                    with st.expander(
                        f"{entry['review_status']} · "
                        f"{entry['reviewed_at']} · "
                        f"{entry['reviewer_name']}"
                    ):

                        st.write(
                            f"**Original AI category:** "
                            f"{entry['original_category']}"
                        )

                        st.write(
                            f"**Reviewed category:** "
                            f"{entry['reviewed_category']}"
                        )

                        st.write(
                            f"**Original AI priority:** "
                            f"{entry['original_priority']}"
                        )

                        st.write(
                            f"**Reviewed priority:** "
                            f"{entry['reviewed_priority']}"
                        )

                        st.write(
                            f"**Original AI team:** "
                            f"{entry['original_team']}"
                        )

                        st.write(
                            f"**Reviewed team:** "
                            f"{entry['reviewed_team']}"
                        )

                        st.write(
                            f"**Reviewer:** {entry['reviewer_name']}"
                        )

                        st.write(
                            f"**Comments:** "
                            f"{entry['reviewer_comment'] or 'No comments'}"
                        )

            else:

                st.info("No audit history recorded yet.")


# ==================================================
# ABOUT
# ==================================================

with tab_about:

    st.subheader("Purpose and scope")

    st.write(
        "This independent portfolio prototype demonstrates "
        "how manufacturing IT teams could structure incoming "
        "production requests."
    )

    st.write(
        "It uses synthetic example data and does not connect "
        "to BMW systems or represent an official BMW solution."
    )

    st.markdown("#### Workflow")

    st.markdown("""
    1. Capture a production IT request.
    2. Detect potentially similar existing requests.
    3. Allow human confirmation before saving duplicates.
    4. Analyse requests using a Groq LLM when available.
    5. Use rule-based analysis as a fallback.
    6. Classify requests and assess priority.
    7. Extract structured requirements.
    8. Identify missing information.
    9. Recommend clarification questions and next steps.
    10. Define proposed acceptance criteria.
    11. Track request status.
    12. Review and approve AI recommendations.
    13. Record review decisions in an audit trail.
    14. Export the request register and review audit history.
    """)

    st.markdown("#### Technology")

    st.markdown("""
    - Python
    - Streamlit
    - SQLite
    - Pandas
    - Groq LLM API
    - OpenAI-compatible Python SDK
    - Rule-based fallback analysis
    - Similarity-based duplicate detection
    - Pytest
    """)

    st.markdown("#### Human oversight")

    st.info(
        "AI outputs are recommendations, not approved decisions. "
        "A human must validate classifications, priorities, routing "
        "and acceptance criteria before operational use."
    )

    st.markdown("#### Project limitations")

    st.write(
        "This prototype uses synthetic data. It does not integrate "
        "with Jira, ServiceNow, factory networks or production systems. "
        "Reviewer names are manually entered and are not authenticated "
        "identities. Audit history records decisions from the time "
        "they are saved; earlier decisions are not reconstructed."
    )
