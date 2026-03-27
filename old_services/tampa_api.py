import pandas as pd
def get_tampa_service_answer(question: str) -> dict:
    q = question.lower().strip()

    pothole_keywords = ["pothole", "pathhole", "potholes", "road damage"]
    trash_keywords = ["trash", "garbage", "pickup", "waste", "recycling"]
    permit_keywords = ["permit", "parking permit", "parking"]
    contact_keywords = ["contact", "phone", "call", "help"]
    sinkhole_keywords = ["cave in", "sinking", "sinkhole", "collapse"]

    if any(word in q for word in sinkhole_keywords):
        return {
            "category": "Emergency Street Issue",
            "answer": "For a cave-in or sinking area, contact the Mobility Department at (813) 274-3101.",
            "phone": "(813) 274-3101",
            "link_label": "Cave-In / Sinking Area Repair",
            "link": "https://www.tampa.gov/service/cave-or-sinking-area-repair-non-pothole",
        }

    if any(word in q for word in pothole_keywords):
        return {
            "category": "Pothole Repair",
            "answer": "You can report potholes through Tampa Connect or the City of Tampa pothole repair service page.",
            "phone": "(813) 274-FAST",
            "link_label": "Pothole Repair Request",
            "link": "https://www.tampa.gov/service/pothole-repair-only-non-cave-insinking-area-repair",
        }

    if any(word in q for word in trash_keywords):
        return {
            "category": "Trash / Solid Waste",
            "answer": "For trash or missed pickup questions, start with Tampa Connect or City of Tampa Utilities.",
            "phone": "(813) 274-8811",
            "link_label": "City of Tampa Utilities",
            "link": "https://www.tampa.gov/city-of-tampa-utilities",
        }

    if any(word in q for word in permit_keywords):
        return {
            "category": "Permits / Parking",
            "answer": "For permits or parking-related city help, start with the City of Tampa services portal.",
            "phone": "(813) 274-8211",
            "link_label": "Customer Service Center",
            "link": "https://www.tampa.gov/services",
        }

    if any(word in q for word in contact_keywords):
        return {
            "category": "General Help",
            "answer": "For general online-services help, call the City of Tampa Service and Information Desk.",
            "phone": "(813) 274-8211",
            "link_label": "Online Services Help",
            "link": "https://www.tampa.gov/info/online-services-help",
        }

    return {
        "category": "General City Services",
        "answer": "Try asking about potholes, trash pickup, permits, parking, water service, or city contact information.",
        "phone": "(813) 274-8211",
        "link_label": "Customer Service Center",
        "link": "https://www.tampa.gov/services",
    }
    import pandas as pd


def get_live_tampa_issues() -> pd.DataFrame:
    # Temporary real-project structure using local sample data.
    # Later we can replace this with a real API call.
    data = [
        {"issue": "Pothole", "lat": 27.9506, "lon": -82.4572, "status": "Open"},
        {"issue": "Missed Trash Pickup", "lat": 27.9610, "lon": -82.4495, "status": "Open"},
        {"issue": "Streetlight Out", "lat": 27.9427, "lon": -82.4518, "status": "In Progress"},
        {"issue": "Water Service", "lat": 27.9525, "lon": -82.4651, "status": "Closed"},
        {"issue": "Parking Help", "lat": 27.9478, "lon": -82.4584, "status": "Open"},
    ]

    return pd.DataFrame(data)