FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    ANIME_PYTHON=/opt/anime-venv/bin/python

WORKDIR /app

# Dependencias del sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Entorno principal: FastAPI, Planos y SegFormer
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt

# Entorno independiente: Anime
COPY requirements-anime.txt .
RUN python -m venv /opt/anime-venv && \
    /opt/anime-venv/bin/pip install --upgrade pip && \
    /opt/anime-venv/bin/pip install --no-cache-dir -r requirements-anime.txt

# Codigo y recursos
COPY src ./src
COPY prompts ./prompts
COPY templates ./templates
COPY static ./static

# Precarga de pesos SegFormer-B0
ARG PRELOAD_MODEL=true
RUN mkdir -p /app/outputs && \
    if [ "$PRELOAD_MODEL" = "true" ]; then python -m src.proteo.planos.download_model; fi

# Usuario sin privilegios
RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000"]
