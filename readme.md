# QR Menü Projem

📱 Flask tabanlı QR kod ile menü ve sipariş sistemi.  
Müşteriler masadaki QR kodu tarayarak menüyü görebilir ve sipariş verebilir.

---

## 🚀 Özellikler
- QR kod ile masa seçme
- Menü kategorileri (yemekler, içecekler vs.)
- Sipariş oluşturma
- Personel giriş ekranı
- Siparişlerin personel panelinden görüntülenmesi

---

## 🛠️ Kullanılan Teknolojiler
- **Python 3**
- **Flask**
- **SQLite** (veritabanı)
- **HTML, CSS, Jinja2**

---

## 📂 Proje Yapısı
qrpos/
├── app.py # Ana uygulama
├── make_qr.py # QR oluşturma
├── models.py # Modeller
├── seed_db.py # Örnek veri
├── instance/ # app.db
├── static/ # CSS/JS/Resim
└── templates/ # HTML şablonları

## ⚙️ Kurulum ve Çalıştırma (lokalde)

1. Repoyu klonla:
```bash
git clone https://github.com/elifayzitozbek/qr_menu_projem.git
cd qr_menu_projem/qrpos

Gerekli kütüphaneleri yükle:
pip install -r ../requirements.txt

Veritabanını oluştur (gerekirse):
python seed_db.py

Sunucuyu başlat:
python app.py

Tarayıcıdan aç:
http://127.0.0.1:5000