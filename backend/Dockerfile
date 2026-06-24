# She'll Be Hired — API + worker image.
# Includes Tectonic so LATEX_RENDER_MODE=subprocess works in-container (ADR-0006).
FROM python:3.11-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

# System deps: curl/ca-certs to fetch Tectonic; fontconfig for PDF fonts;
# build-essential for any wheels that need compiling.
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl ca-certificates fontconfig build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install the Tectonic binary (official drop-in installer).
RUN curl --proto '=https' --tlsv1.2 -fsSL https://drop-sh.fullyjustified.net | sh \
    && mv tectonic /usr/local/bin/tectonic \
    && tectonic --version

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000

# Default: run the API. The worker overrides the command in docker-compose.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
