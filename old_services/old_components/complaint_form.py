import streamlit as st
from services.complaint_service import submit_complaint

def render_complaint_form():
    st.subheader("File a Complaint")

    with st.form("complaint_form"):
        resident_name = st.text_input("Your Name")
        contact_info = st.text_input("Phone or Email")
        complaint_type = st.selectbox(
            "Complaint Type",
            [
                "Pothole",
                "Garbage",
                "Streetlight",
                "Drainage",
                "Water Leakage",
                "Illegal Dumping",
                "Traffic Signal",
                "Sidewalk Damage",
                "Park Issue",
                "Other"
            ]
        )
        description = st.text_area("Description")
        address = st.text_input("Address / Location")
        latitude = st.text_input("Latitude", value="27.9506")
        longitude = st.text_input("Longitude", value="-82.4572")
        uploaded_file = st.file_uploader("Upload Photo (optional)", type=["png", "jpg", "jpeg"])

        submitted = st.form_submit_button("Submit Complaint")

        if submitted:
            image_path = uploaded_file.name if uploaded_file else ""

            complaint_id = submit_complaint(
                resident_name=resident_name,
                contact_info=contact_info,
                complaint_type=complaint_type,
                description=description,
                address=address,
                latitude=latitude,
                longitude=longitude,
                image_path=image_path
            )

            st.success(f"Complaint submitted successfully. Your Complaint ID: {complaint_id}")