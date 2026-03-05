import os.path
import base64
from email.message import EmailMessage

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://mail.google.com/']

REQUIRED_LABELS = {
    'AI-Reading': {'messageListVisibility': 'show', 'labelListVisibility': 'labelShow'},
    'AI-Receipts': {'messageListVisibility': 'show', 'labelListVisibility': 'labelShow'},
    'AI-Review': {'messageListVisibility': 'show', 'labelListVisibility': 'labelShow'},
    'AI-Trash': {'messageListVisibility': 'show', 'labelListVisibility': 'labelShow'}
}

class GmailService:
    def __init__(self):
        self.creds = None
        self.service = None
        self.label_ids = {} # Keep track of label Name -> ID mapping
        self.authenticate()

    def authenticate(self):
        """Shows basic usage of the Gmail API.
        Lists the user's Gmail labels.
        """
        if os.path.exists('token.json'):
            self.creds = Credentials.from_authorized_user_file('token.json', SCOPES)
        # If there are no (valid) credentials available, let the user log in.
        if not self.creds or not self.creds.valid:
            if self.creds and self.creds.expired and self.creds.refresh_token:
                self.creds.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    'credentials.json', SCOPES)
                self.creds = flow.run_local_server(port=0)
            # Save the credentials for the next run
            with open('token.json', 'w') as token:
                token.write(self.creds.to_json())

        try:
            self.service = build('gmail', 'v1', credentials=self.creds)
        except HttpError as error:
            print(f'An error occurred during authentication: {error}')

    def ensure_labels_exist(self):
        """Checks if the required labels exist, and creates them if they don't."""
        try:
            results = self.service.users().labels().list(userId='me').execute()
            labels = results.get('labels', [])
            existing_label_names = {label['name']: label['id'] for label in labels}

            for label_name, label_options in REQUIRED_LABELS.items():
                if label_name not in existing_label_names:
                    print(f"Creating missing label: {label_name}")
                    label_body = {
                        'name': label_name,
                        'messageListVisibility': label_options['messageListVisibility'],
                        'labelListVisibility': label_options['labelListVisibility']
                    }
                    created_label = self.service.users().labels().create(userId='me', body=label_body).execute()
                    self.label_ids[label_name] = created_label['id']
                else:
                    self.label_ids[label_name] = existing_label_names[label_name]
                    
        except HttpError as error:
            print(f'An error occurred configuring labels: {error}')
            
    def get_unread_emails_from_inbox(self, max_results=50):
        """Fetches a list of unread emails currently residing in the INBOX."""
        try:
            # Query for unread emails in the primary inbox. 
            # We exclude anything that is not in the inbox (e.g., already archived).
            query = "is:unread in:inbox"
            results = self.service.users().messages().list(userId='me', labelIds=['INBOX'], q=query, maxResults=max_results).execute()
            messages = results.get('messages', [])

            email_data_list = []
            
            if not messages:
                return email_data_list

            for message in messages:
                msg_id = message['id']
                msg = self.service.users().messages().get(userId='me', id=msg_id, format='full').execute()
                
                payload = msg.get('payload', {})
                headers = payload.get('headers', [])
                
                subject = "No Subject"
                sender = "Unknown Sender"
                
                for header in headers:
                    if header['name'].lower() == 'subject':
                        subject = header['value']
                    elif header['name'].lower() == 'from':
                        sender = header['value']
                
                body = self._get_email_body(payload)
                
                email_data_list.append({
                    'id': msg_id,
                    'sender': sender,
                    'subject': subject,
                    'body': body
                })
                
            return email_data_list

        except HttpError as error:
            print(f'An error occurred fetching emails: {error}')
            return []
            
    def _get_email_body(self, payload):
        """Extracts the plain text body from the email payload."""
        body = ""
        if 'parts' in payload:
            for part in payload['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        data = part['body']['data']
                        body += base64.urlsafe_b64decode(data).decode('utf-8')
                elif 'parts' in part: # Handle nested parts
                   body += self._get_email_body(part)
        elif 'body' in payload and 'data' in payload['body']:
            data = payload['body']['data']
            body = base64.urlsafe_b64decode(data).decode('utf-8')
            
        return body[:2500] # truncate to avoid sending massive html dumps to LLM
        
    def apply_action(self, email_id, action, label_name=None):
        """Applies the determined action to the email."""
        try:
            msg_labels = self.service.users().messages().get(userId='me', id=email_id, format='minimal').execute().get('labelIds', [])
            
            add_label_ids = []
            remove_label_ids = []
            
            
            if action == 'Keep_Star':
                # Remove UNREAD, add STARRED
                add_label_ids.append('STARRED')
                if 'UNREAD' in msg_labels:
                    remove_label_ids.append('UNREAD')
                    
            elif action in ['Archive_Read', 'Trash_Read']:
                # Both involve archiving (removing from INBOX) and removing UNREAD
                if 'INBOX' in msg_labels:
                    remove_label_ids.append('INBOX')
                if 'UNREAD' in msg_labels:
                    remove_label_ids.append('UNREAD')
                    
                # Apply custom label if one is specified by the classification logic
                if label_name and label_name in self.label_ids:
                    add_label_ids.append(self.label_ids[label_name])
                
            if add_label_ids or remove_label_ids:
                body = {
                    'addLabelIds': add_label_ids,
                    'removeLabelIds': remove_label_ids
                }
                self.service.users().messages().modify(userId='me', id=email_id, body=body).execute()
                
        except HttpError as error:
            print(f'An error occurred modifying email {email_id}: {error}')

    def search_messages(self, query):
        """Searches for messages matching the given query."""
        try:
            messages = []
            request = self.service.users().messages().list(userId='me', q=query)
            
            while request is not None:
                response = request.execute()
                if 'messages' in response:
                    messages.extend(response['messages'])
                request = self.service.users().messages().list_next(previous_request=request, previous_response=response)
                
            return messages
        except HttpError as error:
            print(f'An error occurred searching messages: {error}')
            return []
            
    def get_all_headers(self, query=""):
        """Fetches only the headers of all matching emails (for fast sender analysis)."""
        try:
            messages = []
            print(f"Executing query: {query}")
            request = self.service.users().messages().list(userId='me', q=query)
            
            while request is not None:
                response = request.execute()
                if 'messages' in response:
                    messages.extend(response['messages'])
                    # Print progress so we know it's working
                    print(f"\rFound {len(messages)} headers to fetch...", end="", flush=True)
                request = self.service.users().messages().list_next(previous_request=request, previous_response=response)
            
            print() # new line after progress
            
            headers_data = []
            
            if not messages:
                return headers_data
                
            for i, message in enumerate(messages):
                if i % 50 == 0:
                    print(f"\rFetching header data {i}/{len(messages)}...", end="", flush=True)
                    
                msg_id = message['id']
                # format='metadata' pulls ONLY headers, avoiding huge body downloads
                msg = self.service.users().messages().get(userId='me', id=msg_id, format='metadata', metadataHeaders=['From']).execute()
                
                payload = msg.get('payload', {})
                headers = payload.get('headers', [])
                
                sender = "Unknown Sender"
                
                for header in headers:
                    if header['name'].lower() == 'from':
                        sender = header['value']
                        break
                
                headers_data.append(sender)
                
            print(f"\rFetching header data {len(messages)}/{len(messages)}... Done!")    
            return headers_data

        except HttpError as error:
            print(f'An error occurred fetching headers: {error}')
            return []

    def batch_delete_messages(self, message_ids):
        """Permanently deletes a batch of messages by ID."""
        if not message_ids:
            return
            
        try:
            # The API allows a maximum of 1000 IDs per batchDelete request
            batch_size = 1000
            for i in range(0, len(message_ids), batch_size):
                batch = message_ids[i:i + batch_size]
                self.service.users().messages().batchDelete(userId='me', body={'ids': batch}).execute()
        except HttpError as error:
            print(f'An error occurred deleting messages: {error}')

if __name__ == '__main__':
    # Test authentication and label initialization
    print("Initialising Gmail Service...")
    service = GmailService()
    print("Ensuring required labels exist...")
    service.ensure_labels_exist()
    print("Successfully connected to Gmail and verified labels.")
