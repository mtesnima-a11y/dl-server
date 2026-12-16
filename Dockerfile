FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -U flask flask-cors requests yt-dlp gunicorn
WORKDIR /app
COPY app.py .
CMD gunicorn -b 0.0.0.0:${PORT:-10000} -t 300 -k gthread --threads 8 app:app
