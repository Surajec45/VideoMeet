#!/usr/bin/env python3
"""
Comprehensive End-to-End Test Suite for Transcript & Interview Session Features
Tests normal flows, edge cases, and error conditions.
"""

import httpx
import json
import time
from datetime import datetime, timedelta
from typing import Optional, Dict

BASE_URL = "http://localhost:8000"

# Test results tracking
test_results = {
    "passed": 0,
    "failed": 0,
    "errors": []
}


def print_header(text: str):
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)


def print_test(name: str, passed: bool, message: str = ""):
    global test_results
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"{status} - {name}")
    if message:
        print(f"       {message}")
    
    if passed:
        test_results["passed"] += 1
    else:
        test_results["failed"] += 1
        test_results["errors"].append(f"{name}: {message}")


def test_response(name: str, response, expected_status: int = 200, should_contain: Optional[str] = None):
    """Helper to test a response"""
    passed = response.status_code == expected_status
    message = f"Status: {response.status_code}"
    
    if not passed:
        message += f" (expected {expected_status}). Response: {response.text[:100]}"
    elif should_contain:
        try:
            data = response.json()
            data_str = json.dumps(data)
            if should_contain not in data_str:
                passed = False
                message += f" but missing '{should_contain}'"
        except:
            pass
    
    print_test(name, passed, message)
    return passed, response


class TestSetup:
    """Setup test environment"""
    def __init__(self):
        self.patient_token = None
        self.doctor_token = None
        self.appointment_id = None
        self.interview_id = None
        self.doctor_id = None
        
    def authenticate(self):
        """Authenticate test users"""
        print_header("SETUP: Authentication")
        
        # Login as patient
        r = httpx.post(f"{BASE_URL}/api/auth/login", data={
            "username": "patient1@email.com",
            "password": "patient123"
        })
        passed, _ = test_response("Login as patient", r, 200)
        if passed:
            self.patient_token = r.json().get("access_token")
        
        # Login as doctor
        r = httpx.post(f"{BASE_URL}/api/auth/login", data={
            "username": "dr.smith@hospital.com",
            "password": "doctor123"
        })
        passed, _ = test_response("Login as doctor", r, 200)
        if passed:
            self.doctor_token = r.json().get("access_token")
        
        # Get doctor ID
        if self.patient_token:
            r = httpx.get(f"{BASE_URL}/api/auth/doctors", 
                headers={"Authorization": f"Bearer {self.patient_token}"})
            if r.status_code == 200:
                doctors = r.json()
                if doctors:
                    self.doctor_id = doctors[0]["id"]
        
        return self.patient_token and self.doctor_token and self.doctor_id
    
    def create_appointment(self):
        """Create a test appointment"""
        print_header("SETUP: Create Appointment")
        
        scheduled_time = (datetime.utcnow() + timedelta(hours=1)).isoformat()
        r = httpx.post(f"{BASE_URL}/api/appointments/",
            json={
                "doctor_id": self.doctor_id,
                "scheduled_time": scheduled_time,
                "reason": "Test consultation for transcript testing",
                "notes": "Automated test appointment"
            },
            headers={"Authorization": f"Bearer {self.patient_token}"}
        )
        passed, _ = test_response("Create test appointment", r, 201)
        if passed:
            self.appointment_id = r.json().get("id")
        return self.appointment_id is not None
    
    def grant_consent(self):
        """Grant recording consent"""
        print_header("SETUP: Grant Consent")
        
        # Create consent
        r = httpx.post(f"{BASE_URL}/api/consent/",
            json={"appointment_id": self.appointment_id},
            headers={"Authorization": f"Bearer {self.patient_token}"}
        )
        test_response("Create consent request", r, 201)
        
        # Grant consent
        r = httpx.patch(f"{BASE_URL}/api/consent/{self.appointment_id}",
            json={"status": "granted"},
            headers={"Authorization": f"Bearer {self.patient_token}"}
        )
        passed, _ = test_response("Grant consent", r, 200)
        return passed


def test_interview_lifecycle(setup: TestSetup):
    """Test complete interview lifecycle"""
    print_header("TEST SUITE 1: Interview Lifecycle")
    
    # Test 1.1: Create interview
    r = httpx.post(f"{BASE_URL}/api/interviews/",
        json={"appointment_id": setup.appointment_id},
        headers={"Authorization": f"Bearer {setup.patient_token}"}
    )
    passed, resp = test_response("1.1 Create interview", r, 201, "id")
    if passed:
        setup.interview_id = resp.json().get("id")
    
    # Test 1.2: Get interview details
    r = httpx.get(f"{BASE_URL}/api/interviews/{setup.appointment_id}",
        headers={"Authorization": f"Bearer {setup.patient_token}"}
    )
    test_response("1.2 Get interview details", r, 200, "appointment_id")
    
    # Test 1.3: List interviews
    r = httpx.get(f"{BASE_URL}/api/interviews/",
        headers={"Authorization": f"Bearer {setup.patient_token}"}
    )
    test_response("1.3 List all interviews", r, 200)
    
    # Test 1.4: Duplicate interview creation (should fail)
    r = httpx.post(f"{BASE_URL}/api/interviews/",
        json={"appointment_id": setup.appointment_id},
        headers={"Authorization": f"Bearer {setup.patient_token}"}
    )
    test_response("1.4 Duplicate interview creation (should fail)", r, 400)


def test_recording_workflow(setup: TestSetup):
    """Test recording start/stop workflow"""
    print_header("TEST SUITE 2: Recording Workflow")
    
    # Test 2.1: Start recording with consent
    r = httpx.post(f"{BASE_URL}/api/interviews/{setup.appointment_id}/start-recording",
        headers={"Authorization": f"Bearer {setup.doctor_token}"}
    )
    test_response("2.1 Start recording (with consent)", r, 200, "recording_started")
    
    # Test 2.2: Stop recording
    r = httpx.post(f"{BASE_URL}/api/interviews/{setup.appointment_id}/stop-recording",
        headers={"Authorization": f"Bearer {setup.doctor_token}"}
    )
    passed, resp = test_response("2.2 Stop recording", r, 200)
    if passed:
        data = resp.json()
        has_times = data.get("started_at") and data.get("ended_at")
        print_test("2.2a Recording has timestamps", has_times, f"started_at={data.get('started_at')}, ended_at={data.get('ended_at')}")


def test_realtime_transcription(setup: TestSetup):
    """Test real-time transcription workflow"""
    print_header("TEST SUITE 3: Real-Time Transcription")
    
    # Test 3.1: Start real-time session
    r = httpx.post(f"{BASE_URL}/api/interviews/{setup.appointment_id}/realtime/start",
        headers={"Authorization": f"Bearer {setup.doctor_token}"}
    )
    test_response("3.1 Start real-time transcription", r, 200, "started")
    
    # Test 3.2: Add transcript chunks
    test_chunks = [
        {"text": "Good morning, how are you feeling today?", "speaker": "Doctor"},
        {"text": "I've been experiencing headaches.", "speaker": "Patient"},
        {"text": "Can you describe the pain?", "speaker": "Doctor"},
        {"text": "It's a throbbing pain on the right side.", "speaker": "Patient"}
    ]
    
    for i, chunk in enumerate(test_chunks):
        r = httpx.post(f"{BASE_URL}/api/interviews/{setup.appointment_id}/realtime/chunk",
            json=chunk,
            headers={"Authorization": f"Bearer {setup.doctor_token}"}
        )
        test_response(f"3.2.{i+1} Add chunk: '{chunk['text'][:30]}...'", r, 200)
        time.sleep(0.1)  # Small delay between chunks
    
    # Test 3.3: Get current transcript
    r = httpx.get(f"{BASE_URL}/api/interviews/{setup.appointment_id}/realtime/transcript",
        headers={"Authorization": f"Bearer {setup.patient_token}"}
    )
    passed, resp = test_response("3.3 Get real-time transcript", r, 200)
    if passed:
        transcript = resp.json().get("transcript", "")
        has_content = len(transcript) > 50
        has_timestamps = "[" in transcript
        has_speakers = "Doctor:" in transcript and "Patient:" in transcript
        
        print_test("3.3a Transcript has content", has_content, f"Length: {len(transcript)} chars")
        print_test("3.3b Transcript has timestamps", has_timestamps)
        print_test("3.3c Transcript has speaker labels", has_speakers)
    
    # Test 3.4: End transcription session
    r = httpx.post(f"{BASE_URL}/api/interviews/{setup.appointment_id}/realtime/end",
        headers={"Authorization": f"Bearer {setup.doctor_token}"}
    )
    test_response("3.4 End transcription session", r, 200, "ended")


def test_summary_generation(setup: TestSetup):
    """Test summary generation from transcript"""
    print_header("TEST SUITE 4: Summary Generation")
    
    # Test 4.1: Generate summary (doctor only)
    r = httpx.post(f"{BASE_URL}/api/interviews/{setup.appointment_id}/generate-summary",
        headers={"Authorization": f"Bearer {setup.doctor_token}"}
    )
    passed, resp = test_response("4.1 Generate summary (doctor)", r, 200)
    if passed:
        data = resp.json()
        has_summary = bool(data.get("summary"))
        has_key_points = bool(data.get("key_points"))
        
        print_test("4.1a Summary generated", has_summary)
        print_test("4.1b Key points generated", has_key_points)
    
    # Test 4.2: Patient cannot generate summary
    r = httpx.post(f"{BASE_URL}/api/interviews/{setup.appointment_id}/generate-summary",
        headers={"Authorization": f"Bearer {setup.patient_token}"}
    )
    test_response("4.2 Patient cannot generate summary (should fail)", r, 403)
    
    # Test 4.3: Get summary
    r = httpx.get(f"{BASE_URL}/api/interviews/{setup.appointment_id}/summary",
        headers={"Authorization": f"Bearer {setup.patient_token}"}
    )
    test_response("4.3 Get summary", r, 200, "summary")


def test_edge_cases(setup: TestSetup):
    """Test edge cases and error conditions"""
    print_header("TEST SUITE 5: Edge Cases & Error Handling")
    
    # Test 5.1: Invalid appointment ID
    r = httpx.get(f"{BASE_URL}/api/interviews/invalid-appointment-id",
        headers={"Authorization": f"Bearer {setup.patient_token}"}
    )
    test_response("5.1 Invalid appointment ID (should 404)", r, 404)
    
    # Test 5.2: Unauthorized access (different patient)
    # Create another patient token
    r = httpx.post(f"{BASE_URL}/api/auth/login", data={
        "username": "patient2@email.com",  # Assuming this exists
        "password": "patient123"
    })
    if r.status_code == 200:
        other_patient_token = r.json().get("access_token")
        r = httpx.get(f"{BASE_URL}/api/interviews/{setup.appointment_id}",
            headers={"Authorization": f"Bearer {other_patient_token}"}
        )
        test_response("5.2 Unauthorized access by different patient (should 403/404)", r, 403)
    else:
        print_test("5.2 Unauthorized access test (skipped - no second patient)", True, "User doesn't exist")
    
    # Test 5.3: Empty transcript chunk
    r = httpx.post(f"{BASE_URL}/api/interviews/{setup.appointment_id}/realtime/chunk",
        json={"text": "", "speaker": "Doctor"},
        headers={"Authorization": f"Bearer {setup.doctor_token}"}
    )
    # Should succeed but add empty line
    passed, _ = test_response("5.3 Empty transcript chunk", r, 200)
    
    # Test 5.4: Transcript chunk without speaker
    r = httpx.post(f"{BASE_URL}/api/interviews/{setup.appointment_id}/realtime/chunk",
        json={"text": "Test without speaker"},
        headers={"Authorization": f"Bearer {setup.doctor_token}"}
    )
    test_response("5.4 Chunk without speaker (should auto-assign)", r, 200)
    
    # Test 5.5: Get transcript for non-existent interview
    r = httpx.get(f"{BASE_URL}/api/interviews/nonexistent-id/transcript",
        headers={"Authorization": f"Bearer {setup.doctor_token}"}
    )
    test_response("5.5 Get transcript for non-existent interview (should 404)", r, 404)
    
    # Test 5.6: No authentication token
    r = httpx.get(f"{BASE_URL}/api/interviews/{setup.appointment_id}")
    test_response("5.6 Access without token (should 401)", r, 401)


def test_consent_requirement(setup: TestSetup):
    """Test consent requirement for recording"""
    print_header("TEST SUITE 6: Consent Requirements")
    
    # Create a new appointment without consent
    scheduled_time = (datetime.utcnow() + timedelta(hours=2)).isoformat()
    r = httpx.post(f"{BASE_URL}/api/appointments/",
        json={
            "doctor_id": setup.doctor_id,
            "scheduled_time": scheduled_time,
            "reason": "Test without consent",
            "notes": "No consent test"
        },
        headers={"Authorization": f"Bearer {setup.patient_token}"}
    )
    
    if r.status_code == 201:
        no_consent_appointment_id = r.json().get("id")
        
        # Test 6.1: Try to start recording without consent
        r = httpx.post(f"{BASE_URL}/api/interviews/{no_consent_appointment_id}/start-recording",
            headers={"Authorization": f"Bearer {setup.doctor_token}"}
        )
        test_response("6.1 Start recording without consent (should fail)", r, 403)
        
        # Clean up
        httpx.delete(f"{BASE_URL}/api/appointments/{no_consent_appointment_id}",
            headers={"Authorization": f"Bearer {setup.doctor_token}"})
    else:
        print_test("6.1 Consent test (skipped)", True, "Could not create test appointment")


def print_summary():
    """Print test summary"""
    print_header("TEST SUMMARY")
    total = test_results["passed"] + test_results["failed"]
    pass_rate = (test_results["passed"] / total * 100) if total > 0 else 0
    
    print(f"\n{'Total Tests:':<20} {total}")
    print(f"{'Passed:':<20} {test_results['passed']} ✅")
    print(f"{'Failed:':<20} {test_results['failed']} ❌")
    print(f"{'Pass Rate:':<20} {pass_rate:.1f}%\n")
    
    if test_results["errors"]:
        print("\nFailed Tests:")
        for i, error in enumerate(test_results["errors"], 1):
            print(f"  {i}. {error}")
    
    print("\n" + "=" * 70)


def main():
    print_header("TRANSCRIPT & INTERVIEW E2E TEST SUITE")
    print("Starting comprehensive end-to-end testing...")
    print(f"Target: {BASE_URL}")
    print(f"Time: {datetime.utcnow().isoformat()}")
    
    # Setup
    setup = TestSetup()
    
    if not setup.authenticate():
        print("\n❌ FATAL: Authentication failed. Cannot proceed with tests.")
        return
    
    if not setup.create_appointment():
        print("\n❌ FATAL: Could not create test appointment. Cannot proceed with tests.")
        return
    
    if not setup.grant_consent():
        print("\n❌ FATAL: Could not grant consent. Cannot proceed with tests.")
        return
    
    # Run test suites
    try:
        test_interview_lifecycle(setup)
        test_recording_workflow(setup)
        test_realtime_transcription(setup)
        test_summary_generation(setup)
        test_edge_cases(setup)
        test_consent_requirement(setup)
    except Exception as e:
        print(f"\n❌ FATAL ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
    
    # Print summary
    print_summary()


if __name__ == "__main__":
    main()
