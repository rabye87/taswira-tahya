# تصويرة تحيا · the same server for a Docker Space (the free one is a Gradio Space and doesn't use this file; see README.md)
# 6.12 Nothing here follows a branch: the base image by its digest, the packages by exact versions (requirements.txt), the server's own files by
# one commit and their SHA-256 (app.py checks them at every start). Upload with it, from the same commit: app.py and requirements.txt.
FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
RUN apt-get update && apt-get install -y --no-install-recommends git ffmpeg libgl1 libglib2.0-0 libegl1 libgles2 && rm -rf /var/lib/apt/lists/*
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt gradio_client==2.7.2 && pip check
# an ordinary user, no administrator inside
RUN useradd -m -u 1000 user && mkdir -p /home/user/app /home/user/app/cache && chown -R user /home/user/app
WORKDIR /home/user/app
COPY --chown=user app.py /home/user/app/app.py
# the release of this file; the Space's variable SERVER_COMMIT changes it (then SERVER_MANIFEST_SHA256 goes with it, or is left empty)
ENV HOME=/home/user AMPIXA_TH_CACHE=/home/user/app/cache OMP_NUM_THREADS=2 PYTHONUNBUFFERED=1 \
    SERVER_COMMIT=8e8c3d47552dfa64459dcacaf233bcd30b568b20 \
    SERVER_MANIFEST_SHA256=f25041def41c5977a9040ab1b9a6b6a34b9d49a80f1e6d36592e7e8df9d64c31
USER user
EXPOSE 7860
CMD ["python", "app.py"]
