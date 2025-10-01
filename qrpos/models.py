from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Table(db.Model):
    __tablename__ = "tables"           # <— açık isim
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(40), unique=True, nullable=False)
    status = db.Column(db.String(16), default="EMPTY")  # EMPTY | OCCUPIED | PAYING
    orders = db.relationship("Order", backref="table", lazy=True)

class Category(db.Model):
    __tablename__ = "categories"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    slug = db.Column(db.String(120), unique=True, nullable=False)
    order = db.Column(db.Integer, default=0)
    items = db.relationship("Item", backref="category", lazy=True)

class Item(db.Model):
    __tablename__ = "items"
    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("categories.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, default="")
    price = db.Column(db.Float, nullable=False, default=0.0)
    currency = db.Column(db.String(5), default="₺")
    active = db.Column(db.Boolean, default=True)

class Order(db.Model):
    __tablename__ = "orders"
    id = db.Column(db.Integer, primary_key=True)
    table_id = db.Column(db.Integer, db.ForeignKey("tables.id"), nullable=False)
    status = db.Column(db.String(16), default="OPEN")  # OPEN,SUBMITTED,PREPARING,SERVED,PAID,CANCELED
    service_rate = db.Column(db.Float, default=0.0)    # % servis ücreti
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    closed_at = db.Column(db.DateTime)
    items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan", lazy=True)

    def subtotal(self):
        return sum((oi.unit_price_snapshot or 0) * oi.qty for oi in self.items)

    def service_fee(self):
        return round(self.subtotal() * (self.service_rate / 100.0), 2)

    def total(self):
        return round(self.subtotal() + self.service_fee(), 2)

class OrderItem(db.Model):
    __tablename__ = "order_items"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey("items.id"), nullable=False)
    qty = db.Column(db.Integer, default=1)
    unit_price_snapshot = db.Column(db.Float, nullable=False)
    note = db.Column(db.String(200), default="")
    status = db.Column(db.String(20), default="SUBMITTED", nullable=True)
    item = db.relationship("Item")
