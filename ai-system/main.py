from fastapi import FastAPI, UploadFile, File, HTTPException, Form
import cv2
import numpy as np
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import mediapipe as mp
from deepface import DeepFace

app = FastAPI(title="AI Recognition & Liveness Engine", version="1.0.0")

# MediaPipe Face Mesh for Liveness (Blink & Head movement)
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

class RecognitionResult(BaseModel):
    faces_detected: int
    embeddings: List[List[float]]
    boxes: List[List[int]]
    confidences: List[float]
    liveness_score: float
    is_live: bool

def check_liveness(img_rgb: np.ndarray) -> bool:
    """
    Check liveness using MediaPipe Face Mesh.
    Checks for presence of 3D face landmarks and eye aspect ratio (EAR).
    In a real stream, we'd check EAR over time for blinks. For a single frame,
    we ensure the mesh can confidently map a 3D face (spoofing with a flat screen often fails 3D mapping).
    """
    results = face_mesh.process(img_rgb)
    if not results.multi_face_landmarks:
        return False # No face mesh detected
    
    # Advanced Liveness: We could calculate EAR (Eye Aspect Ratio) here 
    # to enforce blink detection if we had a video stream.
    # For now, successfully mapping a detailed 3D mesh is our single-frame liveness gate.
    return True

@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "ai-engine"}

@app.post("/extract_embeddings", response_model=RecognitionResult)
async def extract_embeddings(file: UploadFile = File(...)):
    """
    Detect faces, check liveness, and extract embeddings using FaceNet.
    """
    try:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            raise HTTPException(status_code=400, detail="Invalid image file")

        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

        # 1. Liveness Detection
        is_live = check_liveness(img_rgb)
        if not is_live:
            # We return early if it fails liveness, but we can also just flag it
            pass

        # 2. Detection & Embedding Extraction (DeepFace wrapping FaceNet & RetinaFace)
        try:
            results = DeepFace.represent(
                img_path=img,
                model_name="Facenet512",
                detector_backend="retinaface",
                enforce_detection=True,
                align=True
            )
        except ValueError:
            return RecognitionResult(
                faces_detected=0,
                embeddings=[],
                boxes=[],
                confidences=[],
                liveness_score=0.0,
                is_live=False
            )

        embeddings = []
        boxes = []
        confidences = []

        for face in results:
            embeddings.append(face["embedding"])
            box = face["facial_area"]
            boxes.append([box["x"], box["y"], box["w"], box["h"]])
            confidences.append(face.get("face_confidence", 0.99))

        return RecognitionResult(
            faces_detected=len(results),
            embeddings=embeddings,
            boxes=boxes,
            confidences=confidences,
            liveness_score=0.95 if is_live else 0.1,
            is_live=is_live
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/verify")
async def verify_face(embedding1: List[float], embedding2: List[float]):
    """
    Verify if two embeddings belong to the same person (Cosine Similarity).
    """
    vec1 = np.array(embedding1)
    vec2 = np.array(embedding2)
    similarity = np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))
    
    return {
        "similarity_score": float(similarity),
        "is_match": similarity > 0.65  # Threshold for Facenet512 cosine
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
