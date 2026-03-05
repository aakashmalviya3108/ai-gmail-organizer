import time
import sys
from gmail_service import GmailService
from categorizer import EmailCategorizer

# Map the LLM categories to our specific action tuples: (ActionType, GmailLabelName)
ACTION_MAPPING = {
    "Urgent_VIP":         ("Keep_Star", None),
    "Newsletter_Reading": ("Archive_Read", "AI-Reading"),
    "Receipt_Tracking":   ("Archive_Read", "AI-Receipts"),
    "Cold_Outreach":      ("Archive_Read", "AI-Review"),
    "Junk":               ("Trash_Read", "AI-Trash"), # We use Archive_Read to simulate trash/mark read without deleting
    "Error":              ("Skip", None)
}

# Groq Free Tier limits: 30 RPM -> 1 request every 2 seconds
RATE_LIMIT_DELAY = 2.1 

def print_separator():
    print("-" * 100)

def match_trash_rules(sender):
    """Checks if the sender matches any of the hardcoded trash criteria."""
    sender_lower = sender.lower()
    
    # 0. Specific Exact Matches
    specific_addresses = [
        "connect@easemytrip.com"
    ]
    if any(address in sender_lower for address in specific_addresses):
        return True, "Matched Specific Sender rule"
    
    # 1. Social Media Alerts
    social_domains = [
        "@facebookmail.com", "@twitter.com", "@x.com", "@linkedin.com", 
        "@mail.instagram.com", "@pinterest.com", "@tiktok.com", 
        "@redditmail.com", "@snapchat.com", "@tumblr.com", "@quora.com"
    ]
    if any(domain in sender_lower for domain in social_domains):
        return True, "Matched Social Media domain"

    # 2. Newsletters & Marketing
    marketing_domains = [
        "@substack.com", "@medium.com", "@patreon.com"
    ]
    if any(domain in sender_lower for domain in marketing_domains):
        return True, "Matched Newsletter/Marketing domain"
        
    marketing_prefixes = [
        "newsletter@", "news@", "digest@", "daily@", "weekly@", 
        "marketing@", "promotions@"
    ]
    if any(sender_lower.startswith(prefix) or f"<{prefix}" in sender_lower for prefix in marketing_prefixes):
        return True, "Matched Newsletter/Marketing prefix"

    # 3. Automated/No-Reply
    automated_prefixes = [
        "noreply@", "no-reply@", "donotreply@", "system@", "automated@"
    ]
    if any(sender_lower.startswith(prefix) or f"<{prefix}" in sender_lower for prefix in automated_prefixes):
        return True, "Matched Automated/No-Reply prefix"

    return False, ""

def main():
    print_separator()
    print("Gmail Organizer Agent Starting up...")
    
    # 1. Initialize Clients
    try:
        gmail = GmailService()
        gmail.ensure_labels_exist()
        categorizer = EmailCategorizer()
    except Exception as e:
        print(f"Failed to initialize services: {e}")
        return

    # Loop until the inbox is empty or we hit an API limit
    while True:
        # 2. Fetch Emails
        batch_size = 40 # Increased batch size
        print(f"\nFetching up to {batch_size} unread emails from INBOX...")
        emails = gmail.get_unread_emails_from_inbox(max_results=batch_size)
        
        if not emails:
            print("No unread emails found in INBOX. Inbox Zero achieved!")
            break
            
        print(f"Found {len(emails)} emails to process.\n")
        
        # 3. Categorize Emails
        proposed_actions = []
        
        print("Categorizing emails (Pre-filter + Groq)...")
        
        api_calls_made = 0
        rate_limit_hit = False
        
        for i, email in enumerate(emails):
            # Sanitize subject for printing in terminal (prevents UnicodeEncodeError on emojis)
            safe_subject = email['subject'][:40].encode(sys.stdout.encoding, errors='replace').decode(sys.stdout.encoding)
            sys.stdout.write(f"\rProcessing {i+1}/{len(emails)}: {safe_subject}...")
            sys.stdout.flush()
            
            # 3a. Pre-Filter Check
            is_trash, rule_reason = match_trash_rules(email['sender'])
            
            if is_trash:
                category = "Junk"
                reason = f"Pre-filter: {rule_reason}"
            else:
                # 3b. LLM API Call (with rate-limiting)
                if api_calls_made > 0:
                    time.sleep(RATE_LIMIT_DELAY)
                    
                api_calls_made += 1
                result = categorizer.categorize_email(
                    sender=email['sender'], 
                    subject=email['subject'], 
                    body=email['body']
                )
                category = result.get('category', 'Error')
                reason = result.get('reason', 'Unknown')
                
                # Check for rate limit error
                if category == 'Error' and ('429' in reason or 'rate_limit' in reason):
                    print(f"\n\n[!] API Rate Limit Reached: {reason}")
                    rate_limit_hit = True
                    break
            
            proposed_actions.append({
                'email': email,
                'category': category,
                'reason': reason,
                'action_tuple': ACTION_MAPPING.get(category, ("Skip", None))
            })
            
        print("\nCategorization complete!\n")
        print_separator()
        
        # 4. Manual Review (Now just a log)
        print("EXECUTING PROPOSED ACTIONS\n")
        for i, item in enumerate(proposed_actions):
            email = item['email']
            cat = item['category']
            action, label = item['action_tuple']
            
            safe_sender = email['sender'][:30].encode(sys.stdout.encoding, errors='replace').decode(sys.stdout.encoding)
            safe_subject = email['subject'][:40].encode(sys.stdout.encoding, errors='replace').decode(sys.stdout.encoding)
            safe_reason = item['reason'].encode(sys.stdout.encoding, errors='replace').decode(sys.stdout.encoding)
            
            print(f"[{i+1}] From: {safe_sender:<30} | Subj: {safe_subject:<40}")
            print(f"    -> Category: {cat}")
            print(f"    -> Action:   {action} " + (f"(Label: {label})" if label else ""))
            print(f"    -> Reason:   {safe_reason}")
            print()
        
        print_separator()
        
        # 5. Execute Actions Automatically
        print("\nExecuting actions automatically...")
        for item in proposed_actions:
            email_id = item['email']['id']
            action, label = item['action_tuple']
            
            if action == 'Skip':
                continue
                
            gmail.apply_action(email_id, action, label_name=label)
            
        print("\nBatch processed successfully. Continuing to next batch...")
        
        if rate_limit_hit:
            print("\nStopping script due to API limits. You can run it again later.")
            break

if __name__ == "__main__":
    main()
