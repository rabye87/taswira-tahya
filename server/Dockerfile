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
    SERVER_COMMIT=9b2ba8a8ed5a2997fd3eaaa515ba75e29918a604 \
    SERVER_MANIFEST_SHA256=d00b1db5d616bfe3c171670b1a32738271e6e72cb36b7ce5cbcb89997124d92a
USER user
EXPOSE 7860
CMD ["python", "app.py"]
