import asyncio
import httpx
import sys

BASE_URL = "http://localhost:8000/api"

async def verify_persistence():
    async with httpx.AsyncClient(base_url=BASE_URL) as client:
        # 1. Login
        print("Logging in...")
        response = await client.post("/auth/login", data={
            "username": "doctor@test.com",
            "password": "password123"
        })
        if response.status_code != 200:
            print(f"Login failed: {response.text}")
            return
        
        token = response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # 2. Get an appointment (using the first one found or creating one would be better, but let's list)
        print("Finding appointment...")
        response = await client.get("/appointments/", headers=headers)
        appointments = response.json()
        
        # Pick any appointment that is not completed ideally, or just the one we used before
        target_appt = None
        for appt in appointments:
             # Just pick the first one for simplicity, or specific one
             target_appt = appt
             break
        
        if not target_appt:
            print("No appointments found. Creating one...")
            # Create a dummy appointment if needed (skipping for now, assuming setup_data ran)
            return

        appt_id = target_appt["id"]
        print(f"Using Appointment: {appt_id}")

        # 3. Send a Chunk
        print("Sending transcript chunk...")
        chunk_text = "Testing persistence at " + str(asyncio.get_event_loop().time())
        response = await client.post(f"/interviews/{appt_id}/realtime/chunk", json={
            "text": chunk_text,
            "speaker": "Doctor"
        }, headers=headers)
        
        if response.status_code != 200:
            print(f"Failed to send chunk: {response.text}")
            return
        
        print("Chunk returned by API (immediate echo):", response.json().get("current_transcript"))

        # 4. Verify Persistence via Get
        print("Verifying persistence via GET endpoint...")
        response = await client.get(f"/interviews/{appt_id}/realtime/transcript", headers=headers)
        
        if response.status_code == 200:
            transcript = response.json().get("transcript", "")
            if chunk_text in transcript:
                print("SUCCESS: Chunk found in persisted transcript!")
                print("Full Transcript ends with:", transcript[-100:])
            else:
                print("FAILURE: Chunk NOT found in transcript.")
                print("Transcript:", transcript)
        else:
            print(f"Failed to get transcript: {response.text}")

if __name__ == "__main__":
    asyncio.run(verify_persistence())
