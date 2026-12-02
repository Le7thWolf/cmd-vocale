[app]
title = CMD Vocal
package.name = cmdvocal
package.domain = org.lixploit
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
source.include_patterns = model/*
source.exclude_dirs = tests,scripts,models,bin,.buildozer,.github,.git
version = 0.2.1
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0,pyjnius,android
orientation = portrait
fullscreen = 0
android.permissions = READ_CONTACTS,CALL_PHONE,RECORD_AUDIO
android.minapi = 29
android.api = 33
android.ndk = 25b
android.archs = armeabi-v7a
android.accept_sdk_license = True
android.allow_backup = False
android.add_src = java
android.gradle_dependencies = com.alphacephei:vosk-android:0.3.47,net.java.dev.jna:jna:5.13.0@aar
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
