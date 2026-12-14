from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from .config import settings

pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer = HTTPBearer()

def create_token(subject: str):
    payload = {"sub": subject, "exp": datetime.now(timezone.utc) + timedelta(hours=8)}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")

def require_admin(credentials: HTTPAuthorizationCredentials = Depends(bearer)):
    try:
        data = jwt.decode(credentials.credentials, settings.jwt_secret, algorithms=["HS256"])
        if data.get("sub") != settings.admin_name:
            raise ValueError()
        return data["sub"]
    except (JWTError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired admin token")
