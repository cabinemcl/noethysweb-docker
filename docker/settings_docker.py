# Compatibilité : django-upload-form utilise des fonctions supprimées de Django 4
import os

import django.utils.translation as _translation
_translation.ugettext = _translation.gettext
_translation.ugettext_lazy = _translation.gettext_lazy
_translation.ungettext = _translation.ngettext
_translation.ungettext_lazy = _translation.ngettext_lazy

import django.conf.urls as _urls
from django.urls import re_path as _re_path
if not hasattr(_urls, "url"):
    _urls.url = _re_path

from noethysweb.settings import *

INSTALLED_APPS = [app for app in INSTALLED_APPS if app != "debug_toolbar"]
MIDDLEWARE = [m for m in MIDDLEWARE if not m.startswith("debug_toolbar")]
MIDDLEWARE = list(MIDDLEWARE) + ["noethysweb.setup_initial.FirstRunSetupMiddleware"]

# Sauvegardes chiffrées
DBBACKUP_GPG_RECIPIENT = os.environ.get(
    "DBBACKUP_GPG_RECIPIENT", "sauvegarde@noethys.local"
)
DBBACKUP_GPG_ALWAYS_TRUST = True
DBBACKUP_CLEANUP_KEEP = 14

STORAGES = dict(STORAGES)
STORAGES["dbbackup"] = {
    "BACKEND": "django.core.files.storage.FileSystemStorage",
    "OPTIONS": {"location": "/backups"},
}