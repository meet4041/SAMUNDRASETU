import requests
from django.conf import settings
from django.utils import timezone
from .models import SMSSubscriber, NotificationLog
import json

def send_alert_notifications(alert):
    """
    Send notifications to all active SMS subscribers for a given alert
    Returns the count of subscribers notified
    """
    active_subscribers = SMSSubscriber.objects.filter(is_active=True)
    notified_count = 0
    
    for subscriber in active_subscribers:
        try:
            # Create notification log entry
            notification = NotificationLog.objects.create(
                subscriber=subscriber,
                alert=alert,
                status='pending'
            )
            
            # Send real SMS via Twilio
            success = send_sms_via_twilio(subscriber.phone_number, alert)
            
            if success:
                notification.status = 'sent'
                subscriber.last_notification_sent = timezone.now()
                subscriber.save()
                notified_count += 1
            else:
                notification.status = 'failed'
            
            notification.save()
            
        except Exception as e:
            print(f"Failed to send notification to {subscriber.phone_number}: {str(e)}")
            continue
    
    return notified_count


def send_sms_via_twilio(phone_number, alert):
    """
    Send real SMS via Twilio API
    """
    try:
        from twilio.rest import Client

        # ✅ Credentials pulled from settings.py (which loads .env via decouple)
        account_sid = getattr(settings, 'TWILIO_ACCOUNT_SID', None)
        auth_token = getattr(settings, 'TWILIO_AUTH_TOKEN', None)
        twilio_number = getattr(settings, 'TWILIO_PHONE_NUMBER', None)

        if not all([account_sid, auth_token, twilio_number]):
            print("❌ Twilio credentials not configured!")
            return False

        # Create Twilio client
        client = Client(account_sid, auth_token)

        # Prepare message
        message_body = (
            f"🚨 COASTAL ALERT 🚨\n\n"
            f"{alert.title}\n"
            f"Severity: {alert.severity.upper()}\n\n"
            f"{alert.description}\n\n"
            f"Stay safe! - Coastal Safety Gujarat"
        )

        # Format phone number for India (+91)
        formatted_phone = f"+91{phone_number}" if not phone_number.startswith('+') else phone_number

        print(f"📱 Sending SMS via Twilio to {formatted_phone}...")

        # Send SMS
        message = client.messages.create(
            body=message_body,
            from_=twilio_number,
            to=formatted_phone
        )

        print(f"✅ SMS sent successfully to {phone_number}")
        print(f"   Message SID: {message.sid}")
        print(f"   Status: {message.status}")
        return True

    except ImportError:
        print("❌ Twilio not installed. Run: pip install twilio")
        return False
    except Exception as e:
        print(f"❌ Failed to send SMS via Twilio: {str(e)}")
        return False


def send_sms_via_webhook(phone_number, alert):
    """
    Fallback webhook method (for testing only)
    """
    try:
        message = f"ALERT: {alert.title}\nSeverity: {alert.severity.upper()}\n{alert.description}\n\nStay safe!"
        
        webhook_data = {
            'to': phone_number,
            'message': message,
            'alert_id': alert.id,
            'timestamp': timezone.now().isoformat()
        }
        
        print(f"SMS Webhook Data: {json.dumps(webhook_data, indent=2)}")
        print("⚠️  This is just a simulation. Configure Twilio for real SMS!")
        
        return True
        
    except Exception as e:
        print(f"Error sending SMS: {str(e)}")
        return False
