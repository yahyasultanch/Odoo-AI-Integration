"""
Order Email Processor - Automated Email to Sales Order
Monitors email inbox and processes order requests automatically
"""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import time
import logging
from services.email_monitor import EmailMonitor
from agents.order_booker_agent import OrderBookerAgent

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class OrderEmailProcessor:
    def __init__(self):
        self.email_monitor = EmailMonitor()
        self.order_agent = OrderBookerAgent()
        self.running = False
    
    def process_email(self, email_data):
        """Process a single email and create sales order"""
        logger.info("="*60)
        logger.info(f"📧 Processing email from: {email_data['from']}")
        logger.info(f"   Subject: {email_data['subject']}")
        logger.info("="*60)
        
        try:
            # Process email with Order Booker Agent
            result = self.order_agent.process_email(email_data['full_content'])
            
            if result['success']:
                logger.info(f"✅ SUCCESS: {result['message']}")
                logger.info(f"   Order ID: {result['order_id']}")
                
                # Mark email as read since it was processed successfully
                self.email_monitor.mark_as_read(email_data['id'])
                
                # Optional: Move to "Processed" folder if it exists
                # self.email_monitor.move_to_folder(email_data['id'], 'Processed')
                
                return True
            else:
                logger.error(f"❌ FAILED: {result['message']}")
                logger.error(f"   Errors: {result['errors']}")
                
                # Keep email as unread for manual review
                # self.email_monitor.mark_as_unread(email_data['id'])
                
                return False
                
        except Exception as e:
            logger.error(f"❌ Exception processing email: {str(e)}")
            return False
    
    def run_once(self):
        """Check for new emails and process them once"""
        logger.info("\n🔍 Checking for new order emails...")
        
        if not self.email_monitor.connect():
            logger.error("Failed to connect to email server")
            return
        
        try:
            emails = self.email_monitor.get_unread_emails()
            
            if not emails:
                logger.info("No unread emails found")
                return
            
            logger.info(f"Found {len(emails)} unread email(s). Processing...")
            
            for email_data in emails:
                self.process_email(email_data)
                logger.info("")  # Blank line for readability
                
        finally:
            self.email_monitor.disconnect()
    
    def run_continuous(self):
        """Run continuously, checking for emails at regular intervals"""
        self.running = True
        check_interval = self.email_monitor.check_interval
        
        logger.info("="*60)
        logger.info("🚀 Order Email Processor Started")
        logger.info(f"   Monitoring: {self.email_monitor.email_address}")
        logger.info(f"   Check interval: {check_interval} seconds")
        logger.info("   Press Ctrl+C to stop")
        logger.info("="*60)
        
        try:
            while self.running:
                try:
                    self.run_once()
                except Exception as e:
                    logger.error(f"Error in processing cycle: {str(e)}")
                
                # Wait before next check
                logger.info(f"⏳ Waiting {check_interval} seconds until next check...")
                time.sleep(check_interval)
                
        except KeyboardInterrupt:
            logger.info("\n⏹️  Stopping Order Email Processor...")
            self.running = False
        finally:
            logger.info("Order Email Processor stopped")
    
    def stop(self):
        """Stop the processor"""
        self.running = False


def main():
    processor = OrderEmailProcessor()
    
    # You can choose:
    # 1. Run once (for testing or scheduled tasks)
    # processor.run_once()
    
    # 2. Run continuously (for background service)
    processor.run_continuous()


if __name__ == "__main__":
    main()
