from functools import wraps
from decimal import Decimal, InvalidOperation
from datetime import datetime

from flask import flash, redirect, render_template, request, session, url_for
from sqlalchemy import or_

from ..extensions import db
from ..models import Order, OrderStatusHistory, Payment, PriceSetting, Printer, User
from . import admin


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        admin_user_id = session.get("admin_user_id")
        admin_user = db.session.get(User, admin_user_id) if admin_user_id else None
        if not session.get("admin_authenticated") or not admin_user or admin_user.role != "owner":
            session.pop("admin_authenticated", None)
            session.pop("admin_user_id", None)
            return redirect(url_for("admin.login"))
        return view(*args, **kwargs)
    return wrapped


def get_admin_user():
    return db.session.get(User, session.get("admin_user_id"))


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
        if user is None:
            flash("Bunday admin login topilmadi. Faqat markaz egasi akkauntidan kiring.", "danger")
        elif user.role != "owner":
            flash("Bu hisob admin emas. Talaba yoki operator loginlari admin panelga kira olmaydi.", "danger")
        elif not user.check_password(password):
            flash("Admin paroli noto‘g‘ri.", "danger")
        elif not user.is_active:
            flash("Admin akkaunti bloklangan.", "danger")
        else:
            session["admin_authenticated"] = True
            session["admin_user_id"] = user.id
            return redirect(url_for("admin.dashboard"))
    return render_template("admin/login.html")


@admin.post("/logout")
@admin_required
def logout():
    session.pop("admin_authenticated", None)
    session.pop("admin_user_id", None)
    return redirect(url_for("admin.login"))


@admin.route("/users")
@admin_required
def users():
    admin_user = get_admin_user()
    query_text = str(request.args.get("q", "")).strip()
    role_filter = str(request.args.get("role", "")).strip()
    page = request.args.get("page", 1, type=int)

    user_query = User.query
    if query_text:
        like = f"%{query_text}%"
        user_query = user_query.filter(
            or_(User.full_name.ilike(like), User.username.ilike(like), User.email.ilike(like))
        )
    if role_filter in {"student", "operator", "owner"}:
        user_query = user_query.filter(User.role == role_filter)

    users_page = user_query.order_by(User.created_at.desc()).paginate(
        page=page if page and page > 0 else 1,
        per_page=25,
        error_out=False,
    )
    return render_template(
        "admin/users.html",
        users_page=users_page,
        filters={"q": query_text, "role": role_filter},
        admin_user=admin_user,
    )


@admin.post("/users/<int:user_id>/toggle")
@admin_required
def toggle_user(user_id):
    admin_user = get_admin_user()
    user = db.session.get(User, user_id)
    if not user:
        flash("Foydalanuvchi topilmadi.", "danger")
        return redirect(url_for("admin.users"))
    if user.id == admin_user.id:
        flash("O‘zingizning admin akkauntingizni bloklay olmaysiz.", "danger")
        return redirect(url_for("admin.users"))
    user.is_active = not user.is_active
    db.session.commit()
    status = "faollashtirildi" if user.is_active else "bloklandi"
    flash(f"{user.full_name} akkaunti {status}.", "success")
    return redirect(url_for("admin.users"))


@admin.post("/orders/<int:order_id>/edit")
@admin_required
def edit_order(order_id):
    admin_user = get_admin_user()
    order = db.session.get(Order, order_id)
    if not order:
        flash("Buyurtma topilmadi.", "danger")
        return redirect(url_for("admin.dashboard"))

    try:
        status = str(request.form.get("status", "")).strip()
        page_from = int(request.form.get("pageFrom", ""))
        page_to = int(request.form.get("pageTo", ""))
        copies = int(request.form.get("copies", ""))
        total_price = Decimal(str(request.form.get("totalPrice", "")))
        printer_id = int(request.form.get("printerId", "0") or 0)
        note = str(request.form.get("note", "")).strip()
    except (TypeError, ValueError, InvalidOperation):
        flash("Buyurtma maydonlarini to‘g‘ri kiriting.", "danger")
        return redirect(url_for("admin.dashboard"))

    valid_statuses = {"new", "queued", "printing", "ready", "completed", "cancelled"}
    if status not in valid_statuses:
        flash("Noto‘g‘ri buyurtma holati.", "danger")
        return redirect(url_for("admin.dashboard"))
    if page_from < 1 or page_to < page_from or copies < 1 or copies > 100:
        flash("Betlar oralig‘i yoki nusxalar soni noto‘g‘ri.", "danger")
        return redirect(url_for("admin.dashboard"))
    if not total_price.is_finite() or total_price < 0:
        flash("Buyurtma summasi manfiy bo‘lishi mumkin emas.", "danger")
        return redirect(url_for("admin.dashboard"))
    if len(note) > 255:
        flash("Izoh 255 belgidan oshmasligi kerak.", "danger")
        return redirect(url_for("admin.dashboard"))

    if order.uploaded_file and page_to > order.uploaded_file.page_count:
        flash(
            f"PDF faylda faqat {order.uploaded_file.page_count} ta bet bor.",
            "danger",
        )
        return redirect(url_for("admin.dashboard"))

    printer = None
    if printer_id:
        printer = db.session.get(Printer, printer_id)
        if not printer or not printer.is_active:
            flash("Tanlangan printer faol emas yoki topilmadi.", "danger")
            return redirect(url_for("admin.dashboard"))
        if order.print_parameter and printer.color_mode != order.print_parameter.color_mode:
            flash("Printer rangi buyurtma rangiga mos emas.", "danger")
            return redirect(url_for("admin.dashboard"))

    old_status = order.status
    old_price = order.total_price
    old_copies = order.print_parameter.copies if order.print_parameter else None

    order.status = status
    order.is_urgent = request.form.get("isUrgent") == "on"
    order.total_price = total_price.quantize(Decimal("0.01"))
    order.printer = printer

    now = datetime.utcnow()
    if status == "printing" and old_status != "printing":
        order.printing_started_at = now
    elif status == "ready" and old_status != "ready":
        order.ready_at = now
    elif status == "completed" and old_status != "completed":
        order.completed_at = now
        order.pickup_code_used = True
        if order.payment:
            order.payment.payment_status = "paid"
            order.payment.paid_at = now
            order.payment.accepted_by = admin_user.id
    elif status == "cancelled" and old_status != "cancelled":
        order.cancelled_at = now

    if order.print_parameter:
        params = order.print_parameter
        params.page_from = page_from
        params.page_to = page_to
        params.copies = copies
        params.selected_page_count = page_to - page_from + 1
        params.total_printed_pages = params.selected_page_count * copies
        params.calculated_sheet_count = (
            (params.total_printed_pages + 1) // 2
            if params.side_mode == "double"
            else params.total_printed_pages
        )
        prices = get_prices()
        page_price = (
            prices.color_page_price
            if params.color_mode == "color"
            else prices.black_white_page_price
        )
        params.print_cost = page_price * params.total_printed_pages
        params.binding_cost = (
            prices.spiral_binding_price
            if params.binding_type == "spiral"
            else prices.simple_binding_price
            if params.binding_type == "simple"
            else Decimal("0")
        )
        params.urgent_cost = (
            (params.print_cost + params.binding_cost)
            * prices.urgent_percentage
            / Decimal("100")
            if order.is_urgent
            else Decimal("0")
        )
    if order.payment:
        order.payment.amount = total_price.quantize(Decimal("0.01"))

    change_note = note or "Admin tomonidan tahrirlandi"
    db.session.add(
        OrderStatusHistory(
            order_id=order.id,
            old_status=old_status,
            new_status=status,
            changed_by=admin_user.id,
            note=f"{change_note}. Nusxa: {old_copies or '-'} → {copies}; Summa: {old_price} → {total_price}",
        )
    )
    db.session.commit()
    flash(f"{order.order_number} buyurtmasi saqlandi.", "success")
    return redirect(url_for("admin.dashboard"))


@admin.route("/", methods=["GET", "POST"])
@admin.route("/dashboard", methods=["GET", "POST"])
@admin_required
def dashboard():
    admin_user = get_admin_user()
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
                prices.updated_by = admin_user.id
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

    query_text = str(request.args.get("q", "")).strip()
    status_filter = str(request.args.get("status", "")).strip()
    urgent_filter = str(request.args.get("urgent", "")).strip()
    page = request.args.get("page", 1, type=int)

    order_query = Order.query.join(User, Order.student_id == User.id)
    if query_text:
        like = f"%{query_text}%"
        order_query = order_query.filter(
            or_(
                Order.order_number.ilike(like),
                User.full_name.ilike(like),
                User.username.ilike(like),
            )
        )
    if status_filter in {"new", "queued", "printing", "ready", "completed", "cancelled"}:
        order_query = order_query.filter(Order.status == status_filter)
    if urgent_filter == "yes":
        order_query = order_query.filter(Order.is_urgent.is_(True))
    elif urgent_filter == "no":
        order_query = order_query.filter(Order.is_urgent.is_(False))

    orders_page = order_query.order_by(
        Order.is_urgent.desc(),
        Order.created_at.desc(),
    ).paginate(page=page if page and page > 0 else 1, per_page=25, error_out=False)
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
        admin_user=admin_user,
        prices=prices,
        orders_page=orders_page,
        filters={
            "q": query_text,
            "status": status_filter,
            "urgent": urgent_filter,
        },
        printers=Printer.query.order_by(Printer.id).all(),
        statistics=statistics,
    )
