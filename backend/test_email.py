import asyncio
import os
from dotenv import load_dotenv

# Load .env explicitly
load_dotenv(".env")

from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from pydantic import BaseModel, EmailStr

# Quick mockup of settings
class Settings:
    mail_username = os.getenv("MAIL_USERNAME")
    mail_password = os.getenv("MAIL_PASSWORD")
    mail_from = os.getenv("MAIL_FROM")
    mail_port = int(os.getenv("MAIL_PORT", 587))
    mail_server = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    mail_starttls = os.getenv("MAIL_STARTTLS", "True").lower() == "true"
    mail_ssl_tls = os.getenv("MAIL_SSL_TLS", "False").lower() == "true"

settings = Settings()

print("--- Email Configuration ---")
print(f"Username: {settings.mail_username}")
print(f"From: {settings.mail_from}")
print(f"Server: {settings.mail_server}:{settings.mail_port}")
print(f"StartTLS: {settings.mail_starttls}")
print(f"SSL/TLS: {settings.mail_ssl_tls}")
print("---------------------------")

conf = ConnectionConfig(
    MAIL_USERNAME=settings.mail_username,
    MAIL_PASSWORD=settings.mail_password,
    MAIL_FROM=settings.mail_from,
    MAIL_PORT=settings.mail_port,
    MAIL_SERVER=settings.mail_server,
    MAIL_STARTTLS=settings.mail_starttls,
    MAIL_SSL_TLS=settings.mail_ssl_tls,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)

async def test_email():
    target_email = settings.mail_username  # Send to self
    print(f"\nAttempting to send test email to {target_email}...")
    
    message = MessageSchema(
        subject="Test Email from VideoCalling App",
        recipients=[target_email],
        body="<h1>Success!</h1><p>Your email configuration is working correctly.</p>",
        subtype=MessageType.html
    )

    fm = FastMail(conf)
    try:
        await fm.send_message(message)
        print("\n✅ SUCCESS: Email sent successfully!")
    except Exception as e:
        print(f"\n❌ FAILURE: Could not send email.\nError: {e}")

if __name__ == "__main__":
    if not settings.mail_username or not settings.mail_password:
        print("❌ Error: MAIL_USERNAME or MAIL_PASSWORD not set in .env")
    else:
        asyncio.run(test_email())
