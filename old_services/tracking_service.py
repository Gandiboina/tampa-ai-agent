from services.complaint_service import get_complaint_by_id

def track_complaint(complaint_id):
    return get_complaint_by_id(complaint_id)