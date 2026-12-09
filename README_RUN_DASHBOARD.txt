ROADWATCH AI - RUN THE EXISTING BACKEND + STREAMLIT DASHBOARD

Project structure additions:
  backend/app.py       FastAPI detection API (uses local project paths)
  dashboard/app.py     Streamlit dashboard

FIRST-TIME SETUP (from the project root):
  source venv/bin/activate
  python -m pip install -r requirements.txt

TERMINAL 1 - start the FastAPI backend:
  cd /Users/sruji/Downloads/pothole_project_backup
  source venv/bin/activate
  python -m uvicorn app:app --app-dir backend --reload

TERMINAL 2 - start the Streamlit dashboard:
  cd /Users/sruji/Downloads/pothole_project_backup
  source venv/bin/activate
  python -m streamlit run dashboard/app.py

Open the dashboard:
  http://localhost:8501

Backend API documentation:
  http://127.0.0.1:8000/docs

IMPORTANT:
- Keep Terminal 1 running while using the dashboard.
- The trained model must exist at runs/pothole_yolov8n/weights/best.pt.
- The dashboard calls the local FastAPI /predict endpoint.
- Reports include annotated image and per-detection confidence, bounding-box area,
  severity, coordinates, image details, and optional GPS coordinates.
- Severity is a bounding-box image-area heuristic, not physical pothole depth.
