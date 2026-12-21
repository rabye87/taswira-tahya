# Hugging Face Space entry (Gradio SDK): free accounts can't use Docker Spaces, so the Space runs this file.
# It starts the same server as the Dockerfile: Rabyebot sending + the video engine on the Space's CPU (no GPU used).
import uvicorn

from bot_sender import app

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860)
