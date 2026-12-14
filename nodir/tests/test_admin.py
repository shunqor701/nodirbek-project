from app.extensions import db
from app.models import Order, OrderStatusHistory, Payment, PrintParameter, User
import re


def test_student_cannot_open_separate_admin(client):
    response = client.post(
        "/api/auth/register",
        json={
            "fullName": "Oddiy Talaba",
            "username": "ordinary_student",
            "email": "ordinary@example.com",
            "password": "Student123!",
            "confirm": "Student123!",
        },
    )
    assert response.status_code == 201

    response = client.post(
        "/api/auth/login",
        json={"username": "ordinary_student", "password": "Student123!"},
    )
    assert response.status_code == 200

    response = client.get("/admin/dashboard")
    assert response.status_code == 302
    assert "/admin/login" in response.headers["Location"]


def test_owner_can_login_and_use_separate_admin(app, client):
    with app.app_context():
        owner = User(
            full_name="Separate Admin",
            username="separate_admin",
            email="separate_admin@test.local",
            role="owner",
        )
        owner.set_password("Admin123!")
        db.session.add(owner)
        db.session.commit()

    login = client.post(
        "/admin/login",
        data={"username": "separate_admin", "password": "Admin123!"},
    )
    assert login.status_code == 302
    assert "/admin/dashboard" in login.headers["Location"]

    dashboard = client.get("/admin/dashboard")
    assert dashboard.status_code == 200
    assert b"Admin panel" in dashboard.data or b"Markaz boshqaruvi" in dashboard.data


def test_admin_login_does_not_replace_student_api_session(app, client):
    with app.app_context():
        owner = User(
            full_name="Separate Session Owner",
            username="separate_owner",
            email="separate_owner@example.com",
            role="owner",
        )
        owner.set_password("Admin123!")
        db.session.add(owner)
        db.session.commit()

    client.post(
        "/api/auth/register",
        json={
            "fullName": "Separate Session Student",
            "username": "separate_student",
            "email": "separate_student@example.com",
            "password": "Student123!",
            "confirm": "Student123!",
        },
    )
    login = client.post(
        "/api/auth/login",
        json={"username": "separate_student", "password": "Student123!"},
    )
    assert login.status_code == 200

    admin_login = client.post(
        "/admin/login",
        data={"username": "separate_owner", "password": "Admin123!"},
    )
    assert admin_login.status_code == 302
    assert client.get("/api/student/orders").status_code == 200


def test_owner_admin_login_accepts_real_csrf_token(app, client):
    with app.app_context():
        owner = User(
            full_name="CSRF Admin",
            username="csrf_admin",
            email="csrf_admin@example.com",
            role="owner",
        )
        owner.set_password("Admin123!")
        db.session.add(owner)
        db.session.commit()

    page = client.get("/admin/login")
    assert page.status_code == 200
    match = re.search(br'name="csrf_token" value="([^"]+)"', page.data)
    assert match is not None
    token = match.group(1).decode()

    login = client.post(
        "/admin/login",
        data={
            "username": "csrf_admin",
            "password": "Admin123!",
            "csrf_token": token,
        },
        follow_redirects=False,
    )
    assert login.status_code == 302
    assert "/admin/dashboard" in login.headers["Location"]


def test_owner_can_filter_and_edit_order(app, client):
    with app.app_context():
        owner = User(
            full_name="Edit Admin",
            username="edit_admin",
            email="edit_admin@example.com",
            role="owner",
        )
        owner.set_password("Admin123!")
        student = User(
            full_name="Tahrir Talaba",
            username="edited_student",
            email="edited_student@example.com",
            role="student",
        )
        student.set_password("Student123!")
        db.session.add_all([owner, student])
        db.session.flush()

        order = Order(
            order_number="EDIT-100",
            student_id=student.id,
            status="new",
            pickup_code_hash="unused",
            total_price=5000,
        )
        db.session.add(order)
        db.session.flush()
        db.session.add_all([
            PrintParameter(
                order_id=order.id,
                page_from=1,
                page_to=2,
                copies=1,
                color_mode="bw",
                side_mode="single",
                binding_type="none",
                selected_page_count=2,
                total_printed_pages=2,
                calculated_sheet_count=2,
                print_cost=1000,
                binding_cost=0,
                urgent_cost=0,
            ),
            Payment(order_id=order.id, amount=5000),
        ])
        db.session.commit()
        order_id = order.id

    client.post(
        "/admin/login",
        data={"username": "edit_admin", "password": "Admin123!"},
    )

    filtered = client.get("/admin/dashboard?q=EDIT-100&status=new")
    assert filtered.status_code == 200
    assert b"EDIT-100" in filtered.data

    edited = client.post(
        f"/admin/orders/{order_id}/edit",
        data={
            "status": "ready",
            "pageFrom": "1",
            "pageTo": "2",
            "copies": "3",
            "totalPrice": "7500",
            "printerId": "",
            "isUrgent": "on",
            "note": "Talaba nusxa sonini o‘zgartirdi",
        },
    )
    assert edited.status_code == 302

    with app.app_context():
        order = db.session.get(Order, order_id)
        assert order.status == "ready"
        assert order.is_urgent is True
        assert str(order.total_price) == "7500.00"
        assert order.print_parameter.copies == 3
        assert order.print_parameter.total_printed_pages == 6
        assert order.payment.amount == 7500
        history = OrderStatusHistory.query.filter_by(order_id=order_id).first()
        assert history is not None
        assert "Talaba nusxa sonini o‘zgartirdi" in history.note


def test_admin_can_list_users_and_student_login_goes_to_profile(app, client):
    with app.app_context():
        owner = User(
            full_name="User List Admin",
            username="users_admin",
            email="users_admin@example.com",
            role="owner",
        )
        owner.set_password("Admin123!")
        student = User(
            full_name="Profile Student",
            username="profile_student",
            email="profile_student@example.com",
            role="student",
        )
        student.set_password("Student123!")
        db.session.add_all([owner, student])
        db.session.commit()

    client.post(
        "/admin/login",
        data={"username": "users_admin", "password": "Admin123!"},
    )
    users = client.get("/admin/users?q=Profile Student")
    assert users.status_code == 200
    assert b"Profile Student" in users.data
    assert b"profile_student@example.com" in users.data

    client.post("/admin/logout")
    login = client.post(
        "/auth/login",
        data={"username": "profile_student", "password": "Student123!"},
        follow_redirects=False,
    )
    assert login.status_code == 302
    assert "/student/dashboard" in login.headers["Location"]
