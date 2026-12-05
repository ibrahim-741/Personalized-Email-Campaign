
from email_validator import (
    validate_email,
    EmailNotValidError
)


def check_email(email: str) -> tuple[bool, str, str]:
    """
    Check whether an email address has valid syntax
    and whether its domain can receive emails.
    """

    try:

        result = validate_email(
            email,
            check_deliverability=True
        )

        return True, result.normalized, ""

    except EmailNotValidError as error:

        return False, email, str(error)
