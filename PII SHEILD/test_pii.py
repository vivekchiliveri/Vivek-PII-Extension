import torch
from gliner import GLiNER

# ✅ Model Name (Can be changed later to medium or large)
MODEL_NAME = "urchade/gliner_small-v2.1"

# ✅ PII Labels (Extendable — keeps it generic but effective)
LABELS = [
    "person", "email", "phone number", "address", "credit card", "ssn",
    "date of birth", "passport number", "driver license", "organization",
    "location", "bank account", "iban", "pan number", "aadhaar", "crypto wallet"
]

# ✅ Complex Realistic Test Text Covering Multiple Countries & Formats
TEST_TEXT = """
User Profile:
Name: Johnathan Edward Walker
Email: john.walker@example.com
Phone: +1 202-555-0198
Alternate Contact: (020) 7946 0958
SSN: 123-45-6789
Passport No: XJ2938475
Driving License: DL-0420190147856
Date of Birth: 1985-07-16
Address: 221B Baker Street, London NW1 6XE, United Kingdom
Alternate Address: 742 Evergreen Terrace, Springfield, IL 62704, USA
Organization: FinSecure Global Pvt Ltd
Bank Account: 548975123654
IBAN: GB29 NWBK 6016 1331 9268 19
PAN Number: BDFPS1234K
AADHAAR: 4991 3567 2234
Crypto Wallet: 0x4bbeEB066eD09B7AEd07bF39EEe0460DFa261520
"""

def main():
    print("\n🚀 Loading GLiNER model...")
    model = GLiNER.from_pretrained(MODEL_NAME)
    print("✅ Model loaded successfully:", MODEL_NAME)

    print("\n🔍 Running PII detection...")
    entities = model.predict_entities(TEST_TEXT, LABELS, threshold=0.5)

    if not entities:
        print("⚠ No PII detected!")
        return

    print("\n📌 Detected Entities:")
    summary = {}

    for ent in entities:
        label = ent['label']
        summary[label] = summary.get(label, 0) + 1
        print(f"- {label.upper():15} | {ent['text']:40} | Confidence: {round(ent['score'], 4)}")

    print("\n📊 Summary Count:")
    for label, count in summary.items():
        print(f"  → {label}: {count}")

    # ✅ Anonymize output
    anonymized_text = TEST_TEXT
    sorted_entities = sorted(entities, key=lambda x: x['start'], reverse=True)

    for ent in sorted_entities:
        placeholder = f"[{ent['label'].upper().replace(' ', '_')}]"
        anonymized_text = anonymized_text[:ent['start']] + placeholder + anonymized_text[ent['end']:]

    print("\n🕵 Anonymized Text Preview:\n")
    print(anonymized_text)
    print("\n✅ Task Complete!")

if __name__ == "__main__":
    main()

    print("\n" + "="*50)
    print("🧪 Running Robustness Tests")
    print("="*50)
    
    # Unicode / Emoji Test
    unicode_text = "My email is 📧 test@example.com and I live in 🏠 Tokyo (東京)."
    print(f"\n[TEST] Unicode Input: {unicode_text}")
    
    model = GLiNER.from_pretrained(MODEL_NAME)
    entities = model.predict_entities(unicode_text, LABELS, threshold=0.5)
    
    print(f"[RESULT] Found {len(entities)} entities:")
    for ent in entities:
        print(f"  - {ent['label']}: {ent['text']}")
    
    if any(e['text'] == 'test@example.com' for e in entities):
        print("✅ Unicode test passed (email detected)")
    else:
        print("❌ Unicode test failed (email not detected)")
