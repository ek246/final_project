from sqlalchemy import select
from app.models import Users
from time import time_ns
import pytest

def test_user_can_login_with_new_data(client):
    username= f"pw_test_{time_ns()}"
    email = f"{username}@example.com"

    old_password= "OldPassword123"
    new_password= "NewPassword123"

    registration= client.post("/register",  json={"username": username, "email": email, "password": old_password},)
    assert registration.status_code == 201, registration.text

    login=client.post("/login",  json={"email": email, "password": old_password},)
    assert login.status_code == 200, login.text
    token= login.json()["access_token"]

    edit= client.put( "/me/password",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "current_password": old_password,
            "new_password": new_password,
            "confirm_password": new_password,
        },)
    assert edit.status_code== 200, edit.text()

    new_username = f"{username}_updated"
    new_email = f"{new_username}@example.com"

    profile = client.put(
             "/me/profile",
             headers={"Authorization": f"Bearer {token}"},
            json={"username": new_username, "email": new_email},
)
    assert profile.status_code == 200, profile.text

    old_email_login = client.post(
                      "/login",
                      json={"email": email, "password": new_password},
)
    assert old_email_login.status_code == 401, old_email_login.text

    old_password_login = client.post(
                         "/login",
                         json={"email": new_email, "password": old_password},
)
    assert old_password_login.status_code == 401, old_password_login.text

    new_login = client.post(
                "/login",
                json={"email": new_email, "password": new_password},
)
    assert new_login.status_code == 200, new_login.text

    new_token = new_login.json()["access_token"]
    account = client.get(
              "/me",
              headers={"Authorization": f"Bearer {new_token}"},
)
    assert account.status_code == 200, account.text
    assert account.json()["id"] == registration.json()["id"]
    assert account.json()["username"] == new_username
    assert account.json()["email"] == new_email

@pytest.mark.parametrize("duplicate_field", ["username", "email"])
def test_profile_update_rejects_another_users_data(client, duplicate_field):
    suffix= time_ns()
    password= "TestPassword123"

    first_user = {
        "username": f"profile_a_{suffix}",
        "email": f"profile_a_{suffix}@example.com",}
    second_user = {
        "username": f"profile_b_{suffix}",
        "email": f"profile_b_{suffix}@example.com",} 
    profiles = []
    headers = []
    for user in (first_user, second_user):
        registration= client.post("/register", json={**user, "password": password})
        assert registration.status_code == 201, registration.text
        profiles.append({"id": registration.json()["id"], **user})
        login= client.post("/login", json={"email": user["email"], "password": password})
        assert login.status_code == 200, login.text
        token= login.json()["access_token"]
        headers.append({"Authorization": f"Bearer {token}"})

    headers_first, headers_second= headers
    profiles_first, profiles_second= profiles

    update_attempt= {
        "username": f"profile_new_{suffix}",
        "email": f"profile_new_{suffix}@example.com",
    } 
    update_attempt[duplicate_field] = second_user[duplicate_field]
    response= client.put("/me/profile", json=update_attempt, headers=headers_first)
    assert response.status_code == 409, response.text
    account_one = client.get("/me", headers= headers_first)
    assert account_one.status_code== 200, account_one.text
    assert account_one.json() == profiles_first
    account_two = client.get("/me", headers=headers_second)
    assert account_two.status_code == 200, account_two.text
    assert account_two.json() == profiles_second
