import unittest
from core.parser import parse
from core.contacts import resolve

CONTACTS = {
    "Marie Dupont": "060000001",
    "Marie Curie": "060000002",
    "Jean Mbemba": "060000003",
    "Hélène Okemba": "060000004",
    "Maman": "060000005",
}


class TestParser(unittest.TestCase):
    def test_variantes(self):
        for phrase, cible in [
            ("Appelle Jean", "jean"),
            ("appelle à Hélène", "helene"),
            ("Peux-tu téléphoner à Maman", "maman"),
            ("passe un coup de fil à mon frère", "frere"),
            ("Call Jean Mbemba!", "jean mbemba"),
        ]:
            with self.subTest(phrase=phrase):
                self.assertEqual(parse(phrase).target, cible)

    def test_hors_sujet(self):
        self.assertIsNone(parse("quelle heure est-il"))


class TestContacts(unittest.TestCase):
    def test_exact_et_partiel(self):
        self.assertEqual(resolve("jean", CONTACTS).matches[0].name, "Jean Mbemba")

    def test_accents_et_erreur_stt(self):
        self.assertEqual(resolve("helene", CONTACTS).matches[0].name, "Hélène Okemba")
        self.assertEqual(resolve("jeanne", CONTACTS).status, "ok")

    def test_ambigu(self):
        r = resolve("marie", CONTACTS)
        self.assertEqual(r.status, "ambiguous")
        self.assertEqual(len(r.matches), 2)

    def test_inconnu(self):
        self.assertEqual(resolve("zacharie", CONTACTS).status, "none")


if __name__ == "__main__":
    unittest.main()
