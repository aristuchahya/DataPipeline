FROM apache/airflow:3.1.6-python3.12
USER airflow

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

EXPOSE 8080