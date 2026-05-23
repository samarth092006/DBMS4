from datetime import datetime, timezone


def create_user_document(name: str, email: str, hashed_password: str) -> dict:
    return {
        "name": name.strip(),
        "email": email.lower().strip(),
        "password": hashed_password,
        "created_at": datetime.now(timezone.utc),
    }
