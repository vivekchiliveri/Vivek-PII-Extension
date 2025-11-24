"""Configuration settings for PII Detector - Optimized for GLiNER"""

class Config:
    # Application settings
    APP_NAME = "PII Detector"
    VERSION = "2.0.0"
    WINDOW_WIDTH = 1400
    WINDOW_HEIGHT = 900
    
    # Model settings
    DEFAULT_MODEL = "urchade/gliner_small-v2.1"
    AVAILABLE_MODELS = [
        "urchade/gliner_small-v2.1",
        "urchade/gliner_medium-v2.1",
        "urchade/gliner_large-v2.1"
    ]
    
    # Optimized PII labels for GLiNER (use natural language, spaces instead of underscores)
    # GLiNER works better with descriptive, human-readable entity names
    PII_LABELS = [
        # Personal Information
        "person",
        "name",
        "first name",
        "last name",
        "full name",
        
        # Contact Information
        "email",
        "email address",
        "phone",
        "phone number",
        "mobile number",
        "telephone",
        "fax number",
        "contact",
        
        # Address Information
        "address",
        "street address",
        "city",
        "state",
        "province",
        "country",
        "postal code",
        "zip code",
        "location",
        "place",
        
        # Financial Information
        "credit card",
        "credit card number",
        "debit card",
        "bank account",
        "account number",
        "routing number",
        "swift code",
        "iban",
        "bic code",
        "sort code",
        
        # Government ID Numbers
        "ssn",
        "social security number",
        "tax id",
        "tax identification number",
        "passport",
        "passport number",
        "driver license",
        "license number",
        "national id",
        "national identification number",
        "voter id",
        "ein",
        
        # Medical Information
        "date of birth",
        "birthday",
        "age",
        "medical record number",
        "patient id",
        "health insurance id",
        "insurance number",
        "prescription",
        "medication",
        "diagnosis",
        "condition",
        "blood type",
        
        # Employment Information
        "organization",
        "company",
        "employer",
        "job title",
        "position",
        "employee id",
        "staff number",
        "worker id",
        
        # Educational Information
        "school",
        "university",
        "college",
        "student id",
        "student number",
        "grade",
        
        # Digital Identifiers
        "username",
        "user id",
        "account",
        "login",
        "ip address",
        "mac address",
        "device id",
        "serial number",
        
        # Vehicle Information
        "license plate",
        "vehicle registration",
        "vin",
        
        # Other Identifiers
        "case number",
        "claim number",
        "invoice number",
        "order number",
        "reference number"
    ]
    
    # Detection settings
    DEFAULT_THRESHOLD = 0.3  # Lower threshold for better recall
    MIN_THRESHOLD = 0.0
    MAX_THRESHOLD = 1.0