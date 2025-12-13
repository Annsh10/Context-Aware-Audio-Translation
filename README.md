# Real-Time English ↔ Hindi Audio Translator

A local, privacy-focused real-time audio translation system using Python, Flask, Faster-Whisper, MarianMT, and Piper TTS.

## Features
- **Real-time Pipeline**: Upload audio -> ASR -> Translation -> TTS -> Playback.
- **Glossary Support**: Enforce specific translations for technical terms.
- **Zero External APIs**: Runs entirely locally (no cloud costs).
- **Browser GUI**: Modern interface with live subtitles and audio streaming.

## Prerequisites
1. **Python 3.10+**
2. **FFmpeg** installed and added to system PATH.
3. **Piper TTS** installed manually:
   - Executable: `C:\piper\piper.exe`
   - Models in `C:\piper\voices\`:
     - `hi_IN-rohan-medium.onnx` (+ .json)
     - `en_US-amy-medium.onnx` (+ .json)

## Installation

1. **Activate Virtual Environment**:
   ```powershell
   .\myvenv\Scripts\activate
   ```

2. **Install Dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```
   *Note: If you have a GPU, install the CUDA version of torch separately.*

## Usage

1. **Start the Server**:
   ```powershell
   python app.py
   ```

2. **Open Browser**:
   Go to `http://localhost:5000`

3. **Translate**:
   - Select an audio file (WAV/MP3).
   - Click "Start Translation".
   - Watch subtitles appear and listen to the translated audio.

## Project Structure
- `app.py`: Main Flask application and streaming logic.
- `asr.py`: Speech-to-text using Faster-Whisper.
- `translator.py`: Text translation with glossary support.
- `tts.py`: Text-to-speech using Piper.
- `glossary.py`: Glossary management.
- `static/`: Frontend assets (JS, CSS).
- `templates/`: HTML templates.

## Configuration
- Edit `glossary_en_hi.json` or `glossary_hi_en.json` to add custom terms.
- Adjust `ASR` model size in `app.py` (default: "tiny" for CPU speed).
