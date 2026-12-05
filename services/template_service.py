from string import Template

DEFAULT_SUBJECT = "Welcome to VBLP Tech Coding Round!"

DEFAULT_BODY = """Dear {{Name}},

Welcome to VBLP Tech Coding Round!

We are excited to have you participate. Best of luck!

Regards,
Team VBLP
"""


def render_template(template: str, recipient: dict[str, str]) -> str:
    """
    Replace recipient placeholders in an email template.

    Example:
        {{Name}} becomes the recipient's name.
    """

    rendered = template

    for key, value in recipient.items():
        placeholder = "{{" + key + "}}"
        rendered = rendered.replace(placeholder, str(value))

    return rendered


def get_personalized_email(
    subject_template: str,
    body_template: str,
    recipient: dict[str, str],
) -> tuple[str, str]:
    """Return the personalized subject and body."""

    subject = render_template(subject_template, recipient)
    body = render_template(body_template, recipient)

    return subject, body
