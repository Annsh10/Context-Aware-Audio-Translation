import json
import os
import re

class Glossary:
    def __init__(self, en_hi_path='glossary_en_hi.json', hi_en_path='glossary_hi_en.json'):
        self.en_hi = self._load_json(en_hi_path)
        self.hi_en = self._load_json(hi_en_path)

    def _load_json(self, path):
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}

    def apply_glossary(self, text, source_lang='en'):
        """
        Replaces words in text based on the glossary.
        Simple case-insensitive replacement.
        """
        glossary = self.en_hi if source_lang == 'en' else self.hi_en
        
        # Sort keys by length (descending) to replace longer phrases first
        sorted_keys = sorted(glossary.keys(), key=len, reverse=True)
        
        processed_text = text
        for key in sorted_keys:
            # Use regex for word boundary matching to avoid partial replacements
            # e.g. don't replace 'cat' in 'catastrophe'
            pattern = re.compile(r'\b' + re.escape(key) + r'\b', re.IGNORECASE)
            processed_text = pattern.sub(glossary[key], processed_text)
            
        return processed_text

# Example usage
if __name__ == "__main__":
    g = Glossary()
    print(g.apply_glossary("Hello world, this is an AI computer.", 'en'))
