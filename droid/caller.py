"""Pont Android : permissions, lecture des contacts, appel réel.

Le dossier s'appelle « droid » et non « android » : python-for-android fournit déjà
un module nommé « android », un dossier du même nom le masquerait.
Sur PC, tout est inerte (IS_ANDROID = False) et le reste du projet reste testable.
"""
import re

try:
    from jnius import autoclass
    from android.permissions import Permission, request_permissions
    IS_ANDROID = True
except ImportError:
    IS_ANDROID = False


def ask_permissions(callback=None) -> None:
    if IS_ANDROID:
        request_permissions(
            [Permission.READ_CONTACTS, Permission.CALL_PHONE, Permission.RECORD_AUDIO],
            callback,
        )


def _activity():
    return autoclass("org.kivy.android.PythonActivity").mActivity


def get_contacts() -> dict:
    """{"Marie Dupont": "+242 06 ...", ...} — vide si permission refusée ou hors Android."""
    if not IS_ANDROID:
        return {}
    contacts = {}
    try:
        uri = autoclass("android.provider.ContactsContract$CommonDataKinds$Phone").CONTENT_URI
        cursor = _activity().getContentResolver().query(uri, None, None, None, None)
    except Exception:
        return contacts
    if cursor is None:
        return contacts
    try:
        i_name = cursor.getColumnIndex("display_name")
        i_num = cursor.getColumnIndex("data1")
        while cursor.moveToNext():
            name, number = cursor.getString(i_name), cursor.getString(i_num)
            if name and number:
                contacts.setdefault(name, number)
    finally:
        cursor.close()
    return contacts


def call(number: str) -> str:
    """Lance l'appel. Retourne 'call', 'dial' (composeur ouvert, permission refusée) ou 'sim'."""
    clean = re.sub(r"[^\d+]", "", number)
    if not IS_ANDROID:
        print(f"[simulation] appel vers {clean}")
        return "sim"
    Intent = autoclass("android.content.Intent")
    Uri = autoclass("android.net.Uri")
    uri = Uri.parse("tel:" + clean)
    try:
        _activity().startActivity(Intent(Intent.ACTION_CALL, uri))
        return "call"
    except Exception:  # SecurityException si CALL_PHONE refusée
        _activity().startActivity(Intent(Intent.ACTION_DIAL, uri))
        return "dial"
