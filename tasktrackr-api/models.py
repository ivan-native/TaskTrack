from sqlmodel import SQLModel, Field
from datetime import datetime, timezone
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi import FastAPI, HTTPException, Depends
from typing import Generic, TypeVar, Annotated
from pydantic import BaseModel

# fake_users_db = {
#     "johndoe": {
#         "username": "johndoe",
#         "full_name": "John Doe",
#         "email": "johndoe@example.com",
#         "hashed_password": "$argon2id$v=19$m=65536,t=3,p=4$wagCPXjifgvUFBzq4hqe3w$CYaIb8sB+wtD+Vu/P4uod1+Qof8h+1g7bbDlBID48Rc",
#         "disabled": False,
#     }
# }


"""
note:
have to fix all the /tasks/{id}
"""

class Token(SQLModel):
    access_token: str
    token_type: str

class TokenData(SQLModel):
    username: str | None = None

class User(SQLModel, table = True):
    id: int | None = Field(default=None, primary_key=True)
    # email: str | None = None
    # full_name: str | None = None
    # disabled: bool | None = None
    email: str | None = None
    hashed_password: str
    username: str
    # full_name: str | None = None
    disabled: bool | None = False

class UserCreate(SQLModel):
    username: str
    password: str



class Task(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    user_id: int | None = Field(default=None, foreign_key="user.id")
    title: str 
    description: str = Field(index=True)
    due_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), nullable=True, index=True)

class TaskCreate(SQLModel):
    # user_id: int
    title: str
    description: str | None = None
    due_date: datetime | None = None