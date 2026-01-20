import asyncio
import httpx
from datetime import datetime

BASE_URL = "http://localhost:8000/api"

async def verify_api():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        # 1. Login
        print("Logging in as doctor...")
        response = await client.post("/auth/login", data={
            "username": "doctor@test.com",
            "password": "password123"
        })
        if response.status_code != 200:
            print(f"Login failed: {response.text}")
            return
        
        token = response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("Login successful.")

        # 2. Find the appointment (we know it's the one we just created)
        print("Fetching appointments...")
        response = await client.get("/appointments/", headers=headers)
        appointments = response.json()
        
        target_appt = None
        for appt in appointments:
            if appt["patient"]["email"] == "patient@test.com" and appt["status"] == "completed":
                # Check if it has an interview loaded (optional in listing, but helpful context)
                target_appt = appt
                break
        
        if not target_appt:
            # Fallback: try to find any completed appointment if the specific one isn't found
            # But strictly we want the test data one.
            print("Could not find the test appointment. Dumping appointments:")
            print(appointments)
            return
            
        print(f"Found appointment: {target_appt['id']}")

        # 3. Generate Summary
        print("Triggering summary generation...")
        response = await client.post(f"/interviews/{target_appt['id']}/generate-summary", headers=headers)
        
        if response.status_code == 200:
            print("Summary generation successful!")
            data = response.json()
            print("\n--- Generated Summary ---")
            print(data["summary"])
            print("\n--- Key Points ---")
            print(data["key_points"])
        else:
            print(f"Summary generation failed: {response.status_code} - {response.text}")

        # 4. Verify Persistence (Get Summary)
        print("\nVerifying persistence...")
        response = await client.get(f"/interviews/{target_appt['id']}/summary", headers=headers)
        if response.status_code == 200:
            print("Successfully retrieved saved summary from DB.")
        else:
            print("Failed to retrieve summary.")

if __name__ == "__main__":
    asyncio.run(verify_api())
