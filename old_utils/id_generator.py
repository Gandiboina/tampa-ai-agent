from datetime import datetime
import random

def generate_complaint_id():
    year = datetime.now().year
    number = random.randint(1000, 9999)
    return f"TP-{year}-{number}"