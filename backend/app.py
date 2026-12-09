import os
import cv2
import uuid
import sqlite3
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from ultralytics import YOLO

# Project paths are resolved relative to this file, so this works on macOS,
# Windows, Linux, and Streamlit deployment environments.
BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_PATH = BASE_DIR / "runs" / "pothole_yolov8n" / "weights" / "best.pt"
DB_PATH = BASE_DIR / "pothole_database.db"
OUTPUT_DIR = BASE_DIR / "outputs" / "api"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="ROADWATCH AI - Pothole Detection API")

if not MODEL_PATH.exists():
    raise FileNotFoundError(
        f"YOLO weights not found at {MODEL_PATH}. "
        "Check runs/pothole_yolov8n/weights/best.pt."
    )

model = YOLO(str(MODEL_PATH))


def initialize_database():
    with sqlite3.connect(str(DB_PATH)) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS api_detections (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                image_name TEXT,
                confidence REAL,
                area_percentage REAL,
                severity TEXT,
                latitude REAL,
                longitude REAL
            )
            """
        )


initialize_database()


@app.get("/")
def home():
    return {"message": "ROADWATCH AI Pothole Detection API is running"}


@app.get("/health")
def health():
    return {"status": "healthy", "model_loaded": True}


@app.post("/predict")
async def predict(
    file: UploadFile = File(...),
    latitude: float = Form(None),
    longitude: float = Form(None),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    extension = Path(file.filename).suffix.lower()
    if extension not in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
        raise HTTPException(status_code=400, detail="Unsupported image format")

    image_name = f"{uuid.uuid4().hex}{extension}"
    image_path = OUTPUT_DIR / image_name
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded image is empty")

    image_path.write_bytes(contents)
    image = cv2.imread(str(image_path))
    if image is None:
        image_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Could not read uploaded image")

    height, width = image.shape[:2]
    results = model.predict(image, conf=0.25, imgsz=640, verbose=False)
    result = results[0]
    detections = []

    with sqlite3.connect(str(DB_PATH)) as conn:
        cursor = conn.cursor()
        for box in result.boxes:
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().tolist()
            confidence = float(box.conf[0])
            area = (((x2 - x1) * (y2 - y1)) / (width * height)) * 100

            # Project heuristic: severity is based on bounding-box image-area ratio.
            if area < 1:
                severity = "LOW"
            elif area < 5:
                severity = "MEDIUM"
            else:
                severity = "HIGH"

            cursor.execute(
                """INSERT INTO api_detections
                   (image_name, confidence, area_percentage, severity, latitude, longitude)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (image_name, confidence, float(area), severity, latitude, longitude),
            )
            detections.append(
                {
                    "confidence": round(confidence, 4),
                    "area_percentage": round(float(area), 3),
                    "severity": severity,
                    "coordinates": [round(float(v), 2) for v in (x1, y1, x2, y2)],
                }
            )

    return {
        "image": image_name,
        "image_width": width,
        "image_height": height,
        "total_potholes": len(detections),
        "detections": detections,
        "status": "success",
    }
