from app.extensions import db
from app.models import User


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
