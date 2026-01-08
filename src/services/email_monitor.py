"""
Email Monitor Service
Monitors an email inbox for new order requests and processes them automatically
"""
import imaplib
import email
from email.header import decode_header
import time
import os
from typing import List, Dict
from dotenv import load_dotenv
import logging

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EmailMonitor:
    def __init__(self):
        self.imap_server = os.getenv("EMAIL_IMAP_SERVER", "imap.gmail.com")
        self.email_address = os.getenv("EMAIL_ADDRESS")
        self.email_password = os.getenv("EMAIL_PASSWORD")
        self.check_interval = int(os.getenv("EMAIL_CHECK_INTERVAL", "60"))  # seconds
        self.mail = None
        
        if not self.email_address or not self.email_password:
            raise ValueError("EMAIL_ADDRESS and EMAIL_PASSWORD must be set in .env file")
    
    def connect(self):
        """Connect to the email server"""
        try:
            logger.info(f"Connecting to {self.imap_server}...")
            self.mail = imaplib.IMAP4_SSL(self.imap_server)
            self.mail.login(self.email_address, self.email_password)
            logger.info(f"✅ Successfully connected to {self.email_address}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to connect: {str(e)}")
            return False
    
    def disconnect(self):
        """Disconnect from the email server"""
        if self.mail:
            try:
                self.mail.close()
                self.mail.logout()
                logger.info("Disconnected from email server")
            except:
                pass
    
    def get_unread_emails(self) -> List[Dict]:
        """Fetch all unread emails"""
        try:
            # Select inbox
            self.mail.select("INBOX")
            
            # Search for unread emails
            status, messages = self.mail.search(None, "UNSEEN")
            
            if status != "OK":
                logger.error("Failed to search emails")
                return []
            
            email_ids = messages[0].split()
            
            if not email_ids:
                return []
            
            logger.info(f"Found {len(email_ids)} unread email(s)")
            
            emails = []
            for email_id in email_ids:
                email_data = self._fetch_email(email_id)
                if email_data:
                    emails.append(email_data)
            
            return emails
            
        except Exception as e:
            logger.error(f"Error fetching emails: {str(e)}")
            return []
    
    def _fetch_email(self, email_id) -> Dict:
        """Fetch and parse a single email"""
        try:
            # Fetch the email
            status, msg_data = self.mail.fetch(email_id, "(RFC822)")
            
            if status != "OK":
                return None
            
            # Parse email
            raw_email = msg_data[0][1]
            msg = email.message_from_bytes(raw_email)
            
            # Decode subject
            subject = self._decode_header(msg["Subject"])
            from_email = self._decode_header(msg["From"])
            date = msg["Date"]
            
            # Get email body
            body = self._get_email_body(msg)
            
            # Construct full email content for processing
            email_content = f"""Subject: {subject}
From: {from_email}
Date: {date}

{body}
"""
            
            return {
                "id": email_id.decode(),
                "subject": subject,
                "from": from_email,
                "date": date,
                "body": body,
                "full_content": email_content
            }
            
        except Exception as e:
            logger.error(f"Error parsing email {email_id}: {str(e)}")
            return None
    
    def _decode_header(self, header_value):
        """Decode email header"""
        if header_value is None:
            return ""
        
        decoded = decode_header(header_value)
        header = ""
        for part, encoding in decoded:
            if isinstance(part, bytes):
                header += part.decode(encoding or "utf-8", errors="ignore")
            else:
                header += part
        return header
    
    def _get_email_body(self, msg):
        """Extract email body (text/plain preferred)"""
        body = ""
        
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get("Content-Disposition"))
                
                # Skip attachments
                if "attachment" in content_disposition:
                    continue
                
                # Get text content
                if content_type == "text/plain":
                    try:
                        body = part.get_payload(decode=True).decode(errors="ignore")
                        break
                    except:
                        pass
                elif content_type == "text/html" and not body:
                    try:
                        # Fallback to HTML if no plain text
                        body = part.get_payload(decode=True).decode(errors="ignore")
                    except:
                        pass
        else:
            # Not multipart - get payload directly
            try:
                body = msg.get_payload(decode=True).decode(errors="ignore")
            except:
                body = str(msg.get_payload())
        
        return body
    
    def mark_as_read(self, email_id: str):
        """Mark email as read"""
        try:
            self.mail.store(email_id.encode(), '+FLAGS', '\\Seen')
            logger.info(f"Marked email {email_id} as read")
        except Exception as e:
            logger.error(f"Failed to mark email as read: {str(e)}")
    
    def mark_as_unread(self, email_id: str):
        """Mark email as unread (for failed processing)"""
        try:
            self.mail.store(email_id.encode(), '-FLAGS', '\\Seen')
            logger.info(f"Marked email {email_id} as unread")
        except Exception as e:
            logger.error(f"Failed to mark email as unread: {str(e)}")
    
    def move_to_folder(self, email_id: str, folder: str):
        """Move email to a specific folder"""
        try:
            # Copy to folder
            result = self.mail.copy(email_id.encode(), folder)
            if result[0] == 'OK':
                # Delete from current folder
                self.mail.store(email_id.encode(), '+FLAGS', '\\Deleted')
                self.mail.expunge()
                logger.info(f"Moved email {email_id} to {folder}")
                return True
        except Exception as e:
            logger.error(f"Failed to move email to folder: {str(e)}")
        return False
