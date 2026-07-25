# ReconX — image de production multi-stage, basée sur Python slim (surface d'attaque réduite)
FROM python:3.11-slim AS builder

WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

FROM python:3.11-slim
LABEL org.opencontainers.image.title="ReconX"
LABEL org.opencontainers.image.description="Moteur universel de réconciliation de transactions Banque & Telco"
LABEL org.opencontainers.image.licenses="MIT"

RUN useradd --create-home --shell /bin/bash reconx
COPY --from=builder /root/.local /home/reconx/.local
WORKDIR /app
COPY . .
RUN chown -R reconx:reconx /app

USER reconx
ENV PATH=/home/reconx/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1

ENTRYPOINT ["python", "-m", "reconx.cli"]
CMD ["--help"]
