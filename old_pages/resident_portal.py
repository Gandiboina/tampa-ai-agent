import streamlit as st
import pandas as pd

from components.chatbot_widget import render_chatbot_widget
from components.complaint_form import render_complaint_form


def show_helpline():
    st.subheader("Help Line Numbers")
    st.info("City Services: 311")
    st.info("Emergency: 911")
    st.info("Public Works: (813) 274-8811")


def show_email_support():
    st.subheader("Email Support")
    st.write("Support Email: support@tampaai.gov")
    st.write("Escalation Email: complaints@tampaai.gov")


def render_resident_portal():
    st.title("Resident Portal - Tampa AI")
    st.write("Submit and track public complaints for Tampa residents.")

    if "chat_action" not in st.session_state:
        st.session_state.chat_action = ""

    map_data = pd.DataFrame(
        {
            "lat": [27.9506],
            "lon": [-82.4572],
        }
    )
    st.map(map_data)

    st.markdown("---")

    render_chatbot_widget()

    action = st.session_state.get("chat_action", "")

    if action == "make_complaint":
        st.markdown("---")
        render_complaint_form()

    elif action == "track_complaint":
        st.markdown("---")
        st.subheader("Track Complaint")
        st.info("Open the 'Complaint Tracking' page from the sidebar to track your complaint.")

    elif action == "helpline":
        st.markdown("---")
        show_helpline()

    elif action == "email_support":
        st.markdown("---")
        show_email_support()

    st.markdown("---")
    st.subheader("Manual Complaint Submission")
    render_complaint_form()