FROM python:3.13-slim
WORKDIR /app
RUN python -m pip install --no-cache-dir -U pip
RUN python -m pip install --no-cache-dir \
    pydantic \
    pytest \
    pytest-cov \
    psycopg[binary]
