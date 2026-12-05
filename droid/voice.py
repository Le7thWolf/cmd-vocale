"""Micro hors ligne (Vosk) + confirmation vocale, via le pont Java VoiceBridge.

pyjnius ne retrouve pas les classes de l'application avec son chargeur par défaut.
On récupère donc le chargeur de classes de l'activité, et on appelle UNE méthode
statique Java (VoiceBridge.call) par réflexion, en n'échangeant que du texte.
Inerte sur PC : AVAILABLE = False.
"""
try:
    from jnius import autoclass
    from kivy.clock import Clock
    AVAILABLE = True
except ImportError:
    AVAILABLE = False

_SEP = "\x1f"
_method = None


def _call(*parts) -> str:
    global _method
    if _method is None:
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        cls = activity.getClassLoader().loadClass("org.lixploit.cmdvocal.VoiceBridge")
        for m in cls.getMethods():
            if m.getName() == "call":
                _method = m
                break
        if _method is None:
            raise RuntimeError("VoiceBridge.call introuvable")
    res = _method.invoke(None, [_SEP.join(str(p) for p in parts)])
    res = res if isinstance(res, str) else str(res)
    if res.startswith("error:"):
        raise RuntimeError(res)
    return res


def init_tts() -> None:
    if AVAILABLE:
        _call("initTts")


def say(text: str) -> None:
    """Parle si une voix française est disponible, sinon reste silencieux."""
    if AVAILABLE:
        try:
            _call("say", text)
        except Exception:
            pass


class Voice:
    def __init__(self, model_dir: str):
        _call("load", model_dir)  # lent (quelques secondes)
        self._event = None
        self._on_text = None

    def listen(self, grammar_json: str, on_text, timeout_ms: int = 8000) -> None:
        """on_text(texte) ou on_text(None) si rien entendu / erreur."""
        self.stop()
        self._on_text = on_text
        _call("listen", grammar_json, timeout_ms)
        self._event = Clock.schedule_interval(self._poll, 0.2)

    def _poll(self, dt):
        status = _call("status")
        if status == "listening":
            return
        text = _call("result") if status == "result" else None
        self.stop()
        if self._on_text:
            self._on_text(text or None)

    def stop(self) -> None:
        if self._event is not None:
            self._event.cancel()
            self._event = None
        try:
            _call("stop")
        except Exception:
            pass
