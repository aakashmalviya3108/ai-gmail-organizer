import sys
from gmail_service import GmailService

def confirm_deletion(count):
    print(f"\nWARNING: You are about to PERMANENTLY DELETE {count} emails.")
    print("These emails cannot be recovered once deleted.")
    response = input("Are you absolutely sure you want to proceed? (yes/no): ").strip().lower()
    return response == 'yes'

def main():
    print("-" * 80)
    print("Gmail Permanent Deletion Utility: Specific Senders")
    print("-" * 80)
    
    try:
        gmail = GmailService()
    except Exception as e:
        print(f"Failed to initialize Gmail service: {e}")
        return

    # Gmail search query to find all variations of requested addresses
    # This will search the entire mailbox, not just the inbox
    query = 'from:theindiacable@substack.com OR from:avi@dailydoseofds.com OR from:jobs-listings@linkedin.com'
    
    print(f"Searching for emails matching: {query}")
    print("This may take a moment depending on the size of your mailbox...")
    
    messages = gmail.search_messages(query)
    
    if not messages:
        print("Good news! No emails found matching these criteria.")
        return
        
    print(f"\nFound {len(messages)} emails matching the new criteria.")
    
    if confirm_deletion(len(messages)):
        print("\nDeleting emails... (this might take a while for large quantities)")
        message_ids = [msg['id'] for msg in messages]
        
        try:
            gmail.batch_delete_messages(message_ids)
            print(f"\nSuccessfully, permanently deleted {len(message_ids)} emails.")
        except Exception as e:
            print(f"\nAn error occurred during deletion: {e}")
            print("Some emails may not have been deleted.")
    else:
        print("\nOperation cancelled. No emails were deleted.")

if __name__ == "__main__":
    main()
