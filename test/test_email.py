
from utils.email_checks import check_email


test_emails = [
    "john@gmail.com",
    "john@@gmail.com",
    "john@example.com",
    "john@exampl.com",
    "john@nonexistent-domain-xyz123.com",
    "invalid-email"
]


for email in test_emails:

    is_valid, normalized_email, reason = check_email(email)

    print(f"\nEmail: {email}")

    if is_valid:
        print("Status: VALID")
        print(f"Normalized: {normalized_email}")
    else:
        print("Status: INVALID")
        print(f"Reason: {reason}")
