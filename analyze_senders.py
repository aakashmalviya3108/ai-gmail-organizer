import sys
import re
from collections import Counter
from gmail_service import GmailService

def extract_email_address(sender_string):
    """Extracts just the email address from strings like 'John Doe <john@example.com>'"""
    match = re.search(r'<([^>]+)>', sender_string)
    if match:
        return match.group(1).lower()
    return sender_string.lower().strip()

def main():
    print("-" * 80)
    print("Gmail Sender Frequency Analysis")
    print("This will analyze your entire mailbox to find who emails you the most.")
    print("-" * 80)
    
    try:
        gmail = GmailService()
    except Exception as e:
        print(f"Failed to initialize Gmail service: {e}")
        return

    # To search the whole mailbox, we can just look for emails smaller than a huge size 
    # to effectively match "all" emails. Or exclude the trash. 
    query = '-in:trash' 
    
    print("Fetching sender data from the entire mailbox. This will take a few minutes...")
    
    # This fetches just the "From" header of every email to save massive amounts of network bandwidth
    senders = gmail.get_all_headers(query)
    
    if not senders:
        print("No emails found to analyze.")
        return
        
    print(f"\nAnalyzing {len(senders)} emails...")
    
    # Clean the sender strings to just the core email address
    clean_senders = [extract_email_address(s) for s in senders]
    
    # Count frequencies
    sender_counts = Counter(clean_senders)
    
    # Get top 50
    top_senders = sender_counts.most_common(50)
    
    print("\n" + "="*80)
    print(f"{'RANK':<5} | {'COUNT':<7} | {'SENDER EMAIL'}")
    print("="*80)
    
    for rank, (email, count) in enumerate(top_senders, 1):
        # Sanitize for windows terminal
        safe_email = email.encode(sys.stdout.encoding, errors='replace').decode(sys.stdout.encoding)
        print(f"{rank:<5} | {count:<7} | {safe_email}")

    print("\nAnalysis complete! You can use these addresses in 'delete_senders.py' to clean up your inbox.")

if __name__ == "__main__":
    main()
