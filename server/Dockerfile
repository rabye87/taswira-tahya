# Hugging Face Space (Docker). Paste this file alone into a new Docker Space; it fetches the server from the app's repo.
FROM python:3.12-slim
RUN pip install --no-cache-dir fastapi==0.115.12 uvicorn==0.34.2 httpx==0.28.1 python-multipart==0.0.20
WORKDIR /app
ADD https://raw.githubusercontent.com/rabye87/taswira-tahya/main/server/bot_sender.py /app/bot_sender.py
USER 1000
EXPOSE 7860
CMD ["uvicorn", "bot_sender:app", "--host", "0.0.0.0", "--port", "7860"]
