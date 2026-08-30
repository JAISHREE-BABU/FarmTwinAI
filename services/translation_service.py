"""Regional-language translation service (English / Tamil / Hindi).

Strategy (free-only, always works offline):
  1. Look up the exact phrase in a curated PHRASE_BANK (covers every
     template string this app generates - recommendations, alerts, UI
     labels). This is instant, free, and 100% reliable for our content.
  2. For farmer-typed free text (chat questions) or any phrase not in the
     bank, best-effort call a free public LibreTranslate instance
     (https://libretranslate.com - has a free community endpoint with no
     key for low volume). If that call fails/times out, fall back to
     returning the original English text unchanged with a note.
The English original is always kept available alongside the translation.
"""
from __future__ import annotations

import requests

import config

LIBRETRANSLATE_URL = "https://libretranslate.com/translate"

LANG_CODE = {"en": "en", "ta": "ta", "hi": "hi"}

# Curated phrase bank: English source -> {lang: translation}
PHRASE_BANK: dict[str, dict[str, str]] = {
    "Consider irrigation tomorrow morning.": {
        "ta": "நாளை காலை பாசனம் செய்ய பரிந்துரைக்கப்படுகிறது.",
        "hi": "कल सुबह सिंचाई करने पर विचार करें।",
    },
    "Consider irrigation soon.": {
        "ta": "விரைவில் பாசனம் செய்ய பரிந்துரைக்கப்படுகிறது.",
        "hi": "जल्द ही सिंचाई करने पर विचार करें।",
    },
    "Monitor soil moisture; irrigate if no rain within 2-3 days.": {
        "ta": "மண் ஈரப்பதத்தை கண்காணிக்கவும்; 2-3 நாட்களுக்குள் மழை இல்லையெனில் பாசனம் செய்யவும்.",
        "hi": "मिट्टी की नमी की निगरानी करें; 2-3 दिनों में बारिश न हो तो सिंचाई करें।",
    },
    "Estimated soil moisture is decreasing and rainfall probability is low.": {
        "ta": "மதிப்பிடப்பட்ட மண் ஈரப்பதம் குறைந்து வருகிறது, மழை பெய்யும் வாய்ப்பும் குறைவு.",
        "hi": "अनुमानित मिट्टी की नमी घट रही है और वर्षा की संभावना कम है।",
    },
    "Estimated soil moisture is declining and rainfall probability is low.": {
        "ta": "மதிப்பிடப்பட்ட மண் ஈரப்பதம் குறைந்து வருகிறது, மழை பெய்யும் வாய்ப்பும் குறைவு.",
        "hi": "अनुमानित मिट्टी की नमी घट रही है और वर्षा की संभावना कम है।",
    },
    "Estimated soil moisture is moderate and trending down.": {
        "ta": "மதிப்பிடப்பட்ட மண் ஈரப்பதம் நடுத்தரமாக உள்ளது, மேலும் குறைந்து வருகிறது.",
        "hi": "अनुमानित मिट्टी की नमी मध्यम है और घट रही है।",
    },
    "Possible future water stress": {"ta": "எதிர்கால நீர் அழுத்த சாத்தியம்", "hi": "संभावित भविष्य का जल तनाव"},
    "Avoid unnecessary irrigation while staying ahead of moisture stress": {
        "ta": "தேவையற்ற பாசனத்தைத் தவிர்த்து, ஈரப்பத அழுத்தத்தை முன்கூட்டியே கையாளுங்கள்",
        "hi": "अनावश्यक सिंचाई से बचें और नमी के तनाव से आगे रहें",
    },
    "Water stress": {"ta": "நீர் அழுத்தம்", "hi": "जल तनाव"},
    "Reduce water stress": {"ta": "நீர் அழுத்தத்தை குறைத்தல்", "hi": "जल तनाव कम करें"},
    "Weather forecast": {"ta": "வானிலை முன்னறிவிப்பு", "hi": "मौसम पूर्वानुमान"},
    "Crop stage": {"ta": "பயிர் நிலை", "hi": "फसल चरण"},
    "Estimated soil moisture": {"ta": "மதிப்பிடப்பட்ட மண் ஈரப்பதம்", "hi": "अनुमानित मिट्टी की नमी"},
    "high": {"ta": "அதிகம்", "hi": "उच्च"},
    "medium": {"ta": "நடுத்தரம்", "hi": "मध्यम"},
    "low": {"ta": "குறைவு", "hi": "निम्न"},
    "Live data unavailable. Showing demo data.": {
        "ta": "நேரடி தரவு கிடைக்கவில்லை. டெமோ தரவு காட்டப்படுகிறது.",
        "hi": "लाइव डेटा उपलब्ध नहीं है। डेमो डेटा दिखाया जा रहा है।",
    },
    "Heavy rainfall expected.": {"ta": "கனமழை எதிர்பார்க்கப்படுகிறது.", "hi": "भारी वर्षा की संभावना है।"},
    "Crop growth appears below expected level.": {
        "ta": "பயிர் வளர்ச்சி எதிர்பார்த்த அளவை விட குறைவாக உள்ளது.",
        "hi": "फसल की वृद्धि अपेक्षित स्तर से कम प्रतीत होती है।",
    },
    "Pest risk is increasing.": {"ta": "பூச்சி தாக்குதல் ஆபத்து அதிகரித்து வருகிறது.", "hi": "कीट जोखिम बढ़ रहा है।"},
    "Market price has increased.": {"ta": "சந்தை விலை உயர்ந்துள்ளது.", "hi": "बाजार मूल्य बढ़ गया है।"},
}


def translate(text: str, lang: str) -> str:
    """Translate `text` into `lang` ('en' | 'ta' | 'hi'). Returns the
    original text unchanged for 'en' or on any failure."""
    if lang == "en" or not text:
        return text

    bank_entry = PHRASE_BANK.get(text)
    if bank_entry and lang in bank_entry:
        return bank_entry[lang]

    return _live_translate(text, lang)


def _live_translate(text: str, lang: str) -> str:
    try:
        resp = requests.post(
            LIBRETRANSLATE_URL,
            json={"q": text, "source": "en", "target": LANG_CODE.get(lang, "en"), "format": "text"},
            timeout=5,
        )
        resp.raise_for_status()
        translated = resp.json().get("translatedText", "").strip()
        return translated or text
    except Exception:
        # Free public endpoint unreachable/rate-limited -> keep English.
        return text


def translate_dict(fields: dict, lang: str) -> dict:
    """Translate every string value of a flat dict, keeping keys as-is."""
    return {k: (translate(v, lang) if isinstance(v, str) else v) for k, v in fields.items()}
