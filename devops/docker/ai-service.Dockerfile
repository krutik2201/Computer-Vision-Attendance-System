# AI Service for Face Recognition (GPU support)
FROM nvidia/cuda:11.8.0-cudnn8-runtime-ubuntu22.04

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install Python and OpenCV dependencies
RUN apt-get update && \
    apt-get install -y python3-pip python3-dev libglib2.0-0 libsm6 libxext6 libxrender-dev curl && \
    rm -rf /var/lib/apt/lists/*

COPY requirements-ai.txt .
RUN pip3 install --no-cache-dir -r requirements-ai.txt

COPY ./ai_service ./ai_service

# Download pre-trained models (placeholder script)
# RUN python3 ./ai_service/download_models.py

# Add non-root user
RUN useradd -m aiuser && chown -R aiuser:aiuser /app
USER aiuser

EXPOSE 5000
HEALTHCHECK --interval=30s --timeout=3s \
  CMD curl -f http://localhost:5000/health || exit 1

CMD ["uvicorn", "ai_service.main:app", "--host", "0.0.0.0", "--port", "5000"]
