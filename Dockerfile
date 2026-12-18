# ArchMind AI — image de l'application Streamlit
# Le LLM n'est PAS dans l'image : il tourne dans Ollama (service `ollama` de docker-compose.yml,
# ou Ollama installé sur la machine hôte via OLLAMA_HOST=http://host.docker.internal:11434).
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dépendances d'abord : cette couche reste en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install -r requirements.txt

# MLflow (suivi d'expériences) : seulement si on construit l'image d'entraînement
#   docker build --build-arg INSTALL_MLFLOW=true -t archmind-ai-train .
ARG INSTALL_MLFLOW=false
RUN if [ "$INSTALL_MLFLOW" = "true" ]; then pip install "mlflow==3.18.2"; fi

# Code, catalogue, modèles ML entraînés et données (voir .dockerignore pour les exclusions)
COPY . .

# Utilisateur sans privilèges ; .cache (réponses du LLM) et outputs doivent être inscriptibles
RUN useradd --create-home --uid 1000 archmind \
    && mkdir -p .cache outputs \
    && chown -R archmind:archmind /app
USER archmind

# Valeurs par défaut, remplaçables au lancement (docker run -e …, ou docker-compose.yml)
ENV LLM_PROVIDER=ollama \
    LLM_MODEL=qwen3:1.7b \
    OLLAMA_HOST=http://ollama:11434 \
    ARCHMIND_MODE=client \
    ARCHMIND_MLFLOW=0 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health', timeout=4)"

CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]
