# Environnement commun EduForge AI : Python 3.12, Bubblewrap et dependances verrouillees.
# Le code n'est pas copie dans l'image : compose.yaml monte le depot dans /app.
# Miroir public de l'image officielle (meme empreinte) : Docker Hub limite les
# telechargements anonymes, ce qui bloquait la CI (erreur 429).
FROM mirror.gcr.io/library/ubuntu:24.04

RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        bubblewrap \
        ca-certificates \
        graphviz \
        python3 \
        python3-venv \
        util-linux \
    && rm -rf /var/lib/apt/lists/*

# Points de montage des volumes, accessibles en ecriture a l'utilisateur non root.
RUN install -d -o ubuntu -g ubuntu /opt/venv /app/data/uploads /app/data/database

USER ubuntu

COPY requirements-lock.txt /tmp/requirements-lock.txt
RUN python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir --quiet -r /tmp/requirements-lock.txt \
    && /opt/venv/bin/pip check

ENV PATH=/opt/venv/bin:/usr/bin:/bin \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONUTF8=1

WORKDIR /app
EXPOSE 8000
CMD ["bash"]
