aaafrom __future__ import annotations

import hashlib
import io
import sqlite3
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
import os
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "pothole_database.db"
API_URL = os.getenv("API_URL", "https://roadwatch-ai-api.onrender.com").rstrip("/")

st.set_page_config(
    page_title="ROADWATCH AI | Pothole Intelligence",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)


st.markdown(
    """
    <style>
      /* Main dashboard background */
      .stApp {
          background: #F5F7FB;
      }

      /* Header */
      [data-testid="stHeader"] {
          background: rgba(245,247,251,0.92);
      }

      /* Main content spacing */
      .block-container {
          padding-top: 1.5rem;
          padding-bottom: 2rem;
          max-width: 1450px;
      }

      /* Main text */
      h1, h2, h3, p, label, .stMarkdown {
          color: #172B4D;
      }

      /* Sidebar background */
      [data-testid="stSidebar"] {
          background-color: #20232E !important;
      }

      /* Sidebar text */
      [data-testid="stSidebar"] h1,
      [data-testid="stSidebar"] h2,
      [data-testid="stSidebar"] h3,
      [data-testid="stSidebar"] p,
      [data-testid="stSidebar"] label,
      [data-testid="stSidebar"] span,
      [data-testid="stSidebar"] div {
          color: #FFFFFF;
      }

      /* Sidebar radio buttons */
      [data-testid="stSidebar"] [role="radiogroup"] label {
          color: #FFFFFF !important;
      }

      /* Sidebar captions */
      [data-testid="stSidebar"] .stCaption {
          color: #B8C4D6 !important;
      }

      /* Metric cards */
      [data-testid="stMetric"] {
          background: #FFFFFF;
          border: 1px solid #E1E7EF;
          padding: 15px 18px;
          border-radius: 12px;
      }

      /* Data tables */
      div[data-testid="stDataFrame"] {
          background: white;
          border-radius: 10px;
      }

      /* Subtitle */
      .rw-subtitle {
          color: #64748B;
          font-size: 0.98rem;
          margin-top: -8px;
      }

      /* Dashboard cards */
      .rw-card {
          background: #FFFFFF;
          border: 1px solid #E1E7EF;
          border-radius: 13px;
          padding: 16px 18px;
      }

      .rw-small {
          color: #64748B;
          font-size: 0.83rem;
      }

      /* Severity badges */
      .rw-pill {
          display: inline-block;
          padding: 4px 10px;
          border-radius: 20px;
          font-size: 0.78rem;
          font-weight: 700;
      }

/* Make dashboard metric numbers clearly visible */
[data-testid="stMetric"] {
    background-color: #FFFFFF !important;
    border: 1px solid #DCE3ED;
    border-radius: 12px;
    padding: 18px;
}

/* Metric labels */
[data-testid="stMetricLabel"],
[data-testid="stMetricLabel"] p {
    color: #263B5A !important;
    font-weight: 600 !important;
}

/* Metric values: 18, 0, 2, 16 */
[data-testid="stMetricValue"],
[data-testid="stMetricValue"] div,
[data-testid="stMetricValue"] p {
    color: #172B4D !important;
    font-weight: 700 !important;
    opacity: 1 !important;
}

/* Metric delta text */
[data-testid="stMetricDelta"] {
    color: #263B5A !important;
}

/* All section headings */
.stApp h1,
.stApp h2,
.stApp h3 {
    color: #172B4D !important;
    opacity: 1 !important;
}

/* Inspection result heading */
.stApp h2 {
    color: #172B4D !important;
}
    /* CSV Export button */
.stDownloadButton > button {
    background-color: #1769AA !important;
    color: #FFFFFF !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    padding: 12px 22px !important;
}

/* Button text and icon */
.stDownloadButton > button p,
.stDownloadButton > button span {
    color: #FFFFFF !important;
}

/* Hover effect */
.stDownloadButton > button:hover {
    background-color: #0F4F85 !important;
    color: #FFFFFF !important;
    border: none !important;
}

/* Explanatory note */
.stApp .stMarkdown p {
    color: #475569;
}

/* Sidebar background */
[data-testid="stSidebar"] {
    background-color: #20232E !important;
}

/* Main sidebar title */
[data-testid="stSidebar"] h1 {
    color: #FFFFFF !important;
    font-weight: 800 !important;
}

/* Sidebar headings */
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #FFFFFF !important;
}

/* Sidebar descriptions and labels */
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] .stMarkdown,
[data-testid="stSidebar"] .stCaption {
    color: #D5DCE8 !important;
}

/* Navigation options */
[data-testid="stSidebar"] [role="radiogroup"] label,
[data-testid="stSidebar"] [role="radiogroup"] label p,
[data-testid="stSidebar"] [role="radiogroup"] label span {
    color: #FFFFFF !important;
    font-weight: 600 !important;
}

/* Backend and database information */
[data-testid="stSidebar"] .stMarkdown p {
    color: #B8C5D8 !important;
}

/* Sidebar divider */
[data-testid="stSidebar"] hr {
    border-color: #586174 !important;
}

/* Selected navigation option */
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    color: #FFFFFF !important;
}

    </style>
    """,
    unsafe_allow_html=True,
)



def api_status() -> tuple[bool, str]:
    """Check the deployed FastAPI health endpoint.

    Render free services may need time to wake from an idle state, so use a
    longer read timeout than a local development server would need.
    """
    try:
        response = requests.get(
            f"{API_URL}/health",
            timeout=(10, 90),  # connect timeout, read timeout
        )
        response.raise_for_status()
        health_data = response.json()
        if health_data.get("status") == "healthy":
            return True, "Connected"
        return False, f"Unexpected health response: {health_data}"
    except requests.Timeout:
        return False, "The Render API did not respond in time. It may still be waking up."
    except requests.RequestException as exc:
        return False, f"Could not reach Render API: {exc}"
    except ValueError:
        return False, "The API returned an invalid health response."


def load_history() -> pd.DataFrame:
    if not DB_PATH.exists():
        return pd.DataFrame()
    try:
        with sqlite3.connect(str(DB_PATH)) as conn:
            return pd.read_sql_query(
                """SELECT id, image_name, confidence, area_percentage, severity,
                          latitude, longitude
                   FROM api_detections ORDER BY id DESC""",
                conn,
            )
    except (sqlite3.Error, pd.errors.DatabaseError):
        return pd.DataFrame()


def annotate_image(image: Image.Image, detections: list[dict]) -> Image.Image:
    output = image.copy().convert("RGB")
    draw = ImageDraw.Draw(output)
    colors = {"LOW": (22, 163, 74), "MEDIUM": (217, 119, 6), "HIGH": (220, 38, 38)}
    try:
        font = ImageFont.truetype("Arial.ttf", max(14, output.width // 65))
    except OSError:
        font = ImageFont.load_default()

    for index, item in enumerate(detections, start=1):
        x1, y1, x2, y2 = [int(round(v)) for v in item["coordinates"]]
        severity = item.get("severity", "UNKNOWN")
        color = colors.get(severity, (37, 99, 235))
        draw.rectangle((x1, y1, x2, y2), outline=color, width=max(3, output.width // 300))
        label = f"Pothole {index} | {severity} | {item.get('confidence', 0) * 100:.1f}%"
        left, top, right, bottom = draw.textbbox((x1, max(0, y1 - 24)), label, font=font)
        draw.rectangle((left - 3, top - 2, right + 3, bottom + 2), fill=color)
        draw.text((x1, max(0, y1 - 24)), label, fill="white", font=font)
    return output


def make_pdf_report(image: Image.Image, result: dict, original_name: str, latitude, longitude) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=17*mm, leftMargin=17*mm,
                            topMargin=15*mm, bottomMargin=15*mm)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Subtle", parent=styles["Normal"], textColor=colors.HexColor("#64748B")))
    story = [
        Paragraph("ROADWATCH AI — POTHOLE INSPECTION REPORT", styles["Title"]),
        Paragraph(f"Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}", styles["Subtle"]),
        Spacer(1, 8),
        Paragraph(f"<b>Uploaded image:</b> {original_name}", styles["Normal"]),
        Paragraph(f"<b>Analysis status:</b> {result.get('status', 'unknown').title()}", styles["Normal"]),
        Paragraph(f"<b>Total potholes detected:</b> {result.get('total_potholes', 0)}", styles["Normal"]),
        Paragraph(f"<b>GPS coordinates:</b> {latitude if latitude is not None else 'Not provided'}, {longitude if longitude is not None else 'Not provided'}", styles["Normal"]),
        Spacer(1, 10),
    ]
    image_buffer = io.BytesIO()
    image.save(image_buffer, format="PNG")
    image_buffer.seek(0)
    story.append(RLImage(image_buffer, width=165*mm, height=105*mm, kind="proportional"))
    story.append(Spacer(1, 10))

    rows = [["#", "Confidence", "BBox area", "Severity", "Bounding box (x1,y1,x2,y2)"]]
    for i, item in enumerate(result.get("detections", []), 1):
        coords = ", ".join(f"{v:.0f}" for v in item["coordinates"])
        rows.append([str(i), f"{item['confidence']*100:.2f}%", f"{item['area_percentage']:.3f}%", item["severity"], coords])
    if len(rows) == 1:
        rows.append(["—", "—", "—", "No potholes", "No bounding boxes returned"])
    table = Table(rows, repeatRows=1, colWidths=[10*mm, 27*mm, 23*mm, 24*mm, 75*mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F1F5F9")]),
        ("FONTSIZE", (0,0), (-1,-1), 8),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 7),
        ("BOTTOMPADDING", (0,0), (-1,-1), 7),
    ]))
    story.extend([Paragraph("Detection details", styles["Heading2"]), table, Spacer(1, 10)])
    story.append(Paragraph(
        "Severity is a project heuristic based on each predicted bounding-box area as a percentage of the image area "
        "(LOW: below 1%; MEDIUM: 1% to below 5%; HIGH: 5% or above). It is not a physical measurement of pothole depth or volume.",
        styles["Subtle"],
    ))
    doc.build(story)
    return buffer.getvalue()


# Header + connection indicator
header_left, header_right = st.columns([5, 1])
with header_left:
    st.markdown("#  ROADWATCH AI")
    st.markdown('<div class="rw-subtitle">AI-based pothole detection · Severity estimation · Inspection reporting</div>', unsafe_allow_html=True)
with header_right:
    online, status_text = api_status()
    st.markdown("<br>", unsafe_allow_html=True)

    if online:
        st.success("API ONLINE")
    else:
        st.error("API OFFLINE")

if not online:
    st.warning(
        "The dashboard is open, but the deployed FastAPI service is not responding. "
        "It may be waking up, or its Render deployment may have failed. "
        "Check the Render service logs, then refresh this dashboard."
    )
    st.caption(f"API status detail: {status_text}")

st.sidebar.title("ROADWATCH AI")
st.sidebar.caption("Inspection console")
page = st.sidebar.radio("Navigate", ["Live Detection", "Reports & History", "About the Model"])
st.sidebar.divider()
st.sidebar.caption(f"Backend: {API_URL}")
st.sidebar.caption(f"Database: {DB_PATH.name}")

history = load_history()
if page == "Live Detection":
    st.subheader("New road inspection")
    st.write("Upload a road image. Each analysis is sent to the trained YOLOv8 model and saved as a new detection record.")

    upload_col, gps_col = st.columns([1.35, 1])
    with upload_col:
        uploaded = st.file_uploader("Choose a road image", type=["jpg", "jpeg", "png", "webp"], key="road_image")
    with gps_col:
        st.markdown("**Optional location details**")
        lat_text = st.text_input("Latitude", placeholder="e.g. 31.2520")
        lon_text = st.text_input("Longitude", placeholder="e.g. 75.7050")
        st.caption("Leave blank if GPS coordinates are unavailable.")

    if uploaded:
        raw_bytes = uploaded.getvalue()
        fingerprint = hashlib.sha256(raw_bytes).hexdigest()
        preview = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        st.markdown("#### Uploaded image preview")
        st.image(preview, use_container_width=True)

        if st.button(" Analyze image", type="primary", use_container_width=True, disabled=not online):
            try:
                latitude = float(lat_text) if lat_text.strip() else None
                longitude = float(lon_text) if lon_text.strip() else None
                if (latitude is None) != (longitude is None):
                    st.error("Enter both latitude and longitude, or leave both blank.")
                elif latitude is not None and not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
                    st.error("GPS coordinates are outside valid latitude/longitude ranges.")
                else:
                    with st.spinner("Running YOLOv8 inference and saving inspection records..."):
                        form_data = {}
                        if latitude is not None:
                            form_data = {"latitude": latitude, "longitude": longitude}
                        response = requests.post(
                            f"{API_URL}/predict",
                            files={"file": (uploaded.name, raw_bytes, uploaded.type or "application/octet-stream")},
                            data=form_data,
                            timeout=180,
                        )
                        response.raise_for_status()
                        st.session_state["last_analysis"] = {
                            "fingerprint": fingerprint,
                            "result": response.json(),
                            "original_name": uploaded.name,
                            "image_bytes": raw_bytes,
                            "latitude": latitude,
                            "longitude": longitude,
                            "created_at": datetime.now().strftime("%d %b %Y, %I:%M:%S %p"),
                        }
            except ValueError:
                st.error("Latitude and longitude must be valid numbers.")
            except requests.RequestException as exc:
                detail = ""
                if getattr(exc, "response", None) is not None:
                    detail = f" — {exc.response.text[:500]}"
                st.error(f"Detection request failed: {exc}{detail}")

    analysis = st.session_state.get("last_analysis")
    if analysis:
        result = analysis["result"]
        detections = result.get("detections", [])
        annotated = annotate_image(Image.open(io.BytesIO(analysis["image_bytes"])), detections)
        st.divider()
        st.subheader("Inspection result")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Potholes detected", result.get("total_potholes", 0))
        m2.metric("High severity", sum(d["severity"] == "HIGH" for d in detections))
        m3.metric("Medium severity", sum(d["severity"] == "MEDIUM" for d in detections))
        m4.metric("Low severity", sum(d["severity"] == "LOW" for d in detections))

        image_col, info_col = st.columns([1.35, 1])
        with image_col:
            st.markdown("#### Detection image")
            st.image(annotated, use_container_width=True, caption="Bounding boxes and severity labels")
        with info_col:
            st.markdown("#### Inspection summary")
            st.write(f"**File:** {analysis['original_name']}")
            st.write(f"**Analyzed:** {analysis['created_at']}")
            st.write(f"**API image ID:** `{result.get('image', '—')}`")
            st.write(f"**Image dimensions:** {result.get('image_width', '—')} × {result.get('image_height', '—')} px")
            st.write(f"**GPS:** {analysis['latitude'] if analysis['latitude'] is not None else 'Not provided'}, {analysis['longitude'] if analysis['longitude'] is not None else 'Not provided'}")
            st.write("**Result:** " + ("Potholes found" if detections else "No potholes detected"))

        st.markdown("#### Pothole-wise detection details")
        if detections:
            detail_rows = []
            for idx, item in enumerate(detections, 1):
                detail_rows.append({
                    "Pothole": f"P-{idx}",
                    "Confidence": f"{item['confidence'] * 100:.2f}%",
                    "Bounding-box area": f"{item['area_percentage']:.3f}%",
                    "Severity": item["severity"],
                    "Coordinates (x1, y1, x2, y2)": ", ".join(f"{v:.1f}" for v in item["coordinates"]),
                })
            st.dataframe(pd.DataFrame(detail_rows), use_container_width=True, hide_index=True)
        else:
            st.info("The model did not return any pothole detections for this image.")

        st.caption("Severity method: LOW <1%, MEDIUM 1% to <5%, HIGH ≥5% of image area using the predicted bounding box. This is a visual-area heuristic, not actual pothole depth measurement.")
        report_col, image_dl_col = st.columns(2)
        pdf_bytes = make_pdf_report(annotated, result, analysis["original_name"], analysis["latitude"], analysis["longitude"])
        with report_col:
            st.download_button("Download inspection report (PDF)", pdf_bytes,
                               file_name=f"ROADWATCH_Report_{Path(analysis['original_name']).stem}.pdf",
                               mime="application/pdf", use_container_width=True)
        with image_dl_col:
            image_out = io.BytesIO()
            annotated.save(image_out, format="PNG")
            st.download_button("Download annotated image", image_out.getvalue(),
                               file_name=f"ROADWATCH_Annotated_{Path(analysis['original_name']).stem}.png",
                               mime="image/png", use_container_width=True)

elif page == "Reports & History":
    st.subheader("Inspection records")
    if history.empty:
        st.info("No inspection records are stored yet. Run an image analysis from Live Detection first.")
    else:
        unique_images = history["image_name"].nunique()
        a, b, c, d = st.columns(4)
        a.metric("Detection records", len(history))
        b.metric("Images analyzed", unique_images)
        c.metric("High severity records", int((history.severity == "HIGH").sum()))
        d.metric("Average confidence", f"{history.confidence.mean() * 100:.1f}%")

        filter_col, search_col = st.columns([1, 2])
        with filter_col:
            selected_severity = st.multiselect("Filter by severity", ["HIGH", "MEDIUM", "LOW"], default=["HIGH", "MEDIUM", "LOW"])
        with search_col:
            search_term = st.text_input("Search image name", placeholder="Type part of an image filename")
        filtered = history[history.severity.isin(selected_severity)]
        if search_term:
            filtered = filtered[filtered.image_name.str.contains(search_term, case=False, na=False)]
        display = filtered.copy()
        display["confidence"] = (display["confidence"] * 100).round(2).astype(str) + "%"
        display["area_percentage"] = display["area_percentage"].round(3).astype(str) + "%"
        st.dataframe(display, use_container_width=True, hide_index=True)

        left, right = st.columns(2)
        with left:
            st.markdown("#### Severity distribution")
            severity_counts = history.severity.value_counts().reindex(["LOW", "MEDIUM", "HIGH"], fill_value=0)
            st.bar_chart(severity_counts)
        with right:
            st.markdown("#### Records per uploaded image")
            per_image = history.groupby("image_name").size().sort_values(ascending=False).head(10)
            st.bar_chart(per_image)

        csv_bytes = filtered.to_csv(index=False).encode("utf-8")
        st.download_button(" Export filtered records (CSV)", csv_bytes,
                           file_name="ROADWATCH_Detection_History.csv", mime="text/csv")
        st.caption("Each row represents one detected pothole, not necessarily one uploaded image.")

elif page == "About the Model":
    st.subheader("Model and severity methodology")
    st.markdown("""
    **Detection model:** YOLOv8 object detection, loaded from `runs/pothole_yolov8n/weights/best.pt`.

    **Inference flow:** image upload → API request → YOLOv8 prediction → bounding boxes and confidence → severity heuristic → SQLite record → dashboard report.

    **Severity thresholds used by this project:**
    - **LOW:** bounding-box area below 1% of image area.
    - **MEDIUM:** bounding-box area from 1% to below 5%.
    - **HIGH:** bounding-box area of 5% or more.

    **Interpretation limitation:** confidence is the model's prediction score, not model accuracy. The severity label is based on the bounding-box area ratio; this system does not measure physical depth, volume, or real-world dimensions.
    """)
    st.info("The dashboard displays the model's output and the project's existing severity rules; it does not retrain or modify the trained model.")

st.divider()
st.caption("ROADWATCH AI · YOLOv8 · FastAPI · Streamlit · SQLite")
