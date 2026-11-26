#!/bin/bash
# Arranque de la API (imagen Python 3.12).
# Las librerías ya vienen instaladas en la imagen: si cambias requirements.txt,
# reconstruye con:  docker compose build pypy3 pypy3beta
set -e
cd /home/falcon        # las rutas ssl/ y los .yml son relativas: hay que arrancar desde aquí

# --timeout 120: cada consulta a la AEAT puede tardar hasta 40 s y una petición puede hacer
#   varias (censo + módulos). Con el valor por defecto de gunicorn (30 s) el proceso se
#   reiniciaba a mitad de petición.
# --workers: 1 por defecto, igual que antes. Se puede subir con GUNICORN_WORKERS en el compose.
exec gunicorn main:app \
    --bind 0.0.0.0:8000 \
    --workers "${GUNICORN_WORKERS:-1}" \
    --timeout 120
