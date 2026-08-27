import cv2

def verify_upi_qr(image_path):
    # Load Image
    img = cv2.imread(image_path)
    
    # Initialize QR Code Detector
    detector = cv2.QRCodeDetector()
    
    # Decode QR Code
    data, bbox, _ = detector.detectAndDecode(img)
    
    # Check if QR code is readable
    if not data or bbox is None:
        return "❌ FAKE / TAMPERED (Unable to read QR Data)"
    
    # Check if digital watermark/secret hash is present
    if "secret=SECURE_HASH" in data:
        return f"✅ REAL / GENUINE QR Code (Data: {data})"
    else:
        return f"❌ FAKE / UNVERIFIED QR Code (Missing Secret Hash - Data: {data})"

# --- Testing with Dataset ---
print("\n--- TESTING REAL QR CODES ---")
print("Real 1 Result:", verify_upi_qr("dataset/real_qr/real_1.png"))

print("\n--- TESTING FAKE QR CODES ---")
print("Fake (No Hash) Result:", verify_upi_qr("dataset/fake_qr/fake_no_hash_1.png"))
print("Fake (Tampered) Result:", verify_upi_qr("dataset/fake_qr/fake_tampered_1.png"))