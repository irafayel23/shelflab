FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    REFLEX_TELEMETRY_ENABLED=false \
    PORT=10000

WORKDIR /app

# Install Node.js 24 to compile the Reflex React frontend during image build
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates gnupg \
    && curl -fsSL https://deb.nodesource.com/setup_24.x | bash - \
    && apt-get install -y --no-install-recommends nodejs \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY . .

# Compile the static frontend bundle once at build time and prune node_modules
RUN REFLEX_USE_NPM=true REFLEX_USE_SYSTEM_NODE=true \
    reflex export --frontend-only --no-zip \
    && rm -rf .web/node_modules /root/.npm

ENV SHELFLAB_CLOUD=1 \
    GRANIAN_WORKERS=1

EXPOSE 10000

CMD ["python", "serve.py"]
