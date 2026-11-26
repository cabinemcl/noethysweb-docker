#!/bin/bash
set -e

cd /usr/src/app/noethysweb

# Clé GPG persistée dans le volume gpg_data
export GNUPGHOME="${GNUPGHOME:-/var/lib/noethys-gpg}"
export DBBACKUP_GPG_RECIPIENT="${DBBACKUP_GPG_RECIPIENT:-sauvegarde@noethys.local}"

mkdir -p "$GNUPGHOME"
chmod 700 "$GNUPGHOME"

if gpg --batch --list-secret-keys "$DBBACKUP_GPG_RECIPIENT" >/dev/null 2>&1; then
    echo "Clé GPG existante trouvée."
elif gpg --batch --list-keys "$DBBACKUP_GPG_RECIPIENT" >/dev/null 2>&1; then
    echo "Erreur : clé publique trouvée, mais clé privée absente." >&2
    exit 1
else
    echo "Génération de la clé GPG pour $DBBACKUP_GPG_RECIPIENT"
    gpg --batch --pinentry-mode loopback --passphrase '' \
        --quick-generate-key \
        "Noethys Backup <$DBBACKUP_GPG_RECIPIENT>" \
        rsa3072 encrypt 0
fi

# Rend les variables disponibles pour cron
printenv | grep -E '^(SECRET_KEY|DB_|DBBACKUP_|GNUPGHOME|ALLOWED_HOSTS|URL_|HTTPS|CSRF_|MODE_DEMO|DJANGO_)' > /etc/environment || true

# Attend que PostgreSQL soit prêt
until python - <<'PY'
import os, sys, psycopg2
try:
    psycopg2.connect(
        host=os.environ.get("DB_HOST", "db"),
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ.get("DB_NAME", "noethysweb"),
        user=os.environ.get("DB_USER", "noethysweb"),
        password=os.environ.get("DB_PASSWORD", ""),
    ).close()
except Exception as e:
    print("Base non prête :", e)
    sys.exit(1)
PY
do sleep 2; done

./manage.py migrate --noinput
./manage.py shell -c "from django.apps import apps; from django.contrib.auth.management import create_permissions; [create_permissions(app, verbosity=0) for app in apps.get_app_configs()]"
./manage.py update_permissions
./manage.py collectstatic --noinput

# Installe les tâches définies dans CRONJOBS
./manage.py crontab add

exec /usr/bin/supervisord -c /etc/supervisor/conf.d/supervisord.conf