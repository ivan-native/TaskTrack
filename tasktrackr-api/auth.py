from typing import Annotated
from passlib.context import CryptContext
from fastapi import Depends, FastAPI
from fastapi.security import OAuth2PasswordBearer

app = FastAPI()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")


# @app.get("/items/")
# async def read_items(token: Annotated[str, Depends(oauth2_scheme)]):
#     return {"token": token}

def hash_password(password: str):
    hash = context.hash(password)
    return hash


def verify_password(password: str, hashed: hash):
    match = context.verify(password, hashed)
    return match
    


