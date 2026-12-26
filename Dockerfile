FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 AGENTBENCH_DB=/app/data/agentbench.sqlite3
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m appuser && mkdir -p /app/data && chown appuser /app/data
COPY agentbench ./agentbench
COPY suites ./suites
USER appuser
EXPOSE 8000
CMD ["uvicorn","agentbench.app:app","--host","0.0.0.0","--port","8000"]
