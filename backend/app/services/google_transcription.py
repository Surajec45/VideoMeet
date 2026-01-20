"""
Google Cloud Speech-to-Text service for real-time medical transcription.
"""
import asyncio
import logging
from typing import AsyncGenerator, Optional
from google.cloud import speech
from google.oauth2 import service_account
import os

logger = logging.getLogger(__name__)


class GoogleTranscriptionService:
    """Service for streaming audio transcription using Google Cloud Speech-to-Text."""
    
    def __init__(self, credentials_path: Optional[str] = None, model: str = "medical_dictation", language: str = "en-US"):
        """
        Initialize the Google transcription service.
        
        Args:
            credentials_path: Path to Google Cloud service account JSON file
            model: Speech model to use (default: medical_dictation)
            language: Language code (default: en-US)
        """
        self.model = model
        self.language = language
        self.client = None
        
        # Initialize client with credentials
        if credentials_path and os.path.exists(credentials_path):
            credentials = service_account.Credentials.from_service_account_file(credentials_path)
            self.client = speech.SpeechAsyncClient(credentials=credentials)
        else:
            # Use default credentials (from GOOGLE_APPLICATION_CREDENTIALS env var)
            self.client = speech.SpeechAsyncClient()
        
        logger.info(f"Initialized Google Speech client with model: {model}, language: {language}")
    
    def get_streaming_config(self) -> speech.StreamingRecognitionConfig:
        """Get the streaming recognition configuration."""
        config = speech.RecognitionConfig(
            encoding=speech.RecognitionConfig.AudioEncoding.WEBM_OPUS,
            sample_rate_hertz=48000,
            language_code=self.language,
            model=self.model,
            enable_automatic_punctuation=True,
            enable_word_time_offsets=False,
            use_enhanced=True,
        )
        
        streaming_config = speech.StreamingRecognitionConfig(
            config=config,
            interim_results=True,
        )
        
        return streaming_config
    
    async def transcribe_stream(self, audio_generator: AsyncGenerator[bytes, None]) -> AsyncGenerator[dict, None]:
        """
        Transcribe audio stream in real-time.
        
        Args:
            audio_generator: Async generator yielding audio chunks
            
        Yields:
            dict: Transcription results with text and metadata
        """
        try:
            streaming_config = self.get_streaming_config()
            
            async def request_generator():
                """Generate streaming requests from audio chunks."""
                # First request with config
                yield speech.StreamingRecognizeRequest(streaming_config=streaming_config)
                
                # Subsequent requests with audio
                async for chunk in audio_generator:
                    yield speech.StreamingRecognizeRequest(audio_content=chunk)
            
            # Start streaming recognition
            responses = await self.client.streaming_recognize(requests=request_generator())
            
            # Process responses
            async for response in responses:
                if not response.results:
                    continue
                
                # Get the first result (most recent)
                result = response.results[0]
                
                if result.alternatives:
                    transcript = result.alternatives[0].transcript
                    is_final = result.is_final
                    confidence = result.alternatives[0].confidence if is_final else 0.0
                    
                    yield {
                        "transcript": transcript,
                        "is_final": is_final,
                        "confidence": confidence,
                        "timestamp": None  # Can add timestamp if needed
                    }
        
        except Exception as e:
            logger.error(f"Error in transcription stream: {str(e)}")
            raise


# Singleton instance
_transcription_service: Optional[GoogleTranscriptionService] = None


def get_google_transcription_service(
    credentials_path: Optional[str] = None,
    model: str = "medical_dictation",
    language: str = "en-US"
) -> GoogleTranscriptionService:
    """Get or create the Google transcription service singleton."""
    global _transcription_service
    
    if _transcription_service is None:
        _transcription_service = GoogleTranscriptionService(
            credentials_path=credentials_path,
            model=model,
            language=language
        )
    
    return _transcription_service
