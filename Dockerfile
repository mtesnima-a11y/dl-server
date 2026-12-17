
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg curl unzip ca-certificates && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://deno.land/install.sh | DENO_INSTALL=/usr/local sh
RUN pip install --no-cache-dir -U flask flask-cors requests "yt-dlp[default]" gunicorn
WORKDIR /app
COPY app.py .
CMD gunicorn -b 0.0.0.0:${PORT:-10000} -t 300 -k gthread --threads 8 app:app
