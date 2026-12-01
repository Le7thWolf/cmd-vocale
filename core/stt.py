"""Reconnaissance vocale hors ligne (Vosk).

Le micro est volontairement séparé : transcribe() accepte n'importe quelle source
de morceaux audio (bytes PCM 16 bits, mono, 16 kHz). Sur PC on branche le micro
du PC (audio_pc.py) ; sur Android on branchera AudioRecord, sans toucher à ce fichier.
"""
import json
from typing import Iterable, List, Optional

SAMPLE_RATE = 16000
_BASE_WORDS = ["appelle", "appeler", "téléphone", "téléphoner", "contacte",
               "à", "au", "le", "la", "mon", "ma", "[unk]"]


def load_model(path: str):
    from vosk import Model  # import tardif : le reste du projet marche sans Vosk
    return Model(path)


def build_grammar(contact_names: List[str]) -> str:
    """Restreint le vocabulaire écouté : gain de précision important pour peu d'effort.
    Attention : un mot absent du dictionnaire du modèle est ignoré par Vosk."""
    words = set(_BASE_WORDS)
    for name in contact_names:
        words.update(name.lower().split())
    return json.dumps(sorted(words), ensure_ascii=False)


def transcribe(chunks: Iterable[bytes], model, grammar: Optional[str] = None,
               rate: int = SAMPLE_RATE) -> str:
    """Retourne le premier énoncé complet entendu (ou '' si rien)."""
    from vosk import KaldiRecognizer
    rec = KaldiRecognizer(model, rate, grammar) if grammar else KaldiRecognizer(model, rate)
    for chunk in chunks:
        if rec.AcceptWaveform(chunk):
            text = json.loads(rec.Result()).get("text", "")
            if text:
                return text
    return json.loads(rec.FinalResult()).get("text", "")
