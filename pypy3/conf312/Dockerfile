# API GDC sobre Python 3.12 y Debian 13 "trixie". Sustituye a pypy3/conf38 (PyPy 3.8 sobre Debian 11).
# Se construye con contexto ./pypy3 (ver docker-compose.yml) para leer data/requirements.txt.
FROM python:3.12-slim-trixie

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TZ=Europe/Madrid

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates tzdata \
    && rm -rf /var/lib/apt/lists/*

# Las librerías se instalan una vez, al construir la imagen (antes run.sh las instalaba
# en cada arranque). Producción y beta comparten esta imagen.
COPY data/requirements.txt /tmp/requirements.txt
RUN pip install -r /tmp/requirements.txt && rm /tmp/requirements.txt

WORKDIR /home/falcon
EXPOSE 8000
CMD ["/bin/bash", "/home/falcon/run.sh"]
