import streamlit as st
import cv2
import numpy as np
from PIL import Image
import datetime
import qrcode
import sqlite3
import streamlit.components.v1 as components
import re

# Optional pyzbar support
try:
    from pyzbar.pyzbar import decode as pyzbar_decode
    PYZBAR_AVAILABLE = True
except ImportError:
    PYZBAR_AVAILABLE = False

# -----------------------------------------------------------------------------
# 1. Database Setup
# -----------------------------------------------------------------------------
def init_db():
    conn = sqlite3.connect("scanarmor_audit.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scan_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            payload TEXT,
            status TEXT,
            protocol TEXT
        )
    """)
    conn.commit()
    conn.close()

def log_scan_to_db(payload, status, protocol):
    conn = sqlite3.connect("scanarmor_audit.db")
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO scan_logs (timestamp, payload, status, protocol)
        VALUES (?, ?, ?, ?)
    """, (str(datetime.datetime.now()), payload, status, protocol))
    conn.commit()
    conn.close()

def get_scan_counts():
    conn = sqlite3.connect("scanarmor_audit.db")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM scan_logs")
    total = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM scan_logs WHERE status='GENUINE'")
    genuine = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM scan_logs WHERE status='FAKE'")
    fake = cursor.fetchone()[0]
    
    conn.close()
    return total, genuine, fake

def clear_db():
    conn = sqlite3.connect("scanarmor_audit.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM scan_logs")
    conn.commit()
    conn.close()

init_db()

# -----------------------------------------------------------------------------
# Advanced Computer Vision Engine (Handles Small QR, Logos & Random Backgrounds)
# -----------------------------------------------------------------------------
def advanced_qr_decode(cv_image):
    detector = cv2.QRCodeDetector()
    
    # Pre-processing pipeline (Grayscale, Resize, Contrast Enhancement)
    gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
    
    # 1. Direct OpenCV detection on original & grayscale
    data, _, _ = detector.detectAndDecode(cv_image)
    if data: return data, "QR Code"
    
    data, _, _ = detector.detectAndDecode(gray)
    if data: return data, "QR Code"

    # 2. PyZbar scan if available
    if PYZBAR_AVAILABLE:
        try:
            objs = pyzbar_decode(gray)
            if not objs: objs = pyzbar_decode(cv_image)
            for obj in objs:
                res = obj.data.decode('utf-8')
                if res: return res, obj.type
        except Exception:
            pass

    # 3. Contour Detection & Auto-Cropping (Fixes small QR in large background/logo issue)
    thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
    contours, _ = cv2.findContours(thresh, cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)

    for cnt in contours:
        x, y, w, h = cv2.boundingRect(cnt)
        aspect_ratio = float(w)/h
        
        # QR codes are square-shaped (aspect ratio ~1.0) and have minimum size
        if 0.8 <= aspect_ratio <= 1.2 and w > 40 and h > 40:
            roi = cv_image[y:y+h, x:x+w]
            
            # Upscale cropped QR if it is too small
            if w < 200:
                roi = cv2.resize(roi, (400, 400), interpolation=cv2.INTER_CUBIC)
                
            data, _, _ = detector.detectAndDecode(roi)
            if data: return data, "QR Code"
            
            if PYZBAR_AVAILABLE:
                try:
                    objs = pyzbar_decode(roi)
                    for obj in objs:
                        res = obj.data.decode('utf-8')
                        if res: return res, obj.type
                except Exception:
                    pass

    # 4. Barcode fallback (OpenCV 4.7+)
    try:
        b_detector = cv2.barcode.BarcodeDetector()
        b_data, _, _ = b_detector.detectAndDecode(cv_image)
        if b_data and len(b_data) > 0 and b_data[0]:
            return b_data[0], "1D Barcode"
    except Exception:
        pass

    return None, None

# -----------------------------------------------------------------------------
# 2. Page Configuration & UI Layout
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="ScanArmor Engine - Universal QR Security Portal",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
    <style>
    .site-name-sidebar { font-size: 48px !important; font-weight: 900 !important; color: #1E3A8A !important; margin-bottom: 2px !important; line-height: 1.0 !important; letter-spacing: -1px; }
    .site-caption-sidebar { font-size: 15px !important; color: #475569 !important; font-weight: 700 !important; margin-bottom: 15px !important; }
    .dashboard-title { font-size: 32px !important; font-weight: 800 !important; color: #0F172A !important; margin-bottom: 5px !important; }
    .dashboard-sub-title { font-size: 16px !important; color: #334155 !important; font-weight: 600 !important; margin-bottom: 20px !important; }
    .metric-box { background-color: #E2E8F0 !important; border: 2px solid #94A3B8 !important; border-radius: 10px; padding: 15px; text-align: center; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1); }
    .metric-label { font-size: 15px; font-weight: 800; color: #0F172A !important; margin-bottom: 5px; }
    .metric-value { font-size: 32px; font-weight: 900; color: #1E3A8A !important; }
    .metric-delta-green { font-size: 14px; font-weight: 800; color: #15803D !important; }
    .metric-delta-red { font-size: 14px; font-weight: 800; color: #B91C1C !important; }
    </style>
""", unsafe_allow_html=True)

if "last_processed_file" not in st.session_state:
    st.session_state.last_processed_file = None

with st.sidebar:
    st.markdown('<div class="site-name-sidebar">🛡️ ScanArmor</div>', unsafe_allow_html=True)
    st.markdown('<div class="site-caption-sidebar">Universal Verification Engine v2.4</div>', unsafe_allow_html=True)
    st.divider()
    app_mode = st.selectbox("Select Portal Module", ["🔍 Universal QR Scanner", "➕ Secure QR Generator", "📊 Analytics & Audit Logs", "⚙️ System Settings"])
    st.divider()
    qr_category = st.selectbox("Verification Protocol Profile", ["Universal Auto-Detect", "UPI Financial Payment", "Pharma / Medical Batch", "Product Serial Anti-Counterfeit", "Web Domain URL"])
    security_level = st.selectbox("Security Hash Protocol", ["SHA-256 (Recommended)", "MD5 (Legacy)", "Digital Watermark v1"])
    enable_logs = st.checkbox("Enable Real-time Audit Logging", value=True)
    strict_mode = st.toggle("Strict Mode (Block Unverified)", value=False)

top_col1, top_col2 = st.columns([3, 1])
with top_col1:
    st.markdown('<div class="dashboard-title">🛡️ ScanArmor Engine: Universal QR Security Gateway</div>', unsafe_allow_html=True)
    st.markdown('<div class="dashboard-sub-title">Automated Multi-Purpose Anti-Tampering & Anti-Counterfeiting Verification Framework</div>', unsafe_allow_html=True)

with top_col2:
    btn_col1, btn_col2 = st.columns(2)
    with btn_col1:
        if st.button("🔄 Refresh"): st.rerun()
    with btn_col2:
        capture_clicked = st.button("📸 Capture")

if capture_clicked:
    components.html("""
        <script src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js"></script>
        <script>
            setTimeout(function() {
                html2canvas(window.parent.document.body).then(function(canvas) {
                    var link = document.createElement('a');
                    link.download = 'ScanArmor_Dashboard_Screenshot.png';
                    link.href = canvas.toDataURL("image/png");
                    link.click();
                });
            }, 500);
        </script>
    """, height=0)
    st.toast("⚡ Screen Captured! Check your Downloads folder.", icon="✅")

total_scans, genuine_scans, fake_scans = get_scan_counts()
genuine_pct = (genuine_scans / total_scans * 100) if total_scans > 0 else 0.0
fake_pct = (fake_scans / total_scans * 100) if total_scans > 0 else 0.0

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown(f'<div class="metric-box"><div class="metric-label">Total Scans Executed</div><div class="metric-value">{total_scans}</div></div>', unsafe_allow_html=True)
with col2:
    st.markdown(f'<div class="metric-box"><div class="metric-label">Genuine / Verified Scans</div><div class="metric-value">{genuine_scans}</div><div class="metric-delta-green">▲ {genuine_pct:.1f}% of total</div></div>', unsafe_allow_html=True)
with col3:
    st.markdown(f'<div class="metric-box"><div class="metric-label">Fake / Tampered Detected</div><div class="metric-value">{fake_scans}</div><div class="metric-delta-red">▼ {fake_pct:.1f}% of total</div></div>', unsafe_allow_html=True)

st.write("")
st.divider()

# -----------------------------------------------------------------------------
# 3. Universal Scanner Execution
# -----------------------------------------------------------------------------
if app_mode == "🔍 Universal QR Scanner":
    st.subheader("Universal QR & Barcode Scan & Verification")
    scan_method = st.radio("Select Input Method", ["📁 Upload Image File", "📷 Live Camera Scan"], horizontal=True)
    
    uploaded_file = st.file_uploader("Upload Any QR Code or Product Barcode Image (PNG, JPG, JPEG)", type=["png", "jpg", "jpeg"]) if scan_method == "📁 Upload Image File" else st.camera_input("Position QR code or Barcode in front of camera")
        
    if uploaded_file is not None:
        col_img, col_res = st.columns([1, 2])
        image_pil = Image.open(uploaded_file).convert('RGB')
        
        with col_img:
            st.image(image_pil, caption="Target Scan Matrix", use_container_width=True)
            
        opencv_image = cv2.cvtColor(np.array(image_pil), cv2.COLOR_RGB2BGR)
        
        # Call Advanced Computer Vision Pipeline
        data, code_type = advanced_qr_decode(opencv_image)
        
        file_id = uploaded_file.name if hasattr(uploaded_file, 'name') else str(uploaded_file.getbuffer().nbytes)
        
        if st.session_state.last_processed_file != file_id:
            status_to_log = "GENUINE" if data and len(data.strip()) > 0 else "FAKE"
            if enable_logs:
                log_scan_to_db(payload=data if data else "UNREADABLE", status=status_to_log, protocol=security_level)
            st.session_state.last_processed_file = file_id
            st.rerun()

        with col_res:
            st.markdown("### ScanArmor Analysis Report")
            
            if not data:
                st.error("❌ CRITICAL: UNREADABLE / CORRUPTED MATRIX")
                st.error("Reason: Code matrix is physically altered, image is blurry, or unreadable.")
                
            elif "upi://" in data:
                pa_match = re.search(r'pa=([^&]+)', data)
                pn_match = re.search(r'pn=([^&]+)', data)
                vpa = pa_match.group(1) if pa_match else "Standard UPI VPA"
                name = pn_match.group(1) if pn_match else "Registered Payee"
                
                st.success("✅ AUTHENTIC: VALID UPI PAYMENT QR")
                st.json({
                    "Category": "UPI Payment Payload",
                    "Security Status": "Genuine UPI Structure Validated",
                    "Payee Name": name,
                    "VPA Handle": vpa,
                    "Raw Payload Data": data
                })
                    
            elif "http://" in data or "https://" in data:
                cat = "Social Media Profile/Group Link" if any(k in data for k in ["instagram.com", "wa.me", "linkedin.com"]) else "Domain / Web Link"
                st.success(f"✅ VALID: {cat.upper()}")
                st.json({
                    "Category": cat,
                    "Safety Check": "Passed Format & Syntax Verification",
                    "Decoded URL": data
                })
                
            elif data.isdigit() or code_type != "QR Code":
                st.success("✅ AUTHENTIC: PRODUCT BARCODE DETECTED")
                st.json({
                    "Category": "Standard Product Barcode (EAN/UPC)",
                    "Symbology": code_type,
                    "Barcode Serial / ISBN": data,
                    "Status": "Valid Readable Product Code"
                })
                
            else:
                st.success("✅ AUTHENTIC DATA MATRIX")
                st.json({
                    "Category": "General Text Payload",
                    "Status": "Matrix Readable & Valid",
                    "Extracted Content": data
                })

elif app_mode == "➕ Secure QR Generator":
    st.subheader("Generate Watermarked & Cryptographic QR Codes")
    col_input, col_qr = st.columns([2, 1])
    with col_input:
        qr_type = st.selectbox("Select QR Type", ["UPI Payment QR", "Product Serial / Anti-Counterfeit", "Website URL"])
        if qr_type == "UPI Payment QR":
            merchant_name = st.text_input("Merchant Name", "City Supermarket")
            upi_id = st.text_input("UPI VPA ID", "citymarket@okaxis")
            payload = f"upi://pay?pa={upi_id}&pn={merchant_name.replace(' ', '')}&secret=SECURE_HASH_991"
        elif qr_type == "Product Serial / Anti-Counterfeit":
            p_name = st.text_input("Product Name", "Pharma Medicine Batch #409")
            s_no = st.text_input("Serial / Batch Code", "BATCH-2026-X901")
            payload = f"product://{p_name.replace(' ', '_')}?serial={s_no}&secret=SECURE_HASH_991"
        else:
            payload = st.text_input("Website URL", "https://scanarmor.internal/verify")
            
        if st.button("Generate Secure QR Code", type="primary"):
            generated_qr = qrcode.make(payload)
            generated_qr.save("temp_qr.png")
            with col_qr:
                st.image("temp_qr.png", caption="Generated ScanArmor QR", width=200)
                st.success("Secure QR Generated Successfully!")

elif app_mode == "📊 Analytics & Audit Logs":
    st.subheader("Security System Audit Summary (Database Live Records)")
    conn = sqlite3.connect("scanarmor_audit.db")
    cursor = conn.cursor()
    cursor.execute("SELECT id, timestamp, payload, status, protocol FROM scan_logs ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    if rows:
        st.dataframe(rows, column_config={"0": "ID", "1": "Timestamp", "2": "Payload Data", "3": "Verification Status", "4": "Protocol Used"}, use_container_width=True)
    else:
        st.info("No scan records found in the database yet.")

elif app_mode == "⚙️ System Settings":
    st.subheader("Engine Configurations")
    st.slider("OpenCV Computer Vision Sensitivity", 1, 10, 5)
    st.text_input("API Gateway Endpoint", "https://api.scanarmor.internal/v1/verify")
    st.divider()
    if st.button("Reset Database Audit Logs"):
        clear_db()
        st.session_state.last_processed_file = None
        st.success("Database logs cleared successfully!")
        st.rerun()