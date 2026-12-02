"""Micro hors ligne (Vosk) + confirmation vocale, via le pont Java VoiceBridge.

Python n'appelle que des méthodes Java et lit des champs : aucun proxy pyjnius.
Inerte sur PC : AVAILABLE = False.
"""
try:
    from jnius import autoclass
    from kivy.clock import Clock
    AVAILABLE = True
except ImportError:
    AVAILABLE = False

_bridge = None


def _get():
    global _bridge
    if _bridge is None:
        _bridge = autoclass("org.lixploit.cmdvocal.VoiceBridge")()
    return _bridge


def init_tts() -> None:
    if AVAILABLE:
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        _get().initTts(activity)


def say(text: str) -> None:
    """Parle si une voix française est disponible, sinon reste silencieux."""
    if AVAILABLE:
        try:
            _get().say(text)
        except Exception:
            pass


class Voice:
    def __init__(self, model_dir: str):
        self.bridge = _get()
        self.bridge.load(model_dir)  # lent (quelques secondes)
        self._event = None
        self._on_text = None

    def listen(self, grammar_json: str, on_text, timeout_ms: int = 8000) -> None:
        """on_text(texte) ou on_text(None) si rien entendu / erreur."""
        self.stop()
        self._on_text = on_text
        self.bridge.listen(grammar_json, timeout_ms)
        self._event = Clock.schedule_interval(self._poll, 0.2)

    def _poll(self, dt):
        status = self.bridge.status
        if status == "listening":
            return
        text = self.bridge.lastResult if status == "result" else None
        self.stop()
        if self._on_text:
            self._on_text(text)

    def stop(self) -> None:
        if self._event is not None:
            self._event.cancel()
            self._event = None
        try:
            self.bridge.stop()
        except Exception:
            pass
