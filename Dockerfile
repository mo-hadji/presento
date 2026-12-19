# Presento — container image for a free Hugging Face Space (Docker SDK).
# The PDF export needs a real LibreOffice and an Arabic-capable font.
FROM python:3.11-slim-bookworm

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DEBIAN_FRONTEND=noninteractive

# LibreOffice Impress (PDF export) + Noto fonts (Arabic shaping in the PDF).
RUN apt-get update && apt-get install -y --no-install-recommends \
        libreoffice-impress \
        libreoffice-core \
        fonts-noto-core \
        fonts-dejavu-core \
        fontconfig \
        libgl1 \
        libglib2.0-0 \
    && fc-cache -f \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Hugging Face Spaces runs containers as uid 1000 and expects port 7860.
RUN useradd -m -u 1000 user \
    && chown -R user:user /app
USER user
ENV HOME=/home/user \
    PORT=7860

EXPOSE 7860
CMD ["sh", "-c", "python3 app.py --host 0.0.0.0 --port ${PORT:-7860}"]
