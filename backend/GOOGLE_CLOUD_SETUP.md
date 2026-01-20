# Google Cloud Speech-to-Text Setup Guide

## Step 1: Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click "Select a project" → "New Project"
3. Enter project name (e.g., "care-platform-transcription")
4. Click "Create"

## Step 2: Enable Speech-to-Text API

1. In the Google Cloud Console, go to "APIs & Services" → "Library"
2. Search for "Cloud Speech-to-Text API"
3. Click on it and press "Enable"

## Step 3: Create Service Account

1. Go to "IAM & Admin" → "Service Accounts"
2. Click "Create Service Account"
3. Enter details:
   - Name: `transcription-service`
   - Description: `Service account for real-time transcription`
4. Click "Create and Continue"

## Step 4: Grant Permissions

1. In the "Grant this service account access to project" section
2. Select role: "Cloud Speech Client"
3. Click "Continue" → "Done"

## Step 5: Create and Download Key

1. Find your new service account in the list
2. Click the three dots (⋮) → "Manage keys"
3. Click "Add Key" → "Create new key"
4. Select "JSON" format
5. Click "Create"
6. **Save the downloaded JSON file securely**

## Step 6: Configure Your Application

1. **Option A - Environment Variable (Recommended)**:
   ```bash
   # Set in your system environment or .env file
   GOOGLE_APPLICATION_CREDENTIALS=C:\path\to\your\service-account-key.json
   ```

2. **Option B - Direct Path in .env**:
   ```bash
   GOOGLE_APPLICATION_CREDENTIALS=C:\Users\suraj yadav\VideoCalling\backend\credentials\service-account.json
   ```

## Step 7: Verify Setup

Run this Python script to test your credentials:

```python
from google.cloud import speech

try:
    client = speech.SpeechClient()
    print("✅ Google Cloud credentials are valid!")
except Exception as e:
    print(f"❌ Error: {e}")
```

## Important Notes

- **Keep your JSON key file secure** - Never commit it to version control
- Add `*.json` to your `.gitignore` if storing credentials in the project
- The Medical Dictation model costs ~$0.024 per 15 seconds
- Free tier includes 60 minutes per month

## Pricing

- **Medical Model**: $0.024 per 15 seconds (~$5.76/hour)
- **Standard Model**: $0.006 per 15 seconds (~$1.44/hour)
- **Free Tier**: First 60 minutes/month free

View current pricing: https://cloud.google.com/speech-to-text/pricing

## Troubleshooting

### "Application Default Credentials are not available"
- Ensure `GOOGLE_APPLICATION_CREDENTIALS` points to valid JSON file
- Check file path has no typos
- Try absolute path instead of relative path

### "Permission denied"
- Verify service account has "Cloud Speech Client" role
- Recreate the key if needed

### "API not enabled"
- Ensure Speech-to-Text API is enabled in your project
- Wait a few minutes after enabling (propagation delay)
