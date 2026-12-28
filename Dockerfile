FROM python:3.12-slim
WORKDIR /srv
# CPU-only torch keeps the image far smaller.
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY frontend frontend
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
