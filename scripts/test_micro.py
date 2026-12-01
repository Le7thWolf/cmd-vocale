"""Test de bout en bout sur PC.

  python -m scripts.test_micro --texte "appelle maman"     # sans micro ni modèle
  python -m scripts.test_micro --modele models/vosk-model-small-fr-0.22   # avec micro
"""
import argparse

from core.contacts import resolve
from core.parser import parse

# Remplace par quelques-uns de tes vrais contacts pour tester.
CONTACTS = {
    "Maman": "060000001",
    "Jean Mbemba": "060000002",
    "Hélène Okemba": "060000003",
    "Marie Dupont": "060000004",
    "Marie Curie": "060000005",
}


def handle(text: str) -> None:
    print(f"Entendu : « {text} »")
    cmd = parse(text)
    if not cmd:
        print("→ Pas une demande d'appel.")
        return
    res = resolve(cmd.target, CONTACTS)
    if res.status == "ok":
        m = res.matches[0]
        print(f"→ J'appelle {m.name} ({m.number})  [score {m.score:.2f}]")
    elif res.status == "ambiguous":
        print("→ Lequel ? " + " ou ".join(m.name for m in res.matches))
    else:
        print(f"→ Aucun contact ne ressemble à « {cmd.target} ».")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--texte")
    ap.add_argument("--modele")
    a = ap.parse_args()
    if a.texte:
        handle(a.texte)
    elif a.modele:
        from core.audio_pc import mic_chunks
        from core.stt import build_grammar, load_model, transcribe
        model = load_model(a.modele)
        print("Parle maintenant (8 s max)…")
        handle(transcribe(mic_chunks(), model, build_grammar(list(CONTACTS))))
    else:
        ap.error("Utilise --texte ou --modele")
