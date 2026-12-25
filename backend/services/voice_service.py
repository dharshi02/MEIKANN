"""
Voice transcription service for MEIKANN.
Accepts uploaded audio files, converts them to PCM WAV via ffmpeg when needed,
and transcribes speech using SpeechRecognition (Google Web Speech API).
Note: Frontend also supports live browser Web Speech API for immediate speech-to-text.
"""

import os
import shutil
import subprocess
import tempfile
from typing import Dict

import speech_recognition as sr

MAX_AUDIO_BYTES = 15 * 1024 * 1024  # 15 MB
ALLOWED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac"}

SPEECH_LANG_MAP = {
    "en": "en-IN",
    "ta": "ta-IN",
    "hi": "hi-IN",
}


def transcribe_audio(audio_bytes: bytes, filename: str, language: str = "en") -> Dict:
    ext = os.path.splitext(filename or ".webm")[1].lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise ValueError("Unsupported audio format. Please upload WAV, MP3, M4A, OGG, or WEBM audio.")
    if len(audio_bytes) == 0:
        raise ValueError("The uploaded audio file is empty.")
    if len(audio_bytes) > MAX_AUDIO_BYTES:
        raise ValueError("Audio file exceeds the 15 MB limit.")

    locale = SPEECH_LANG_MAP.get(language, "en-IN")
    tmp_in = None
    tmp_wav = None

    try:
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f_in:
            f_in.write(audio_bytes)
            tmp_in = f_in.name

        if ext == ".wav":
            wav_path = tmp_in
        else:
            if not shutil.which("ffmpeg"):
                return {
                    "success": False,
                    "transcript": "",
                    "language_used": locale,
                    "error": "Audio conversion requires ffmpeg on the server. Please use live browser microphone input or upload a WAV file.",
                }
            tmp_wav = tempfile.mktemp(suffix=".wav")
            cmd = [
                "ffmpeg", "-y", "-i", tmp_in,
                "-ac", "1", "-ar", "16000",
                tmp_wav,
            ]
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
            if res.returncode != 0 or not os.path.exists(tmp_wav):
                return {
                    "success": False,
                    "transcript": "",
                    "language_used": locale,
                    "error": "Could not decode the uploaded audio file.",
                }
            wav_path = tmp_wav

        recognizer = sr.Recognizer()
        with sr.AudioFile(wav_path) as source:
            audio_data = recognizer.record(source)

        transcript = recognizer.recognize_google(audio_data, language=locale)
        return {
            "success": True,
            "engine": "SpeechRecognition (Google Web Speech)",
            "language_used": locale,
            "transcript": transcript,
            "warning": "Please review and edit the transcription before running scam detection.",
        }
    except sr.UnknownValueError:
        return {
            "success": False,
            "transcript": "",
            "language_used": locale,
            "error": "Speech could not be understood clearly. Please try speaking closer to the microphone or type the message.",
        }
    except sr.RequestError:
        return {
            "success": False,
            "transcript": "",
            "language_used": locale,
            "error": "Server speech-to-text service is currently unreachable. You can use the live browser microphone option or edit text manually.",
        }
    except Exception as exc:
        return {
            "success": False,
            "transcript": "",
            "language_used": locale,
            "error": f"Audio transcription failed ({type(exc).__name__}).",
        }
    finally:
        for p in (tmp_in, tmp_wav):
            if p and os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass
