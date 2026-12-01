[app]
title = CMD Vocal
package.name = cmdvocal
package.domain = org.lixploit
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
source.exclude_dirs = tests,scripts,models,bin,.buildozer,.github,.git
version = 0.1.0
requirements = python3,kivy==2.3.0,pyjnius,android
orientation = portrait
fullscreen = 0
android.permissions = READ_CONTACTS,CALL_PHONE,RECORD_AUDIO
android.minapi = 29
android.api = 33
android.ndk = 25b
android.archs = armeabi-v7a, arm64-v8a
android.accept_sdk_license = True
android.allow_backup = False

[buildozer]
log_level = 2
warn_on_root = 1
