from flask import Flask
from models import db, Table, Category, Item

def make_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///app.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    return app

app = make_app()
with app.app_context():
    db.create_all()

    # Masalar
    if not Table.query.first():
        for t in range(1, 11):
            db.session.add(Table(name=f"Masa {t}", status="EMPTY"))
        db.session.commit()

    # Kategoriler
    if not Category.query.first():
        cats = [
            ("Burgerler", "burgerler", 1),
            ("Pizzalar", "pizzalar", 2),
            ("Beyaz Et", "beyaz-et", 3),
            ("Kırmızı Et", "kirmizi-et", 4),
            ("Sıcak İçecekler", "sicak-icecekler", 5),
            ("Soğuk İçecekler", "soguk-icecekler", 6),
            ("Kokteyller", "kokteyller", 7),
        ]
        for name, slug, order in cats:
            db.session.add(Category(name=name, slug=slug, order=order))
        db.session.commit()

    # Ürünler (örnek)
    if not Item.query.first():
        def add(cat_slug, name, price, desc=""):
            cat = Category.query.filter_by(slug=cat_slug).first()
            db.session.add(Item(category_id=cat.id, name=name, price=price, description=desc))
        add("burgerler", "Cheeseburger", 220, "Cheddar, turşu")
        add("burgerler", "BBQ Burger", 240, "BBQ sos")
        add("pizzalar", "Margherita", 200, "Mozzarella, fesleğen")
        db.session.commit()

print("✓ seed tamam: app.db oluşturuldu ve örnek veriler eklendi.")
