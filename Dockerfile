FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Dependencias minimas de sistema para OpenCV headless, Pillow y HEALTHCHECK
RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Capa de dependencias Python (PyTorch solo CPU + stack web/IA)
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt

# Codigo fuente, plantillas de prompts y activos estaticos
COPY src ./src
COPY prompts ./prompts
COPY templates ./templates
COPY static ./static

# Precarga de pesos SegFormer-B0 (~14.2 MB) para portabilidad offline del modo Planos
ARG PRELOAD_MODEL=true
RUN mkdir -p /app/outputs && \
    if [ "$PRELOAD_MODEL" = "true" ]; then python -m src.proteo.planos.download_model; fi

# Seguridad: ejecucion con usuario sin privilegios de root
RUN useradd --create-home --shell /bin/bash appuser && \
    chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000"]
