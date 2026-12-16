# Shipit OS generated buildozer.spec
# Edit title / package.name / requirements as needed, then re-run shipit.

[app]

title = Phone Hub
package.name = phonehub
package.domain = org.moonsz
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf,txt,json,html,js,css,mp3,wav,ogg,gif,xml
source.exclude_exts = spec,pyc,pyo
source.exclude_dirs = tests, bin, venv, .venv, .git, .github, dist, build, __pycache__
version = 0.1.0

# Убрали фиксацию python3 — Buildozer сам подберёт версию под hostpython3
requirements = python3,kivy==2.3.0,plyer

orientation = portrait
fullscreen = 0

#------------------------------------------------------------------------------
# Android specific
#------------------------------------------------------------------------------

android.api = 33
android.minapi = 24
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a, armeabi-v7a
android.logcat_filters = *:S python:D

android.build_tools_version = 34.0.0

android.permissions = CAMERA,INTERNET,VIBRATE,POST_NOTIFICATIONS,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE

#------------------------------------------------------------------------------
# Buildozer settings
#------------------------------------------------------------------------------

[buildozer]

log_level = 2
warn_on_root = 0
