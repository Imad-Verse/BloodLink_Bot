
# Blood Type System Logic
# Defines IDs, Names, and Compatibility Rules

# 1. Data Structure with Unique IDs and Trilingual Names
BLOOD_TYPES_DATA = {
    1: {"symbol": "O-", "name": {"ar": "O سالب", "en": "O Negative", "fr": "O Négatif"}},
    2: {"symbol": "O+", "name": {"ar": "O موجب", "en": "O Positive", "fr": "O Positif"}},
    3: {"symbol": "A-", "name": {"ar": "A سالب", "en": "A Negative", "fr": "A Négatif"}},
    4: {"symbol": "A+", "name": {"ar": "A موجب", "en": "A Positive", "fr": "A Positif"}},
    5: {"symbol": "B-", "name": {"ar": "B سالب", "en": "B Negative", "fr": "B Négatif"}},
    6: {"symbol": "B+", "name": {"ar": "B موجب", "en": "B Positive", "fr": "B Positif"}},
    7: {"symbol": "AB-", "name": {"ar": "AB سالب", "en": "AB Negative", "fr": "AB Négatif"}},
    8: {"symbol": "AB+", "name": {"ar": "AB موجب", "en": "AB Positive", "fr": "AB Positif"}},
}

# 2. Donation Rules (Who can DONATE TO Whom)
# Key: Donor Type -> Value: List of Compatible Recipient Types
# Based on medical logic provided:
CAN_DONATE_TO = {
    "O-": ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"], # Universal Donor
    "O+": ["O+", "A+", "B+", "AB+"],
    "A-": ["A-", "A+", "AB-", "AB+"],
    "A+": ["A+", "AB+"],
    "B-": ["B-", "B+", "AB-", "AB+"],
    "B+": ["B+", "AB+"],
    "AB-": ["AB-", "AB+"],
    "AB+": ["AB+"] # Universal Recipient
}

# 3. Helper Functions

def get_blood_data(type_symbol=None, type_id=None):
    """Retrieve full data for a blood type by Symbol or ID."""
    for bid, data in BLOOD_TYPES_DATA.items():
        if type_id and bid == type_id:
            return data
        if type_symbol and data["symbol"] == type_symbol:
            return data
    return None

def get_compatible_donors(recipient_type):
    """
    Returns a list of blood types that can donate TO the given recipient_type.
    (Inverts the CAN_DONATE_TO logic).
    """
    donors = []
    # Identify which donors have 'recipient_type' in their 'CAN_DONATE_TO' list
    for donor, recipients in CAN_DONATE_TO.items():
        if recipient_type in recipients:
            donors.append(donor)
    return donors

def get_compatible_recipients(donor_type):
    """Returns list of types the donor can give to."""
    return CAN_DONATE_TO.get(donor_type, [])

def get_all_types():
    return [d["symbol"] for d in BLOOD_TYPES_DATA.values()]
