# Campus Pulse API — FastAPI + Uvicorn
# Same Python as Render (.python-version 3.11.9) and CI
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "run_api.py"]
