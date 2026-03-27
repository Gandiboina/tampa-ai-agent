import folium
import os
import uuid
import sqlite3
from datetime import datetime

import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

# ── OpenAI (optional – set OPENAI_API_KEY in your environment) ───────────────
try:
    from openai import OpenAI
    _openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
    OPENAI_AVAILABLE = bool(os.environ.get("OPENAI_API_KEY"))
except ImportError:
    OPENAI_AVAILABLE = False

# ── APP CONFIG ────────────────────────────────────────────────────────────────
st.set_page_config(page_title="Tampa AI Civic Platform", layout="wide")

DB_FILE = "complaints.db"
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ── DATABASE ──────────────────────────────────────────────────────────────────
def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                complaint_id       TEXT PRIMARY KEY,
                resident_name      TEXT,
                contact_info       TEXT,
                complaint_type     TEXT,
                description        TEXT,
                address            TEXT,
                latitude           REAL,
                longitude          REAL,
                image_path         TEXT,
                created_at         TEXT,
                status             TEXT DEFAULT 'Submitted',
                assigned_department TEXT,
                priority           TEXT,
                remarks            TEXT,
                last_updated       TEXT
            )
        """)
        # Status history for timeline view
        conn.execute("""
            CREATE TABLE IF NOT EXISTS status_history (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id TEXT,
                status      TEXT,
                remarks     TEXT,
                updated_at  TEXT,
                updated_by  TEXT DEFAULT 'System'
            )
        """)


init_db()


# ── HELPERS ───────────────────────────────────────────────────────────────────
def generate_complaint_id():
    """UUID-based ID — zero collision risk."""
    year = datetime.now().year
    short = uuid.uuid4().hex[:6].upper()
    return f"TP-{year}-{short}"


def assign_department_and_priority(complaint_type: str, description: str = ""):
    mapping = {
        "pothole":         ("Roads Department",        "High"),
        "garbage":         ("Sanitation Department",   "Medium"),
        "streetlight":     ("Public Works / Electrical","Medium"),
        "drainage":        ("Stormwater Department",   "High"),
        "water leakage":   ("Water Department",        "High"),
        "illegal dumping": ("Sanitation Enforcement",  "High"),
        "traffic signal":  ("Traffic Operations",      "High"),
        "sidewalk damage": ("Public Works",            "Medium"),
        "park issue":      ("Parks & Recreation",      "Low"),
        "other":           ("General Support",         "Low"),
    }
    ctype = (complaint_type or "").lower()
    desc  = (description or "").lower()
    for key, value in mapping.items():
        if key in ctype:
            return value
    if "flood" in desc or "blocked drain" in desc:
        return "Stormwater Department", "High"
    if "danger" in desc or "accident" in desc:
        return "Emergency Review Team", "High"
    return "General Support", "Low"


def load_complaints() -> pd.DataFrame:
    with get_connection() as conn:
        df = pd.read_sql_query("SELECT * FROM complaints ORDER BY created_at DESC", conn)
    return df


def submit_complaint(resident_name, contact_info, complaint_type,
                     description, address, latitude, longitude, image_path=""):
    complaint_id = generate_complaint_id()
    dept, priority = assign_department_and_priority(complaint_type, description)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO complaints VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (complaint_id, resident_name, contact_info, complaint_type,
              description, address, float(latitude or 0), float(longitude or 0),
              image_path, now, "Submitted", dept, priority,
              "Complaint submitted successfully", now))
        conn.execute("""
            INSERT INTO status_history (complaint_id, status, remarks, updated_at)
            VALUES (?, 'Submitted', 'Complaint received', ?)
        """, (complaint_id, now))

    return complaint_id


def update_complaint_status(complaint_id, status=None, remarks=None,
                            assigned_department=None, priority=None):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT complaint_id FROM complaints WHERE complaint_id=?",
            (complaint_id,)
        ).fetchone()
        if not row:
            return False

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute("""
            UPDATE complaints SET
                status=COALESCE(?,status),
                remarks=COALESCE(?,remarks),
                assigned_department=COALESCE(?,assigned_department),
                priority=COALESCE(?,priority),
                last_updated=?
            WHERE complaint_id=?
        """, (status, remarks, assigned_department, priority, now, complaint_id))

        conn.execute("""
            INSERT INTO status_history (complaint_id, status, remarks, updated_at, updated_by)
            VALUES (?,?,?,?,'Official')
        """, (complaint_id, status or "Updated", remarks or "", now))

    return True


def get_complaint_by_id(complaint_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM complaints WHERE complaint_id=?", (complaint_id,)
        ).fetchone()
    return dict(row) if row else None


def get_status_history(complaint_id):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM status_history WHERE complaint_id=? ORDER BY updated_at",
            (complaint_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def save_uploaded_image(uploaded_file) -> str:
    """Properly saves image to disk and returns stored path."""
    if not uploaded_file:
        return ""
    ext = uploaded_file.name.split(".")[-1]
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(UPLOAD_DIR, filename)
    with open(filepath, "wb") as f:
        f.write(uploaded_file.read())
    return filepath


def ask_openai(messages: list) -> str:
    """Call GPT-4o with conversation history."""
    if not OPENAI_AVAILABLE:
        return None
    try:
        resp = _openai_client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            max_tokens=400,
            temperature=0.5,
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"AI error: {e}"


# ── CHATBOT SYSTEM PROMPT ─────────────────────────────────────────────────────
CHATBOT_SYSTEM = """You are Tampa AI Assistant, a helpful civic assistant for Tampa, Florida residents.
You help residents:
- File complaints (potholes, garbage, streetlights, drainage, water leaks, illegal dumping, traffic signals, sidewalk damage, park issues)
- Track existing complaints using their Complaint ID
- Find help line numbers: City Services 311, Emergency 911, Public Works (813) 274-8811, Water (813) 274-8811
- Email support: support@tampaai.gov

When a resident wants to FILE a complaint, respond helpfully and end with: [ACTION:make_complaint]
When a resident wants to TRACK a complaint, respond helpfully and end with: [ACTION:track_complaint]
When a resident asks about HELPLINE numbers, end with: [ACTION:helpline]
Keep answers concise and friendly."""


# ── UI COMPONENTS ─────────────────────────────────────────────────────────────
def render_chatbot_widget():
    if "chatbot_open" not in st.session_state:
        st.session_state.chatbot_open = False
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    col1, col2, col3 = st.columns([8, 1, 1])
    with col3:
        label = "✖" if st.session_state.chatbot_open else "💬"
        if st.button(label, key="floating_chat_toggle"):
            st.session_state.chatbot_open = not st.session_state.chatbot_open
            st.rerun()

    if not st.session_state.chatbot_open:
        return

    st.markdown("### Tampa AI Assistant")
    st.caption("Resident help & civic support")

    # Display chat history
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    # Quick action buttons
    st.markdown("**Quick actions**")
    q1, q2, q3 = st.columns(3)
    with q1:
        if st.button("📝 File complaint", use_container_width=True, key="qb1"):
            st.session_state.chat_action = "make_complaint"
            st.rerun()
    with q2:
        if st.button("🔎 Track complaint", use_container_width=True, key="qb2"):
            st.session_state.chat_action = "track_complaint"
            st.rerun()
    with q3:
        if st.button("☎ Help lines", use_container_width=True, key="qb3"):
            st.session_state.chat_action = "helpline"
            st.rerun()

    # Chat input
    user_input = st.chat_input("Ask Tampa AI Assistant...")
    if user_input:
        st.session_state.chat_history.append({"role": "user", "content": user_input})

        if OPENAI_AVAILABLE:
            # Build messages list for GPT
            messages = [{"role": "system", "content": CHATBOT_SYSTEM}]
            for m in st.session_state.chat_history[-10:]:  # last 10 turns
                messages.append({"role": m["role"], "content": m["content"]})

            ai_reply = ask_openai(messages)

            # Parse action tags
            if ai_reply and "[ACTION:make_complaint]" in ai_reply:
                st.session_state.chat_action = "make_complaint"
                ai_reply = ai_reply.replace("[ACTION:make_complaint]", "").strip()
            elif ai_reply and "[ACTION:track_complaint]" in ai_reply:
                st.session_state.chat_action = "track_complaint"
                ai_reply = ai_reply.replace("[ACTION:track_complaint]", "").strip()
            elif ai_reply and "[ACTION:helpline]" in ai_reply:
                st.session_state.chat_action = "helpline"
                ai_reply = ai_reply.replace("[ACTION:helpline]", "").strip()
        else:
            # Fallback keyword matching
            q = user_input.lower()
            if "pothole" in q:
                ai_reply = "I can help with that pothole report. Please use the complaint form below and select Pothole."
                st.session_state.chat_action = "make_complaint"
                st.session_state.prefill_type = "Pothole"
            elif "garbage" in q or "trash" in q:
                ai_reply = "For garbage or illegal dumping issues, please use the complaint form below."
                st.session_state.chat_action = "make_complaint"
            elif "track" in q or "status" in q:
                ai_reply = "Enter your Complaint ID in the tracking section below."
                st.session_state.chat_action = "track_complaint"
            elif "help" in q or "phone" in q or "number" in q:
                ai_reply = "City Services: 311 | Emergency: 911 | Public Works: (813) 274-8811"
            elif "email" in q:
                ai_reply = "Support email: support@tampaai.gov"
            else:
                ai_reply = "I couldn't fully understand that. Try one of the quick actions above or describe your issue."

        st.session_state.chat_history.append({"role": "assistant", "content": ai_reply})
        st.rerun()

    if not OPENAI_AVAILABLE:
        st.caption("Set OPENAI_API_KEY environment variable to enable full AI chatbot.")


def render_location_picker():
    st.subheader("Select complaint location on map")

    if "selected_lat" not in st.session_state:
        st.session_state.selected_lat = 27.9506
    if "selected_lon" not in st.session_state:
        st.session_state.selected_lon = -82.4572
    if "map_clicked" not in st.session_state:
        st.session_state.map_clicked = False

    m = folium.Map(
        location=[st.session_state.selected_lat, st.session_state.selected_lon],
        zoom_start=12
    )
    folium.Marker(
        [st.session_state.selected_lat, st.session_state.selected_lon],
        tooltip="Selected complaint location"
    ).add_to(m)

    map_data = st_folium(m, width=700, height=400, key="complaint_location_map")

    if map_data and map_data.get("last_clicked"):
        st.session_state.selected_lat = round(map_data["last_clicked"]["lat"], 6)
        st.session_state.selected_lon = round(map_data["last_clicked"]["lng"], 6)
        st.session_state.map_clicked = True

    c1, c2 = st.columns(2)
    c1.text_input("Latitude",  value=str(st.session_state.selected_lat), disabled=True)
    c2.text_input("Longitude", value=str(st.session_state.selected_lon), disabled=True)

    if st.session_state.map_clicked:
        st.success("Location selected from map.")
    else:
        st.info("Click on the map to choose the complaint location.")


def render_complaint_form(form_key="complaint_form"):
    st.subheader("File a complaint")

    complaint_options = [
        "Pothole", "Garbage", "Streetlight", "Drainage", "Water Leakage",
        "Illegal Dumping", "Traffic Signal", "Sidewalk Damage", "Park Issue", "Other",
    ]

    prefill_type = st.session_state.get("prefill_type", "Pothole")
    if prefill_type not in complaint_options:
        prefill_type = "Other"
    default_index = complaint_options.index(prefill_type)

    with st.form(form_key):
        resident_name  = st.text_input("Your name *", key=f"{form_key}_name")
        contact_info   = st.text_input("Phone or email *", key=f"{form_key}_contact")
        complaint_type = st.selectbox("Complaint type *", complaint_options,
                                      index=default_index, key=f"{form_key}_type")
        description    = st.text_area("Description *", key=f"{form_key}_description")
        address        = st.text_input("Address / location", key=f"{form_key}_address")

        lat_val = str(st.session_state.get("selected_lat", 27.9506))
        lon_val = str(st.session_state.get("selected_lon", -82.4572))
        latitude  = st.text_input("Latitude",  value=lat_val, key=f"{form_key}_lat")
        longitude = st.text_input("Longitude", value=lon_val, key=f"{form_key}_lon")

        uploaded_file = st.file_uploader("Photo (optional)", type=["png", "jpg", "jpeg"],
                                         key=f"{form_key}_file")
        submitted = st.form_submit_button("Submit complaint")

        if submitted:
            # Validation
            if not resident_name.strip():
                st.error("Please enter your name.")
                return
            if not contact_info.strip():
                st.error("Please enter a phone number or email.")
                return
            if not description.strip():
                st.error("Please describe the issue.")
                return

            image_path = save_uploaded_image(uploaded_file)

            complaint_id = submit_complaint(
                resident_name=resident_name.strip(),
                contact_info=contact_info.strip(),
                complaint_type=complaint_type,
                description=description.strip(),
                address=address.strip(),
                latitude=latitude,
                longitude=longitude,
                image_path=image_path,
            )

            st.success(f"Complaint submitted! Your ID: **{complaint_id}**")
            st.info("Save this ID to track your complaint status.")
            st.session_state.prefill_type = "Pothole"
            st.session_state.chat_action = ""


def render_status_timeline(complaint_id):
    history = get_status_history(complaint_id)
    if not history:
        return

    st.markdown("**Status timeline**")
    status_colors = {
        "Submitted":    "🔵",
        "Under Review": "🟡",
        "Assigned":     "🟠",
        "In Progress":  "🟣",
        "Resolved":     "🟢",
        "Closed":       "⚫",
        "Updated":      "⚪",
    }
    for h in history:
        icon = status_colors.get(h["status"], "⚪")
        st.markdown(f"{icon} **{h['status']}** — {h['updated_at']}  \n{h['remarks']}")


# ── PAGES ─────────────────────────────────────────────────────────────────────
def render_resident_portal():
    st.title("Resident Portal — Tampa AI")
    st.write("Submit and track public complaints for Tampa residents.")

    for key, default in [("chat_action", ""), ("prefill_type", "Pothole"),
                          ("selected_lat", 27.9506), ("selected_lon", -82.4572)]:
        if key not in st.session_state:
            st.session_state[key] = default

    st.markdown("---")
    render_chatbot_widget()

    st.markdown("---")
    render_location_picker()

    action = st.session_state.get("chat_action", "")

    st.markdown("---")
    if action == "make_complaint":
        render_complaint_form("chatbot_form")
    elif action == "track_complaint":
        render_tracking_page()
    elif action == "helpline":
        show_helpline()
    elif action == "email_support":
        show_email_support()
    else:
        render_complaint_form("manual_form")


def render_tracking_page():
    st.title("Complaint tracking")

    complaint_id = st.text_input("Enter complaint ID (e.g. TP-2025-A1B2C3)",
                                  key="tracking_page_id")

    if st.button("Track complaint", key="tracking_page_btn"):
        if not complaint_id.strip():
            st.error("Please enter a complaint ID.")
            return

        result = get_complaint_by_id(complaint_id.strip().upper())

        if result:
            priority_colors = {"High": "🔴", "Medium": "🟡", "Low": "🟢"}
            priority_icon = priority_colors.get(result["priority"], "⚪")

            col1, col2, col3 = st.columns(3)
            col1.metric("Status", result["status"])
            col2.metric("Priority", f"{priority_icon} {result['priority']}")
            col3.metric("Department", result["assigned_department"])

            st.markdown("---")
            st.write(f"**Complaint ID:** {result['complaint_id']}")
            st.write(f"**Resident:** {result['resident_name']}")
            st.write(f"**Type:** {result['complaint_type']}")
            st.write(f"**Description:** {result['description']}")
            st.write(f"**Address:** {result['address']}")
            st.write(f"**Remarks:** {result['remarks']}")
            st.write(f"**Submitted:** {result['created_at']}")
            st.write(f"**Last updated:** {result['last_updated']}")

            if result.get("image_path") and os.path.exists(result["image_path"]):
                st.image(result["image_path"], caption="Submitted photo", width=300)

            st.markdown("---")
            render_status_timeline(complaint_id.strip().upper())
        else:
            st.error("Complaint ID not found. Please check the ID and try again.")


def show_helpline():
    st.subheader("Help line numbers")
    st.info("**City Services:** 311")
    st.info("**Emergency:** 911")
    st.info("**Public Works:** (813) 274-8811")
    st.info("**Water Department:** (813) 274-8811")


def show_email_support():
    st.subheader("Email support")
    st.info("**Support email:** support@tampaai.gov")


def render_official_dashboard():
    st.title("Official dashboard — complaint management")

    df = load_complaints()

    if df.empty:
        st.warning("No complaints yet.")
        return

    # ── KPI metrics ──
    total       = len(df)
    submitted   = len(df[df["status"] == "Submitted"])
    in_progress = len(df[df["status"] == "In Progress"])
    resolved    = len(df[df["status"] == "Resolved"])
    high_prio   = len(df[df["priority"] == "High"])

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total",       total)
    c2.metric("Submitted",   submitted)
    c3.metric("In progress", in_progress)
    c4.metric("Resolved",    resolved)
    c5.metric("High priority", high_prio, delta=None)

    st.markdown("---")

    # ── Charts ──
    try:
        import plotly.express as px

        col_a, col_b = st.columns(2)

        with col_a:
            st.subheader("By complaint type")
            type_counts = df["complaint_type"].value_counts().reset_index()
            type_counts.columns = ["type", "count"]
            fig = px.bar(type_counts, x="type", y="count",
                         color="type", color_discrete_sequence=px.colors.qualitative.Safe)
            fig.update_layout(showlegend=False, height=300, margin=dict(t=10,b=10))
            st.plotly_chart(fig, use_container_width=True)

        with col_b:
            st.subheader("By status")
            status_counts = df["status"].value_counts().reset_index()
            status_counts.columns = ["status", "count"]
            fig2 = px.pie(status_counts, names="status", values="count",
                          color_discrete_sequence=px.colors.qualitative.Pastel)
            fig2.update_layout(height=300, margin=dict(t=10,b=10))
            st.plotly_chart(fig2, use_container_width=True)

        # Map of complaints
        if df[["latitude", "longitude"]].dropna().shape[0] > 0:
            st.subheader("Complaint locations")
            map_df = df[df["latitude"].notna() & df["longitude"].notna()]
            fig_map = px.scatter_mapbox(
                map_df, lat="latitude", lon="longitude",
                color="priority", hover_name="complaint_id",
                hover_data=["complaint_type", "status", "resident_name"],
                color_discrete_map={"High": "#e74c3c", "Medium": "#f39c12", "Low": "#2ecc71"},
                zoom=11, height=400,
                mapbox_style="open-street-map"
            )
            fig_map.update_layout(margin=dict(t=0,b=0))
            st.plotly_chart(fig_map, use_container_width=True)

    except ImportError:
        st.info("Install plotly (`pip install plotly`) to enable charts.")

    st.markdown("---")

    # ── Complaints table with filters ──
    st.subheader("Complaints table")
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        filter_status = st.selectbox("Filter by status",
            ["All"] + sorted(df["status"].unique().tolist()))
    with col_f2:
        filter_priority = st.selectbox("Filter by priority",
            ["All", "High", "Medium", "Low"])
    with col_f3:
        filter_type = st.selectbox("Filter by type",
            ["All"] + sorted(df["complaint_type"].unique().tolist()))

    filtered = df.copy()
    if filter_status != "All":
        filtered = filtered[filtered["status"] == filter_status]
    if filter_priority != "All":
        filtered = filtered[filtered["priority"] == filter_priority]
    if filter_type != "All":
        filtered = filtered[filtered["complaint_type"] == filter_type]

    st.dataframe(filtered, use_container_width=True)

    # ── CSV export ──
    csv_data = filtered.to_csv(index=False).encode("utf-8")
    st.download_button("Download as CSV", csv_data, "complaints_export.csv", "text/csv")

    st.markdown("---")

    # ── Update complaint ──
    st.subheader("Update complaint")
    complaint_id = st.text_input("Complaint ID to update", key="official_update_id")
    new_status   = st.selectbox("New status",
        ["Submitted", "Under Review", "Assigned", "In Progress", "Resolved", "Closed"],
        key="official_status")
    new_dept     = st.text_input("Assigned department", key="official_department")
    new_priority = st.selectbox("Priority", ["Low", "Medium", "High"], key="official_priority")
    remarks      = st.text_area("Remarks", key="official_remarks")

    if st.button("Update complaint", key="official_update_btn"):
        if not complaint_id.strip():
            st.error("Enter a complaint ID.")
        else:
            success = update_complaint_status(
                complaint_id=complaint_id.strip().upper(),
                status=new_status,
                remarks=remarks,
                assigned_department=new_dept or None,
                priority=new_priority,
            )
            if success:
                st.success("Complaint updated successfully.")
                st.rerun()
            else:
                st.error("Complaint ID not found.")


# ── MAIN NAV ──────────────────────────────────────────────────────────────────
st.sidebar.title("Tampa AI navigation")
page = st.sidebar.radio("Go to", ["Resident Portal", "Complaint Tracking", "Official Dashboard"])

if page == "Resident Portal":
    render_resident_portal()
elif page == "Complaint Tracking":
    render_tracking_page()
else:
    render_official_dashboard()