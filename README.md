# AI Gmail Organizer

An autonomous inbox manager that uses the Gmail API and Groq (Llama 3) to categorize, label, and clean up your emails. Keep your primary inbox at Inbox Zero automatically!

## Features
* **Auto-Categorization:** Uses LLMs to read incoming emails and sort them into `Urgent_VIP`, `Newsletter_Reading`, `Receipt_Tracking`, `Cold_Outreach`, or `Junk`.
* **Sender Analysis:** Includes a utility script to analyze your entire mailbox and tell you exactly who emails you the most.
* **Bulk Deletion:** Includes a utility script to permanently delete emails from specific annoying senders in bulk.

## Prerequisites
* Python 3.8+
* A Google Cloud Project with the Gmail API enabled.
* A Groq API Key.

## Setup Instructions

**1. Install Dependencies**
Run the following command in your terminal:
`pip install google-api-python-client google-auth-httplib2 google-auth-oauthlib groq python-dotenv`

**2. Set up your Groq API Key**
* Rename the `.env.example` file to `.env`.
* Open `.env` and replace `your_api_key_here` with your actual Groq API key.

**3. Set up your Gmail API Credentials**
* Go to the Google Cloud Console, enable the Gmail API, and create an OAuth 2.0 Desktop App Client.
* Download the JSON credentials file.
* Rename the downloaded file to `credentials.json` and place it in the root folder of this project (use `credentials.example.json` as a reference).

## Usage

**1. The Main Organizer**
Run the main script to categorize and label your unread inbox emails:
`python main.py`
*(Note: The first time you run this, a browser window will open asking you to log into your Google Account to authorize the app. This will generate a `token.json` file).*

**2. Analyze Top Senders**
Find out who is cluttering your inbox the most:
`python analyze_senders.py`

**3. Delete Specific Senders**
Permanently delete emails from specific addresses (edit the `query` variable inside the script first):
`python delete_senders.py`

## Security Warning
**NEVER** upload your `.env`, `credentials.json`, or `token.json` files to GitHub. Make sure they are listed in your `.gitignore` file before committing any code!
