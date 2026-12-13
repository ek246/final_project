from time import time_ns
from playwright.sync_api import expect
import pytest

BASE_URL= "http://127.0.0.1:8000"

def test_user_can_update_account_and_sign_in_again(page, browser):
    suffix= time_ns()
    old_username= f"settings_{suffix}"
    oid_email= f"{old_username}@example.com"
    old_password= "oldPassword123"
    updated_username = f"updated_{suffix}"
    updated_email = f"{updated_username}@example.com"
    updated_password = "NewPassword456"

    registration= page.request.post(
        f"{BASE_URL}/register",
        data={
            "username": old_username,
            "password": old_password,
            "email": oid_email,
        }
   )
    assert registration.status== 201, registration.text()

    page.goto(f"{BASE_URL}/login")
    page.get_by_label("Email", exact= True).fill(oid_email)
    page.get_by_label("Password", exact= True).fill(old_password)
    page.get_by_role("button", name= "Log In", exact= True).click() 
    page.get_by_role("link", name= "Account Settings").click()

    username_field= page.get_by_label("Username", exact= True)   
    email_field= page.get_by_label("Email", exact= True)
    expect(username_field).to_have_value(old_username)
    expect(email_field).to_have_value(oid_email)

    username_field.fill(updated_username)
    email_field.fill(updated_email)
    page.get_by_role("button", name="Review edits").click()

    preview= page.locator("#profile-changes")
    expect(preview).to_be_visible()
    expect(preview).to_contain_text(updated_username)
    expect(preview).to_contain_text(updated_email)

    page.get_by_role("button", name="Accept changes", exact= True).click()
    expect(page.locator("#profile-message")).to_have_text(
        "Your profile changes have been saved."
    )
    page.get_by_label("Current Password", exact=True).fill(old_password)
    page.get_by_label("New Password", exact=True).fill(updated_password)
    page.get_by_label("Accept New Password", exact=True).fill(updated_password)
    page.get_by_role("button", name="Change password", exact=True).click()
    expect(page.locator("#password-message")).to_have_text(
        "Password change complete"
    )
    new_context= browser.new_context()
    try:
        login_page = new_context.new_page()
        login_page.goto(f"{BASE_URL}/login")
        login_page.get_by_label("Email", exact=True).fill(updated_email)
        login_page.get_by_label("Password", exact=True).fill(updated_password)
        login_page.get_by_role("button", name="Log In", exact=True).click()
        expect(login_page.locator("#login-message")).to_have_text(
            f"Login successful. Welcome, {updated_username}."
        )
    finally:
        new_context.close()
def test_review_profile_edits_without_saving(page):
    suffix= time_ns()
    old_username= f"settings_{suffix}"
    old_email= f"{old_username}@example.com"
    password= "oldPassword123"

    draft_username=f"draft_{suffix}"
    draft_email=f"{draft_username}@example.com"
    registration = page.request.post(
        f"{BASE_URL}/register",
        data={
            "username": old_username,
            "email": old_email,
            "password": password,
        },
    )
    assert registration.status == 201, registration.text()

    page.goto(f"{BASE_URL}/login")
    page.get_by_label("Email", exact=True).fill(old_email)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_role("button", name="Log In", exact=True).click()
    page.get_by_role("link", name="Account Settings").click()

    username_field = page.get_by_label("Username", exact=True)
    email_field = page.get_by_label("Email", exact=True)
    expect(username_field).to_have_value(old_username)
    expect(email_field).to_have_value(old_email)

    username_field.fill(draft_username)
    email_field.fill(draft_email)
    page.get_by_role("button", name="Review edits", exact=True).click()

    preview = page.locator("#profile-changes")
    expect(preview).to_be_visible()
    expect(preview).to_contain_text(old_username)
    expect(preview).to_contain_text(draft_username)
    expect(preview).to_contain_text(old_email)
    expect(preview).to_contain_text(draft_email)

    page.get_by_role("button", name="Return To Editing", exact=True).click()
    expect(preview).to_be_hidden()
    expect(username_field).to_have_value(draft_username)
    expect(email_field).to_have_value(draft_email)

    page.reload()
    expect(username_field).to_have_value(old_username)
    expect(email_field).to_have_value(old_email)

def test_user_submits_mismatched_new_passwords(page):
    username = f"mismatch_{time_ns()}"
    email = f"{username}@example.com"
    current_password = "OldPassword123"

    registration= page.request.post(
        f"{BASE_URL}/register",
        data={
            "username":username,
            "email":email,
            "password":current_password,
        },
    )
    assert registration.status== 201, registration.text()
    page.goto(f"{BASE_URL}/login")
    page.get_by_label("Email", exact=True).fill(email)
    page.get_by_label("Password", exact=True).fill(current_password)
    page.get_by_role("button", name="Log In", exact=True).click()
    page.get_by_role("link", name="Account Settings").click()

    page.get_by_label("Current Password", exact=True).fill(current_password)
    page.get_by_label("New Password", exact=True).fill("NewPassword123")
    page.get_by_label("Accept New Password", exact=True).fill("NewPassword456")
    page.get_by_role("button", name="Change password", exact=True).click()

    message = page.locator("#password-message")
    expect(message).to_be_visible()
    expect(message).to_have_text("New passwords do not match.")

def test_change_password_denies_wrong_current_password(page, browser):
    username= f"wrong_password_{time_ns()}"
    email= f"{username}@example.com"
    old_password= "OldPassword123"
    new_password= "NewPassword223"

    registration = page.request.post(
        f"{BASE_URL}/register",
        data={
            "username": username,
            "email": email,
            "password": old_password,
        },
    )
    assert registration.status == 201, registration.text()

    page.goto(f"{BASE_URL}/login")
    page.get_by_label("Email", exact=True).fill(email)
    page.get_by_label("Password", exact=True).fill(old_password)
    page.get_by_role("button", name="Log In", exact=True).click()
    page.get_by_role("link", name="Account Settings").click()

    page.get_by_label("Current Password", exact=True).fill("WrongPassword123")
    page.get_by_label("New Password", exact=True).fill(new_password)
    page.get_by_label("Accept New Password", exact=True).fill(new_password)
    page.get_by_role("button", name="Change password", exact=True).click()

    message = page.locator("#password-message")
    expect(message).to_be_visible()
    expect(message).to_have_text("Old password was incorrect")

    fresh_context = browser.new_context()
    try:
        login_page = fresh_context.new_page()
        login_page.goto(f"{BASE_URL}/login")
        login_page.get_by_label("Email", exact=True).fill(email)
        login_page.get_by_label("Password", exact=True).fill(old_password)
        login_page.get_by_role("button", name="Log In", exact=True).click()
        expect(login_page.locator("#login-message")).to_have_text(
            f"Login successful. Welcome, {username}."
        )
    finally:
        fresh_context.close()
@pytest.mark.parametrize("duplicate_field", ["username", "email"])
def test_profile_update_denies_duplicated_account_data(page, duplicate_field):
    suffix= time_ns()
    username= f"settings_{suffix}"
    first_email= f"{username}@example.com"
    other_username= f"other_{suffix}"
    duplicate_email= f"{other_username}@example.com"
    password= "OldPassword123"

    for account_username, account_email in(
        (username, first_email),
        (other_username, duplicate_email),
    ):
        registration= page.request.post(
            f"{BASE_URL}/register",
            data={
                "username": account_username,
                "email": account_email,
                "password": password,
            }
        )
        assert registration.status== 201, registration.text()
    page.goto(f"{BASE_URL}/login")
    page.get_by_label("Email", exact=True).fill(first_email)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_role("button", name="Log In", exact=True).click()
    page.get_by_role("link", name="Account Settings", exact=True).click()

    username_field= page.get_by_label("Username", exact=True)
    email_field= page.get_by_label("Email", exact=True)
    expect(username_field).to_have_value(username)
    expect(email_field).to_have_value(first_email)
    if duplicate_field == "username":
        duplicate_value = other_username
        username_field.fill(duplicate_value)
    else:
        duplicate_value = duplicate_email
        email_field.fill(duplicate_value)
    page.get_by_role("button", name="Review edits", exact=True).click()
    expect(page.locator("#profile-changes")).to_contain_text(duplicate_value)

    with page.expect_response(
        lambda response: response.url == f"{BASE_URL}/me/profile"
        and response.request.method == "PUT"
    ) as update:
        page.get_by_role("button", name="Accept changes", exact=True).click()

    response = update.value
    assert response.status == 409, response.text()

    message = page.locator("#profile-message")
    expect(message).to_be_visible()
    expect(message).to_have_text("Username or email is already being used")

    page.reload()
    expect(username_field).to_have_value(username, timeout=15_000)
    expect(email_field).to_have_value(first_email, timeout=15_000)
              
