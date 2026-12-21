# تصويرة تحيا · your server: Rabyebot sends the videos, and the video engine works on the CPU when the free GPU is used up
FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libegl1 libgles2 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir fastapi==0.115.12 uvicorn==0.34.2 httpx==0.28.1 python-multipart==0.0.20
# the video engine: Ampixa talkinghead (Apache-2.0) at the reviewed commit, CPU only (no PyTorch, no GPU)
RUN pip install --no-cache-dir "ampixa-talkinghead @ git+https://github.com/Ampixa/talkinghead.git@7200e67e3522fb4875bd64d3024d58872ad36445"
RUN useradd -m -u 1000 user && mkdir -p /app/cache && chown -R user /app
ENV HOME=/home/user AMPIXA_TH_CACHE=/app/cache OMP_NUM_THREADS=2
WORKDIR /app
ADD --chown=user https://raw.githubusercontent.com/rabye87/taswira-tahya/main/server/bot_sender.py /app/bot_sender.py
USER user
EXPOSE 7860
CMD ["uvicorn", "bot_sender:app", "--host", "0.0.0.0", "--port", "7860"]
