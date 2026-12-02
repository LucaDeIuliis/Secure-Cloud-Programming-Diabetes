FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY model/ ./model/
COPY service/ ./service/
RUN useradd -m mluser && chown -R mluser:mluser /app
USER mluser

EXPOSE 8001
CMD ["uvicorn", "service.predict:app", "--host", "0.0.0.0", "--port", "8001"]