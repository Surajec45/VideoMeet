from datetime import datetime, timedelta
from typing import List
from sqlmodel import select, Session
from app.models import Appointment, Notification, NotificationType, User, AppointmentStatus

from fastapi_mail import FastMail, MessageSchema, ConnectionConfig, MessageType
from app.core.config import get_settings

settings = get_settings()

class NotificationService:
    def __init__(self, session: Session):
        self.session = session
        print(f"[Debug] Email Settings: User={settings.mail_username}, Server={settings.mail_server}")
        self.conf = ConnectionConfig(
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

    async def send_email(self, to_email: str, subject: str, content: str):
        """
        Send email using Gmail SMTP via fastapi-mail.
        """
        message = MessageSchema(
            subject=subject,
            recipients=[to_email],
            body=content,
            subtype=MessageType.html
        )

        fm = FastMail(self.conf)
        try:
            await fm.send_message(message)
            print(f"✅ Email sent to {to_email}")
            return True
        except Exception as e:
            print(f"❌ Failed to send email to {to_email}: {e}")
            return False

    async def notify_appointment_confirmation(self, appointment: Appointment, patient: User, doctor: User):
        """Send confirmation email to patient and doctor."""
        
        # Notify Patient
        message_patient = f"Your appointment with Dr. {doctor.full_name} is confirmed for {appointment.scheduled_time}."
        await self.send_email(patient.email, "Appointment Confirmed", message_patient)
        
        notif_patient = Notification(
            user_id=patient.id,
            appointment_id=appointment.id,
            type=NotificationType.APPOINTMENT_CONFIRMATION,
            message=message_patient
        )
        self.session.add(notif_patient)

        # Notify Doctor
        message_doctor = f"New appointment with {patient.full_name} on {appointment.scheduled_time}."
        await self.send_email(doctor.email, "New Appointment Scheduled", message_doctor)
        
        notif_doctor = Notification(
            user_id=doctor.id,
            appointment_id=appointment.id,
            type=NotificationType.APPOINTMENT_CONFIRMATION,
            message=message_doctor
        )
        self.session.add(notif_doctor)
        
        await self.session.commit()

    async def check_upcoming_appointments(self):
        """
        Check for appointments in the next 24 hours that haven't been reminded.
        This would typically be run by a scheduler/cron job.
        For this hackathon, we can expose an endpoint to trigger it.
        """
        now = datetime.utcnow()
        tomorrow = now + timedelta(days=1)
        
        # Find pending appointments in the next 24h
        statement = select(Appointment).where(
            Appointment.status == AppointmentStatus.CONFIRMED,
            Appointment.scheduled_time >= now,
            Appointment.scheduled_time <= tomorrow
        )
        results = await self.session.execute(statement)
        appointments = results.scalars().all()
        
        count = 0
        for appointment in appointments:
            # Check if we already sent a reminder
            stmt_notif = select(Notification).where(
                Notification.appointment_id == appointment.id,
                Notification.type == NotificationType.APPOINTMENT_REMINDER
            )
            existing = await self.session.execute(stmt_notif)
            if existing.scalar_one_or_none():
                continue

            # Send Reminder
            # Fetch patient and doctor
            patient = await self.session.get(User, appointment.patient_id)
            doctor = await self.session.get(User, appointment.doctor_id)
            
            # Notify Patient
            if patient:
                msg_patient = f"Reminder: You have an appointment tomorrow at {appointment.scheduled_time} with Dr. {doctor.full_name if doctor else 'Unknown'}."
                await self.send_email(patient.email, "Appointment Reminder", msg_patient)
                
                notif_patient = Notification(
                    user_id=patient.id,
                    appointment_id=appointment.id,
                    type=NotificationType.APPOINTMENT_REMINDER,
                    message=msg_patient
                )
                self.session.add(notif_patient)
                count += 1

            # Notify Doctor
            if doctor:
                msg_doctor = f"Reminder: You have an appointment tomorrow at {appointment.scheduled_time} with {patient.full_name if patient else 'Unknown'}."
                await self.send_email(doctor.email, "Appointment Reminder", msg_doctor)
                
                notif_doctor = Notification(
                    user_id=doctor.id,
                    appointment_id=appointment.id,
                    type=NotificationType.APPOINTMENT_REMINDER,
                    message=msg_doctor
                )
                self.session.add(notif_doctor)
        
        await self.session.commit()
        return count
