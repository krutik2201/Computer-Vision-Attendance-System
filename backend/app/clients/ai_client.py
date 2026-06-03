import httpx
from typing import List, Dict, Any, Optional
from fastapi import HTTPException
import logging

logger = logging.getLogger(__name__)

class AIServiceClient:
    """
    REST API Client for communicating with the dedicated AI Recognition Engine.
    Handles timeouts, retries, and error recovery for FaceNet/YOLO inferences.
    """
    def __init__(self, base_url: str = "http://ai-service:5000"):
        self.base_url = base_url
        self.timeout = 10.0 # seconds
        self.client = httpx.AsyncClient(timeout=self.timeout)

    async def check_health(self) -> bool:
        """Ping the AI Service health check endpoint."""
        try:
            response = await self.client.get(f"{self.base_url}/health")
            return response.status_code == 200
        except httpx.RequestError as exc:
            logger.error(f"AI Service Health Check Failed: {exc}")
            return False

    async def extract_embeddings(self, image_data: bytes) -> Dict[str, Any]:
        """
        Send image data to the AI Engine to extract embeddings.
        """
        try:
            files = {"file": ("image.jpg", image_data, "image/jpeg")}
            response = await self.client.post(
                f"{self.base_url}/extract_embeddings",
                files=files
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            logger.error(f"AI Engine HTTP Error: {exc.response.text}")
            raise HTTPException(status_code=exc.response.status_code, detail=f"AI Engine Error: {exc.response.text}")
        except httpx.RequestError as exc:
            logger.error(f"AI Engine Connection Error: {exc}")
            raise HTTPException(status_code=503, detail="AI Service is currently unavailable")

    async def verify_embeddings(self, embedding1: List[float], embedding2: List[float]) -> Dict[str, Any]:
        """
        Verify two embeddings against each other on the AI Engine.
        """
        try:
            payload = {
                "embedding1": embedding1,
                "embedding2": embedding2
            }
            response = await self.client.post(
                f"{self.base_url}/verify",
                json=payload
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            logger.error(f"AI Engine Verification Error: {exc.response.text}")
            raise HTTPException(status_code=exc.response.status_code, detail="Verification failed")
        except httpx.RequestError as exc:
            logger.error(f"AI Engine Connection Error: {exc}")
            raise HTTPException(status_code=503, detail="AI Service is currently unavailable")

    async def close(self):
        await self.client.aclose()
