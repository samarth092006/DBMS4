from fastapi import APIRouter, HTTPException, status
from pymongo.errors import DuplicateKeyError

from database import users_collection, verify_admin
from models.user_model import create_user_document
from schemas.user_schema import LoginRequest, RegisterRequest
from utils.auth import create_access_token, hash_password, verify_password
from utils.recommendation import flight_to_public


router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def refresh_users_export() -> None:
    try:
        from export_data import export_users

        export_users()
    except Exception as exc:
        print(f"Could not refresh users.json export: {exc}")


def user_public(user: dict) -> dict:
    public = flight_to_public(user)
    public.pop("password", None)
    return public


@router.post("/register")
def register(payload: RegisterRequest):
    if users_collection.find_one({"email": payload.email}):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    document = create_user_document(payload.name, payload.email, hash_password(payload.password))
    try:
        result = users_collection.insert_one(document)
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered") from exc

    user = users_collection.find_one({"_id": result.inserted_id})
    refresh_users_export()
    token = create_access_token(str(result.inserted_id), role="user", name=user["name"])
    return {"message": "Registration successful", "access_token": token, "token_type": "bearer", "user": user_public(user)}


@router.post("/login")
def login(payload: LoginRequest):
    user = users_collection.find_one({"email": payload.email})
    if not user or not verify_password(payload.password, user.get("password", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    token = create_access_token(str(user["_id"]), role="user", name=user["name"])
    return {"message": "Login successful", "access_token": token, "token_type": "bearer", "user": user_public(user)}


@router.post("/admin-login")
def admin_login(payload: LoginRequest):
    if not verify_admin(payload.email, payload.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin credentials")
    token = create_access_token(payload.email, role="admin", name="Administrator")
    return {
        "message": "Admin login successful",
        "access_token": token,
        "token_type": "bearer",
        "user": {"email": payload.email, "name": "Administrator", "role": "admin"},
    }


@router.post("/logout")
def logout():
    return {"message": "Logout successful. Remove the token from client storage."}
