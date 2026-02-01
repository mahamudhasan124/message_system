from twilio.rest import Client
from django.conf import settings

def send_otp_sms(mobile_number, otp_code):
    """
    Send OTP via SMS using Twilio
    """
    try:
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        
        message = client.messages.create(
            body=f'Your OTP for staff message system is: {otp_code}',
            from_=settings.TWILIO_PHONE_NUMBER,
            to=mobile_number
        )
        return True
    except Exception as e:
        print(f"Error sending SMS: {e}")
        return False