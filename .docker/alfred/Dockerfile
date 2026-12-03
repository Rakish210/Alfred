# Alfred — OpenCode çalışma imajı
#
# Build bağlamı: bu klasör (.docker/alfred)
# Sunucuda: docker compose -f /srv/alfred-stack/docker-compose.yml build
#
# Katman sırası bilinçli: en az değişen en üstte.
#   1) sistem paketleri   — nadiren değişir
#   2) Python venv        — ara sıra
#   3) OpenCode CLI       — ara sıra
# Yeni bir Python paketi eklerken yalnızca 2. katman yeniden kurulur.

FROM node:22-bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Europe/Istanbul \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    PATH=/opt/venv/bin:$PATH \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

# 1) Sistem araçları
#    python3      : Byte, Davinci, Nota
#    curl/unzip/jq/rg : teşhis, indirme, JSON, arama
#    ffmpeg       : Davinci video
#    poppler      : PDF → görsel / metin
#    tesseract    : taranmış belge (rus/tur/eng)
#    libreoffice  : docx → PDF, gerçek sayfa sayısı
#    fonts-*      : Times New Roman eşdeğeri (Liberation) + Kiril/Kazak (DejaVu, Noto)
RUN apt-get update && apt-get install -y --no-install-recommends \
        git ca-certificates openssh-client \
        python3 python3-venv python3-pip \
        curl wget unzip jq ripgrep \
        ffmpeg \
        poppler-utils \
        tesseract-ocr tesseract-ocr-eng tesseract-ocr-rus tesseract-ocr-tur \
        libreoffice-writer \
        fonts-liberation fonts-dejavu-core fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

# 2) Python sanal ortamı (/opt/venv, PATH'te)
RUN python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --upgrade pip \
    && /opt/venv/bin/pip install \
        "ezdxf>=1.4,<2" \
        Pillow \
        python-docx \
        openpyxl \
        numpy \
        PyMuPDF \
        lxml \
        PyYAML \
        matplotlib \
        opencv-python-headless \
    && find /opt/venv -name '__pycache__' -type d -prune -exec rm -rf {} +

# 3) OpenCode CLI (imaj boyutunun büyük kısmı burada)
RUN npm install -g @opencode/cli \
    && npm cache clean --force

WORKDIR /workspace
CMD ["sleep", "infinity"]
