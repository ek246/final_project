from app.schemas.userSchema import UserCreate, UserRead, ProfileUpdate, PasswordChange
from app.models.users import Users
import pytest
from datetime import datetime
from pydantic import ValidationError
from unittest.mock import Mock
from fastapi import HTTPException
from main import change_password
def test_user_create_schema():
    user_create = UserCreate(username="JDoe", email="jdoe@example.com", password="my_password")
    assert user_create.username == "JDoe"
    assert user_create.email == "jdoe@example.com"
    assert user_create.password == "my_password"
def test_user_read_schema():
    user_read = UserRead(id=1, username="JDoe", email="jdoe@example.com", created_at="2024-06-06T12:00:00")
    assert user_read.id == 1
    assert user_read.username == "JDoe"
    assert user_read.email == "jdoe@example.com"
    assert user_read.created_at == datetime(2024, 6, 6, 12, 0, 0)

def test_user_create_invalid_username():
    with pytest.raises(ValidationError):
        UserCreate(username="jj", email="jdoe@example.com", password="my_password")
    with pytest.raises(ValidationError):
        UserCreate(username="a" * 51, email="jdoe@example.com", password="my_password") 
def test_user_create_invalid_email():
    with pytest.raises(ValidationError):
        UserCreate(username="JDoe", email="invalid_email", password="my_password")
def test_user_create_invalid_password():
    with pytest.raises(ValidationError):
        UserCreate(username="JDoe", email="jdoe@example.com", password="short")
def test_user_create_missing_fields():
    with pytest.raises(ValidationError):
        UserCreate(username="JDoe", email="jdoe@example.com")
    with pytest.raises(ValidationError):
        UserCreate(email="jdoe@example.com", password="my_password")
    with pytest.raises(ValidationError):
        UserCreate(username="JDoe", password="my_password")
    with pytest.raises(ValidationError):
        UserCreate()
def test_user_read_excludes_sensitive_fields():
    fake_user = data = {
        "id": 1,
        "username": "JDoe",
        "email": "jdoe@example.com",
        "created_at": "2024-06-06T12:00:00",
        "password": "my_password"
    }
    profile = UserRead.model_validate(fake_user).model_dump()
    assert profile["username"] == "JDoe"
    assert "password" not in profile
    assert "password_hash" not in profile

def test_profile_update_accepts_valid_data():
    profile= ProfileUpdate(username= "ethan_updated", email= "ethan@example.com")

    assert profile.username == "ethan_updated"
    assert profile.email == "ethan@example.com"
@pytest.mark.parametrize("username", ["ek", "e" * 51])
def test_profile_update_rejects_usernames_outside_required_length(username):
    with pytest.raises(ValidationError) as e:
        ProfileUpdate(username= username, email= "ethan@example.com")
    assert e.value.errors()[0]["loc"] == ("username",)
def test_profile_update_rejects_invalid_email():
    with pytest.raises(ValidationError) as e:
        ProfileUpdate(username= "ethan_updated", email= "invalid_email")
def test_profile_update_rejects_blank_current_password():
    with pytest.raises(ValidationError) as e:
        PasswordChange(
            current_password= "",
            new_password="NewPassword123",
            confirm_password="NewPassword123",
        )
        assert e.value.errors()[0]["loc"] == ("current_password",)
@pytest.mark.parametrize(
    ("new_password", "expected_message"),
    [
        ("a" * 7, "Password is below 8 characters"),
        ("é" * 37, "Password is too long and must not have any null characters. Please try a new one"),
        ("Password\x00123", "Password is too long and must not have any null characters. Please try a new one"),
        ("a" * 70, "Password is above 50 characters"),
    ],
)
def test_change_password_rejects_invalid_length(new_password, expected_message):
    password_data = PasswordChange(
        current_password="CurrentPassword123",
        new_password=new_password,
        confirm_password=new_password,
    )
    db = Mock()

    with pytest.raises(HTTPException) as error:
        change_password(password_data, current_user=Mock(), db=db)

    assert error.value.status_code == 400
    assert error.value.detail == expected_message
    db.commit.assert_not_called()
def test_profile_update_rejects_incorrect_current_password():
    password_data= PasswordChange(
        current_password= "IncorrectPassword123",
        new_password= "CorrectPassword123",
        confirm_password= "CorrectPassword123",
    )
    current_user= Mock()
    current_user.verify_password.return_value= False
    current_user.password_hash = "existing-hash"
    db = Mock()

    with pytest.raises(HTTPException) as e:
        change_password(password_data, current_user=current_user, db=db)

    assert e.value.status_code == 400
    assert e.value.detail == "Old password was incorrect"
    current_user.verify_password.assert_called_once_with("IncorrectPassword123")
    assert current_user.password_hash == "existing-hash"
    db.commit.assert_not_called()

def test_new_passwords_are_different():
 password_data= PasswordChange(
        current_password= "CurrentPassword123",
        new_password= "CorrectPassword123",
        confirm_password= "CorrectPassword124",
    )
 current_user= Mock()
 db= Mock()

 with pytest.raises(HTTPException) as e:
        change_password(password_data, current_user=current_user, db=db)

 assert e.value.status_code == 400
 assert e.value.detail == "Passwords do not match"
 current_user.verify_password.assert_not_called()
 db.commit.assert_not_called()

def test_change_password_saves_new_hash_when_both_passwords_are_similar(monkeypatch):
    password_data= PasswordChange(
         current_password= "CurrentPassword123",
         new_password= "CorrectPassword123",
         confirm_password= "CorrectPassword123",
        )
    current_user= Mock()
    current_user.verify_password.return_value= True
    current_user.password_hash = "existing-hash"
    db= Mock()

    hash_password = Mock(return_value="new-hash")
    monkeypatch.setattr(Users, "hash_password", hash_password)
    result= change_password(password_data, current_user=current_user, db=db)

    current_user.verify_password.assert_called_once_with("CurrentPassword123")
    hash_password.assert_called_once_with("CorrectPassword123")
    assert current_user.password_hash== "new-hash"
    db.commit.assert_called_once_with()
    assert result == {"message": "Password change complete"}
    

