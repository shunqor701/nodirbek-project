from functools import wraps
from decimal import Decimal, InvalidOperation

from flask import flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user, logout_user

from ..extensions import db
from ..models import Order, Payment, PriceSetting, Printer, User
from . import admin


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != "owner":
            session.pop("admin_authenticated", None)
            return redirect(url_for("admin.login"))
        if not session.get("admin_authenticated"):
            return redirect(url_for("admin.login"))
        return view(*args, **kwargs)
    return wrapped


def get_prices():
    prices = PriceSetting.query.first()
    if prices is None:
        prices = PriceSetting()
        db.session.add(prices)
        db.session.flush()
    return prices


@admin.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = str(request.form.get("username", "")).strip()
        password = str(request.form.get("password", ""))
        user = User.query.filter(
            (User.username == username) | (User.email == username)
        ).first()
        if user and user.role == "owner" and user.check_password(password):
            login_user(user)
            session["admin_authenticated"] = True
            return redirect(url_for("admin.dashboard"))
        flash("Admin login yoki paroli noto‘g‘ri.", "danger")
    return render_template("admin/login.html")


@admin.post("/logout")
@admin_required
def logout():
    session.pop("admin_authenticated", None)
    logout_user()
    return redirect(url_for("admin.login"))


@admin.route("/", methods=["GET", "POST"])
@admin.route("/dashboard", methods=["GET", "POST"])
@admin_required
def dashboard():
    prices = get_prices()
    if request.method == "POST":
        action = request.form.get("action")
        try:
            if action == "save-prices":
                fields = {
                    "black_white_page_price": "blackWhitePagePrice",
                    "color_page_price": "colorPagePrice",
                    "simple_binding_price": "simpleBindingPrice",
                    "spiral_binding_price": "spiralBindingPrice",
                    "urgent_percentage": "urgentPercentage",
                }
                for field, key in fields.items():
                    value = Decimal(str(request.form.get(key, "")))
                    if not value.is_finite() or value < 0:
                        raise InvalidOperation
                    setattr(prices, field, value)
                max_size = int(request.form.get("maxFileSizeMb", "16"))
                urgent = getattr(prices, "urgent_percentage")
                if urgent > 100 or max_size < 1 or max_size > 100:
                    raise InvalidOperation
                prices.max_file_size_mb = max_size
                prices.updated_by = current_user.id
                db.session.commit()
                flash("Narx sozlamalari saqlandi.", "success")
            elif action == "add-printer":
                name = str(request.form.get("printerName", "")).strip()
                color_mode = request.form.get("printerColorMode")
                if len(name) < 2 or color_mode not in {"bw", "color"}:
                    raise InvalidOperation
                db.session.add(Printer(name=name, color_mode=color_mode))
                db.session.commit()
                flash("Printer qo‘shildi.", "success")
            elif action == "toggle-printer":
                printer = db.session.get(Printer, int(request.form.get("printerId", "0")))
                if printer:
                    printer.is_active = not printer.is_active
                    db.session.commit()
                    flash("Printer holati yangilandi.", "success")
            elif action == "delete-printer":
                printer = db.session.get(Printer, int(request.form.get("printerId", "0")))
                if not printer:
                    raise InvalidOperation
                if printer.orders:
                    flash("Bu printerga biriktirilgan buyurtmalar bor.", "danger")
                else:
                    db.session.delete(printer)
                    db.session.commit()
                    flash("Printer o‘chirildi.", "success")
        except (InvalidOperation, ValueError, TypeError):
            db.session.rollback()
            flash("Kiritilgan sozlamalarni tekshirib, qayta urinib ko‘ring.", "danger")
        return redirect(url_for("admin.dashboard"))

    orders = Order.query.order_by(Order.created_at.desc()).limit(50).all()
    all_orders = Order.query.all()
    statistics = {
        "total_orders": len(all_orders),
        "printed_pages": sum(
            order.print_parameter.total_printed_pages
            for order in all_orders if order.print_parameter
        ),
        "revenue": sum(
            (order.payment.amount for order in all_orders
             if order.payment and order.payment.payment_status == "paid"),
            Decimal("0"),
        ),
        "ready_orders": sum(order.status == "ready" for order in all_orders),
    }
    return render_template(
        "admin/dashboard.html",
        prices=prices,
        orders=orders,
        printers=Printer.query.order_by(Printer.id).all(),
        statistics=statistics,
    )
