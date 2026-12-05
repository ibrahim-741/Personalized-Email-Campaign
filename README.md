
# Personalized Email Campaign Automation

A Python application that automates personalized email campaigns using recipient data from CSV files and Gmail SMTP. It provides a Streamlit interface to prepare campaigns, validate recipients, customize email templates, send emails, and review reports.

## Features

- Upload recipient CSV files and validate the required `Name` and `Email` fields.
- Detect duplicate email addresses and separate rejected records.
- Check email syntax and domain mail configuration.
- Customize email subjects and bodies using placeholders such as `{{Name}}`.
- Preview personalized emails before sending.
- Send emails through Gmail SMTP using an App Password.
- Monitor campaign progress.
- Review campaign history and download reports.

## Application Overview

### 1. Overview

View campaign metrics and recent campaign activity.

### 2. Create Campaign

Upload a CSV, validate records, review accepted and rejected recipients, customize the email, preview it, confirm the campaign, and monitor execution.

### 3. Campaign History

Select a previous campaign to review its summary, delivery log, and downloadable reports.

## Campaign Workflow

```text
CSV Upload
    |
    v
Read and Validate Records
    |
    +------> Rejected Records
    |
    v
Remove Duplicate Email Addresses
    |
    v
Customize Email Template
    |
    v
Personalized Email Preview
    |
    v
Campaign Execution
    |
    v
Gmail SMTP
    |
    v
Record Processing Results
    |
    v
Campaign Summary and Reports
```

## Technologies Used

- Python
- Streamlit
- Gmail SMTP
- Pandas
- CSV and JSON
- pathlib
- python-dotenv
- email-validator
- uv

## Project Structure

```text
personalized-email-campaign/
│
├── data/
│   ├── recipients.example.csv
│   └── campaign_*/
│       ├── original_recipients.csv
│       ├── validated_recipients.csv
│       ├── rejected_recipients.csv
│       ├── email_delivery_log.csv
│       └── campaign_summary.json
│
├── services/
│   ├── __init__.py
│   ├── campaign_service.py
│   ├── history_service.py
│   └── template_service.py
│
├── utils/
│   ├── __init__.py
│   ├── csv_handler.py
│   ├── email_checks.py
│   └── run_manager.py
│
├── app.py
├── main.py
├── .env
├── .env.example
├── .gitignore
├── pyproject.toml
├── uv.lock
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.11 or later
- Git
- uv
- A Gmail account

### 1. Install uv

On macOS:

```bash
brew install uv
```

Verify:

```bash
python3 --version
uv --version
git --version
```

### 2. Clone the Repository

Replace the placeholder with your GitHub repository URL:

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd personalized-email-campaign
```

### 3. Install Dependencies

```bash
uv sync
```

### 4. Configure Gmail Credentials

Create a `.env` file in the project root:

```env
GMAIL_ADDRESS=your_email@gmail.com
GMAIL_APP_PASSWORD=your_16_character_app_password
```

Enable 2-Step Verification in your Google Account and generate an App Password if your account is eligible.

**Security:** Use an App Password, not your normal Gmail password. Never commit `.env` or expose your credentials.

### 5. Prepare the Recipient CSV

The CSV must contain the required columns `Name` and `Email`.

```csv
Name,Email
Ibrahim,ibrahim@example.com
Alex,alex@example.com
John,john@example.com
```

The application checks email syntax and domain mail configuration. This does not guarantee that a specific mailbox exists or that a message will reach the recipient's inbox.

### 6. Run the Application

```bash
uv run streamlit run app.py
```

Open the local URL shown in your terminal. By default:

```text
http://localhost:8501
```

## Running Your First Campaign

1. Open **Create Campaign**.
2. Upload your recipient CSV.
3. Validate the records and review valid and rejected entries.
4. Customize the subject and body.
5. Use placeholders such as `{{Name}}` to personalize the email.
6. Review the live preview.
7. Confirm and start the campaign.
8. Monitor progress and review the final report.

### Example Email Template

**Subject:**

```text
Welcome to VBLP Tech Coding Round!
```

**Body:**

```text
Dear {{Name}},

Welcome to VBLP Tech Coding Round!

We are excited to have you participate. Best of luck!

Regards,
Team VBLP
```

The application replaces supported placeholders with values from the recipient record.

## Campaign Output Structure

Each campaign execution is stored in its own timestamped directory under `data/`.

Example:

```text
data/
└── campaign_2026-12-06_01-11-48-293193/
    ├── original_recipients.csv
    ├── validated_recipients.csv
    ├── rejected_recipients.csv
    ├── email_delivery_log.csv
    └── campaign_summary.json
```

### Output Files

| File | Purpose |
|---|---|
| `original_recipients.csv` | Original uploaded recipient data |
| `validated_recipients.csv` | Records that passed validation |
| `rejected_recipients.csv` | Invalid or duplicate records |
| `email_delivery_log.csv` | Individual email processing results |
| `campaign_summary.json` | Overall campaign execution summary |

Each campaign has its own directory, keeping its input and execution records separate.

## Understanding Email Processing Statuses

| Status | Meaning |
|---|---|
| `SUBMITTED` | Gmail accepted the message for processing |
| `FAILED` | The application received an error while processing the email |
| `UNKNOWN` | The application could not determine the final submission outcome |
| `NOT_ATTEMPTED` | The recipient was not attempted, for example after execution stopped due to a connection problem |

**Important:** `SUBMITTED` does not guarantee inbox delivery. Gmail accepting a message for processing is different from confirmed delivery to the recipient.

---

## 🧠 My Building Intuition – How I Built This From Scratch

I didn't want to build this project by simply following a tutorial. I wanted to understand how a practical automation system works, identify the problem it solves, and design the components needed to build it.

### 1. Starting With a Real-World Problem

I began with a simple question:

**What if someone needs to send personalized emails to hundreds of recipients without manually composing every email?**

I then identified the main questions:

- Where will recipient information come from?
- How can invalid email addresses be identified?
- How can duplicate recipients be avoided?
- How can each email be personalized?
- How will the application connect to an email service?
- How can each email attempt be tracked?
- How can campaign reports be stored and reviewed later?

Thinking through these questions helped me understand the workflow before implementing it.

### 2. Breaking the Problem Into Smaller Components

Instead of putting all the logic in one Python file, I separated the application into components with clear responsibilities:

- **CSV Handler:** Reads recipient data, validates records, and separates accepted and rejected records.
- **Email Validation:** Checks email syntax and domain mail configuration.
- **Template Service:** Replaces dynamic placeholders with recipient information.
- **Campaign Service:** Coordinates campaign preparation and execution.
- **Run Manager:** Creates campaign directories and stores campaign output.
- **History Service:** Reads previous campaign summaries and delivery logs.
- **Streamlit UI:** Provides the interface through which a user operates the application.

This helped keep the code organized and made individual parts easier to understand and maintain.

### 3. Designing the End-to-End Workflow

```text
CSV Upload
    |
    v
Read Recipient Data
    |
    v
Validate and Clean Records
    |
    +------> Rejected Records
    |
    v
Prepare Email Template
    |
    v
Personalize and Preview
    |
    v
Execute Campaign
    |
    v
Send Through Gmail SMTP
    |
    v
Log Each Processing Result
    |
    v
Generate Campaign Summary
    |
    v
Review Campaign History
```

The goal was to make every stage responsible for one part of the process while allowing the complete application to work as a single system.

### 4. Building Incrementally

I developed the application in smaller steps rather than implementing every feature at once:

1. Started by reading recipient information from CSV files.
2. Added email validation and duplicate detection.
3. Implemented email sending through Gmail SMTP.
4. Introduced reusable email templates and personalization.
5. Separated business logic into service modules.
6. Added timestamped campaign directories and execution reports.
7. Built the Streamlit interface.
8. Integrated campaign history, progress tracking, and downloadable reports.

Building incrementally made it easier to test each part, understand errors, and connect the components gradually.

### 5. Thinking Beyond Sending Emails

One important design decision was to treat every execution as an independent campaign.

Rather than overwriting previous campaign output, the application creates a separate timestamped directory for each campaign. This preserves the original input, validated data, rejected records, delivery log, and summary.

It also makes it easier to investigate an execution later instead of relying only on information displayed on the screen.

### 6. What I Learned

Building this project gave me practical experience with:

- Modular Python application architecture
- Separation of concerns
- CSV processing and file handling
- Input validation and duplicate detection
- SMTP communication
- Dynamic template rendering
- Error handling and execution logging
- Streamlit application development
- Organizing campaign data and reports
- Connecting multiple components into an end-to-end workflow

**My biggest takeaway:** Building an application is not just about writing functions. It is about understanding a problem, breaking it into manageable components, deciding how those components should communicate, and gradually turning the solution into a working system.

---

## Security and Responsible Usage

- Keep `.env` out of version control.
- Use `.env.example` to document required environment variable names without including real credentials.
- Never commit Gmail App Passwords or other secrets.
- Avoid uploading real recipient information to public repositories.
- Start with a small, authorized recipient list.
- Follow applicable email, privacy, and anti-spam requirements.

## Future Improvements

Possible enhancements for future versions:

- Support for additional email providers.
- Rich HTML email templates.
- More detailed campaign analytics.
- Retry handling for selected temporary errors.
- Campaign scheduling.
- More configurable validation rules.

## Suggested .gitignore

```gitignore
.env
.venv/
__pycache__/
*.py[cod]
.streamlit/secrets.toml
```

## .env.example

```env
GMAIL_ADDRESS=your_email@gmail.com
GMAIL_APP_PASSWORD=your_app_password
```

---

**Built with Python, Streamlit, and a problem-solving mindset.**
