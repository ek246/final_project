from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field

class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserRead(BaseModel):
    model_config= ConfigDict(from_attributes=True)

    id: int
    username: str
    email: EmailStr
    created_at: datetime

class ProfileUpdate(BaseModel):
    username: str = Field (min_length=3, max_length=50)
    email: EmailStr = Field (max_legth=255)

class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str
    confirm_password: str