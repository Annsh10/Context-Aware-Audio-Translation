from flask import Flask, render_template, request, Response, jsonify
import queue
import threading
import time
import os
import io
import json
from asr import ASR
from translator import Translator
from tts import PiperTTS
from utils import format_sse, save_chunk_to_wav

import subprocess
import tempfile
import base64

app = Flask(__name__)

# Global Queues for the pipeline
# In a production app, these should be session-scoped (e.g., dict of queues by session ID)
# For this single-user demo, global is fine.
audio_input_queue = queue.Queue()
subtitle_queue = queue.Queue()

# Initialize Models (Lazy loading or global)
# We load them globally to avoid reloading per request
asr_model = None
translator_model = None
tts_model = None
model_lock = threading.Lock()

def load_models():
    global asr_model, translator_model, tts_model
    with model_lock:
        if asr_model is None:
            # Using 'medium' for better accuracy as requested.
            # Note: This is slower on CPU than 'small' or 'tiny'.
            asr_model = ASR(model_size="medium") 
        if translator_model is None:
            translator_model = Translator()
        if tts_model is None:
            tts_model = PiperTTS()

# Background Processing Thread
def processing_worker():
    """
    Consumes audio chunks from input queue, runs ASR -> Translate -> TTS,
    and populates output queues.
    """
    print("Worker started.")
    load_models()
    
    while True:
        try:
            # Get audio chunk (wav bytes)
            # Timeout allows checking for exit conditions if needed
            audio_chunk = audio_input_queue.get(timeout=1) 
            
            if audio_chunk is None: # Sentinel to stop
                break
                
            # 1. ASR
            # We need to wrap bytes in a file-like object
            audio_file = io.BytesIO(audio_chunk)
            
            with model_lock:
                segments, detected_lang = asr_model.transcribe_segment(audio_file)
            
            for seg in segments:
                original_text = seg['text']
                print(f"ASR: {original_text} ({detected_lang})")
                
                # Determine target language
                target_lang = 'hi' if detected_lang == 'en' else 'en'
                
                # 2. Translation
                with model_lock:
                    translated_text = translator_model.translate(original_text, source_lang=detected_lang)
                
                # 4. TTS
                # Generate audio for the translated text
                with model_lock:
                    tts_audio = tts_model.generate_audio(translated_text, lang=target_lang)
                
                audio_b64 = None
                if tts_audio:
                    print(f"TTS: Generated {len(tts_audio)} bytes of audio.")
                    audio_b64 = base64.b64encode(tts_audio).decode('utf-8')
                else:
                    print("TTS: Failed to generate audio.")

                # 3. Send Subtitles + Audio (SSE)
                subtitle_data = json.dumps({
                    "original": original_text,
                    "translated": translated_text,
                    "lang": detected_lang,
                    "audio": audio_b64
                })
                subtitle_queue.put(subtitle_data)
            
            audio_input_queue.task_done()
            
        except queue.Empty:
            continue
        except Exception as e:
            print(f"Error in processing worker: {e}")

# Start worker thread
worker_thread = threading.Thread(target=processing_worker, daemon=True)
worker_thread.start()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/translate_voice', methods=['POST'])
def translate_voice():
    """
    Handles Push-to-Talk voice input.
    Receives WEBM, converts to WAV, runs ASR -> Translate -> TTS, returns JSON.
    """
    try:
        if 'audio' not in request.files:
            return jsonify({"error": "No audio file provided"}), 400
            
        audio_file = request.files['audio']
        
        # Ensure models are loaded
        load_models()
        
        # 1. Save WEBM to temp file
        with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as temp_webm:
            audio_file.save(temp_webm.name)
            webm_path = temp_webm.name
            
        wav_path = webm_path + ".wav"
        
        # 2. Convert WEBM to 16kHz Mono WAV using FFmpeg
        # ffmpeg -i input.webm -ar 16000 -ac 1 -f wav output.wav
        cmd = [
            'ffmpeg', '-y', 
            '-i', webm_path,
            '-ar', '16000',
            '-ac', '1',
            '-f', 'wav',
            wav_path
        ]
        
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        
        # 3. Run ASR
        # faster-whisper accepts file path
        with model_lock:
            segments, detected_lang = asr_model.transcribe_segment(wav_path)
        
        # Combine all segments (usually just one for voice command)
        full_text = " ".join([seg['text'] for seg in segments]).strip()
        print(f"Voice ASR: {full_text} ({detected_lang})")
        
        if not full_text:
            return jsonify({"original": "", "translated": "", "audio": None})

        # 4. Translate
        target_lang = 'hi' if detected_lang == 'en' else 'en'
        with model_lock:
            translated_text = translator_model.translate(full_text, source_lang=detected_lang)
        print(f"Voice Trans: {translated_text}")
        
        # 5. TTS
        with model_lock:
            tts_audio = tts_model.generate_audio(translated_text, lang=target_lang)
            
        audio_b64 = None
        if tts_audio:
            audio_b64 = base64.b64encode(tts_audio).decode('utf-8')
            
        # Cleanup temp files
        try:
            os.remove(webm_path)
            os.remove(wav_path)
        except:
            pass
            
        return jsonify({
            "original": full_text,
            "translated": translated_text,
            "lang": detected_lang,
            "audio": audio_b64
        })

    except Exception as e:
        print(f"Voice Error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/upload_chunk', methods=['POST'])
def upload_chunk():
    """
    Receives a chunk of audio (WAV/binary) from the frontend.
    """
    try:
        audio_data = request.data
        if audio_data:
            audio_input_queue.put(audio_data)
            return jsonify({"status": "received", "size": len(audio_data)})
        return jsonify({"status": "empty"}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/stream_subtitles')
def stream_subtitles():
    """
    SSE Endpoint for subtitles.
    """
    def generate():
        while True:
            try:
                # Get subtitle from queue
                data = subtitle_queue.get(timeout=0.5)
                yield format_sse(data, event="subtitle")
            except queue.Empty:
                # Send keep-alive comment to keep connection open
                yield ": keep-alive\n\n"
    
    return Response(generate(), mimetype='text/event-stream')


if __name__ == '__main__':
    app.run(debug=True, threaded=True, port=5000)
