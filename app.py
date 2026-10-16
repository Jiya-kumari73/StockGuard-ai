"""
StockGuard AI - Complete Retail Shop Management & Shelf Vision Platform
Built with Python, Streamlit, SQLite, Werkzeug Scrypt Authentication, and YOLOv8 Vision.
"""

import io
import os
import time
import socket
from datetime import datetime, date
from PIL import Image
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Import database & auth module
import database

def get_local_ip():
    """Dynamically resolves the machine's local Wi-Fi / LAN IP address."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def get_deployment_status():
    """Resolves deployment context: detects public HTTPS cloud vs local workstation."""
    public_url = os.getenv("PUBLIC_URL") or os.getenv("RENDER_EXTERNAL_URL") or os.getenv("APP_URL")
    if not public_url and os.getenv("RAILWAY_PUBLIC_DOMAIN"):
        public_url = f"https://{os.getenv('RAILWAY_PUBLIC_DOMAIN')}"
    if not public_url and os.getenv("FLY_APP_NAME"):
        public_url = f"https://{os.getenv('FLY_APP_NAME')}.fly.dev"
    if not public_url and os.getenv("SPACE_HOST"):
        public_url = f"https://{os.getenv('SPACE_HOST')}"

    if public_url:
        return {
            "is_public": True,
            "url": public_url.rstrip("/"),
            "badge": "🌐 Public HTTPS Live",
            "type": "Cloud Production",
        }
    if os.getenv("STREAMLIT_SHARING_HOST") or os.getenv("SPACE_ID"):
        host = os.getenv("STREAMLIT_SHARING_HOST") or "share.streamlit.io"
        return {
            "is_public": True,
            "url": f"https://{host}",
            "badge": "🌐 Cloud Deployed",
            "type": "Cloud Production",
        }
    local_ip = get_local_ip()
    return {
        "is_public": False,
        "url": f"http://{local_ip}:8501",
        "badge": "💻 Local Development",
        "type": "Local Workstation",
    }

# Initialize SQLite database on startup
database.init_db()

# Page configuration
st.set_page_config(
    page_title="StockGuard AI | Complete Shop Management & Vision System",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------
# Progressive Web App (PWA) Support for Android & iOS
# ---------------------------------------------------------
st.markdown(
    """
    <meta name="mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="application-name" content="StockGuard AI">
    <meta name="apple-mobile-web-app-title" content="StockGuard AI">
    <meta name="theme-color" content="#0b0f19">
    <meta name="msapplication-navbutton-color" content="#0b0f19">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <link rel="manifest" href="/app/static/manifest.json">
    <link rel="icon" type="image/png" sizes="192x192" href="https://img.icons8.com/fluency/192/shield.png">
    <link rel="apple-touch-icon" href="https://img.icons8.com/fluency/192/shield.png">
    <script>
      if ('serviceWorker' in navigator) {
        window.addEventListener('load', function() {
          navigator.serviceWorker.register('/app/static/sw.js')
            .catch(function(err) { console.log('PWA ServiceWorker error:', err); });
        });
      }
    </script>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# Custom Modern UI Styling & Glassmorphic CSS
# ---------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }
    
    .brand-banner {
        background: linear-gradient(135deg, #090d16 0%, #1e1b4b 45%, #064e3b 100%);
        padding: 20px 26px;
        border-radius: 14px;
        color: #ffffff;
        margin-bottom: 20px;
        border: 1px solid rgba(255, 255, 255, 0.12);
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.25);
    }
    
    .brand-title {
        font-size: 2.0rem;
        font-weight: 800;
        letter-spacing: -0.03em;
        background: linear-gradient(90deg, #38bdf8, #818cf8, #34d399);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 4px;
        display: flex;
        align-items: center;
        gap: 10px;
    }
    
    .brand-sub {
        color: #94a3b8;
        font-size: 0.95rem;
        font-weight: 500;
        margin: 0;
    }
    
    .metric-card {
        background: rgba(30, 41, 59, 0.65);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 12px;
        padding: 16px 18px;
        transition: transform 0.2s ease, border-color 0.2s ease;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
    }
    
    .metric-card:hover {
        transform: translateY(-2px);
        border-color: rgba(99, 102, 241, 0.4);
    }
    
    .metric-title {
        font-size: 0.8rem;
        font-weight: 600;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 6px;
    }
    
    .metric-val {
        font-size: 1.7rem;
        font-weight: 800;
        color: #f8fafc;
        line-height: 1.1;
    }
    
    .metric-sub {
        font-size: 0.78rem;
        margin-top: 5px;
        font-weight: 500;
    }
    
    .text-emerald { color: #10b981; }
    .text-amber { color: #f59e0b; }
    .text-rose { color: #f43f5e; }
    .text-cyan { color: #06b6d4; }
    .text-indigo { color: #818cf8; }
    
    .section-title {
        font-size: 1.25rem;
        font-weight: 700;
        color: #f1f5f9;
        margin-bottom: 14px;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    
    .receipt-box {
        background: #0f172a;
        border: 1px dashed #475569;
        border-radius: 10px;
        padding: 20px;
        font-family: 'Courier New', Courier, monospace;
        color: #f8fafc;
        margin: 15px 0;
    }
    
    .auth-container {
        max-width: 1150px;
        margin: 25px auto 40px auto;
        width: 100%;
    }
    
    .auth-panel {
        background: rgba(30, 41, 59, 0.75);
        backdrop-filter: blur(16px);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 16px;
        padding: 28px 24px;
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.4);
        display: flex;
        flex-direction: column;
        justify-content: flex-start;
        transition: transform 0.2s ease, border-color 0.2s ease;
    }

    .auth-panel:hover {
        border-color: rgba(56, 189, 248, 0.35);
    }
    
    .auth-card {
        background: rgba(30, 41, 59, 0.75);
        backdrop-filter: blur(16px);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-radius: 16px;
        padding: 30px;
        max-width: 520px;
        width: 95%;
        margin: 30px auto;
        box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.4);
    }
    
    .pill-tag {
        display: inline-block;
        padding: 4px 10px;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 600;
        background: #1e293b;
        color: #94a3b8;
        border: 1px solid #334155;
    }

    /* Mobile & Tablet Responsive Media Queries */
    @media (max-width: 768px) {
        .auth-container {
            margin: 10px auto !important;
            padding: 0 4px !important;
        }
        .auth-panel {
            padding: 20px 16px !important;
            margin-bottom: 20px !important;
        }
        .brand-banner {
            padding: 14px 16px !important;
            border-radius: 10px !important;
        }
        .brand-title {
            font-size: 1.35rem !important;
            flex-direction: column !important;
            align-items: flex-start !important;
            gap: 6px !important;
        }
        .brand-sub {
            font-size: 0.8rem !important;
        }
        .metric-card {
            padding: 12px 14px !important;
            margin-bottom: 8px !important;
            border-radius: 10px !important;
        }
        .metric-val {
            font-size: 1.35rem !important;
        }
        .metric-title {
            font-size: 0.72rem !important;
        }
        .auth-card {
            padding: 20px 16px !important;
            margin: 15px auto !important;
            width: 95% !important;
            border-radius: 12px !important;
        }
        .receipt-box {
            padding: 12px !important;
            font-size: 0.70rem !important;
            overflow-x: auto !important;
        }
        div[data-testid="column"] {
            min-width: 100% !important;
            flex: 1 1 100% !important;
            margin-bottom: 16px !important;
        }
        div[data-testid="stHorizontalBlock"] {
            flex-wrap: wrap !important;
        }
    }

    @media (min-width: 769px) and (max-width: 1024px) {
        div[data-testid="column"] {
            min-width: 48% !important;
            flex: 1 1 48% !important;
            margin-bottom: 12px !important;
        }
        div[data-testid="stHorizontalBlock"] {
            flex-wrap: wrap !important;
        }
        .metric-val {
            font-size: 1.5rem !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False

if "user" not in st.session_state:
    st.session_state["user"] = None

if "pos_cart" not in st.session_state:
    st.session_state["pos_cart"] = []

if "last_receipt" not in st.session_state:
    st.session_state["last_receipt"] = None

# Shelf Vision states
if "detection_summary" not in st.session_state:
    st.session_state["detection_summary"] = {}

if "raw_detections" not in st.session_state:
    st.session_state["raw_detections"] = []

if "annotated_image" not in st.session_state:
    st.session_state["annotated_image"] = None

if "source_image" not in st.session_state:
    st.session_state["source_image"] = None

if "last_scan_meta" not in st.session_state:
    st.session_state["last_scan_meta"] = {
        "timestamp": None,
        "inference_ms": 0.0,
        "total_items": 0,
        "shelf_name": "Main Display Bay",
    }

# Demo shelf profiles
DEMO_PROFILES = {
    "Beverage & Drink Compartment": {
        "file": "samples/shelf_beverages.jpg",
        "section": "Aisle 3 - Cold Drinks & Refreshments",
        "description": "High-density retail beverage shelving with chilled sodas, sparkling water, and juices.",
    },
    "Fresh Produce Display (Fruit Crates)": {
        "file": "samples/shelf_produce.jpg",
        "section": "Aisle 1 - Organic Produce Market",
        "description": "Tiered grocery fruit display featuring fresh bananas, crisp apples, and citrus oranges.",
    },
    "Snack & Canned Shelf (Empty Gaps Test)": {
        "file": "samples/shelf_snacks.jpg",
        "section": "Aisle 5 - Packaged Snacks & Dry Pantry",
        "description": "Retail shelf with prominent empty compartments designed to test out-of-stock discrepancy detection.",
    },
}

# ---------------------------------------------------------
# YOLO Model Loader (Cached for Performance)
# ---------------------------------------------------------
@st.cache_resource(show_spinner=False)
def load_yolo_model(model_name: str = "yolov8n.pt"):
    """Loads and caches the pretrained YOLO model weights."""
    from ultralytics import YOLO
    return YOLO(model_name)

# =========================================================
# AUTHENTICATION ROUTING & VIEWS
# =========================================================

def render_first_admin_setup():
    """Renders the secure initial setup page to register the first administrator."""
    st.markdown(
        """
        <div class="auth-card">
            <div style="text-align: center; margin-bottom: 20px;">
                <div style="font-size: 2.8rem; margin-bottom: 8px;">🛡️</div>
                <h2 style="font-weight: 800; color: #38bdf8; margin-bottom: 4px;">StockGuard AI</h2>
                <h4 style="color: #f1f5f9; margin-top: 0; font-weight: 700;">Initial Administrator Setup</h4>
                <p style="color: #94a3b8; font-size: 0.88rem; line-height: 1.4;">
                    No administrator account was detected in the database. Please initialize your primary store administrator account to secure the system.
                </p>
            </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("first_admin_form", clear_on_submit=False):
        full_name = st.text_input("Administrator Full Name", placeholder="e.g. Alex Morgan").strip()
        email = st.text_input("Administrator Work Email", placeholder="e.g. admin@yourshop.com").strip().lower()
        password = st.text_input("Password (min 6 characters)", type="password")
        confirm_password = st.text_input("Confirm Password", type="password")

        # Optional token verification if ADMIN_SETUP_TOKEN is configured in environment
        expected_token = os.getenv("ADMIN_SETUP_TOKEN")
        token_input = None
        if expected_token:
            token_input = st.text_input("Admin Bootstrap Setup Token", type="password", help="Required by server environment variable ADMIN_SETUP_TOKEN").strip()

        st.caption("🔒 Passwords are cryptographically hashed using Scrypt before being saved to SQLite. Once registered, public administrator setup is permanently locked.")
        submit = st.form_submit_button("🚀 Create Administrator & Initialize System", type="primary", use_container_width=True)

        if submit:
            if expected_token and token_input != expected_token:
                st.error("Invalid Admin Bootstrap Setup Token. Setup authorization failed.")
            elif not full_name or not email or not password:
                st.error("Please fill in all required fields.")
            elif not database.is_valid_email(email):
                st.error("Please enter a valid email address.")
            elif len(password) < 6:
                st.error("Password must be at least 6 characters long.")
            elif password != confirm_password:
                st.error("Passwords do not match. Please verify your password.")
            else:
                ok, msg = database.create_first_admin(email, password, full_name, email=email)
                if ok:
                    st.success(f"🎉 {msg}")
                    time.sleep(1.0)
                    st.rerun()
                else:
                    st.error(msg)

    st.markdown("</div>", unsafe_allow_html=True)

def render_auth_page():
    """
    Renders a professional, responsive authentication page:
    - Desktop: Two side-by-side panels (Left: Create Account, Right: Login)
    - Mobile: Stacked panels with accessible cards
    - Left panel: Full name, Email, Password, Confirm password
    - Right panel: Email (or username), Password, Forgot password link
    """
    deploy_info = get_deployment_status()
    st.markdown(
        f"""
        <div style="text-align: center; margin: 15px auto 25px auto; max-width: 700px;">
            <div style="display: inline-flex; align-items: center; gap: 8px; font-size: 2.2rem; font-weight: 800; background: linear-gradient(90deg, #38bdf8, #818cf8, #34d399); -webkit-background-clip: text; -webkit-text-fill-color: transparent;">
                🛡️ StockGuard AI
            </div>
            <div style="color: #f1f5f9; font-size: 1.15rem; font-weight: 700; margin-top: 4px;">
                Secure Shop Management & Shelf Vision Platform
            </div>
            <p style="color: #94a3b8; font-size: 0.90rem; margin-top: 6px;">
                Integrated Retail Inventory, Multi-Item Point of Sale, Scrypt Security, and YOLOv8 Vision Audits.
            </p>
            <div style="display: flex; justify-content: center; gap: 8px; flex-wrap: wrap; margin-top: 10px;">
                <span class="pill-tag" style="color: #10b981; border-color: rgba(16, 185, 129, 0.3);">🔒 HTTPS Production Ready</span>
                <span class="pill-tag" style="color: #38bdf8; border-color: rgba(56, 189, 248, 0.3);">🛡️ Scrypt Hash Encrypted</span>
                <span class="pill-tag" style="color: #818cf8; border-color: rgba(129, 140, 248, 0.3);">💾 Persistent SQLite WAL</span>
                <span class="pill-tag" style="color: #f59e0b; border-color: rgba(245, 158, 11, 0.3);">{deploy_info['badge']}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("<div class='auth-container'>", unsafe_allow_html=True)
    col_left, col_right = st.columns(2, gap="large")

    # =========================================================
    # LEFT PANEL: CREATE ACCOUNT
    # =========================================================
    with col_left:
        st.markdown(
            """
            <div class="auth-panel">
                <div class="auth-panel-header" style="text-align: center; margin-bottom: 18px;">
                    <div style="font-size: 2.2rem; margin-bottom: 4px;">✨</div>
                    <div class="auth-panel-title">Create Account</div>
                    <div class="auth-panel-sub">Join store operations team (Staff Access)</div>
                </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("create_account_form", clear_on_submit=False):
            reg_name = st.text_input("Full Name", placeholder="e.g. Sarah Jenkins", key="reg_full_name")
            reg_email = st.text_input("Work Email Address", placeholder="e.g. sarah@mystore.com", key="reg_email_field")
            reg_pass = st.text_input("Password (min 6 characters)", type="password", key="reg_pass_field")
            reg_confirm = st.text_input("Confirm Password", type="password", key="reg_confirm_field")

            st.caption("🔒 Public self-registration automatically provisions Staff role. Administrator privileges are granted by store administrators.")
            reg_submit = st.form_submit_button("✨ Create Staff Account", type="primary", use_container_width=True)

            if reg_submit:
                ok, msg = database.register_user(reg_name, reg_email, reg_pass, reg_confirm)
                if ok:
                    st.success(f"🎉 {msg}")
                    st.info("👉 You can now enter your email and password in the Login panel on the right to sign in.")
                else:
                    st.error(f"❌ {msg}")

        st.markdown("</div>", unsafe_allow_html=True)

    # =========================================================
    # RIGHT PANEL: LOGIN & FORGOT PASSWORD LINK
    # =========================================================
    with col_right:
        st.markdown(
            """
            <div class="auth-panel">
                <div class="auth-panel-header" style="text-align: center; margin-bottom: 18px;">
                    <div style="font-size: 2.2rem; margin-bottom: 4px;">🔑</div>
                    <div class="auth-panel-title">Account Login</div>
                    <div class="auth-panel-sub">Sign in to your shop management portal</div>
                </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("login_form", clear_on_submit=False):
            login_ident = st.text_input("Email Address or Username", placeholder="e.g. sarah@mystore.com or admin", key="login_ident")
            login_pass = st.text_input("Password", type="password", placeholder="Enter your password", key="login_pwd")

            login_submit = st.form_submit_button("🔑 Sign In to Console", type="primary", use_container_width=True)

            if login_submit:
                if not login_ident or not login_pass:
                    st.error("Please enter both email/username and password.")
                else:
                    user = database.authenticate_user(login_ident, login_pass)
                    if user:
                        st.session_state["authenticated"] = True
                        st.session_state["user"] = user
                        st.session_state["pos_cart"] = []
                        st.success(f"Welcome back, {user['full_name']}!")
                        time.sleep(0.4)
                        st.rerun()
                    else:
                        st.error("Invalid email, username, or password. Please try again or use the password reset link below.")

        # Forgot password link and self-service reset expander
        st.markdown("<div style='margin-top: 14px;'></div>", unsafe_allow_html=True)
        with st.expander("🔗 Forgot Password? Click here to reset"):
            st.markdown(
                """
                <div style="font-size: 0.83rem; color: #94a3b8; margin-bottom: 12px; line-height: 1.4;">
                    Recover your account using a secure 15-minute verification code. All inventory, products, and sales records remain preserved.
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.markdown("**Step 1: Request Security Reset Code**")
            with st.form("request_code_form"):
                r_req_email = st.text_input("Registered Email or Username", placeholder="name@store.com or admin", key="r_req_email")
                req_btn = st.form_submit_button("📩 Send 15-Minute Reset Code", use_container_width=True)
                if req_btn:
                    if not r_req_email.strip():
                        st.error("Please enter your registered email address or username.")
                    else:
                        database.create_password_reset_token(r_req_email)
                        st.success(
                            "📩 If an account associated with this email or username exists, a secure 15-minute verification code "
                            "has been dispatched to its registered email address. Please check your inbox and spam folder."
                        )
                        if not os.getenv("SMTP_SERVER"):
                            st.info(
                                "ℹ️ Server Configuration Note: Automated outbound email delivery is not configured on this host "
                                "(`SMTP_SERVER` not set in `.env`). Store administrators can also reset user credentials using: `python reset_password.py`."
                            )

            st.markdown("---")
            st.markdown("**Step 2: Enter Code & New Password**")
            with st.form("confirm_reset_form", clear_on_submit=True):
                r_confirm_ident = st.text_input("Email or Username", key="r_confirm_ident")
                r_code = st.text_input("6-Digit Verification Code", max_chars=6, key="r_code")
                r_new_password = st.text_input("New Password (min 6 characters)", type="password", key="r_new_password")
                r_confirm_new_p = st.text_input("Confirm New Password", type="password", key="r_confirm_new_p")

                reset_btn = st.form_submit_button("🔄 Update Password & Enable Login", type="primary", use_container_width=True)
                if reset_btn:
                    ok, msg = database.verify_and_reset_password(r_confirm_ident, r_code, r_new_password, r_confirm_new_p)
                    if ok:
                        st.success(f"🎉 {msg}")
                    else:
                        st.error(f"❌ {msg}")

        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

# ---------------------------------------------------------
# User Authentication Enforcement
# ---------------------------------------------------------
if not database.has_admin():
    render_first_admin_setup()
    st.stop()

if not st.session_state.get("authenticated", False):
    render_auth_page()
    st.stop()

# =========================================================
# MAIN AUTHENTICATED SHOP MANAGEMENT APPLICATION
# =========================================================
current_user = st.session_state["user"]

# ---------------------------------------------------------
# Sidebar Navigation & User Profile
# ---------------------------------------------------------
with st.sidebar:
    st.markdown(
        f"""
        <div style="background: rgba(30, 41, 59, 0.7); padding: 14px 16px; border-radius: 12px; border: 1px solid rgba(255, 255, 255, 0.08); margin-bottom: 16px;">
            <div style="font-size: 0.75rem; text-transform: uppercase; color: #94a3b8; font-weight: 700; letter-spacing: 0.05em;">Current User</div>
            <div style="font-size: 1.05rem; font-weight: 800; color: #f8fafc; margin-top: 2px;">{current_user['full_name']}</div>
            <div style="display: flex; gap: 6px; margin-top: 6px;">
                <span class="pill-tag" style="color: #38bdf8; border-color: rgba(56, 189, 248, 0.3);">@{current_user['username']}</span>
                <span class="pill-tag" style="color: #10b981; border-color: rgba(16, 185, 129, 0.3);">{current_user['role'].upper()}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    deploy_info = get_deployment_status()
    if deploy_info["is_public"]:
        st.markdown(
            f"""
            <div style="background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.35); border-radius: 10px; padding: 10px 12px; margin-bottom: 14px;">
                <div style="font-size: 0.72rem; text-transform: uppercase; color: #10b981; font-weight: 700; letter-spacing: 0.04em;">🌐 Public HTTPS Active</div>
                <div style="font-size: 0.88rem; font-weight: 700; color: #f8fafc; margin-top: 2px;">
                    <code>{deploy_info['url']}</code>
                </div>
                <div style="font-size: 0.72rem; color: #94a3b8; margin-top: 4px;">
                    Accessible across cellular, mobile & desktop browsers.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"""
            <div style="background: rgba(56, 189, 248, 0.1); border: 1px solid rgba(56, 189, 248, 0.3); border-radius: 10px; padding: 10px 12px; margin-bottom: 14px;">
                <div style="font-size: 0.72rem; text-transform: uppercase; color: #38bdf8; font-weight: 700; letter-spacing: 0.04em;">💻 Local / Dev Access</div>
                <div style="font-size: 0.88rem; font-weight: 700; color: #f8fafc; margin-top: 2px;">
                    <code>{deploy_info['url']}</code>
                </div>
                <div style="font-size: 0.72rem; color: #94a3b8; margin-top: 4px;">
                    Public HTTPS deployment configuration active.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    app_mode = st.radio(
        "Navigation",
        [
            "📊 Dashboard",
            "📦 Products",
            "📋 Inventory & Stock Tracking",
            "🛒 Sales & Cashier POS",
            "📸 Shelf Vision Scanner",
            "📑 Reports & CSV Export",
            "👤 Account & Staff",
        ],
        index=0,
    )

    st.markdown("---")
    if st.button("🚪 Log Out", use_container_width=True):
        st.session_state["authenticated"] = False
        st.session_state["user"] = None
        st.session_state["pos_cart"] = []
        st.rerun()

    st.markdown("---")
    st.markdown(
        f"""
        <div style="font-size: 0.78rem; color: #64748b; line-height: 1.4;">
            <strong>StockGuard AI Enterprise</strong><br/>
            Database: SQLite (<code>{os.path.basename(database.DB_PATH)}</code>)<br/>
            Mode: {deploy_info['type']}<br/>
            Engine: YOLOv8n + PyTorch
        </div>
        """,
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------
# Top Header Banner
# ---------------------------------------------------------
deploy_header = get_deployment_status()
header_badge_style = "background: rgba(16, 185, 129, 0.2); color: #10b981; border: 1px solid rgba(16, 185, 129, 0.3);" if deploy_header["is_public"] else "background: rgba(56, 189, 248, 0.2); color: #38bdf8; border: 1px solid rgba(56, 189, 248, 0.3);"
header_badge_text = "🌐 PUBLIC HTTPS ACTIVE" if deploy_header["is_public"] else f"📱 ACCESS: {deploy_header['url']}"

st.markdown(
    f"""
    <div class="brand-banner">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px;">
            <div>
                <div class="brand-title">
                    <span>🛡️ StockGuard AI</span>
                    <span style="font-size: 0.8rem; font-weight: 700; padding: 4px 10px; border-radius: 6px; background: rgba(56, 189, 248, 0.2); color: #38bdf8; border: 1px solid rgba(56, 189, 248, 0.3);">
                        SHOP MANAGEMENT
                    </span>
                    <span style="font-size: 0.8rem; font-weight: 700; padding: 4px 10px; border-radius: 6px; {header_badge_style}">
                        {header_badge_text}
                    </span>
                </div>
                <p class="brand-sub">
                    Integrated Shop Inventory, Multi-Item Point of Sale, YOLO Computer Vision, and Real-Time Stock Audits.
                </p>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Fetch latest database state
products_df = database.get_products_df()
sales_df = database.get_sales_df()
stock_moves_df = database.get_stock_movements_df(100)

# =========================================================
# PAGE 1: DASHBOARD
# =========================================================
if app_mode == "📊 Dashboard":
    is_admin = current_user["role"] == "admin"
    if is_admin:
        st.markdown("<div class='section-title'>📊 Executive Store Dashboard & Global KPIs</div>", unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='section-title'>📊 Staff Console & Performance — {current_user['full_name']} (@{current_user['username']})</div>", unsafe_allow_html=True)

    # Calculate Dashboard Metrics
    total_prods = len(products_df)
    total_units = int(products_df["quantity"].sum()) if not products_df.empty else 0
    total_val = float(products_df["inventory_value"].sum()) if not products_df.empty else 0.0

    low_stock_df = products_df[products_df["is_low_stock"]] if not products_df.empty else pd.DataFrame()
    low_stock_count = len(low_stock_df)

    # Scoped sales for staff vs admin
    kpi_sales_df = sales_df if is_admin else (sales_df[sales_df["cashier_username"] == current_user["username"]] if not sales_df.empty else pd.DataFrame())
    total_sales_count = len(kpi_sales_df)
    total_revenue = float(kpi_sales_df["total_amount"].sum()) if not kpi_sales_df.empty else 0.0
    total_profit = float(kpi_sales_df["profit"].sum()) if not kpi_sales_df.empty else 0.0

    # Top KPI Row
    col_kpi1, col_kpi2, col_kpi3, col_kpi4, col_kpi5 = st.columns(5)
    with col_kpi1:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-title">Total Products</div>
                <div class="metric-val text-cyan">{total_prods}</div>
                <div class="metric-sub text-slate-400">Active SKUs in Catalog</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_kpi2:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-title">Total Stock Units</div>
                <div class="metric-val text-indigo">{total_units}</div>
                <div class="metric-sub text-slate-400">${total_val:,.2f} Inventory Value</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_kpi3:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-title">Sales Revenue</div>
                <div class="metric-val text-emerald">${total_revenue:,.2f}</div>
                <div class="metric-sub text-emerald">Profit: ${total_profit:,.2f}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_kpi4:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-title">Total Transactions</div>
                <div class="metric-val text-cyan">{total_sales_count}</div>
                <div class="metric-sub text-slate-400">Completed Orders</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col_kpi5:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-title">Low Stock Alerts</div>
                <div class="metric-val {'text-rose' if low_stock_count > 0 else 'text-emerald'}">{low_stock_count}</div>
                <div class="metric-sub text-rose">{low_stock_count} Products Need Restock</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")

    # Urgent Alert Notice
    if low_stock_count > 0:
        st.warning(
            f"⚠️ **Action Needed:** {low_stock_count} product(s) are at or below minimum threshold! "
            f"Check the **'Inventory & Stock Tracking'** page to restock."
        )

    # Charts Row
    col_chart1, col_chart2 = st.columns([3, 2])

    with col_chart1:
        if not products_df.empty:
            cat_summary = products_df.groupby("category").agg(
                Units=("quantity", "sum"),
                Value=("inventory_value", "sum")
            ).reset_index()

            fig_bar = px.bar(
                cat_summary,
                x="category",
                y="Units",
                color="category",
                text="Units",
                title="📦 Current Stock Volume by Category",
                color_discrete_sequence=px.colors.qualitative.Prism,
            )
            fig_bar.update_layout(template="plotly_dark", height=320, margin=dict(l=20, r=20, t=40, b=20), showlegend=False)
            st.plotly_chart(fig_bar, use_container_width=True)
        else:
            st.info("No product data available.")

    with col_chart2:
        if not sales_df.empty:
            pay_summary = sales_df.groupby("payment_method")["total_amount"].sum().reset_index()
            fig_pie = px.pie(
                pay_summary,
                names="payment_method",
                values="total_amount",
                title="💳 Revenue by Payment Method",
                hole=0.45,
                color_discrete_sequence=px.colors.qualitative.Safe,
            )
            fig_pie.update_layout(template="plotly_dark", height=320, margin=dict(l=20, r=20, t=40, b=20))
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.info("No sales transactions yet. Use the 'Sales & Cashier POS' tab to record sales.")

    st.markdown("---")

    # Recent Sales Table (Role-scoped)
    if is_admin:
        st.markdown("#### 🧾 Recent Store Sales Transactions (Store-Wide)")
        display_recent_sales = sales_df
    else:
        st.markdown(f"#### 🧾 My Recent Sales Transactions (Cashier: @{current_user['username']})")
        display_recent_sales = sales_df[sales_df["cashier_username"] == current_user["username"]] if not sales_df.empty else pd.DataFrame()

    if not display_recent_sales.empty:
        st.dataframe(
            display_recent_sales[["receipt_no", "customer_name", "total_amount", "profit", "payment_method", "cashier_username", "created_at"]].head(8),
            use_container_width=True,
            column_config={
                "receipt_no": st.column_config.TextColumn("Receipt No"),
                "customer_name": st.column_config.TextColumn("Customer"),
                "total_amount": st.column_config.NumberColumn("Total Amount", format="$%.2f"),
                "profit": st.column_config.NumberColumn("Profit", format="$%.2f"),
                "payment_method": st.column_config.TextColumn("Payment"),
                "cashier_username": st.column_config.TextColumn("Cashier"),
                "created_at": st.column_config.TextColumn("Date & Time"),
            }
        )
    else:
        st.info("No sales records found for this account. Ring up customer purchases in the POS tab to see them here.")

# =========================================================
# PAGE 2: PRODUCT MANAGEMENT
# =========================================================
elif app_mode == "📦 Products":
    st.markdown("<div class='section-title'>📦 Product Catalog & Inventory Management</div>", unsafe_allow_html=True)

    prod_tab1, prod_tab2, prod_tab3, prod_tab4 = st.tabs([
        "📋 View All Products",
        "➕ Add New Product",
        "✏️ Edit Product",
        "🗑️ Delete Product",
    ])

    # Tab 1: Product List with Search & Filtering
    with prod_tab1:
        col_search1, col_search2 = st.columns([3, 1])
        with col_search1:
            search_query = st.text_input("🔍 Search Products (SKU or Name):", placeholder="Type SKU or product name...").strip()
        with col_search2:
            cat_list = ["All"] + sorted(products_df["category"].unique().tolist()) if not products_df.empty else ["All"]
            cat_filter = st.selectbox("Filter Category:", cat_list)

        filtered_prods = database.get_products_df(search_query=search_query, category=cat_filter)

        st.dataframe(
            filtered_prods[["id", "sku", "name", "category", "cost_price", "selling_price", "quantity", "min_stock_level", "max_capacity", "inventory_value", "profit_margin_pct", "yolo_mapping"]],
            use_container_width=True,
            column_config={
                "id": st.column_config.NumberColumn("ID", width="small"),
                "sku": st.column_config.TextColumn("SKU Code", width="medium"),
                "name": st.column_config.TextColumn("Product Name", width="large"),
                "cost_price": st.column_config.NumberColumn("Cost Price", format="$%.2f"),
                "selling_price": st.column_config.NumberColumn("Selling Price", format="$%.2f"),
                "quantity": st.column_config.NumberColumn("On-Hand Stock"),
                "min_stock_level": st.column_config.NumberColumn("Min Safe Stock"),
                "max_capacity": st.column_config.NumberColumn("Max Capacity"),
                "inventory_value": st.column_config.NumberColumn("Total Value", format="$%.2f"),
                "profit_margin_pct": st.column_config.NumberColumn("Margin", format="%.1f%%"),
                "yolo_mapping": st.column_config.TextColumn("YOLO Class Tag"),
            }
        )

    # Tab 2: Add New Product
    with prod_tab2:
        st.markdown("#### ➕ Register New Product in Catalog")
        if current_user["role"] != "admin":
            st.warning("🔒 Staff Access Mode: Registering new catalog products is restricted to Administrators.")
            st.info("Staff members have catalog lookup and restocking privileges. To restock existing items, navigate to '📋 Inventory & Stock Tracking'.")
        else:
            with st.form("add_product_form", clear_on_submit=True):
                f_col1, f_col2, f_col3 = st.columns(3)
                with f_col1:
                    new_sku = st.text_input("SKU Code (e.g. BEV-COK-01)", placeholder="Unique SKU code").strip().upper()
                    new_name = st.text_input("Product Name", placeholder="e.g. Classic Sparkling Cola").strip()
                    new_category = st.selectbox("Category", ["Beverages", "Fresh Produce", "Packaged Snacks", "Pantry", "Personal Care", "Media", "General Merchandise"])
                with f_col2:
                    new_cost = st.number_input("Cost Price ($)", min_value=0.0, max_value=10000.0, value=1.00, step=0.1)
                    new_price = st.number_input("Selling Price ($)", min_value=0.01, max_value=10000.0, value=2.49, step=0.1)
                    new_qty = st.number_input("Initial On-Hand Stock", min_value=0, max_value=100000, value=40, step=1)
                with f_col3:
                    new_min_t = st.number_input("Minimum Safe Stock Level", min_value=1, max_value=5000, value=10, step=1)
                    new_max_c = st.number_input("Shelf / Display Capacity", min_value=1, max_value=10000, value=50, step=1)
                    new_yolo = st.text_input("YOLO Vision Tag", value="bottle", help="Pretrained class: bottle, cup, apple, banana, orange, bowl, book, etc.").strip().lower()

                submit_add = st.form_submit_button("💾 Save Product to SQLite Database", type="primary", use_container_width=True)

                if submit_add:
                    if current_user["role"] != "admin":
                        st.error("Server-side authorization check failed: Administrator role required.")
                        st.stop()
                    if not new_sku or not new_name:
                        st.error("SKU Code and Product Name are required.")
                    elif new_price <= 0:
                        st.error("Selling price must be greater than zero.")
                    else:
                        ok, msg = database.add_product(
                            sku=new_sku,
                            name=new_name,
                            category=new_category,
                            cost_price=new_cost,
                            selling_price=new_price,
                            quantity=new_qty,
                            min_stock_level=new_min_t,
                            max_capacity=new_max_c,
                            yolo_mapping=new_yolo,
                            username=current_user["username"],
                        )
                        if ok:
                            st.success(f"🎉 {msg}")
                            st.rerun()
                        else:
                            st.error(msg)

    # Tab 3: Edit Product
    with prod_tab3:
        st.markdown("#### ✏️ Update Product Details & Prices")
        if current_user["role"] != "admin":
            st.warning("🔒 Staff Access Mode: Modifying master SKU definitions and wholesale cost prices is restricted to Administrators.")
            st.info("To add shipment quantities or update shelf facings, use the '📋 Inventory & Stock Tracking' tab.")
        elif not products_df.empty:
            edit_options = {f"{r['sku']} - {r['name']} (ID: {r['id']})": r["id"] for _, r in products_df.iterrows()}
            selected_edit_label = st.selectbox("Select Product to Modify:", list(edit_options.keys()))
            target_prod_id = edit_options[selected_edit_label]

            selected_row = products_df[products_df["id"] == target_prod_id].iloc[0]

            with st.form("edit_product_form"):
                e_col1, e_col2, e_col3 = st.columns(3)
                with e_col1:
                    e_sku = st.text_input("SKU Code", value=selected_row["sku"]).strip().upper()
                    e_name = st.text_input("Product Name", value=selected_row["name"]).strip()
                    cat_index = ["Beverages", "Fresh Produce", "Packaged Snacks", "Pantry", "Personal Care", "Media", "General Merchandise"].index(selected_row["category"]) if selected_row["category"] in ["Beverages", "Fresh Produce", "Packaged Snacks", "Pantry", "Personal Care", "Media", "General Merchandise"] else 0
                    e_cat = st.selectbox("Category", ["Beverages", "Fresh Produce", "Packaged Snacks", "Pantry", "Personal Care", "Media", "General Merchandise"], index=cat_index)
                with e_col2:
                    e_cost = st.number_input("Cost Price ($)", min_value=0.0, max_value=10000.0, value=float(selected_row["cost_price"]), step=0.1)
                    e_price = st.number_input("Selling Price ($)", min_value=0.01, max_value=10000.0, value=float(selected_row["selling_price"]), step=0.1)
                    e_qty = st.number_input("Current Stock Quantity", min_value=0, max_value=100000, value=int(selected_row["quantity"]), step=1)
                with e_col3:
                    e_min = st.number_input("Min Safe Stock", min_value=1, max_value=5000, value=int(selected_row["min_stock_level"]), step=1)
                    e_max = st.number_input("Max Capacity", min_value=1, max_value=10000, value=int(selected_row["max_capacity"]), step=1)
                    e_yolo = st.text_input("YOLO Vision Tag", value=str(selected_row["yolo_mapping"] or "")).strip().lower()

                submit_edit = st.form_submit_button("💾 Save Changes", type="primary", use_container_width=True)
                if submit_edit:
                    if current_user["role"] != "admin":
                        st.error("Server-side authorization check failed: Administrator role required.")
                        st.stop()
                    ok, msg = database.update_product(
                        product_id=target_prod_id,
                        sku=e_sku,
                        name=e_name,
                        category=e_cat,
                        cost_price=e_cost,
                        selling_price=e_price,
                        quantity=e_qty,
                        min_stock_level=e_min,
                        max_capacity=e_max,
                        yolo_mapping=e_yolo,
                        username=current_user["username"],
                    )
                    if ok:
                        st.success(f"✅ {msg}")
                        st.rerun()
                    else:
                        st.error(msg)
        else:
            st.info("No products available to edit.")

    # Tab 4: Delete Product
    with prod_tab4:
        st.markdown("#### 🗑️ Remove Product from Database")
        if current_user["role"] != "admin":
            st.error("🔒 Access Denied: Only Administrators can permanently remove products from the catalog.")
            st.info("Staff members have view and restocking privileges. Please ask a store administrator if an item needs removal.")
        elif not products_df.empty:
            del_options = {f"{r['sku']} - {r['name']} (Stock: {r['quantity']})": r["id"] for _, r in products_df.iterrows()}
            selected_del_label = st.selectbox("Select Product to Delete:", list(del_options.keys()))
            confirm_delete = st.checkbox("I confirm that I want to delete this product and its catalog record.")

            if st.button("❌ Permanently Delete Product", type="secondary"):
                if current_user["role"] != "admin":
                    st.error("Server-side authorization check failed: Administrator role required.")
                    st.stop()
                if confirm_delete and selected_del_label:
                    target_id = del_options[selected_del_label]
                    ok, msg = database.delete_product(target_id, username=current_user["username"])
                    if ok:
                        st.success(f"✅ {msg}")
                        st.rerun()
                    else:
                        st.error(msg)
                else:
                    st.warning("Please check the confirmation box before deleting.")
        else:
            st.info("No products available to delete.")

# =========================================================
# PAGE 3: INVENTORY & STOCK TRACKING
# =========================================================
elif app_mode == "📋 Inventory & Stock Tracking":
    st.markdown("<div class='section-title'>📋 Inventory Tracking & Stock Movements Ledger</div>", unsafe_allow_html=True)

    inv_tab1, inv_tab2, inv_tab3 = st.tabs([
        "🚨 Low-Stock Alerts & Quick Restock",
        "📜 Stock Movement History",
        "📦 Complete Stock Overview",
    ])

    # Tab 1: Low-Stock Alerts & Restock
    with inv_tab1:
        st.markdown("#### ⚠️ Active Low-Stock Alerts (`quantity <= min_stock_level`)")
        low_stock_prods = products_df[products_df["is_low_stock"]] if not products_df.empty else pd.DataFrame()

        if not low_stock_prods.empty:
            for _, row in low_stock_prods.iterrows():
                col_al1, col_al2, col_al3 = st.columns([3, 1, 1])
                with col_al1:
                    st.error(
                        f"**CRITICAL LOW STOCK:** `{row['name']}` (SKU: `{row['sku']}`) has **{row['quantity']} units** remaining "
                        f"(Safe Threshold: {row['min_stock_level']}). Retail Value: ${row['inventory_value']:.2f}."
                    )
                with col_al2:
                    if st.button(f"⚡ Restock +25 ({row['sku']})", key=f"quick_restock_25_{row['id']}"):
                        ok, msg = database.restock_product(row['id'], 25, reason="Quick Restock +25", username=current_user["username"])
                        if ok:
                            st.success(msg)
                            st.rerun()
                with col_al3:
                    if st.button(f"📦 Restock +50 ({row['sku']})", key=f"quick_restock_50_{row['id']}"):
                        ok, msg = database.restock_product(row['id'], 50, reason="Quick Restock +50", username=current_user["username"])
                        if ok:
                            st.success(msg)
                            st.rerun()
        else:
            st.success("🟢 **All Products in Healthy Stock!** No products are currently below their minimum thresholds.")

        st.markdown("---")
        st.markdown("#### ⚡ Custom Quantity Restock")
        if not products_df.empty:
            with st.form("custom_restock_form"):
                cr_col1, cr_col2, cr_col3 = st.columns([2, 1, 2])
                with cr_col1:
                    r_opts = {f"{r['sku']} - {r['name']} (Current: {r['quantity']})": r["id"] for _, r in products_df.iterrows()}
                    chosen_r_label = st.selectbox("Select Product:", list(r_opts.keys()))
                with cr_col2:
                    r_qty = st.number_input("Units to Add:", min_value=1, max_value=50000, value=20, step=1)
                with cr_col3:
                    r_reason = st.text_input("Restock Reason / PO #:", value="Supplier Delivery")

                if st.form_submit_button("📥 Receive & Update Stock", type="primary", use_container_width=True):
                    target_prod_id = r_opts[chosen_r_label]
                    ok, msg = database.restock_product(target_prod_id, r_qty, reason=r_reason, username=current_user["username"])
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    # Tab 2: Stock Movements History Ledger
    with inv_tab2:
        st.markdown("#### 📜 Audit Trail: All Stock Changes & Movements")
        st.markdown("Every sale, manual adjustment, initial stock setup, or supplier restock is logged permanently below.")
        
        if not stock_moves_df.empty:
            st.dataframe(
                stock_moves_df,
                use_container_width=True,
                column_config={
                    "id": st.column_config.NumberColumn("ID", width="small"),
                    "created_at": st.column_config.TextColumn("Date & Time"),
                    "sku": st.column_config.TextColumn("SKU"),
                    "product_name": st.column_config.TextColumn("Product"),
                    "change_type": st.column_config.TextColumn("Change Type"),
                    "quantity_change": st.column_config.NumberColumn("Qty Change"),
                    "previous_stock": st.column_config.NumberColumn("Prev Stock"),
                    "new_stock": st.column_config.NumberColumn("New Stock"),
                    "reason": st.column_config.TextColumn("Notes / Reference"),
                    "user_username": st.column_config.TextColumn("User"),
                }
            )
        else:
            st.info("No stock movements logged yet.")

    # Tab 3: Complete Stock Overview
    with inv_tab3:
        st.markdown("#### 📦 Complete Stock Level Matrix")
        st.dataframe(
            products_df[["sku", "name", "category", "quantity", "min_stock_level", "max_capacity", "cost_price", "selling_price", "inventory_value"]],
            use_container_width=True,
            column_config={
                "cost_price": st.column_config.NumberColumn("Cost Price", format="$%.2f"),
                "selling_price": st.column_config.NumberColumn("Selling Price", format="$%.2f"),
                "inventory_value": st.column_config.NumberColumn("Inventory Valuation", format="$%.2f"),
            }
        )

# =========================================================
# PAGE 4: SALES & CASHIER POS (MULTI-PRODUCT CART)
# =========================================================
elif app_mode == "🛒 Sales & Cashier POS":
    st.markdown("<div class='section-title'>🛒 Point of Sale (POS) — Multi-Product Checkout</div>", unsafe_allow_html=True)
    st.markdown("Add multiple items to the customer's cart, apply optional discounts or taxes, and complete checkout. Stock is automatically deducted.")

    pos_col_left, pos_col_right = st.columns([1, 1], gap="medium")

    # LEFT PANEL: Add Items to Cart
    with pos_col_left:
        st.markdown("#### 🔍 Select Products to Add")
        if not products_df.empty:
            # Map products
            pos_prod_options = {
                f"{r['sku']} - {r['name']} | Price: ${r['selling_price']:.2f} (In Stock: {r['quantity']})": r["id"]
                for _, r in products_df.iterrows()
            }
            selected_pos_label = st.selectbox("Choose Product:", list(pos_prod_options.keys()))
            selected_pos_id = pos_prod_options[selected_pos_label]
            selected_prod_data = products_df[products_df["id"] == selected_pos_id].iloc[0]

            available_stock = int(selected_prod_data["quantity"])

            # Check quantity currently in cart
            existing_cart_qty = sum(item["quantity"] for item in st.session_state["pos_cart"] if item["product_id"] == selected_pos_id)
            remaining_available = max(0, available_stock - existing_cart_qty)

            st.markdown(
                f"""
                <div style="background: rgba(30, 41, 59, 0.5); padding: 10px 14px; border-radius: 8px; margin-bottom: 12px; border: 1px solid rgba(255, 255, 255, 0.05);">
                    <strong>SKU:</strong> <code>{selected_prod_data['sku']}</code> | 
                    <strong>Price:</strong> <span style="color: #38bdf8; font-weight: bold;">${selected_prod_data['selling_price']:.2f}</span> | 
                    <strong>Stock Available:</strong> <span style="color: {'#10b981' if remaining_available > 0 else '#f43f5e'}; font-weight: bold;">{remaining_available} units</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            add_qty = st.number_input("Quantity to Add:", min_value=1, max_value=max(1, remaining_available), value=1, step=1)

            col_add_btn, col_clear_btn = st.columns([2, 1])
            with col_add_btn:
                if st.button("➕ Add to Cart", type="primary", use_container_width=True, disabled=(remaining_available <= 0)):
                    if add_qty > remaining_available:
                        st.error(f"Cannot add {add_qty} units! Only {remaining_available} units available.")
                    else:
                        # Check if already in cart
                        found = False
                        for item in st.session_state["pos_cart"]:
                            if item["product_id"] == selected_pos_id:
                                item["quantity"] += add_qty
                                item["total_price"] = round(item["quantity"] * item["unit_price"], 2)
                                found = True
                                break
                        if not found:
                            st.session_state["pos_cart"].append({
                                "product_id": selected_pos_id,
                                "sku": selected_prod_data["sku"],
                                "name": selected_prod_data["name"],
                                "quantity": add_qty,
                                "unit_price": float(selected_prod_data["selling_price"]),
                                "unit_cost": float(selected_prod_data["cost_price"]),
                                "total_price": round(add_qty * float(selected_prod_data["selling_price"]), 2),
                            })
                        st.success(f"Added {add_qty}x {selected_prod_data['name']} to cart!")
                        st.rerun()

            with col_clear_btn:
                if st.button("🗑️ Clear Cart", use_container_width=True):
                    st.session_state["pos_cart"] = []
                    st.rerun()

        else:
            st.info("No products available to sell.")

    # RIGHT PANEL: Cart & Checkout
    with pos_col_right:
        st.markdown("#### 🛒 Customer Shopping Cart")
        
        if st.session_state["pos_cart"]:
            cart_df = pd.DataFrame(st.session_state["pos_cart"])
            st.dataframe(
                cart_df[["sku", "name", "unit_price", "quantity", "total_price"]],
                use_container_width=True,
                column_config={
                    "sku": st.column_config.TextColumn("SKU"),
                    "name": st.column_config.TextColumn("Product"),
                    "unit_price": st.column_config.NumberColumn("Unit Price", format="$%.2f"),
                    "quantity": st.column_config.NumberColumn("Qty"),
                    "total_price": st.column_config.NumberColumn("Line Total", format="$%.2f"),
                }
            )

            # Cart Subtotal
            cart_subtotal = round(sum(item["total_price"] for item in st.session_state["pos_cart"]), 2)

            col_disc, col_tax = st.columns(2)
            with col_disc:
                discount_val = st.number_input("Discount ($):", min_value=0.0, max_value=float(cart_subtotal), value=0.0, step=0.5)
            with col_tax:
                tax_pct = st.number_input("Tax Rate (%):", min_value=0.0, max_value=50.0, value=0.0, step=0.5)

            tax_amount = round((max(0.0, cart_subtotal - discount_val)) * (tax_pct / 100.0), 2)
            grand_total = round(max(0.0, cart_subtotal - discount_val) + tax_amount, 2)

            col_cust, col_pay = st.columns(2)
            with col_cust:
                customer_name = st.text_input("Customer Name / Phone:", value="Walk-in Customer")
            with col_pay:
                payment_method = st.selectbox("Payment Method:", ["Cash", "Credit / Debit Card", "UPI / Digital", "Store Credit"])

            pos_notes = st.text_input("Receipt Note:", placeholder="e.g. Counter 1 cashier note")

            # Checkout Total Display
            st.markdown(
                f"""
                <div style="background: rgba(15, 23, 42, 0.8); border: 1px solid rgba(56, 189, 248, 0.3); border-radius: 10px; padding: 14px 18px; margin: 12px 0;">
                    <div style="display: flex; justify-content: space-between; font-size: 0.95rem; color: #94a3b8;">
                        <span>Subtotal:</span>
                        <span>${cart_subtotal:,.2f}</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; font-size: 0.95rem; color: #f43f5e;">
                        <span>Discount:</span>
                        <span>-${discount_val:,.2f}</span>
                    </div>
                    <div style="display: flex; justify-content: space-between; font-size: 0.95rem; color: #38bdf8;">
                        <span>Tax ({tax_pct}%):</span>
                        <span>+${tax_amount:,.2f}</span>
                    </div>
                    <hr style="border-color: rgba(255, 255, 255, 0.1); margin: 8px 0;" />
                    <div style="display: flex; justify-content: space-between; font-size: 1.4rem; font-weight: 800; color: #10b981;">
                        <span>Grand Total:</span>
                        <span>${grand_total:,.2f}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if st.button("💳 Complete Transaction & Deduct Stock", type="primary", use_container_width=True):
                ok, receipt_data, msg = database.process_multi_item_sale(
                    cart_items=st.session_state["pos_cart"],
                    payment_method=payment_method,
                    customer_name=customer_name,
                    cashier_username=current_user["username"],
                    discount_amount=discount_val,
                    tax_rate_pct=tax_pct,
                    notes=pos_notes,
                )
                if ok:
                    st.success(f"🎉 {msg}")
                    st.session_state["last_receipt"] = receipt_data
                    st.session_state["pos_cart"] = []
                    st.rerun()
                else:
                    st.error(f"❌ {msg}")

        else:
            st.info("Shopping cart is empty. Select products on the left and click 'Add to Cart'.")

    # DISPLAY RECEIPT IF AVAILABLE
    if st.session_state.get("last_receipt"):
        st.markdown("---")
        rec = st.session_state["last_receipt"]
        st.markdown("### 🧾 Official Sales Receipt")

        receipt_lines = [
            f"==================================================",
            f"               STOCKGUARD AI STORE                ",
            f"          Official Sales & Audit Receipt          ",
            f"==================================================",
            f"Receipt No   : {rec['receipt_no']}",
            f"Date & Time  : {rec['date']}",
            f"Cashier      : {rec['cashier']}",
            f"Customer     : {rec['customer']}",
            f"Payment Mode : {rec['payment_method']}",
            f"--------------------------------------------------",
            f"{'Item':<24} {'Qty':>4}  {'Price':>8}  {'Total':>9}",
            f"--------------------------------------------------",
        ]
        for it in rec["items"]:
            name_snip = it['name'][:24]
            receipt_lines.append(f"{name_snip:<24} {it['quantity']:>4}  ${it['unit_price']:>7.2f}  ${it['total_price']:>8.2f}")

        receipt_lines.extend([
            f"--------------------------------------------------",
            f"{'Subtotal:':<38} ${rec['subtotal']:>9.2f}",
            f"{'Discount:':<38} -${rec['discount']:>8.2f}",
            f"{'Tax:':<38} +${rec['tax']:>8.2f}",
            f"--------------------------------------------------",
            f"{'GRAND TOTAL:':<38} ${rec['grand_total']:>9.2f}",
            f"==================================================",
            f"       Thank you for shopping with us!            ",
            f"==================================================",
        ])
        receipt_text = "\n".join(receipt_lines)

        st.markdown(f"<div class='receipt-box'><pre>{receipt_text}</pre></div>", unsafe_allow_html=True)

        col_rc_dl, col_rc_close = st.columns([2, 1])
        with col_rc_dl:
            st.download_button(
                label="📥 Download Printable Receipt (TXT)",
                data=receipt_text,
                file_name=f"Receipt_{rec['receipt_no']}.txt",
                mime="text/plain",
                type="primary",
            )
        with col_rc_close:
            if st.button("✖️ Dismiss Receipt"):
                st.session_state["last_receipt"] = None
                st.rerun()

# =========================================================
# PAGE 5: SHELF VISION SCANNER (YOLOv8 AI)
# =========================================================
elif app_mode == "📸 Shelf Vision Scanner":
    st.markdown("<div class='section-title'>📸 Computer Vision Shelf Scanner (YOLOv8 Pretrained)</div>", unsafe_allow_html=True)
    st.markdown("Scan retail shelves to detect items, count facing stock, identify empty shelf gaps, and sync vision counts into the database.")

    input_source = st.radio(
        "Choose Shelf Imagery Source:",
        ["🚀 Quick Demo Mode (Preloaded Retail Scenes)", "📁 Upload Shelf Photo", "📷 Capture via Camera"],
        horizontal=True,
    )

    loaded_image = None
    source_name = "User Input"

    if input_source == "🚀 Quick Demo Mode (Preloaded Retail Scenes)":
        selected_demo_key = st.selectbox("Select Scenario:", list(DEMO_PROFILES.keys()), index=0)
        demo_meta = DEMO_PROFILES[selected_demo_key]
        demo_img_path = demo_meta["file"]

        st.markdown(f"**Section:** `{demo_meta['section']}` | **Description:** {demo_meta['description']}")

        if os.path.exists(demo_img_path):
            loaded_image = Image.open(demo_img_path).convert("RGB")
            source_name = f"Demo: {selected_demo_key}"
        else:
            st.error(f"Demo image not found at `{demo_img_path}`.")

    elif input_source == "📁 Upload Shelf Photo":
        uploaded_file = st.file_uploader("Upload clear shelf photo (JPG, PNG, WEBP):", type=["jpg", "jpeg", "png", "webp"])
        if uploaded_file is not None:
            loaded_image = Image.open(uploaded_file).convert("RGB")
            source_name = uploaded_file.name

    elif input_source == "📷 Capture via Camera":
        camera_photo = st.camera_input("Snap shelf photo using webcam")
        if camera_photo is not None:
            loaded_image = Image.open(camera_photo).convert("RGB")
            source_name = "Webcam Live Capture"

    # Vision Execution
    if loaded_image is not None:
        col_v_run, col_v_sync = st.columns([2, 2])
        with col_v_run:
            run_yolo = st.button("⚡ Run YOLO Vision Audit", type="primary", use_container_width=True)

        if run_yolo:
            with st.spinner("🤖 YOLOv8 scanning retail items..."):
                t_start = time.time()
                yolo_model = load_yolo_model("yolov8n.pt")
                results = yolo_model.predict(source=loaded_image, conf=0.25, iou=0.45, verbose=False)
                t_infer = (time.time() - t_start) * 1000
                res = results[0]

                boxes = res.boxes
                detections_list = []
                counts_by_class = {}

                for i, box in enumerate(boxes):
                    cls_id = int(box.cls[0])
                    class_name = yolo_model.names[cls_id]
                    if class_name == "person":
                        continue
                    conf = float(box.conf[0])
                    xyxy = [float(coord) for coord in box.xyxy[0]]

                    counts_by_class[class_name] = counts_by_class.get(class_name, 0) + 1
                    detections_list.append({
                        "ID": i + 1,
                        "Class": class_name,
                        "Confidence": f"{conf:.2%}",
                        "BBox": [round(c, 1) for c in xyxy],
                    })

                annotated_np = res.plot()
                annotated_img = Image.fromarray(annotated_np[..., ::-1])

                st.session_state["source_image"] = loaded_image
                st.session_state["annotated_image"] = annotated_img
                st.session_state["detection_summary"] = counts_by_class
                st.session_state["raw_detections"] = detections_list
                st.session_state["last_scan_meta"] = {
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "inference_ms": round(t_infer, 1),
                    "total_items": len(detections_list),
                    "shelf_name": source_name,
                }

                # Auto-sync to database
                database.sync_yolo_detections_to_db(counts_by_class, location=source_name, username=current_user["username"])
                st.success(f"🎉 Found {len(detections_list)} retail objects in {t_infer:.1f} ms and synced to database!")
                st.rerun()

    # Display Results if available
    if st.session_state["annotated_image"] is not None:
        st.markdown("---")
        meta = st.session_state["last_scan_meta"]
        st.markdown(
            f"""
            <div style="margin-bottom: 10px;">
                <span class="pill-tag">📍 Source: {meta.get('shelf_name', 'Shelf')}</span>
                <span class="pill-tag">⏱️ Inference: {meta.get('inference_ms', 0)} ms</span>
                <span class="pill-tag">📦 Detected: {meta.get('total_items', 0)} units</span>
                <span class="pill-tag">🕒 Timestamp: {meta.get('timestamp', '')}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        v_tab1, v_tab2, v_tab3, v_tab4, v_tab5 = st.tabs([
            "🎯 Annotated Detections",
            "📷 Original Image",
            "📊 Detection Breakdown",
            "🚨 Shelf Discrepancy Matrix",
            "🔬 Accuracy & Verification Guide",
        ])
        with v_tab1:
            st.image(st.session_state["annotated_image"], use_container_width=True, caption="YOLOv8 Bounding Boxes & Confidence Labels")
        with v_tab2:
            st.image(st.session_state["source_image"], use_container_width=True, caption="Original Shelf Photo")
        with v_tab3:
            summary = st.session_state["detection_summary"]
            if summary:
                s_df = pd.DataFrame([{"Class": k.capitalize(), "Count": v} for k, v in summary.items()]).sort_values(by="Count", ascending=False)
                fig_v = px.bar(s_df, x="Class", y="Count", color="Count", text="Count", title="Detected Classes Count")
                fig_v.update_layout(template="plotly_dark", height=320)
                st.plotly_chart(fig_v, use_container_width=True)
            else:
                st.info("No items detected in scan.")

        with v_tab4:
            st.markdown("#### 🚨 Real-Time Shelf Discrepancy Audit Matrix")
            st.markdown("Compares YOLO detected shelf facings against expected planogram counts and database catalog stock.")
            fresh_prods = database.get_products_df()
            if not fresh_prods.empty:
                disc_rows = []
                for _, p_row in fresh_prods.iterrows():
                    mapping = (p_row.get("yolo_mapping") or "").strip().lower()
                    det = int(p_row.get("detected_shelf_count", 0))
                    exp = int(p_row.get("expected_shelf_count", 0))
                    inv = int(p_row.get("quantity", 0))

                    if not mapping:
                        status = "⚪ Unmapped (Custom Packaging)"
                    elif det < exp:
                        status = f"⚠️ Facing Shortage (-{exp - det})"
                    elif det > exp:
                        status = f"🔵 Facing Surplus (+{det - exp})"
                    else:
                        status = "🟢 Optimal Facings"

                    disc_rows.append({
                        "SKU": p_row["sku"],
                        "Product Name": p_row["name"],
                        "Category": p_row["category"],
                        "YOLO Tag": mapping if mapping else "(No COCO Mapping)",
                        "Detected Facings": det if mapping else "N/A",
                        "Expected Facings": exp,
                        "Warehouse Stock": inv,
                        "Audit Status": status,
                    })
                disc_df = pd.DataFrame(disc_rows)
                st.dataframe(disc_df, use_container_width=True)
            else:
                st.info("No products registered in catalog.")

        with v_tab5:
            st.markdown("#### 🔬 AI Vision Limitations & Manual Verification Protocol")
            st.warning(
                "⚠️ **Pretrained AI Accuracy Limitations Notice:**\n\n"
                "- **No 100% Accuracy Claim:** Detection accuracy varies based on shelf lighting, packaging glare, "
                "partial physical occlusions, and camera resolution.\n"
                "- **Class Recognition Scope:** Pretrained YOLOv8 identifies general COCO categories (e.g. `bottle`, `cup`, "
                "`banana`, `apple`, `orange`, `bowl`, `book`). It **cannot** differentiate specific branded snack packaging "
                "without custom fine-tuning.\n"
                "- **Stack Depth Blind Spots:** A standard 2D shelf camera captures visible front facings only. "
                "Items stored directly behind front rows are naturally occluded.\n\n"
                "**📋 Recommended Store Verification Protocol:**\n"
                "1. Treat YOLO scanner counts as **rapid discrepancy indicators**, not final financial inventory.\n"
                "2. When a shortage alert is flagged, store staff must conduct a physical spot check on that shelf bay.\n"
                "3. Perform manual adjustments in the **Inventory** tab before committing purchase orders or write-offs."
            )

# =========================================================
# PAGE 6: REPORTS & CSV EXPORT
# =========================================================
elif app_mode == "📑 Reports & CSV Export":
    st.markdown("<div class='section-title'>📑 Reports, Sales Analytics & CSV Export</div>", unsafe_allow_html=True)
    st.markdown("Search and filter sales transactions by date range and payment method. Export complete data for accounting or spreadsheets.")

    # Filter Controls (Role-aware: Staff view their own transactions; Admin views all)
    if current_user["role"] == "admin":
        users_df = database.get_users_df()
        cashier_list = ["All Cashiers"] + sorted(users_df["username"].tolist()) if not users_df.empty else ["All Cashiers"]
        col_f1, col_f2, col_f3, col_f4 = st.columns(4)
        with col_f1:
            start_d = st.date_input("Start Date:", value=date.today() - pd.Timedelta(days=30))
        with col_f2:
            end_d = st.date_input("End Date:", value=date.today())
        with col_f3:
            filter_pay = st.selectbox("Payment Method:", ["All", "Cash", "Credit / Debit Card", "UPI / Digital", "Store Credit"])
        with col_f4:
            filter_cashier = st.selectbox("Cashier Filter:", cashier_list)
        cashier_filter = None if filter_cashier == "All Cashiers" else filter_cashier
    else:
        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            start_d = st.date_input("Start Date:", value=date.today() - pd.Timedelta(days=30))
        with col_f2:
            end_d = st.date_input("End Date:", value=date.today())
        with col_f3:
            filter_pay = st.selectbox("Payment Method:", ["All", "Cash", "Credit / Debit Card", "UPI / Digital", "Store Credit"])
        cashier_filter = current_user["username"]
        st.info(f"🔒 **Staff Access:** Showing only sales transactions processed by your account (**{current_user['full_name']} / @{current_user['username']}**).")

    filtered_sales = database.get_sales_df(start_date=start_d, end_date=end_d, payment_method=filter_pay, cashier_username=cashier_filter)

    # Summary KPIs
    tot_orders = len(filtered_sales)
    tot_rev = float(filtered_sales["total_amount"].sum()) if not filtered_sales.empty else 0.0
    tot_prof = float(filtered_sales["profit"].sum()) if not filtered_sales.empty else 0.0
    avg_order = (tot_rev / tot_orders) if tot_orders > 0 else 0.0

    r_col1, r_col2, r_col3, r_col4 = st.columns(4)
    with r_col1:
        st.metric("Orders", tot_orders)
    with r_col2:
        st.metric("Total Revenue", f"${tot_rev:,.2f}")
    with r_col3:
        st.metric("Total Net Profit", f"${tot_prof:,.2f}")
    with r_col4:
        st.metric("Avg Order Value", f"${avg_order:,.2f}")

    st.markdown("---")
    st.markdown("#### 🧾 Filtered Sales Ledger")
    st.dataframe(
        filtered_sales,
        use_container_width=True,
        column_config={
            "total_amount": st.column_config.NumberColumn("Total", format="$%.2f"),
            "profit": st.column_config.NumberColumn("Profit", format="$%.2f"),
        }
    )

    st.markdown("---")
    st.markdown("#### 📥 One-Click CSV Report Downloads")
    dl_col1, dl_col2, dl_col3 = st.columns(3)

    with dl_col1:
        sales_csv = filtered_sales.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Export Sales Report (CSV)",
            data=sales_csv,
            file_name=f"StockGuard_Sales_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            type="primary",
            use_container_width=True,
        )

    with dl_col2:
        prod_csv = products_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Export Products Catalog (CSV)",
            data=prod_csv,
            file_name=f"StockGuard_Products_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with dl_col3:
        moves_csv = stock_moves_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Export Stock Movements (CSV)",
            data=moves_csv,
            file_name=f"StockGuard_Stock_Movements_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True,
        )

# =========================================================
# PAGE 7: ACCOUNT & STAFF MANAGEMENT
# =========================================================
elif app_mode == "👤 Account & Staff":
    st.markdown("<div class='section-title'>👤 Account Details & Staff Management</div>", unsafe_allow_html=True)

    col_u_left, col_u_right = st.columns(2)

    with col_u_left:
        st.markdown("#### 🔑 Change Password")
        with st.form("change_pass_form", clear_on_submit=True):
            old_p = st.text_input("Current Password", type="password")
            new_p = st.text_input("New Password (min 6 chars)", type="password")
            confirm_new_p = st.text_input("Confirm New Password", type="password")

            if st.form_submit_button("Update Password", type="primary", use_container_width=True):
                if not old_p or not new_p:
                    st.error("Please fill in all password fields.")
                elif len(new_p) < 6:
                    st.error("New password must be at least 6 characters.")
                elif new_p != confirm_new_p:
                    st.error("New passwords do not match.")
                else:
                    ok, msg = database.change_password(current_user["username"], old_p, new_p)
                    if ok:
                        st.success(f"✅ {msg}")
                    else:
                        st.error(f"❌ {msg}")

    with col_u_right:
        if current_user["role"] == "admin":
            st.markdown("#### 👥 Create New Staff / Cashier Account")
            st.caption("Only Administrators can register new user accounts or grant Admin roles.")
            with st.form("create_staff_form", clear_on_submit=True):
                s_name = st.text_input("Full Name", placeholder="e.g. John Cashier").strip()
                s_email = st.text_input("Work Email Address", placeholder="e.g. john@yourshop.com").strip().lower()
                s_user = st.text_input("Username (Optional login identifier)", placeholder="e.g. john_c").strip().lower()
                s_pass = st.text_input("Temporary Password (min 6 chars)", type="password")
                s_role = st.selectbox("Role Permission", ["staff", "admin"])

                if st.form_submit_button("➕ Register User Account", type="primary", use_container_width=True):
                    if current_user["role"] != "admin":
                        st.error("Server-side authorization check failed: Administrator role required.")
                        st.stop()
                    final_user = s_user or (s_email.split("@")[0] if "@" in s_email else s_name.lower().replace(" ", "_"))
                    ok, msg = database.create_staff_user(final_user, s_pass, s_name, role=s_role, creator_username=current_user["username"], email=s_email or None)
                    if ok:
                        st.success(f"✅ {msg}")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")
        else:
            st.info("Staff Account: Contact an Administrator to add new users or modify system permissions.")

    if current_user["role"] == "admin":
        st.markdown("---")
        st.markdown("#### 👥 Registered System Users")
        users_table = database.get_users_df()
        st.dataframe(users_table, use_container_width=True)
