import asyncio
import sys
import os
from datetime import datetime, timedelta
from passlib.context import CryptContext

# Add backend directory to path
sys.path.append(os.path.join(os.path.dirname(__file__)))

from app.core.database import async_session
from app.models import User, UserRole, Appointment, AppointmentStatus, Interview
from sqlmodel import select

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def setup_data():
    async with async_session() as session:
        print("Setting up test data...")
        
        # 1. Get or Create Doctor
        result = await session.execute(select(User).where(User.email == "doctor@test.com"))
        doctor = result.scalar_one_or_none()
        if not doctor:
            doctor = User(
                email="doctor@test.com",
                full_name="Dr. Test User",
                role=UserRole.DOCTOR,
                password_hash=pwd_context.hash("password123"),
                is_active=True
            )
            session.add(doctor)
            await session.commit()
            await session.refresh(doctor)
            print(f"Created Doctor: {doctor.email}")
        else:
            print(f"Found Doctor: {doctor.email}")

        # 2. Get or Create Patient
        result = await session.execute(select(User).where(User.email == "patient@test.com"))
        patient = result.scalar_one_or_none()
        if not patient:
            patient = User(
                email="patient@test.com",
                full_name="Test Patient",
                role=UserRole.PATIENT,
                password_hash=pwd_context.hash("password123"),
                is_active=True
            )
            session.add(patient)
            await session.commit()
            await session.refresh(patient)
            print(f"Created Patient: {patient.email}")
        else:
            print(f"Found Patient: {patient.email}")

        # 3. Create Completed Appointment
        appointment = Appointment(
            doctor_id=doctor.id,
            patient_id=patient.id,
            scheduled_time=datetime.utcnow() - timedelta(hours=2),
            reason="Follow-up Consultation",
            status=AppointmentStatus.COMPLETED,
            room_id="room-test-summary"
        )
        session.add(appointment)
        await session.commit()
        await session.refresh(appointment)
        print(f"Created Appointment: {appointment.id}")

        # 4. Create Interview with Transcript (No Summary)
        transcript_text = """
[09:00:00] Doctor: Good morning, how are you feeling today?
[09:00:05] Patient: I've been having some headaches lately, mostly in the evenings.
[09:00:15] Doctor: I see. How long has this been going on?
[09:00:20] Patient: For about a week now. It's a throbbing pain on the left side.
[09:00:30] Doctor: Have you been under any stress recently?
[09:00:35] Patient: Yes, work has been very busy.
[09:00:45] Doctor: That could be tension headaches. I recommend taking regular breaks and staying hydrated.
[09:00:55] Patient: Okay, I will try that. Thank you doctor.
[09:01:00] Doctor: You're welcome. Let's follow up in a week if it doesn't improve.
"""
        interview = Interview(
            appointment_id=appointment.id,
            transcript_text=transcript_text,
            started_at=datetime.utcnow() - timedelta(hours=2),
            ended_at=datetime.utcnow() - timedelta(hours=1, minutes=55),
            duration_seconds=300
        )
        session.add(interview)
        await session.commit()
        print(f"Created Interview for Appointment: {appointment.id}")
        
        print("Done!")

if __name__ == "__main__":
    asyncio.run(setup_data())
