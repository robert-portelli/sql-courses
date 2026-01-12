FROM python:3.13-slim
WORKDIR /app
RUN python -m pip install -U pip
RUN python -m pip install -U pytest pytest-cov
