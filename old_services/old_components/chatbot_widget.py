import streamlit as st

def render_chatbot_widget():
    st.markdown("""
    <style>
    .chatbot-box {
        position: fixed;
        bottom: 90px;
        right: 20px;
        width: 320px;
        background: white;
        border-radius: 15px;
        box-shadow: 0 4px 20px rgba(0,0,0,0.2);
        padding: 15px;
        z-index: 9999;
        border: 1px solid #ddd;
    }
    .chatbot-header {
        font-size: 18px;
        font-weight: bold;
        margin-bottom: 10px;
        color: #0b5394;
    }
    .chatbot-message {
        background: #f1f3f4;
        padding: 10px;
        border-radius: 10px;
        margin-bottom: 10px;
        font-size: 14px;
    }
    .floating-btn {
        position: fixed;
        bottom: 20px;
        right: 20px;
        width: 60px;
        height: 60px;
        border-radius: 50%;
        background-color: #0b5394;
        color: white;
        font-size: 30px;
        text-align: center;
        line-height: 60px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        z-index: 9999;
    }
    </style>
    """, unsafe_allow_html=True)

    if "chatbot_open" not in st.session_state:
        st.session_state.chatbot_open = False

    col1, col2, col3 = st.columns([8, 1, 1])
    with col3:
        if st.button("💬", key="open_chat_btn"):
            st.session_state.chatbot_open = not st.session_state.chatbot_open

    if st.session_state.chatbot_open:
        st.markdown("""
        <div class="chatbot-box">
            <div class="chatbot-header">Tampa AI Assistant</div>
            <div class="chatbot-message">
                Hi, I’m Tampa AI Assistant. How can I help you today?
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("### Quick Help")
        if st.button("Make Complaint"):
            st.session_state.chat_action = "make_complaint"

        if st.button("Track Complaint"):
            st.session_state.chat_action = "track_complaint"

        if st.button("Help Line Numbers"):
            st.session_state.chat_action = "helpline"

        if st.button("Email Support"):
            st.session_state.chat_action = "email_support"

        user_query = st.text_input("Type your question", key="chat_input")

        if user_query:
            q = user_query.lower()

            if "pothole" in q:
                st.info("To report a pothole, click 'Make Complaint' and choose Pothole as the complaint type.")
            elif "track" in q:
                st.info("To track your complaint, click 'Track Complaint' and enter your Complaint ID.")
            elif "help" in q or "number" in q:
                st.info("City Help Line: 311 | Emergency: 911")
            elif "email" in q:
                st.info("Support Email: support@tampaai.gov")
            else:
                st.warning("Sorry, I could not understand that. Please use one of the quick actions.")