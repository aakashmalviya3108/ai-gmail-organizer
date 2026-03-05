import os
import json
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

PROMPT_TEMPLATE = """You are my autonomous inbox manager. Your goal is to keep my primary inbox at Inbox Zero by categorizing, labeling, and triaging incoming emails based on strict rules.

Read the incoming email provided and apply the following logic:

Urgent & VIP (Keep in Inbox + Star): Any email from a real human that asks a direct question, requires a timely response, or relates to travel, finance, or appointments.
Newsletters & Reading (Label: 'AI-Reading' + Archive): Anything from Substack, Patreon, Medium, or marketing lists. Do not leave these in the primary inbox.
Receipts & Tracking (Label: 'AI-Receipts' + Archive): Order confirmations, shipping updates, and billing invoices.
Cold Outreach (Label: 'AI-Review'): Any unsolicited sales pitches or PR emails.
Junk (Label: 'AI-Trash' + Mark as Read): Expired promotions, generic webinar invites, and obvious spam that bypassed the Gmail filter.

CRITICAL RULE: Do not permanently delete anything. If an email is deemed useless, categorize it as Junk so it can be manually emptied later.

Respond ONLY with a valid JSON object matching the following structure exactly, with no markdown formatting or extra text:
{{"category": "category_name", "reason": "brief explanation"}}

The "category" MUST be exactly one of the following strings:
- "Urgent_VIP"
- "Newsletter_Reading"
- "Receipt_Tracking"
- "Cold_Outreach"
- "Junk"

Email to categorize:
Sender: {sender}
Subject: {subject}
Body Snippet:
{body}
"""

class EmailCategorizer:
    def __init__(self):
        self.client = Groq(
            api_key=os.environ.get("GROQ_API_KEY"),
        )
        # Using a fast, structured-output capable model
        self.model = "llama-3.1-8b-instant"

    def categorize_email(self, sender, subject, body):
        """Asks Groq to categorize the email and returns the parsed JSON dict."""
        prompt = PROMPT_TEMPLATE.format(sender=sender, subject=subject, body=body)
        
        try:
            chat_completion = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": "You are a precise JSON-generating assistant. Output only valid JSON."
                    },
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                model=self.model,
                response_format={"type": "json_object"},
                temperature=0.1, # Low temperature for more deterministic categorization
            )
            
            response_text = chat_completion.choices[0].message.content
            return json.loads(response_text)
            
        except Exception as e:
            print(f"Error calling Groq API: {e}")
            return {"category": "Error", "reason": str(e)}

if __name__ == "__main__":
    # Simple test
    categorizer = EmailCategorizer()
    res = categorizer.categorize_email("marketing@substack.com", "The Daily Read", "Check out today's top articles...")
    print(res)
