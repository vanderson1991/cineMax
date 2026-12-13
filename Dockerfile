FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY servidor.py index.html admin.html catalogo.js version.json ./
COPY capas ./capas
COPY avatars ./avatars
ENV PYTHONUNBUFFERED=1 CINE_HOST=0.0.0.0 CINE_DATA=/data
EXPOSE 8080
CMD ["python","servidor.py"]
