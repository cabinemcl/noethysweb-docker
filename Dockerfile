FROM python:3.12-bookworm

ENV PYTHONUNBUFFERED=1
ENV DJANGO_SETTINGS_MODULE=noethysweb.settings_docker

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        cron supervisor nginx libgl1 libglib2.0-0 \
        curl ca-certificates gnupg && \
    curl -fsSL https://www.postgresql.org/media/keys/ACCC4CF8.asc \
        | gpg --dearmor -o /usr/share/keyrings/postgresql.gpg && \
    echo "deb [signed-by=/usr/share/keyrings/postgresql.gpg] https://apt.postgresql.org/pub/repos/apt bookworm-pgdg main" \
        > /etc/apt/sources.list.d/pgdg.list && \
    apt-get update && \
    apt-get install -y --no-install-recommends postgresql-client-16 && \
    rm -f /etc/nginx/sites-enabled/default && \
    rm -rf /var/lib/apt/lists/*
WORKDIR /usr/src/app

# Télécharge Noethysweb à la version demandée (remplace COPY . .)
ARG NOETHYS_VERSION
RUN test -n "$NOETHYS_VERSION" && \
    curl -fsSL "https://github.com/Noethys/Noethysweb/archive/refs/tags/${NOETHYS_VERSION}.tar.gz" \
    | tar xz --strip-components=1
    
COPY requirements.txt /tmp/requirements-local.txt
# Django 4.2 : django-cryptography ne fonctionne pas avec Django 5
RUN pip install --no-cache-dir "Django>=4.2.8,<5.0" \
    -r requirements.txt -r /tmp/requirements-local.txt \
    gunicorn psycopg2-binary six

RUN cat <<'CONF' > /etc/supervisor/conf.d/supervisord.conf
[supervisord]
nodaemon=true
logfile=/dev/null
logfile_maxbytes=0

[program:cron]
command=/usr/sbin/cron -f
autostart=true
autorestart=true
stdout_logfile=/dev/fd/1
stdout_logfile_maxbytes=0
stderr_logfile=/dev/fd/2
stderr_logfile_maxbytes=0

[program:app]
command=gunicorn noethysweb.wsgi --bind 127.0.0.1:8000 --workers 3 --timeout 120 --limit-request-line 0
directory=/usr/src/app/noethysweb
autostart=true
autorestart=true
stdout_logfile=/dev/fd/1
stdout_logfile_maxbytes=0
stderr_logfile=/dev/fd/2
stderr_logfile_maxbytes=0

[program:nginx]
command=nginx -g "daemon off;"
autostart=true
autorestart=true
stdout_logfile=/dev/fd/1
stdout_logfile_maxbytes=0
stderr_logfile=/dev/fd/2
stderr_logfile_maxbytes=0
CONF

WORKDIR /usr/src/app/noethysweb

COPY docker/settings_production.py ./noethysweb/settings_production.py
COPY docker/settings_docker.py ./noethysweb/settings_docker.py
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY docker/entrypoint.sh /entrypoint.sh
COPY docker/setup_initial.py ./noethysweb/setup_initial.py
RUN sed -i 's/\r$//' /entrypoint.sh ./manage.py && chmod +x ./manage.py /entrypoint.sh

VOLUME ["/usr/src/app/noethysweb/media"]
EXPOSE 80

CMD ["/entrypoint.sh"]
