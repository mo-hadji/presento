# Waraq — container image for a free Render web service (Docker).
# PDF export needs a real LibreOffice plus Arabic fonts; the design expects
# Noto Naskh Arabic for headings and Noto Sans Arabic for body text.
FROM python:3.11-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
        libreoffice-impress \
        libreoffice-core \
        fonts-noto-core \
        fonts-noto-extra \
        fonts-dejavu-core \
        fontconfig \
        libgl1 \
        libglib2.0-0 \
    && fc-cache -f \
    && (fc-list | grep -qi 'naskh arabic' || (echo "Noto Naskh Arabic missing" && exit 1)) \
    && (fc-list | grep -qi 'sans arabic' || (echo "Noto Sans Arabic missing" && exit 1)) \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Render runs the container as an unprivileged user and injects $PORT.
RUN useradd -m -u 1000 user \
    && chown -R user:user /app
USER user
ENV HOME=/home/user

EXPOSE 8777
CMD ["sh", "-c", "python3 app.py --host 0.0.0.0 --port ${PORT:-8777}"]
