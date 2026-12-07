import os
import time
import secrets


def env(nom, defaut=None):
    return os.environ.get(nom, defaut)


def secret_key():
    """Variable SECRET_KEY si fournie, sinon fichier persistant (créé au besoin)."""
    cle = env("SECRET_KEY")
    if cle:
        return cle
    chemin = env("SECRET_KEY_FILE", "/usr/src/app/secrets/secret_key")
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    try:
        # Création atomique : un seul processus gagne, les autres relisent
        fd = os.open(chemin, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    for _ in range(50):  # attend que l'autre processus ait fini d'écrire
        with open(chemin) as f:
            cle = f.read().strip()
        if cle:
            return cle
        time.sleep(0.1)
    raise RuntimeError("Impossible de lire la SECRET_KEY")


SECRET_KEY = secret_key()
DEBUG = False
MODE_DEMO = env("MODE_DEMO", "false") == "true"

URL_ROOT = env("URL_ROOT", "")
URL_GESTION = env("URL_GESTION", "administrateur/")
URL_BUREAU = env("URL_BUREAU", "utilisateur/")
URL_PORTAIL = env("URL_PORTAIL", "")

ALLOWED_HOSTS = [h.strip() for h in env("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]
CSRF_TRUSTED_ORIGINS = [o.strip() for o in env("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": env("DB_NAME", "noethysweb"),
        "USER": env("DB_USER", "noethysweb"),
        "PASSWORD": env("DB_PASSWORD", ""),
        "HOST": env("DB_HOST", "db"),
        "PORT": env("DB_PORT", "5432"),
    }
}

HTTPS = env("HTTPS", "false") == "true"
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
COOKIES_SECURE = env("COOKIES_SECURE", "true" if HTTPS else "false") == "true"
CSRF_COOKIE_SECURE = COOKIES_SECURE
SESSION_COOKIE_SECURE = COOKIES_SECURE
SECURE_SSL_REDIRECT = False
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_AGE = 60 * 60 * 12
SESSION_EXPIRE_AT_BROWSER_CLOSE = True

CRONTAB_PYTHON_EXECUTABLE = "/usr/local/bin/python"
CRONTAB_COMMAND_SUFFIX = "2>&1"
CRONJOBS = [
    ("25 23 * * *", "noethysweb.cron.Vider_rep_temp"),
    ("45 23 * * *", "noethysweb.cron.Traiter_attentes"),
    ("00 03 * * *", "noethysweb.cron.Generer_taches"),
]

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.filebased.FileBasedCache",
        "LOCATION": "/tmp/django_cache",
    }
}
