"""Micro hors ligne (Vosk Android via pyjnius) + confirmation vocale (TTS Android).

Inerte sur PC : AVAILABLE = False. Les classes Java Vosk viennent de l'AAR
déclaré dans buildozer.spec (android.gradle_dependencies).
"""
import json

try:
    from jnius import PythonJavaClass, autoclass, java_method
    from kivy.clock import Clock
    AVAILABLE = True
except ImportError:
    AVAILABLE = False

if AVAILABLE:
    class _Listener(PythonJavaClass):
        """Reçoit les résultats de Vosk (thread Java) et les renvoie au thread Kivy."""
        __javainterfaces__ = ["org/vosk/android/RecognitionListener"]
        __javacontext__ = "app"

        def __init__(self, callback):
            super().__init__()
            self.callback = callback

        def _post(self, text):
            Clock.schedule_once(lambda dt: self.callback(text), 0)

        @java_method("(Ljava/lang/String;)V")
        def onPartialResult(self, hypothesis):
            pass

        @java_method("(Ljava/lang/String;)V")
        def onResult(self, hypothesis):
            text = json.loads(hypothesis).get("text", "")
            if text:
                self._post(text)

        @java_method("(Ljava/lang/String;)V")
        def onFinalResult(self, hypothesis):
            pass

        @java_method("(Ljava/lang/Exception;)V")
        def onError(self, exception):
            self._post(None)

        @java_method("()V")
        def onTimeout(self):
            self._post(None)

    class _TtsInit(PythonJavaClass):
        __javainterfaces__ = ["android/speech/tts/TextToSpeech$OnInitListener"]

        @java_method("(I)V")
        def onInit(self, status):
            global _ready
            if status == 0 and _tts is not None:
                locale = autoclass("java.util.Locale").FRANCE
                _ready = _tts.setLanguage(locale) >= 0


_tts = None
_ready = False
_tts_listener = None


def init_tts() -> None:
    global _tts, _tts_listener
    if not AVAILABLE:
        return
    activity = autoclass("org.kivy.android.PythonActivity").mActivity
    _tts_listener = _TtsInit()
    _tts = autoclass("android.speech.tts.TextToSpeech")(activity, _tts_listener)


def say(text: str) -> None:
    """Parle si une voix française est disponible, sinon reste silencieux."""
    if _tts is not None and _ready:
        try:
            _tts.speak(text, 0, None, "cmdvocal")  # 0 = QUEUE_FLUSH
        except Exception:
            pass


class Voice:
    def __init__(self, model_dir: str):
        self.model = autoclass("org.vosk.Model")(model_dir)  # lent : à appeler hors thread UI
        self.service = None
        self._listener = None

    def listen(self, grammar_json: str, on_text, timeout_ms: int = 8000) -> None:
        """on_text(texte) ou on_text(None) si rien entendu / erreur, côté thread Kivy."""
        self.stop()
        recognizer = autoclass("org.vosk.Recognizer")(self.model, 16000.0, grammar_json)
        self.service = autoclass("org.vosk.android.SpeechService")(recognizer, 16000.0)

        def done(text):
            self.stop()  # ne jamais appeler stop() depuis le thread Java du micro
            on_text(text)

        self._listener = _Listener(done)
        self.service.startListening(self._listener, timeout_ms)

    def stop(self) -> None:
        if self.service is not None:
            try:
                self.service.stop()
                self.service.shutdown()
            except Exception:
                pass
            self.service = None
