def assign_department_and_priority(complaint_type: str, description: str = ""):
    complaint_type = (complaint_type or "").lower()
    description = (description or "").lower()

    mapping = {
        "pothole": ("Roads Department", "High"),
        "garbage": ("Sanitation Department", "Medium"),
        "streetlight": ("Public Works / Electrical", "Medium"),
        "drainage": ("Stormwater Department", "High"),
        "water leakage": ("Water Department", "High"),
        "illegal dumping": ("Sanitation Enforcement", "High"),
        "traffic signal": ("Traffic Operations", "High"),
        "sidewalk damage": ("Public Works", "Medium"),
        "park issue": ("Parks & Recreation", "Low"),
        "other": ("General Support", "Low"),
    }

    for key, value in mapping.items():
        if key in complaint_type:
            return value

    if "flood" in description or "blocked drain" in description:
        return "Stormwater Department", "High"
    if "danger" in description or "accident" in description:
        return "Emergency Review Team", "High"

    return "General Support", "Low"