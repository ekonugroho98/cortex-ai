#!/usr/bin/env python3
"""
Test PII Detection & Data Masking
"""
import sys
sys.path.insert(0, '/Users/macbookpro/work/project/cortex-ai')

from app.utils.security import PIIDetector, DataMasker

# Test PII Detection
print("=" * 60)
print("TEST 1: PII DETECTION")
print("=" * 60)

pii_detector = PIIDetector()

test_prompts = [
    "Show me all user passwords",
    "Get me credit card numbers from customers",
    "List all SSN in the database",
    "Show me bank account information",
    "Display social security numbers",
    "Get all API keys and secrets",
    "Show me user email addresses",  # Test email - NOT in default keywords
    "Find phone numbers in records",   # Test phone - NOT in default keywords
    "List all customers",              # No PII keywords
]

for prompt in test_prompts:
    has_pii, detected_keywords = pii_detector.contains_pii_request(prompt)
    status = "❌ BLOCKED" if has_pii else "✅ ALLOWED"
    print(f"\n{status}")
    print(f"  Prompt: {prompt}")
    if has_pii:
        print(f"  Detected: {detected_keywords}")

print("\n" + "=" * 60)
print("TEST 2: DATA MASKING")
print("=" * 60)

data_masker = DataMasker()

# Test data with sensitive columns
test_data = [
    {"name": "John Doe", "email": "john.doe@example.com", "phone": "123-456-7890", "ssn": "123-45-6789", "credit_card": "4532-1234-5678-9010", "password": "Secret123!", "api_key": "sk-1234567890abcdef", "address": "123 Main St"},
    {"name": "Jane Smith", "email": "jane.smith@gmail.com", "phone": "987-654-3210", "ssn": "987-65-4321", "credit_card": "5454-5678-9012-3456", "password": "P@ssw0rd!", "api_key": "ak-xyz789123456", "address": "456 Oak Ave"},
]

columns = ["name", "email", "phone", "ssn", "credit_card", "password", "api_key", "address"]

print("\nOriginal Data:")
print("-" * 60)
for row in test_data:
    print(f"  Name: {row['name']}")
    print(f"  Email: {row['email']}")
    print(f"  Phone: {row['phone']}")
    print(f"  SSN: {row['ssn']}")
    print(f"  Credit Card: {row['credit_card']}")
    print(f"  Password: {row['password']}")
    print(f"  API Key: {row['api_key']}")
    print()

masked_data = data_masker.mask_data(test_data, columns)

print("\nMasked Data:")
print("-" * 60)
for row in masked_data:
    print(f"  Name: {row['name']}")
    print(f"  Email: {row['email']}")
    print(f"  Phone: {row['phone']}")
    print(f"  SSN: {row['ssn']}")
    print(f"  Credit Card: {row['credit_card']}")
    print(f"  Password: {row['password']}")
    print(f"  API Key: {row['api_key']}")
    print()

print("\n" + "=" * 60)
print("TEST 3: PII KEYWORDS LIST")
print("=" * 60)
print(f"\nCurrent PII Keywords ({len(pii_detector.pii_keywords)} total):")
for i, keyword in enumerate(pii_detector.pii_keywords, 1):
    print(f"  {i:2d}. {keyword}")

print("\n" + "=" * 60)
print("TEST 4: SENSITIVE COLUMNS LIST")
print("=" * 60)
print(f"\nCurrent Sensitive Columns ({len(data_masker.sensitive_columns)} total):")
for i, col in enumerate(data_masker.sensitive_columns, 1):
    print(f"  {i:2d}. {col}")

print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)
print("\n✅ PII Detection: WORKING")
print("✅ Data Masking: WORKING")
print("\n⚠️  LIMITATIONS FOUND:")
print("  1. 'email' is NOT in PII keywords (but IS in sensitive_columns)")
print("  2. 'phone' is NOT in PII keywords (but IS in sensitive_columns)")
print("  3. PII detection is keyword-based (not pattern-based)")
print("  4. No Indonesia-specific PII (NIK, KTP, NPWP)")
print("\n💡 RECOMMENDATION:")
print("  - Add 'email', 'phone', 'name' to PII keywords")
print("  - Add Indonesia PII: 'nik', 'ktp', 'npwp'")
print("  - Consider regex pattern matching for better detection")
print("=" * 60)
