
#for testing the GMAIL SMTP connection and authentication
import os
import smtplib
from dotenv import load_dotenv

load_dotenv()

gmail_address = os.getenv("GMAIL_ADDRESS", "").strip()
gmail_password = os.getenv("GMAIL_APP_PASSWORD", "").replace(" ", "").strip()

try:
    with smtplib.SMTP_SSL(
        "smtp.gmail.com",
        465,
        timeout=20
    ) as server:

        print("Connected using SSL")

        server.login(gmail_address, gmail_password)

        print("Gmail authentication successful!")

except Exception as error:
    print(f"Error: {type(error).__name__}: {error}")
