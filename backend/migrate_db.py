#!/usr/bin/env python3
"""
Database migration script to add new columns:
- meeting_number to appointments table
- summary_text, key_points to interviews table
"""
import asyncio
import os
import sys

# Add the backend directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


from app.core.config import get_settings

settings = get_settings()
DATABASE_URL = settings.database_url


async def migrate():
    engine = create_async_engine(DATABASE_URL, echo=True)
    
    async with engine.begin() as conn:
        # Add meeting_number column to appointments if not exists
        try:
            await conn.execute(text("""
                ALTER TABLE appointments 
                ADD COLUMN IF NOT EXISTS meeting_number VARCHAR(20);
            """))
            print("✅ Added meeting_number column to appointments")
        except Exception as e:
            print(f"Note: meeting_number column - {e}")
        
        # Add summary_text column to interviews if not exists
        try:
            await conn.execute(text("""
                ALTER TABLE interviews 
                ADD COLUMN IF NOT EXISTS summary_text TEXT;
            """))
            print("✅ Added summary_text column to interviews")
        except Exception as e:
            print(f"Note: summary_text column - {e}")
        
        # Add key_points column to interviews if not exists
        try:
            await conn.execute(text("""
                ALTER TABLE interviews 
                ADD COLUMN IF NOT EXISTS key_points TEXT;
            """))
            print("✅ Added key_points column to interviews")
        except Exception as e:
            print(f"Note: key_points column - {e}")
        
        # Update existing appointments with meeting numbers
        try:
            # Fetch appointments needing update
            result = await conn.execute(text("SELECT id, created_at FROM appointments WHERE meeting_number IS NULL"))
            appointments = result.fetchall()
            
            import random
            import hashlib
            from datetime import datetime
            
            count = 0
            for appt in appointments:
                appt_id = appt.id
                # Handle created_at being string or datetime
                created_at = appt.created_at
                if isinstance(created_at, str):
                    try:
                        dt = datetime.fromisoformat(created_at)
                    except:
                        dt = datetime.now()
                elif hasattr(created_at, 'year'):
                    dt = created_at
                else:
                    dt = datetime.now()
                
                year = dt.year
                rand_str = hashlib.md5(str(random.random()).encode()).hexdigest()[:6].upper()
                meeting_number = f"CARE-{year}-{rand_str}"
                
                await conn.execute(text(
                    "UPDATE appointments SET meeting_number = :mn WHERE id = :id"
                ), {"mn": meeting_number, "id": appt_id})
                count += 1
                
            if count > 0:
                print(f"✅ Updated {count} existing appointments with meeting numbers")
            else:
                print("No appointments needed update")
                
        except Exception as e:
            print(f"Note: updating meeting numbers - {e}")
    
    await engine.dispose()
    print("\n🎉 Migration completed successfully!")


if __name__ == "__main__":
    asyncio.run(migrate())
