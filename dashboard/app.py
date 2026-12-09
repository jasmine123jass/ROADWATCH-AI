from __future__ import annotations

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
