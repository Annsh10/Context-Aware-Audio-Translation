import numpy as np
import io

class ASR:
    def __init__(self, model_size="tiny", device="cpu", compute_type="int8"):
        # Lazy import to speed up initial server startup
        from faster_whisper import WhisperModel
        
        """
        Initialize Faster-Whisper model.
        Using 'tiny' or 'base' for speed on CPU.
        """
        print(f"Loading Whisper model: {model_size} on {device}...")
        self.model = WhisperModel(model_size, device=device, compute_type=compute_type)
        print("Whisper model loaded.")

    def transcribe_segment(self, audio_data, beam_size=5):
        """
        Transcribe a segment of audio.
        audio_data: can be a file path or a binary file-like object.
        Returns a list of segments with start, end, and text.
        """
        # faster-whisper accepts a file-like object or path
        # vad_filter=True helps remove silence/hallucinations
        # beam_size=5 provides much better accuracy for Hindi (fixes spelling errors like 'dyan' vs 'dhyan')
        segments, info = self.model.transcribe(
            audio_data, 
            beam_size=beam_size,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=500)
        )
        
        detected_lang = info.language
        
        # Fix for Hindi being detected as Urdu (common issue due to similar phonology)
        # We force 'hi' to ensure Devanagari script output instead of Urdu script
        if detected_lang == 'ur':
            print("ASR: Detected Urdu. Forcing Hindi (hi) for Devanagari script.")
            segments, info = self.model.transcribe(
                audio_data, 
                beam_size=beam_size,
                language='hi',
                vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500)
            )
            detected_lang = 'hi'
        
        result = []
        for segment in segments:
            result.append({
                "start": segment.start,
                "end": segment.end,
                "text": segment.text.strip()
            })
        return result, detected_lang

    def transcribe_stream(self, audio_chunk_iterator):
        """
        Placeholder for true streaming if needed.
        For this project, we process chunks as they arrive in the pipeline.
        """
        pass
