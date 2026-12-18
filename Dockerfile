FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8001 8002 8003 8004 8005 8501

CMD ["sh", "-c", "\
    uvicorn ingestion.main:app --host 0.0.0.0 --port 8001 & \
    uvicorn analytics.main:app --host 0.0.0.0 --port 8002 & \
    uvicorn detection.main:app --host 0.0.0.0 --port 8003 & \
    uvicorn auth.main:app --host 0.0.0.0 --port 8004 & \
    uvicorn prediction.main:app --host 0.0.0.0 --port 8005 & \
    sleep 3 && \
    streamlit run dashboard/app.py --server.port 8501 --server.address 0.0.0.0 \
"]
