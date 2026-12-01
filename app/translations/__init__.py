from app.translations.en import MESSAGES as EN_MESSAGES
from app.translations.ur import MESSAGES as UR_MESSAGES

TRANSLATIONS = {
    'en': EN_MESSAGES,
    'ur': UR_MESSAGES
}


def get_text(key: str, lang: str = 'en', default: str = None) -> str:
    """Retrieve translated text for a key in the given language.
    Falls back to English if the key is missing in the target language.
    """
    lang = lang.lower() if lang else 'en'
    if lang not in TRANSLATIONS:
        lang = 'en'
    
    val = TRANSLATIONS[lang].get(key)
    if val is not None:
        return val
    
    # Fallback to English
    val = TRANSLATIONS['en'].get(key)
    if val is not None:
        return val
    
    return default if default is not None else key
