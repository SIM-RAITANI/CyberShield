import smtplib
import json
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Optional
import requests
from datetime import datetime

class AlertManager:
    def __init__(self, 
                 smtp_server: str = None, 
                 smtp_port: int = 587,
                 email_user: str = None, 
                 email_password: str = None,
                 slack_webhook_url: str = None,
                 alert_email_recipients: List[str] = None):
        
        self.smtp_server = smtp_server
        self.smtp_port = smtp_port
        self.email_user = email_user
        self.email_password = email_password
        self.slack_webhook_url = slack_webhook_url
        self.alert_email_recipients = alert_email_recipients or []
        
        # Test configurations
        self.email_configured = self._test_email_config()
        self.slack_configured = self._test_slack_config()

    def _test_email_config(self) -> bool:
        """Test email configuration"""
        if not all([self.smtp_server, self.email_user, self.email_password, self.alert_email_recipients]):
            return False
        
        try:
            # Test SMTP connection
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.email_user, self.email_password)
            server.quit()
            logging.info("Email configuration test successful")
            return True
        except Exception as e:
            logging.warning(f"Email configuration test failed: {e}")
            return False

    def _test_slack_config(self) -> bool:
        """Test Slack configuration"""
        if not self.slack_webhook_url:
            return False
        
        try:
            # Test Slack webhook
            test_payload = {"text": "Alert system test message"}
            response = requests.post(self.slack_webhook_url, json=test_payload, timeout=10)
            if response.status_code == 200:
                logging.info("Slack configuration test successful")
                return True
            else:
                logging.warning(f"Slack configuration test failed: {response.status_code}")
                return False
        except Exception as e:
            logging.warning(f"Slack configuration test failed: {e}")
            return False

    def send_alert(self, 
                   alert_type: str, 
                   message: str, 
                   data: Dict = None, 
                   priority: str = "medium") -> bool:
        """Send alert via configured channels"""
        success = True
        
        # Create alert content
        alert_content = self._create_alert_content(alert_type, message, data, priority)
        
        # Send email alert
        if self.email_configured:
            if not self._send_email_alert(alert_content):
                success = False
        
        # Send Slack alert
        if self.slack_configured:
            if not self._send_slack_alert(alert_content):
                success = False
        
        # Log alert
        logging.warning(f"ALERT [{priority.upper()}] {alert_type}: {message}")
        
        return success

    def _create_alert_content(self, alert_type: str, message: str, data: Dict, priority: str) -> Dict:
        """Create structured alert content"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        content = {
            "timestamp": timestamp,
            "alert_type": alert_type,
            "priority": priority,
            "message": message,
            "data": data or {}
        }
        
        return content

    def _send_email_alert(self, alert_content: Dict) -> bool:
        """Send email alert"""
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.email_user
            msg['To'] = ", ".join(self.alert_email_recipients)
            msg['Subject'] = f"[{alert_content['priority'].upper()}] {alert_content['alert_type']} - Drug Detection Alert"
            
            # Create email body
            body = f"""
Drug Detection Alert

Time: {alert_content['timestamp']}
Type: {alert_content['alert_type']}
Priority: {alert_content['priority'].upper()}

Message:
{alert_content['message']}

Additional Data:
{json.dumps(alert_content['data'], indent=2)}

---
This is an automated alert from the Drug Detection System.
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.email_user, self.email_password)
            text = msg.as_string()
            server.sendmail(self.email_user, self.alert_email_recipients, text)
            server.quit()
            
            logging.info("Email alert sent successfully")
            return True
            
        except Exception as e:
            logging.error(f"Failed to send email alert: {e}")
            return False

    def _send_slack_alert(self, alert_content: Dict) -> bool:
        """Send Slack alert"""
        try:
            # Create Slack message
            priority_emoji = {
                "low": "🟡",
                "medium": "🟠", 
                "high": "🔴",
                "critical": "🚨"
            }
            
            emoji = priority_emoji.get(alert_content['priority'], "🔵")
            
            slack_message = {
                "text": f"{emoji} *Drug Detection Alert*",
                "attachments": [
                    {
                        "color": "danger" if alert_content['priority'] in ['high', 'critical'] else "warning",
                        "fields": [
                            {
                                "title": "Alert Type",
                                "value": alert_content['alert_type'],
                                "short": True
                            },
                            {
                                "title": "Priority",
                                "value": alert_content['priority'].upper(),
                                "short": True
                            },
                            {
                                "title": "Time",
                                "value": alert_content['timestamp'],
                                "short": True
                            },
                            {
                                "title": "Message",
                                "value": alert_content['message'],
                                "short": False
                            }
                        ]
                    }
                ]
            }
            
            # Add data if available
            if alert_content['data']:
                slack_message["attachments"][0]["fields"].append({
                    "title": "Additional Data",
                    "value": f"```{json.dumps(alert_content['data'], indent=2)}```",
                    "short": False
                })
            
            # Send to Slack
            response = requests.post(self.slack_webhook_url, json=slack_message, timeout=10)
            
            if response.status_code == 200:
                logging.info("Slack alert sent successfully")
                return True
            else:
                logging.error(f"Slack alert failed: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logging.error(f"Failed to send Slack alert: {e}")
            return False

    def send_drug_detection_alert(self, 
                                 post_data: Dict, 
                                 analysis_result: Dict, 
                                 confidence_threshold: float = 0.8) -> bool:
        """Send specific drug detection alert"""
        if analysis_result.get("confidence", 0) < confidence_threshold:
            return False
        
        alert_data = {
            "post_id": post_data.get("id"),
            "source": post_data.get("source"),
            "channel": post_data.get("channel_name"),
            "text": post_data.get("text", "")[:200] + "..." if len(post_data.get("text", "")) > 200 else post_data.get("text", ""),
            "confidence": analysis_result.get("confidence"),
            "intent": analysis_result.get("intent"),
            "drug_terms": analysis_result.get("drug_terms", []),
            "phones": post_data.get("phones", []),
            "emails": post_data.get("emails", []),
            "urls": post_data.get("urls", [])
        }
        
        priority = "critical" if analysis_result.get("confidence", 0) > 0.9 else "high"
        
        message = f"High confidence drug-related post detected from {post_data.get('source')} channel {post_data.get('channel_name')}"
        
        return self.send_alert(
            alert_type="drug_detection",
            message=message,
            data=alert_data,
            priority=priority
        )

    def send_system_alert(self, alert_type: str, message: str, data: Dict = None) -> bool:
        """Send system-level alert"""
        return self.send_alert(
            alert_type=alert_type,
            message=message,
            data=data,
            priority="medium"
        )

    def send_error_alert(self, error_message: str, error_data: Dict = None) -> bool:
        """Send error alert"""
        return self.send_alert(
            alert_type="system_error",
            message=f"System error: {error_message}",
            data=error_data,
            priority="high"
        )

# Example usage
def main():
    """Example usage of AlertManager"""
    # Configuration via environment variables
    import os
    
    alert_manager = AlertManager(
        smtp_server=os.getenv('SMTP_SERVER'),
        smtp_port=int(os.getenv('SMTP_PORT', '587')),
        email_user=os.getenv('EMAIL_USER'),
        email_password=os.getenv('EMAIL_PASSWORD'),
        slack_webhook_url=os.getenv('SLACK_WEBHOOK_URL'),
        alert_email_recipients=os.getenv('ALERT_EMAIL_RECIPIENTS', '').split(',')
    )
    
    # Test alerts
    alert_manager.send_system_alert("test", "This is a test alert")
    
    # Simulate drug detection alert
    post_data = {
        "id": "test_post_123",
        "source": "telegram",
        "channel_name": "@test_channel",
        "text": "Selling MDMA, contact me for details",
        "phones": ["+1234567890"],
        "emails": ["test@example.com"]
    }
    
    analysis_result = {
        "confidence": 0.95,
        "intent": "offer",
        "drug_terms": ["mdma"]
    }
    
    alert_manager.send_drug_detection_alert(post_data, analysis_result)

if __name__ == "__main__":
    main()
