from glossary import Glossary

class Translator:
    def __init__(self):
        # Lazy import to speed up initial server startup
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM, pipeline
        import torch
        
        self.glossary = Glossary()
        
        # Use NLLB-200 (Distilled 600M) for better quality than MarianMT
        # It handles both directions in one model
        print("Loading NLLB-200 Translation model (this may take a while)...")
        model_name = "facebook/nllb-200-distilled-600M"
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        
        # Create pipelines for cleaner usage
        # device=-1 for CPU, device=0 for GPU if available
        device = 0 if torch.cuda.is_available() else -1
        self.translator_pipe = pipeline('translation', model=self.model, tokenizer=self.tokenizer, device=device)
        print("Translation model loaded.")

    def translate(self, text, source_lang='en'):
        """
        Translates text applying glossary rules.
        source_lang: 'en' or 'hi'
        """
        if not text:
            return ""

        # 1. Apply Glossary
        text_with_glossary = self.glossary.apply_glossary(text, source_lang)
        
        # 2. Translate using NLLB
        # NLLB codes: English = eng_Latn, Hindi = hin_Deva
        src_code = "eng_Latn" if source_lang == 'en' else "hin_Deva"
        tgt_code = "hin_Deva" if source_lang == 'en' else "eng_Latn"

        try:
            output = self.translator_pipe(
                text_with_glossary, 
                src_lang=src_code, 
                tgt_lang=tgt_code,
                max_length=400
            )
            result = output[0]['translation_text']
            return result
        except Exception as e:
            print(f"Translation Error: {e}")
            return text
