"""Comprend une phrase transcrite et en extrait l'action + le nom du contact."""
import re
import unicodedata
from dataclasses import dataclass
from typing import Optional

_VERBS = (
    r"appelle|appeler|appel|telephone|telephoner|contacte|contacter|"
    r"joins|joindre|call|passe un coup de fil|donne un coup de fil"
)
_FILLERS = r"(?:\s+(?:a|au|aux|le|la|les|l|mon|ma|ton|ta|moi))*"
_PATTERN = re.compile(rf"\b(?:{_VERBS})\b{_FILLERS}\s+(?P<name>.+)$")


@dataclass
class Command:
    action: str  # "call" pour la V1
    target: str  # nom (normalisé) du contact visé


def normalize(text: str) -> str:
    """minuscules, sans accents ni ponctuation : « Hélène ! » -> « helene »."""
    text = unicodedata.normalize("NFD", text.lower())
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = re.sub(r"[^a-z0-9\s]", " ", text)  # apostrophes incluses
    return re.sub(r"\s+", " ", text).strip()


def parse(text: str) -> Optional[Command]:
    """Retourne une Command, ou None si la phrase n'est pas une demande d'appel."""
    match = _PATTERN.search(normalize(text))
    if not match:
        return None
    return Command(action="call", target=match.group("name").strip())
