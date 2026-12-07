# Alfred — OpenCode çalışma imajı
#
# Build bağlamı: bu klasör (.docker/alfred)
# Sunucuda: docker compose -f /srv/alfred-stack/docker-compose.yml build
#
# Katman sırası bilinçli: en az değişen en üstte.
#   1) sistem paketleri   — nadiren değişir
#   2) Python venv        — ara sıra
#   3) OpenCode CLI       — ara sıra
# Katmanlar birleştirilmedi; yeni bir Python paketi eklendiğinde yalnızca
# 2. katman yeniden kurulur, npm katmanı yeniden çalışmaz.

FROM node:22-bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    TZ=Europe/Istanbul \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    PATH=/opt/venv/bin:$PATH \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1

# 1) Sistem araçları
#    git/openssh-client : klonlama, uzak depo
#    python3/venv/pip   : /opt/venv
#    curl/unzip/jq/rg   : teşhis, indirme, JSON, arama
#    ffmpeg             : Davinci video
#    poppler-utils      : PDF → görsel / metin
#    tesseract-ocr-*    : taranmış belge (eng/rus/tur)
#    libreoffice-writer : docx → PDF, gerçek sayfa sayısı
#    tzdata             : TZ=Europe/Istanbul glibc tarafında karşılık bulsun
#    fontconfig         : fc-list/fc-cache, font paketleri önbelleğe alınsın
#    fonts-*            : Liberation (Arial/Times eşdeğeri) + Kiril (DejaVu/Noto)
#    wget kurulmuyor    : indirme ihtiyacını curl karşılıyor; imajda wget
#                         çağıran araç/betik yok (denetim raporuna bkz.)
RUN apt-get update && apt-get install -y --no-install-recommends \
        git ca-certificates openssh-client \
        python3 python3-venv python3-pip \
        curl unzip jq ripgrep \
        ffmpeg \
        poppler-utils \
        tesseract-ocr tesseract-ocr-eng tesseract-ocr-rus tesseract-ocr-tur \
        libreoffice-writer \
        tzdata fontconfig \
        fonts-liberation fonts-dejavu-core fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

# 2) Python sanal ortamı (/opt/venv, PATH'te)
#    Sürümler üst sınırla çitlendi; kırıcı major sıçramalar bilinçli olarak
#    dışarıda (PyMuPDF 2.x, OpenCV 5.x). --only-binary kaynak derleme yapmaz:
#    Python 3.11 için tekerleği olmayan sürüm otomatik atlanır.
RUN python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --upgrade "pip>=24,<27" \
    && /opt/venv/bin/pip install --only-binary=:all: --no-compile \
        "ezdxf>=1.4,<2" \
        "Pillow>=10,<14" \
        "python-docx>=1.1,<2" \
        "openpyxl>=3.1,<4" \
        "numpy>=1.26,<3" \
        "PyMuPDF>=1.24,<2" \
        "requests>=2.31,<3" \
        "lxml>=5,<7" \
        "PyYAML>=6,<7" \
        "matplotlib>=3.8,<4" \
        "opencv-python-headless>=4.9,<5" \
        "websockets>=13,<16"

# 3) OpenCode CLI (imaj boyutunun büyük kısmı burada).
#    CLI sürümü sabitlenmiyor; OpenCode ile güncel kalması isteniyor.
RUN npm install -g @opencode/cli \
    && npm cache clean --force

WORKDIR /workspace

# Kullanıcı bilinçli olarak root bırakıldı: USER node YOK.
# OpenCode oturumu ve kimlik bilgileri /root/.local/share/opencode altındaki
# kalıcı hacimde (opencode.db). Kullanıcı değişirse oturum ve anahtarlar
# kaybolur. Bu bilinçli bir erteleme; ayrı bir iş olarak ele alınmalı.

CMD ["sleep", "infinity"]
