import streamlit as st
import pandas as pd
from services.complaint_service import load_complaints, update_complaint_status

def render_official_dashboard():
    st.title("Official Dashboard - Complaint Management")

    df = load_complaints()

    if df.empty:
        st.warning("No complaints available.")
        return

    st.subheader("Dashboard Summary")

    total = len(df)
    submitted = len(df[df["status"] == "Submitted"])
    in_progress = len(df[df["status"] == "In Progress"])
    resolved = len(df[df["status"] == "Resolved"])

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total", total)
    c2.metric("Submitted", submitted)
    c3.metric("In Progress", in_progress)
    c4.metric("Resolved", resolved)

    st.markdown("---")
    st.subheader("Filters")

    status_filter = st.selectbox("Filter by Status", ["All"] + sorted(df["status"].dropna().unique().tolist()))
    type_filter = st.selectbox("Filter by Type", ["All"] + sorted(df["complaint_type"].dropna().unique().tolist()))
    priority_filter = st.selectbox("Filter by Priority", ["All"] + sorted(df["priority"].dropna().unique().tolist()))

    filtered_df = df.copy()

    if status_filter != "All":
        filtered_df = filtered_df[filtered_df["status"] == status_filter]
    if type_filter != "All":
        filtered_df = filtered_df[filtered_df["complaint_type"] == type_filter]
    if priority_filter != "All":
        filtered_df = filtered_df[filtered_df["priority"] == priority_filter]

    st.dataframe(filtered_df, use_container_width=True)

    st.markdown("---")
    st.subheader("Update Complaint")

    complaint_id = st.text_input("Complaint ID to update")
    new_status = st.selectbox("New Status", ["Submitted", "Under Review", "Assigned", "In Progress", "Resolved", "Closed"])
    new_department = st.text_input("Assigned Department")
    new_priority = st.selectbox("Priority", ["Low", "Medium", "High"])
    remarks = st.text_area("Remarks")

    if st.button("Update Complaint"):
        success = update_complaint_status(
            complaint_id=complaint_id,
            status=new_status,
            remarks=remarks,
            assigned_department=new_department,
            priority=new_priority
        )

        if success:
            st.success("Complaint updated successfully")
            st.rerun()
        else:
            st.error("Complaint ID not found")