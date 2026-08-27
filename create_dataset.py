import os
import qrcode
from PIL import Image, ImageDraw

# 1. Automatically create required folders
os.makedirs("dataset/real_qr", exist_ok=True)
os.makedirs("dataset/fake_qr", exist_ok=True)

# -------------------------------------------------------------
# 2. CREATE REAL QR CODES (With Digital Signature / Hash)
# -------------------------------------------------------------
print("Generating Real QR codes...")
real_upi_list = [
    "upi://pay?pa=shop1@okicici&pn=Shop1&secret=SECURE_HASH_991",
    "upi://pay?pa=user2@sbi&pn=User2&secret=SECURE_HASH_992",
    "upi://pay?pa=store3@paytm&pn=Store3&secret=SECURE_HASH_993",
    "upi://pay?pa=cafe4@ybl&pn=Cafe4&secret=SECURE_HASH_994",
    "upi://pay?pa=dsk5@axis&pn=DSK5&secret=SECURE_HASH_995"
]

for i, upi_data in enumerate(real_upi_list):
    qr = qrcode.make(upi_data)
    qr.save(f"dataset/real_qr/real_{i+1}.png")

# -------------------------------------------------------------
# 3. CREATE FAKE QR CODES (Without Hash or Tampered)
# -------------------------------------------------------------
print("Generating Fake QR codes...")

# Fake Type A: Simple QR codes without digital watermark/secret key
fake_upi_list = [
    "upi://pay?pa=hacker1@ybl&pn=FakeUser1",
    "upi://pay?pa=fraud2@paytm&pn=FakeUser2",
    "upi://pay?pa=scammer3@icici&pn=FakeUser3"
]

for i, upi_data in enumerate(fake_upi_list):
    qr = qrcode.make(upi_data)
    qr.save(f"dataset/fake_qr/fake_no_hash_{i+1}.png")

# Fake Type B: Tampered QR codes (Damaged images)
for i in range(2):
    # Open a real QR code and draw a black box over it (tamper the image)
    img = Image.open(f"dataset/real_qr/real_{i+1}.png")
    draw = ImageDraw.Draw(img)
    draw.rectangle([50, 50, 100, 100], fill="black")  # Damaged a part of the QR code
    img.save(f"dataset/fake_qr/fake_tampered_{i+1}.png")

print("✅ Dataset successfully created!")