"""CMD Vocal — V0.2 : commande vocale hors ligne (ou tapée) -> confirmation parlée -> appel."""
import os

from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput

from core.contacts import resolve
from core.parser import parse
from core.stt import build_grammar
from droid import caller, voice

DEMO_CONTACTS = {"Maman": "060000001", "Jean Mbemba": "060000002"}
MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model")


class Root(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=24, spacing=16, **kwargs)
        self.voice = None
        self.voice_ready = False
        self.out = Label(text="Écris ou dis : appelle Maman", halign="center")
        self.out.bind(size=lambda w, s: setattr(w, "text_size", (w.width, None)))
        self.field = TextInput(hint_text="appelle …", multiline=False,
                               size_hint_y=None, height=110)
        self.field.bind(on_text_validate=lambda *_: self.process(self.field.text))
        self.btn = Button(text="Appeler", size_hint_y=None, height=120)
        self.btn.bind(on_release=lambda *_: self.process(self.field.text))
        self.talk = Button(text="PARLER", size_hint_y=None, height=220, font_size=48)
        self.talk.bind(on_release=self.listen)
        for w in (self.out, self.field, self.btn, self.talk):
            self.add_widget(w)
        if voice.AVAILABLE:
            self.out.text = "Chargement du modèle vocal…"
            # Java depuis le thread principal uniquement (pyjnius échoue dans un thread Python)
            Clock.schedule_once(self._load_voice, 0.6)

    def _load_voice(self, dt):
        try:
            self.voice = voice.Voice(MODEL_DIR)
        except Exception as e:
            self.out.text = f"Micro indisponible : {e}"
            return
        Clock.schedule_interval(self._check_ready, 0.5)  # le modèle se charge en tâche de fond

    def _check_ready(self, dt):
        try:
            ready = self.voice.ready()
        except Exception as e:
            self.voice = None
            self.out.text = f"Micro indisponible : {e}"
            return False
        if ready:
            self.voice_ready = True
            self.out.text = "Prêt. Touche PARLER et dis : appelle Maman"
            return False  # arrête la vérification

    def _contacts(self):
        contacts = caller.get_contacts()
        if not contacts and not caller.IS_ANDROID:
            contacts = DEMO_CONTACTS
        return contacts

    def listen(self, *_):
        if not (self.voice and self.voice_ready):
            self.out.text = "Le micro n'est pas prêt (modèle en chargement ou absent)."
            return
        contacts = self._contacts()
        self.out.text = "J'écoute…"
        try:
            self.voice.listen(build_grammar(list(contacts)), self.on_heard)
        except Exception as e:
            self.out.text = f"Erreur micro : {e}"

    def on_heard(self, text):
        if not text:
            err = self.voice.error if self.voice else ""
            self.out.text = f"Erreur micro : {err}" if err else "Je n'ai rien entendu. Touche PARLER."
            return
        self.field.text = text
        self.process(text, spoken=True)

    def process(self, text, spoken=False):
        cmd = parse(text)
        if not cmd:
            self.out.text = f"Je n'ai pas compris : « {text} »"
            return
        contacts = self._contacts()
        if not contacts:
            self.out.text = "Aucun contact lisible. Autorise l'accès aux contacts."
            return
        res = resolve(cmd.target, contacts)
        if res.status == "none":
            self.out.text = f"Aucun contact ne ressemble à « {cmd.target} »."
        elif res.status == "ambiguous":
            self.out.text = "Lequel ? " + " ou ".join(m.name for m in res.matches)
            if spoken:
                voice.say(self.out.text)
        else:
            m = res.matches[0]
            self.out.text = f"J'appelle {m.name}…"
            if spoken:
                voice.say(f"J'appelle {m.name}")
            Clock.schedule_once(lambda dt: self._dial(m.number), 1.8 if spoken else 0)

    def _dial(self, number):
        if caller.call(number) == "dial":
            self.out.text += "\n(Autorise « Téléphone » pour appeler directement.)"


class CmdVocalApp(App):
    title = "CMD Vocal"

    def build(self):
        return Root()

    def on_start(self):
        caller.ask_permissions()


if __name__ == "__main__":
    CmdVocalApp().run()
