# QR dosyalarını üretir: static/qrcodes/menu.png ve table_1..table_10.png
import os, qrcode

out_dir = os.path.join("static", "qrcodes")
os.makedirs(out_dir, exist_ok=True)

# Tek QR -> /m
qrcode.make("http://127.0.0.1:5000/m").save(os.path.join(out_dir, "menu.png"))

# (opsiyonel) masa QR'ları -> /m?t=<id>
for t in range(1, 11):
    qrcode.make(f"http://127.0.0.1:5000/m?t={t}").save(os.path.join(out_dir, f"table_{t}.png"))

print("✓ QR'ler üretildi →", out_dir)
