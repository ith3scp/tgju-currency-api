# ---------------------------------------------------------------------------
# By default the image is built from official sources (Docker Hub + PyPI).
# If those are slow or blocked in your region, you can point the build at a
# mirror with build args, e.g.:
#   docker build --build-arg BASE_IMAGE=mirror.example.com/python:3.12-slim \
#                --build-arg PIP_INDEX_URL=https://mirror.example.com/simple .
# ---------------------------------------------------------------------------
ARG BASE_IMAGE=python:3.12-slim

FROM ${BASE_IMAGE}

WORKDIR /app

# PyPI index used for pip (override with --build-arg PIP_INDEX_URL=...)
ARG PIP_INDEX_URL=https://pypi.org/simple

COPY requirements.txt .
RUN pip install --no-cache-dir --index-url "${PIP_INDEX_URL}" -r requirements.txt

COPY app ./app
COPY currencies.yml .

ENV DATABASE_PATH=/data/prices.db \
    PYTHONUNBUFFERED=1

# Directory that gets mounted as a volume so the DB survives restarts
RUN mkdir -p /data
VOLUME /data

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
