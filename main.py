"""CMD Vocal — V0.1 : commande tapée -> vrai appel. Le micro (Vosk) arrive à l'étape suivante."""
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput

from core.contacts import resolve
from core.parser import parse
from droid import caller

DEMO_CONTACTS = {"Maman": "060000001", "Jean Mbemba": "060000002"}


class Root(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=24, spacing=16, **kwargs)
        self.out = Label(text="Écris par exemple : appelle Maman", halign="center")
        self.out.bind(size=lambda w, s: setattr(w, "text_size", (w.width, None)))
        self.field = TextInput(hint_text="appelle …", multiline=False,
                               size_hint_y=None, height=110)
        self.field.bind(on_text_validate=self.submit)
        self.btn = Button(text="Appeler", size_hint_y=None, height=130)
        self.btn.bind(on_release=self.submit)
        for w in (self.out, self.field, self.btn):
            self.add_widget(w)

    def submit(self, *_):
        cmd = parse(self.field.text)
        if not cmd:
            self.out.text = "Je n'ai pas compris. Essaie : appelle Maman"
            return
        contacts = caller.get_contacts()
        if not contacts and not caller.IS_ANDROID:
            contacts = DEMO_CONTACTS
        if not contacts:
            self.out.text = "Aucun contact lisible. Autorise l'accès aux contacts."
            return
        res = resolve(cmd.target, contacts)
        if res.status == "none":
            self.out.text = f"Aucun contact ne ressemble à « {cmd.target} »."
        elif res.status == "ambiguous":
            self.out.text = "Lequel ? " + " ou ".join(m.name for m in res.matches)
        else:
            m = res.matches[0]
            self.out.text = f"J'appelle {m.name}…"
            if caller.call(m.number) == "dial":
                self.out.text += "\n(Autorise « Téléphone » pour appeler directement.)"


class CmdVocalApp(App):
    title = "CMD Vocal"

    def build(self):
        return Root()

    def on_start(self):
        caller.ask_permissions()


if __name__ == "__main__":
    CmdVocalApp().run()
