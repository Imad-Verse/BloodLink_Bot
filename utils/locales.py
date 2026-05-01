import json
import os
from config import DEFAULT_LANG

class LocaleManager:
    def __init__(self, locales_dir="locales"):
        self.locales = {}
        # Resolve path relative to this file's parent directory (project root)
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.locales_dir = os.path.join(base_dir, locales_dir)
        self.load_locales()

    def load_locales(self):
        for filename in os.listdir(self.locales_dir):
            if filename.endswith(".json"):
                lang_code = filename.split(".")[0]
                with open(os.path.join(self.locales_dir, filename), "r", encoding="utf-8") as f:
                    self.locales[lang_code] = json.load(f)

    def get(self, key, lang=DEFAULT_LANG, **kwargs):
        """
        Get a localized string by key and language.
        Falls back to DEFAULT_LANG if lang is not found.
        Support string formatting with kwargs.
        """
        if lang not in self.locales:
            lang = DEFAULT_LANG
        
        text = self.locales.get(lang, {}).get(key, key)
        
        if kwargs:
            try:
                return text.format(**kwargs)
            except KeyError:
                return text
        return text

# Create a global instance
_manager = LocaleManager()

def get_text(key, lang=DEFAULT_LANG, **kwargs):
    return _manager.get(key, lang, **kwargs)
