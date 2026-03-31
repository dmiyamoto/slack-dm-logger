FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir slack-sdk==3.34.0

COPY fetch_dm.py .

CMD ["python", "fetch_dm.py"]
