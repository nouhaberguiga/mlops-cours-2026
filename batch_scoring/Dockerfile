FROM python:3.12-slim

WORKDIR /app

RUN groupadd --gid 10001 ml \
    && useradd --uid 10001 --gid ml --no-create-home \
       --shell /usr/sbin/nologin ml

COPY batch_scoring/requirements.txt ./requirements.txt

RUN pip install --no-cache-dir -r requirements.txt

COPY dataset.yaml ./
COPY src/__init__.py src/dataset_config.py src/
COPY packaging/app/export_onnx.py packaging/app/
COPY gx/expectations/scoring_contract.json gx/expectations/
COPY batch_scoring/__init__.py batch_scoring/run.py batch_scoring/

RUN mkdir -p packaging/model \
    && chown -R 10001:10001 /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app

USER 10001:10001

CMD ["python", "-m", "batch_scoring.run"]
