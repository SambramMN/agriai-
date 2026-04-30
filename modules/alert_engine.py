"""
AgriAI — Alert Engine
In-app notifications, email alerts, and SMS alerts (Twilio).
"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import Config
from modules.db_manager import save_alert


def create_alert(alert_type, message, severity='info'):
    """Create an in-app alert notification."""
    save_alert(alert_type, message, severity)
    return True


def send_email_alert(subject, body, to_email=None):
    """
    Send email alert via SMTP.
    Requires MAIL_USERNAME and MAIL_PASSWORD in config.
    """
    if not Config.MAIL_USERNAME or not Config.MAIL_PASSWORD:
        print("[ALERT] Email not configured. Skipping email alert.")
        return False

    try:
        msg = MIMEMultipart()
        msg['From'] = Config.MAIL_USERNAME
        msg['To'] = to_email or Config.MAIL_USERNAME
        msg['Subject'] = f"🌱 AgriAI Alert: {subject}"

        html_body = f"""
        <html>
        <body style="font-family: 'Inter', Arial, sans-serif; background: #0f1923; color: #e0e0e0; padding: 20px;">
            <div style="max-width: 600px; margin: auto; background: #1a2632; border-radius: 12px; padding: 30px; border: 1px solid rgba(74, 222, 128, 0.2);">
                <h2 style="color: #4ade80; margin-top: 0;">🌱 AgriAI Smart Intelligence</h2>
                <hr style="border-color: rgba(74, 222, 128, 0.2);">
                <h3 style="color: #f0f0f0;">{subject}</h3>
                <p style="color: #b0b0b0; line-height: 1.6;">{body}</p>
                <hr style="border-color: rgba(74, 222, 128, 0.2);">
                <p style="color: #666; font-size: 12px;">This is an automated alert from AgriAI Smart Intelligence Platform.</p>
            </div>
        </body>
        </html>
        """

        msg.attach(MIMEText(html_body, 'html'))

        server = smtplib.SMTP(Config.MAIL_SERVER, Config.MAIL_PORT)
        server.starttls()
        server.login(Config.MAIL_USERNAME, Config.MAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        print(f"[ALERT] Email sent to {to_email or Config.MAIL_USERNAME}")
        return True

    except Exception as e:
        print(f"[ALERT] Email failed: {e}")
        return False


def send_sms_alert(message):
    """
    Send SMS alert via Twilio API.
    Requires TWILIO_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE, ALERT_PHONE in config.
    """
    if not Config.TWILIO_SID or not Config.TWILIO_AUTH_TOKEN:
        print("[ALERT] Twilio not configured. Skipping SMS alert.")
        return False

    try:
        # Import only when needed
        from twilio.rest import Client
        client = Client(Config.TWILIO_SID, Config.TWILIO_AUTH_TOKEN)
        sms = client.messages.create(
            body=f"🌱 AgriAI Alert: {message}",
            from_=Config.TWILIO_PHONE,
            to=Config.ALERT_PHONE
        )
        print(f"[ALERT] SMS sent: {sms.sid}")
        return True
    except ImportError:
        print("[ALERT] Twilio library not installed. Run: pip install twilio")
        return False
    except Exception as e:
        print(f"[ALERT] SMS failed: {e}")
        return False


def trigger_alert(alert_type, message, severity='info', send_email=False, send_sms=False):
    """
    Master alert function — creates in-app alert and optionally sends email/SMS.
    """
    create_alert(alert_type, message, severity)

    if send_email and severity in ('warning', 'critical'):
        send_email_alert(f"{severity.upper()}: {alert_type}", message)

    if send_sms and severity == 'critical':
        send_sms_alert(message)

    return True
