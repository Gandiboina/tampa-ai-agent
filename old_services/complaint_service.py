import os
import pandas as pd
from datetime import datetime
from utils.id_generator import generate_complaint_id
from services.routing_service import assign_department_and_priority

DATA_FILE = "data/complaints.csv"

def ensure_data_file():
    os.makedirs("data", exist_ok=True)
    if not os.path.exists(DATA_FILE):
        df = pd.DataFrame(columns=[
            "complaint_id",
            "resident_name",
            "contact_info",
            "complaint_type",
            "description",
            "address",
            "latitude",
            "longitude",
            "image_path",
            "created_at",
            "status",
            "assigned_department",
            "priority",
            "remarks",
            "last_updated"
        ])
        df.to_csv(DATA_FILE, index=False)

def load_complaints():
    ensure_data_file()
    return pd.read_csv(DATA_FILE)

def save_complaints(df):
    df.to_csv(DATA_FILE, index=False)

def submit_complaint(resident_name, contact_info, complaint_type, description,
                     address, latitude, longitude, image_path=""):
    ensure_data_file()
    df = load_complaints()

    complaint_id = generate_complaint_id()
    assigned_department, priority = assign_department_and_priority(complaint_type, description)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    new_row = {
        "complaint_id": complaint_id,
        "resident_name": resident_name,
        "contact_info": contact_info,
        "complaint_type": complaint_type,
        "description": description,
        "address": address,
        "latitude": latitude,
        "longitude": longitude,
        "image_path": image_path,
        "created_at": now,
        "status": "Submitted",
        "assigned_department": assigned_department,
        "priority": priority,
        "remarks": "Complaint submitted successfully",
        "last_updated": now
    }

    df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
    save_complaints(df)

    return complaint_id

def update_complaint_status(complaint_id, status=None, remarks=None, assigned_department=None, priority=None):
    df = load_complaints()
    idx = df[df["complaint_id"] == complaint_id].index

    if len(idx) == 0:
        return False

    idx = idx[0]
    if status is not None:
        df.at[idx, "status"] = status
    if remarks is not None:
        df.at[idx, "remarks"] = remarks
    if assigned_department is not None:
        df.at[idx, "assigned_department"] = assigned_department
    if priority is not None:
        df.at[idx, "priority"] = priority

    df.at[idx, "last_updated"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    save_complaints(df)
    return True

def get_complaint_by_id(complaint_id):
    df = load_complaints()
    result = df[df["complaint_id"] == complaint_id]
    if result.empty:
        return None
    return result.iloc[0].to_dict()