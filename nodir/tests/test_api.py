from app.extensions import db
from app.models import Order, Payment, Printer, PrintParameter, UploadedFile, User
from app.utils import hash_code
from io import BytesIO
from pypdf import PdfWriter


def make_blank_pdf():
    output = BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.write(output)
    output.seek(0)
    return output


def test_student_can_register_login_and_load_orders(client):
    response = client.post(
        "/api/auth/register",
        json={
            "fullName": "Test Talaba",
            "username": "api_student",
            "email": "api_student@example.com",
            "password": "Strong123!",
            "confirm": "Strong123!",
        },
    )
    assert response.status_code == 201
    assert response.json["user"]["role"] == "student"

    response = client.post(
        "/api/auth/login",
        json={"username": "api_student", "password": "Strong123!"},
    )
    assert response.status_code == 200

    response = client.get("/api/student/orders")
    assert response.status_code == 200
    assert response.json["orders"] == []


def test_student_api_requires_authentication(client):
    response = client.get("/api/student/orders")
    assert response.status_code == 401
    assert response.is_json


def test_student_can_submit_pdf_order_through_api(client):
    client.post(
        "/api/auth/register",
        json={
            "fullName": "PDF API Talaba",
            "username": "pdf_api_student",
            "email": "pdf_api_student@example.com",
            "password": "Strong123!",
            "confirm": "Strong123!",
        },
    )
    login = client.post(
        "/api/auth/login",
        json={"username": "pdf_api_student", "password": "Strong123!"},
    )
    assert login.status_code == 200
    assert login.json["user"]["role"] == "student"

    response = client.post(
        "/api/student/orders",
        data={
            "file": (make_blank_pdf(), "hujjat.pdf", "application/pdf"),
            "pageFrom": "1",
            "pageTo": "1",
            "copies": "1",
            "colorMode": "bw",
            "sideMode": "single",
            "bindingType": "none",
        },
    )
    assert response.status_code == 201


def test_student_can_login_logout_and_login_again(client):
    client.post(
        "/api/auth/register",
        json={
            "fullName": "Qayta Kirish Talaba",
            "username": "repeat_student",
            "email": "repeat_student@example.com",
            "password": "Strong123!",
            "confirm": "Strong123!",
        },
    )

    first_login = client.post(
        "/api/auth/login",
        json={"username": "repeat_student", "password": "Strong123!"},
    )
    assert first_login.status_code == 200

    logout = client.post("/api/auth/logout")
    assert logout.status_code == 200
    assert client.get("/api/student/orders").status_code == 401

    second_login = client.post(
        "/api/auth/login",
        json={"username": "repeat_student", "password": "Strong123!"},
    )
    assert second_login.status_code == 200
    assert client.get("/api/student/orders").status_code == 200


def test_pickup_marks_payment_paid_and_code_used(app, client):
    with app.app_context():
        operator = User(full_name="API Operator", username="api_operator", email="api_operator@test.local", role="operator")
        operator.set_password("Operator123!")
        student = User(full_name="API Student", username="api_student_pickup", email="api_pickup@test.local", role="student")
        student.set_password("Student123!")
        db.session.add_all([operator, student])
        db.session.flush()
        order = Order(
            order_number="PICKUP01",
            student_id=student.id,
            status="ready",
            pickup_code_hash=hash_code("123456"),
            total_price=5000,
        )
        db.session.add(order)
        db.session.flush()
        db.session.add(Payment(order_id=order.id, amount=5000))
        db.session.commit()
        order_id = order.id

    client.post("/api/auth/login", json={"username": "api_operator", "password": "Operator123!"})
    response = client.post("/api/operator/pickup", json={"code": "123456"})
    assert response.status_code == 200

    with app.app_context():
        order = db.session.get(Order, order_id)
        assert order.status == "completed"
        assert order.pickup_code_used is True
        assert order.payment.payment_status == "paid"
        assert order.payment.accepted_by is not None


def test_status_printing_assigns_matching_printer(app, client):
    with app.app_context():
        operator = User(full_name="Printer Operator", username="printer_operator", email="printer_operator@test.local", role="operator")
        operator.set_password("Operator123!")
        student = User(full_name="Printer Student", username="printer_student", email="printer_student@test.local", role="student")
        student.set_password("Student123!")
        db.session.add_all([operator, student])
        db.session.flush()
        printer = Printer(name="Rangli printer", color_mode="color")
        db.session.add(printer)
        db.session.flush()
        order = Order(order_number="PRINT01", student_id=student.id, status="new", pickup_code_hash=hash_code("111111"), total_price=1500)
        db.session.add(order)
        db.session.flush()
        db.session.add(PrintParameter(
            order_id=order.id, page_from=1, page_to=1, copies=1,
            color_mode="color", side_mode="single", binding_type="none",
            selected_page_count=1, total_printed_pages=1, calculated_sheet_count=1,
            print_cost=1500, binding_cost=0, urgent_cost=0,
        ))
        db.session.commit()
        order_id = order.id

    client.post("/api/auth/login", json={"username": "printer_operator", "password": "Operator123!"})
    response = client.patch(f"/api/operator/orders/{order_id}/status", json={"status": "printing"})
    assert response.status_code == 200

    with app.app_context():
        order = db.session.get(Order, order_id)
        assert order.status == "printing"
        assert order.printer.color_mode == "color"
