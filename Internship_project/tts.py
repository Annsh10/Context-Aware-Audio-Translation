import subprocess
import os
import uuid

class PiperTTS:
    def __init__(self, piper_path=r"C:\piper\piper.exe", models_dir=r"C:\piper\voices"):
        self.piper_path = piper_path
        self.models_dir = models_dir
        
        # Define model paths
        self.models = {
            'hi': os.path.join(models_dir, "hi_IN-rohan-medium.onnx"),
            'en': os.path.join(models_dir, "en_US-amy-medium.onnx")
        }
        
        # Verify paths
        if not os.path.exists(self.piper_path):
            print(f"WARNING: Piper executable not found at {self.piper_path}")
        for lang, path in self.models.items():
            if not os.path.exists(path):
                print(f"WARNING: Model for {lang} not found at {path}")

    def generate_audio(self, text, lang='hi'):
        """
        Generates audio for the given text using Piper.
        Returns raw WAV bytes.
        """
        if not text:
            return None

        model_path = self.models.get(lang)
        if not model_path:
            print(f"No model found for language {lang}")
            return None
            
        # Check for config file (common cause of crashes if missing)
        config_path = model_path + ".json"
        if not os.path.exists(config_path):
            print(f"CRITICAL ERROR: Model config not found at {config_path}")
            print(f"Please ensure you have the .json config file (e.g., {os.path.basename(config_path)}) in {self.models_dir}")
            return None

        # Clean text: remove newlines and excessive whitespace
        text = text.replace('\n', ' ').strip()
        
        # Use temporary files to avoid pipe buffer issues on Windows
        import tempfile
        
        # Create a temp input file
        # We use delete=False because we need to close it before passing to subprocess
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', delete=False, suffix='.txt') as tmp_in:
            tmp_in.write(text)
            tmp_in_path = tmp_in.name
            
        tmp_out_path = tmp_in_path + ".wav"
        
        cmd = [
            self.piper_path,
            "--model", model_path,
            "--output_file", tmp_out_path
        ]

        try:
            # Run Piper with file redirection
            with open(tmp_in_path, 'r', encoding='utf-8') as stdin_f:
                process = subprocess.run(
                    cmd,
                    stdin=stdin_f,
                    capture_output=True,
                    text=True
                )
            
            if process.returncode != 0:
                print(f"Piper Error (Code {process.returncode}): {process.stderr}")
                return None
            
            if os.path.exists(tmp_out_path):
                with open(tmp_out_path, 'rb') as f:
                    wav_bytes = f.read()
                return wav_bytes
            else:
                print("Piper finished but no output file was created.")
                return None
                
        except Exception as e:
            print(f"TTS Generation Error: {e}")
            return None
        finally:
            # Cleanup temp files
            if os.path.exists(tmp_in_path):
                try: os.remove(tmp_in_path)
                except: pass
            if os.path.exists(tmp_out_path):
                try: os.remove(tmp_out_path)
                except: pass
