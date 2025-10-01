from flask import Flask, render_template, request, redirect, url_for, session, abort, flash
from functools import wraps
from datetime import datetime
from sqlalchemy.exc import IntegrityError  # <— eklendi
from models import db, Table, Category, Item, Order, OrderItem

app = Flask(__name__, template_folder="templates", static_folder="static")


app.config["SECRET_KEY"] = "dev-secret"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///app.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["STAFF_PASSWORD"] = "1234"  
db.init_app(app)


@app.before_request
def _force_staff_login():
    if request.path.startswith("/staff") and request.endpoint not in ("staff_login", "static"):
        if not session.get("staff_ok"):
            return redirect(url_for("staff_login", next=request.path))


def ensure_seed():
    """Eksik masa/kategori/ürünleri ekler; aynı isimli ürünü tekrar eklemez.
       Ayrı olarak: OrderItem.status kolonu yoksa ekler (ürün-bazlı durum için)."""
   
    with db.engine.begin() as conn:
        table_name = OrderItem.__table__.name
        cols = [row[1] for row in conn.exec_driver_sql(f"PRAGMA table_info({table_name})").fetchall()]
        if "status" not in cols:
            conn.exec_driver_sql(f'ALTER TABLE {table_name} ADD COLUMN status TEXT DEFAULT "SUBMITTED"')
            conn.exec_driver_sql(f'UPDATE {table_name} SET status="SUBMITTED" WHERE status IS NULL')

    created_or_added = False

  
    if not Table.query.first():
        for t in range(1, 11):
            db.session.add(Table(name=f"Masa {t}", status="EMPTY"))
        created_or_added = True

   
    base_cats = [
        ("Burgerler", "burgerler", 1),
        ("Pizzalar", "pizzalar", 2),
        ("Beyaz Et", "beyaz-et", 3),
        ("Kırmızı Et", "kirmizi-et", 4),
        ("Sıcak İçecekler", "sicak-icecekler", 5),
        ("Soğuk İçecekler", "soguk-icecekler", 6),
        ("Kokteyller", "kokteyller", 7),
    ]
    for name, slug, order in base_cats:
        if not Category.query.filter_by(slug=slug).first():
            db.session.add(Category(name=name, slug=slug, order=order))
            created_or_added = True

  
    def ensure_category(slug: str) -> Category:
        cat = Category.query.filter_by(slug=slug).first()
        if not cat:
            cat = Category(name=slug.replace("-", " ").title(), slug=slug, order=99)
            db.session.add(cat); db.session.flush()
        return cat

    def add_if_missing(cat_slug: str, name: str, price: float, desc: str = "") -> bool:
        cat = ensure_category(cat_slug)
        exists = Item.query.filter_by(category_id=cat.id, name=name).first()
        if exists:
            return False
        try:
            item = Item(category_id=cat.id, name=name, price=price, description=desc, active=True)
        except TypeError:
            item = Item(category_id=cat.id, name=name, price=price, description=desc)
        db.session.add(item); return True

    
    add_if_missing("burgerler", "Cheeseburger", 220, "Cheddar, turşu")
    add_if_missing("burgerler", "Bufalo Burger", 235, "Özel bufalo sos")
    add_if_missing("burgerler", "Whopper Burger", 210, "Domates, soğan")
    add_if_missing("burgerler", "BBQ Burger", 240, "BBQ sos")

    add_if_missing("pizzalar", "Margherita", 200, "Mozzarella, fesleğen")
    add_if_missing("pizzalar", "Bol Malzemos", 260, "Sucuk, domates, zeytin")
    add_if_missing("pizzalar", "Tavuklu Pizza", 280, "Tavuk, özel sos, fesleğen")
    add_if_missing("pizzalar", "Dört Peynirli Pizza", 225, "Peynir karışımı")

    add_if_missing("beyaz-et", "Izgara Tavuk", 150, "Baharatlı ızgara göğsü")
    add_if_missing("beyaz-et", "Tavuk Şinitzel", 160, "Pane fileto")
    add_if_missing("beyaz-et", "Tavuk Kanat", 170, "Acılı kanat")
    add_if_missing("beyaz-et", "Tavuklu Salata", 140, "Mevsim salata")
    add_if_missing("beyaz-et", "Tavuk Wrap", 130, "Lavaş içinde tavuk")

    add_if_missing("kirmizi-et", "Izgara Biftek", 250, "Özel soslu dana")
    add_if_missing("kirmizi-et", "Kuzu Pirzola", 270, "Izgara kuzu")
    add_if_missing("kirmizi-et", "Dana Bonfile", 260, "Marine bonfile")
    add_if_missing("kirmizi-et", "Köfte", 180, "Izgara köfte")
    add_if_missing("kirmizi-et", "Et Sote", 190, "Domatesli sote")

    add_if_missing("sicak-icecekler", "Çay", 20, "Taze demlenmiş")
    add_if_missing("sicak-icecekler", "Türk Kahvesi", 40, "Klasik")
    add_if_missing("sicak-icecekler", "Latte", 50, "Espresso + süt")
    add_if_missing("sicak-icecekler", "Cappuccino", 50, "Süt köpüğü")
    add_if_missing("sicak-icecekler", "Espresso", 35, "Yoğun kahve")

    add_if_missing("soguk-icecekler", "Ayran", 30, "Yoğurtlu içecek")
    add_if_missing("soguk-icecekler", "Kola", 40, "Gazlı içecek")
    add_if_missing("soguk-icecekler", "Fanta", 40, "Portakal aromalı")
    add_if_missing("soguk-icecekler", "Ice Tea", 35, "Şeftali aromalı")
    add_if_missing("soguk-icecekler", "Meyve Suyu", 30, "Karışık meyve")

    add_if_missing("kokteyller", "Mojito", 90, "Nane, limon, soda")
    add_if_missing("kokteyller", "Pina Colada", 100, "Ananas, hindistan cevizi")
    add_if_missing("kokteyller", "Margarita", 110, "Lime, tequila")
    add_if_missing("kokteyller", "Cosmopolitan", 95, "Votka, lime")
    add_if_missing("kokteyller", "Bloody Mary", 105, "Domates suyu, baharat")

    db.session.commit()


def staff_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("staff_ok"):
            return redirect(url_for("staff_login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/staff/login", methods=["GET", "POST"])
def staff_login():
    if request.method == "POST":
        pin = request.form.get("pin", "")
        if pin == app.config["STAFF_PASSWORD"]:
            session["staff_ok"] = True
            flash("Personel girişi başarılı.", "success")
            return redirect(request.args.get("next") or url_for("staff_home"))
        flash("Hatalı şifre!", "danger")
    return render_template("staff_login.html")

@app.route("/staff/logout")
def staff_logout():
    session.pop("staff_ok", None)
    flash("Personel çıkış yapıldı.", "success")
    return redirect(url_for("welcome_page"))


def get_or_create_open_order(table_id: int) -> Order:
    o = Order.query.filter_by(table_id=table_id).order_by(Order.id.desc()).first()
    if not o or o.status in ("PAID", "CANCELED"):
        o = Order(table_id=table_id, status="OPEN")
        t = Table.query.get(table_id)
        if t: t.status = "OCCUPIED"
        db.session.add(o); db.session.commit()
    return o

@app.context_processor
def inject_globals():
    table_id = session.get("table_id")
    cart_count = 0
    has_open_order = False
    if table_id:
        o = Order.query.filter_by(table_id=table_id).order_by(Order.id.desc()).first()
        if o and o.status not in ("PAID", "CANCELED"):
            has_open_order = True
            cart_count = sum(i.qty for i in o.items)
    return {
        "table_id": table_id,
        "cart_count": cart_count,
        "has_open_order": has_open_order,
        "staff_ok": bool(session.get("staff_ok")),
    }


@app.route("/", endpoint="welcome_page")
def welcome_view():
    return render_template("welcome.html")

@app.route("/categories", endpoint="categories_page")
def categories_view():
    cats = Category.query.order_by(Category.order, Category.name).all()
    return render_template("categories.html", categories=cats)

@app.route("/menu", endpoint="menu_page")
def menu_page():
    cats = Category.query.order_by(Category.order, Category.name).all()
    return render_template("categories.html", categories=cats)


@app.route("/m", methods=["GET", "POST"], endpoint="choose_table")
def choose_table():
    if request.method == "POST":
        session["table_id"] = int(request.form["table_id"])
        return redirect(url_for("menu_page"))
    t = request.args.get("t")
    if t and t.isdigit():
        session["table_id"] = int(t)
        return redirect(url_for("menu_page"))
    tables = Table.query.order_by(Table.id).all()
    return render_template("choose_table.html", tables=[t.id for t in tables])

@app.route("/change-table")
def change_table():
    session.pop("table_id", None)
    flash("Masa seçimi temizlendi.", "success")
    return redirect(url_for("choose_table"))


@app.route("/c/<slug>", endpoint="category_page")
def category_page(slug):
    cat = Category.query.filter_by(slug=slug).first_or_404()
    items = (Item.query.filter_by(category_id=cat.id, active=True).order_by(Item.name).all()
             if hasattr(Item, "active")
             else Item.query.filter_by(category_id=cat.id).order_by(Item.name).all())
    cats = Category.query.order_by(Category.order, Category.name).all()
    return render_template("category_detail.html", category=cat, items=items, categories=cats)


@app.post("/order/add", endpoint="customer_add_item")
def customer_add_item():
    table_id = session.get("table_id")
    if not table_id:
        return redirect(url_for("choose_table"))
    item_id = int(request.form["item_id"])
    qty = int(request.form.get("qty", 1))
    note = request.form.get("note", "")
    slug = request.form.get("slug")

    order = get_or_create_open_order(table_id)
    item = Item.query.get_or_404(item_id)
    db.session.add(OrderItem(order_id=order.id, item_id=item.id, qty=qty,
                             unit_price_snapshot=item.price, note=note))
    db.session.commit()
    return redirect(url_for("category_page", slug=slug) if slug else url_for("order_view"))

@app.get("/order", endpoint="order_view")
def order_view():
    table_id = session.get("table_id")
    if not table_id:
        return redirect(url_for("choose_table"))
    order = Order.query.filter_by(table_id=table_id).order_by(Order.id.desc()).first()
    genel_toplam = 0
    if order and order.items:
        genel_toplam = sum(((oi.unit_price_snapshot or oi.item.price) * oi.qty) for oi in order.items)
    return render_template("order.html", order=order, genel_toplam=genel_toplam)

@app.post("/order/remove/<int:oiid>", endpoint="order_remove")
def order_remove(oiid):
    table_id = session.get("table_id")
    if not table_id:
        return redirect(url_for("choose_table"))
    oi = OrderItem.query.get_or_404(oiid)
    if oi.order.table_id != table_id:
        abort(403)
    db.session.delete(oi); db.session.commit()
    return redirect(url_for("order_view"))

@app.post("/order/submit", endpoint="order_submit")
def order_submit():
    table_id = session.get("table_id")
    if not table_id:
        return redirect(url_for("choose_table"))
    order = Order.query.filter_by(table_id=table_id).order_by(Order.id.desc()).first()
    if order and order.items:
        order.status = "SUBMITTED"
        db.session.commit()
        flash("Siparişiniz başarıyla oluşturuldu! 🎉", "success")
    else:
        flash("Sepetiniz boş. Ürün ekleyin lütfen.", "warning")
    return redirect(url_for("order_view"))

@app.post("/order/clear", endpoint="order_clear")
def order_clear():
    table_id = session.get("table_id")
    if not table_id:
        return redirect(url_for("choose_table"))
    order = Order.query.filter_by(table_id=table_id).order_by(Order.id.desc()).first()
    if order:
        for oi in list(order.items):
            db.session.delete(oi)
        db.session.commit()
    return redirect(url_for("order_view"))

# -------------------- Personel --------------------
@app.route("/staff")
@staff_required
def staff_home():
    tables = Table.query.order_by(Table.id).all()
    open_orders = {}
    for t in tables:
        o = Order.query.filter_by(table_id=t.id).order_by(Order.id.desc()).first()
        if o and o.status not in ("PAID", "CANCELED"):
            open_orders[t.id] = o
    return render_template("staff.html", tables=tables, open_orders=open_orders)

@app.route("/staff/tables/<int:tid>/open")
@staff_required
def staff_open_table(tid):
    Table.query.get_or_404(tid)
    get_or_create_open_order(tid)
    return redirect(url_for("staff_order", tid=tid))

@app.route("/staff/tables/<int:tid>/order")
@staff_required
def staff_order(tid):
    t = Table.query.get_or_404(tid)
    o = get_or_create_open_order(tid)
    cats = Category.query.order_by(Category.order, Category.name).all()
    items_by_cat = {
        c.id: (Item.query.filter_by(category_id=c.id, active=True).order_by(Item.name).all()
               if hasattr(Item, "active")
               else Item.query.filter_by(category_id=c.id).order_by(Item.name).all())
        for c in cats
    }
    return render_template("staff_order.html", table=t, order=o, categories=cats, items_by_cat=items_by_cat)

@app.post("/staff/orders/<int:oid>/add_item")
@staff_required
def staff_add_item(oid):
    o = Order.query.get_or_404(oid)
    item_id = int(request.form["item_id"])
    qty = int(request.form.get("qty", 1))
    note = request.form.get("note", "")
    item = Item.query.get_or_404(item_id)
    db.session.add(OrderItem(order_id=oid, item_id=item_id, qty=qty,
                             unit_price_snapshot=item.price, note=note))
    db.session.commit()
    return redirect(url_for("staff_order", tid=o.table_id))

@app.post("/staff/orders/<int:oid>/remove_item/<int:oiid>")
@staff_required
def staff_remove_item(oid, oiid):
    oi = OrderItem.query.get_or_404(oiid)
    db.session.delete(oi); db.session.commit()
    o = Order.query.get_or_404(oid)
    return redirect(url_for("staff_order", tid=o.table_id))

@app.post("/staff/orderitems/<int:oiid>/status", endpoint="staff_update_item_status")
@staff_required
def staff_update_item_status(oiid):
    oi = OrderItem.query.get_or_404(oiid)
    new_status = request.form.get("status", "SUBMITTED")
    oi.status = new_status
    db.session.commit()
    flash(f"'{oi.item.name}' durumu '{new_status}' yapıldı.", "success")
    return redirect(url_for("staff_order", tid=oi.order.table_id))

@app.post("/staff/orders/<int:oid>/status")
@staff_required
def staff_update_status(oid):
    o = Order.query.get_or_404(oid)
    new_status = request.form["status"]
    o.status = new_status
    t = o.table
    if new_status == "PAID":
        o.closed_at = datetime.utcnow(); t.status = "EMPTY"
    elif new_status in ("SUBMITTED", "PREPARING", "SERVED", "OPEN"):
        t.status = "OCCUPIED"
    elif new_status == "CANCELED":
        t.status = "EMPTY"; o.closed_at = datetime.utcnow()
    db.session.commit()
    return redirect(url_for("staff_order", tid=o.table_id))

# <<< YENİ: Toplu "Hesap Ödendi – Masayı Sıfırla" >>>
@app.post("/staff/tables/<int:tid>/paid_reset")
@staff_required
def staff_paid_reset(tid):
    """Masadaki TÜM açık siparişleri PAID yapar, kalemleri temizler ve masayı EMPTY yapar."""
    t = Table.query.get_or_404(tid)
    open_orders = Order.query.filter(
        Order.table_id == tid,
        Order.status.in_(["OPEN", "SUBMITTED", "PREPARING", "SERVED"])
    ).all()
    for o in open_orders:
        for oi in list(o.items):
            db.session.delete(oi)
        o.status = "PAID"
        o.closed_at = datetime.utcnow()
    t.status = "EMPTY"
    db.session.commit()
    flash(f"{t.name} hesabı ödendi, masa sıfırlandı.", "success")
    return redirect(url_for("staff_home"))

@app.post("/staff/tables/<int:tid>/set_service")
@staff_required
def staff_set_service(tid):
    o = Order.query.filter_by(table_id=tid).order_by(Order.id.desc()).first()
    if o:
        o.service_rate = float(request.form.get("service_rate", 0) or 0)
        db.session.commit()
    return redirect(url_for("staff_order", tid=tid))

# -------------------- MENÜ YÖNETİMİ (STAFF) --------------------
@app.get("/staff/menu")
@staff_required
def staff_menu():
    cats = Category.query.order_by(Category.order, Category.name).all()
    items_by_cat = {
        c.id: Item.query.filter_by(category_id=c.id).order_by(Item.name).all()
        for c in cats
    }
    return render_template("staff_menu.html", categories=cats, items_by_cat=items_by_cat)

@app.route("/staff/items/new", methods=["GET", "POST"])
@staff_required
def staff_item_new():
    cats = Category.query.order_by(Category.order, Category.name).all()
    if request.method == "POST":
        category_id = int(request.form["category_id"])
        name = request.form["name"].strip()
        price = float(request.form.get("price") or 0)
        description = request.form.get("description", "").strip()
        exists = Item.query.filter_by(category_id=category_id, name=name).first()
        if exists:
            flash("Bu kategoride aynı isimde ürün zaten var.", "warning")
            return redirect(url_for("staff_item_new"))
        db.session.add(Item(category_id=category_id, name=name, price=price,
                            description=description, active=True))
        db.session.commit()
        flash("Ürün eklendi.", "success")
        return redirect(url_for("staff_menu"))
    return render_template("staff_item_form.html", categories=cats, item=None)

@app.route("/staff/items/<int:item_id>/edit", methods=["GET", "POST"])
@staff_required
def staff_item_edit(item_id):
    item = Item.query.get_or_404(item_id)
    cats = Category.query.order_by(Category.order, Category.name).all()
    if request.method == "POST":
        item.category_id = int(request.form["category_id"])
        item.name = request.form["name"].strip()
        item.price = float(request.form.get("price") or 0)
        item.description = request.form.get("description", "").strip()
        try:
            db.session.commit()
            flash("Ürün güncellendi.", "success")
        except IntegrityError:
            db.session.rollback()
            flash("Aynı kategoride aynı isim zaten var.", "danger")
        return redirect(url_for("staff_menu"))
    return render_template("staff_item_form.html", categories=cats, item=item)

@app.post("/staff/items/<int:item_id>/toggle")
@staff_required
def staff_item_toggle(item_id):
    item = Item.query.get_or_404(item_id)
    item.active = not bool(item.active)
    db.session.commit()
    flash(f"'{item.name}' {'aktif' if item.active else 'pasif'} yapıldı.", "success")
    return redirect(url_for("staff_menu"))

@app.post("/staff/items/<int:item_id>/delete")
@staff_required
def staff_item_delete(item_id):
    item = Item.query.get_or_404(item_id)
    try:
        db.session.delete(item)
        db.session.commit()
        flash("Ürün silindi.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Bu ürün geçmiş siparişlerde kullanılmış. Silinemez.", "danger")
    return redirect(url_for("staff_menu"))

# -------------------- BOOTSTRAP / RUN --------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        ensure_seed()
    app.run(debug=True, host="127.0.0.1", port=5000)
