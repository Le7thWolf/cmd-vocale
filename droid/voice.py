"""Micro hors ligne (Vosk) + confirmation vocale, via le pont Java VoiceBridge.

pyjnius ne retrouve pas les classes de l'application par leur nom. On procède donc ainsi :
1. on demande à l'activité son chargeur de classes et on force le chargement de
   VoiceBridge (qui démarre alors un thread Java) ;
2. ensuite Python et Java échangent uniquement par les propriétés système Java
   (java.lang.System), une classe que pyjnius trouve toujours.
Inerte sur PC : AVAILABLE = False.
"""
try:
    from jnius import autoclass
    from kivy.clock import Clock
    AVAILABLE = True
except ImportError:
    AVAILABLE = False

_CLASS = "org.lixploit.cmdvocal.VoiceBridge"
_SEP = "\x1f"
_seq = 0
_started = False
_invoker = None


def _system():
    return autoclass("java.lang.System")


def _invoke_start(cls):
    """Dernier recours : appeler VoiceBridge.start par réflexion (Method.invoke)."""
    global _invoker
    from jnius import JavaMethod, cast
    from jnius.reflect import Method as _Method
    if _invoker is None:
        class _InvokableMethod(_Method):
            __javaclass__ = "java/lang/reflect/Method"
            invoke = JavaMethod("(Ljava/lang/Object;[Ljava/lang/Object;)Ljava/lang/Object;")
        _invoker = _InvokableMethod
    for m in cls.getMethods():
        if m.getName() == "start":
            cast(_invoker, m).invoke(None, [""])
            return
    raise RuntimeError("méthode start introuvable")


def start() -> None:
    global _started
    if _started:
        return
    system = _system()
    try:
        activity = autoclass("org.kivy.android.PythonActivity").mActivity
        loader = activity.getClassLoader()
        cls = loader.loadClass(_CLASS)
    except Exception as e:
        raise RuntimeError(f"chargeur de classes : {str(e)[:100]}")
    attempts = (
        ("forName", lambda: autoclass("java.lang.Class").forName(_CLASS, True, loader)),
        ("newInstance", lambda: cls.newInstance()),  # peut lever une erreur de conversion : sans importance
        ("invoke", lambda: _invoke_start(cls)),
    )
    errors = []
    for name, attempt in attempts:
        try:
            attempt()
        except Exception as e:
            errors.append(f"{name}: {str(e)[:70]}")
        if system.getProperty("cmdvocal.alive") == "1":
            _started = True
            return
    raise RuntimeError("pont Java non démarré — " + " | ".join(errors))


def _send(*parts) -> int:
    global _seq
    _seq += 1
    _system().setProperty(f"cmdvocal.cmd.{_seq}", _SEP.join(str(p) for p in parts))
    return _seq


def _reply(seq):
    """None tant que Java n'a pas traité la commande, sinon sa réponse."""
    res = _system().getProperty(f"cmdvocal.res.{seq}")
    return None if res is None else str(res)


def say(text: str) -> None:
    """Parle si une voix française est disponible, sinon reste silencieux."""
    if AVAILABLE and _started:
        try:
            _send("say", text)
        except Exception:
            pass


class Voice:
    def __init__(self, model_dir: str):
        start()
        _send("initTts")
        self._load_seq = _send("load", model_dir)  # asynchrone : voir ready()
        self._listen_seq = None
        self._event = None
        self._on_text = None
        self.error = ""

    def ready(self):
        """None = chargement en cours ; True = prêt ; lève RuntimeError si échec."""
        res = _reply(self._load_seq)
        if res is None:
            return None
        if res.startswith("error:"):
            raise RuntimeError(res[6:])
        return True

    def listen(self, grammar_json: str, on_text, timeout_ms: int = 8000) -> None:
        """on_text(texte) ou on_text(None) si rien entendu / erreur (voir self.error)."""
        self.stop()
        self._on_text = on_text
        self.error = ""
        self._listen_seq = _send("listen", grammar_json, timeout_ms)
        self._event = Clock.schedule_interval(self._poll, 0.2)

    def _poll(self, dt):
        if _reply(self._listen_seq) is None:  # Java n'a pas encore démarré l'écoute
            return
        system = _system()
        status = system.getProperty("cmdvocal.status")
        if status == "listening":
            return
        result = system.getProperty("cmdvocal.result") or ""
        if status == "error":
            self.error = result
        self.stop()
        if self._on_text:
            self._on_text(result if status == "result" and result else None)

    def stop(self) -> None:
        if self._event is not None:
            self._event.cancel()
            self._event = None
        if AVAILABLE and _started:
            try:
                _send("stop")
            except Exception:
                pass
