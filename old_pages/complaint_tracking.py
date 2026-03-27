import streamlit as st
from services.tracking_service import track_complaint

def render_tracking_page():
    st.title("Track Complaint")

    complaint_id = st.text_input("Enter Complaint ID")

    if st.button("Track"):
        result = track_complaint(complaint_id)

        if result:
            st.success("Complaint found")
            st.write(f"**Complaint ID:** {result['complaint_id']}")
            st.write(f"**Name:** {result['resident_name']}")
            st.write(f"**Type:** {result['complaint_type']}")
            st.write(f"**Description:** {result['description']}")
            st.write(f"**Address:** {result['address']}")
            st.write(f"**Status:** {result['status']}")
            st.write(f"**Assigned Department:** {result['assigned_department']}")
            st.write(f"**Priority:** {result['priority']}")
            st.write(f"**Remarks:** {result['remarks']}")
            st.write(f"**Created At:** {result['created_at']}")
            st.write(f"**Last Updated:** {result['last_updated']}")
        else:
            st.error("Complaint ID not found")