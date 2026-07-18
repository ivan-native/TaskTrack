from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from annotated_types import T
from sqlmodel import select
from typing import Generic, TypeVar, Annotated
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
import database 
import jwt
from jwt.exceptions import InvalidTokenError
from database import SessionDep
from models import User, UserCreate, Task, TaskCreate, Token, TokenData
from auth import hash_password, verify_password
from dotenv import load_dotenv
import os

"""
User:
- id
- email
- password

Task
- id
- user_id
- title
- description (optional)
- status
- due_date (optional)
"""

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

DUMMY_HASH = hash_password("dummypassword")

@asynccontextmanager
async def lifespan(app: FastAPI):
    database.create_db_and_tables()
    yield 

app = FastAPI(lifespan=lifespan)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def get_user(db, username: str):
    if username in db:
        user_dict = db[username]
        return UserCreate(**user_dict)


def authenticate_user(fake_db, username: str, password: str):
    user = get_user(fake_db, username)
    if not user:
        verify_password(password, DUMMY_HASH)
        return False
    if not verify_password(password, user.hashed_password):
        return False
    return user

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


async def get_current_user(token: Annotated[User, Depends(oauth2_scheme)], session: SessionDep):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise credentials_exception
        token_data = TokenData(username=username)
    except InvalidTokenError:
        raise credentials_exception
    user = session.exec(select(User).where(User.username == token_data.username)).first()
    if user is None:
        raise credentials_exception
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
):
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

# def fake_decode_token(token):
#     # This doesn't provide any security at all
#     # Check the next version
#     user = get_user(fake_users_db, token)
#     return user


@app.post("/token")
async def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], session: SessionDep) -> Token:
    user_login = session.exec(select(User).where(User.username == form_data.username))
    user = user_login.first()
    if not user:
        raise HTTPException(status_code=401, detail="Email does not exist")
    password = verify_password(form_data.password, user.hashed_password)
    if password == False:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username}, expires_delta=access_token_expires
    )

    return Token(access_token=access_token, token_type="bearer")

# @app.post("/token")
# async def login_for_access_token(
#     form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
# ) -> Token:
#     user = authenticate_user(fake_users_db, form_data.username, form_data.password)
#     if not user:
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Incorrect username or password",
#             headers={"WWW-Authenticate": "Bearer"},
#         )
#     access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
#     access_token = create_access_token(
#         data={"sub": user.username}, expires_delta=access_token_expires
#     )
#     return Token(access_token=access_token, token_type="bearer")

@app.get("/users/me/")
async def read_users_me(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> User:
    return current_user


@app.get("/users/me/items/")
async def read_own_items(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return [{"item_id": "Foo", "owner": current_user.username}]


# @app.get("/users/me")
# async def read_users_me(
#     current_user: Annotated[User, Depends(get_current_active_user)],
# ):
#     return current_user


# @app.get("/items/")
# async def read_items(token: Annotated[str, Depends(oauth2_scheme)]):
#     return {"token": token}

#fastapi dev main.py

T = TypeVar("T")
class Response(BaseModel, Generic[T]):
    data: T


"""
need to fix email for this


what I want to add:
another parameter for unhashed password

"""

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/user", status_code=201, response_model=Response[User])
async def create_user(user: UserCreate, session: SessionDep):
    user.password = hash_password(user.password)
    u = User(username=user.username, hashed_password=user.password, disabled=False)

    session.add(u)
    session.commit()
    session.refresh(u)
    return {"data": u}

@app.get("/user", response_model=Response[list[User]])
async def read_user(session: SessionDep):
    data = session.exec(select(User)).all()
    return {"data": data}


@app.get("/user/{id}",  response_model=Response[User])
async def read_user(id: int, session: SessionDep):
    data = session.get(User, id)
    if not data:
        raise HTTPException(status_code=404)
    return {"data": data}    

@app.put("/user/{id}", response_model=Response[User])
async def update_user(id: int, user: UserCreate, session: SessionDep):
    data = session.get(User, id)
    if not data:
        raise HTTPException(status_code=404)
    data.username = user.username
    data.hashed_password = hash_password(user.password)
    session.add(data)
    session.commit()
    session.refresh(data)
    return {"data": data}

@app.delete("/user/{id}", status_code=204)
async def delete_user(id: int, session: SessionDep):
    data = session.get(User, id)
    if not data:
        raise HTTPException(status_code=404)
    session.delete(data)
    session.commit()


# Tasks


"""
To fix:

for post, put, and delete, make it so that i can only do modifications
on the tasks connected to the user_id for that account
"""
@app.post("/tasks", status_code=201, response_model=Response[Task])
async def create_task(task: TaskCreate, session: SessionDep, current_user: Annotated[User, Depends(get_current_active_user)]):
    data = Task.model_validate(task)
    data.user_id = current_user.id

    session.add(data)
    session.commit()
    session.refresh(data)
    return {"data": data}

@app.get("/tasks", response_model=Response[list[Task]])
async def read_task(session: SessionDep, current_user: Annotated[User, Depends(get_current_active_user)]):
    data = session.exec(select(Task).where(Task.user_id == current_user.id))
    return {"data": data} 

"""
need to fix below
"""

@app.get("/tasks/{id}",  response_model=Response[Task])
async def read_task(id: int, session: SessionDep, current_user: Annotated[User, Depends(get_current_active_user)]):
    data = session.get(Task, id)
    if not data or data.user_id != current_user.id:
        raise HTTPException(status_code=404)
    return {"data": data}    


@app.put("/tasks/{id}", response_model=Response[Task])
async def update_task(id: int, task: TaskCreate, session: SessionDep, current_user: Annotated[User, Depends(get_current_active_user)]):
    data = session.get(Task,id)
    if not data or data.user_id != current_user.id:
        raise HTTPException(status_code=404)
    data.title = task.title
    data.description = task.description
    data.due_date = task.due_date 
    session.add(data)
    session.commit()
    session.refresh(data)
    return {"data": data}

@app.delete("/tasks/{id}", status_code=204)
async def delete_task(id: int, session: SessionDep, current_user: Annotated[User, Depends(get_current_active_user)]):
    data = session.get(Task, id)
    if not data or data.user_id != current_user.id:
        raise HTTPException(status_code=404)
    session.delete(data)
    session.commit()

