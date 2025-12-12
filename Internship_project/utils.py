import io
import wave
import numpy as np

def save_chunk_to_wav(audio_bytes, sample_rate=16000, channels=1):
    """
    Converts raw audio bytes (assuming 16-bit PCM) to a WAV buffer.
    """
    wav_io = io.BytesIO()
    with wave.open(wav_io, 'wb') as wav_file:
        wav_file.setnchannels(channels)
        wav_file.setsampwidth(2)  # 16-bit PCM
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_bytes)
    wav_io.seek(0)
    return wav_io

def format_sse(data, event=None):
    """
    Formats a string or dict as a Server-Sent Event.
    """
    msg = f"data: {data}\n\n"
    if event:
        msg = f"event: {event}\n{msg}"
    return msg

def create_srt_entry(index, start_time, end_time, text):
    """
    Creates a single SRT subtitle entry.
    start_time and end_time are in seconds.
    """
    def format_time(seconds):
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds - int(seconds)) * 1000)
        return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"

    return f"{index}\n{format_time(start_time)} --> {format_time(end_time)}\n{text}\n\n"
