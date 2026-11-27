from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
import hashlib, hmac, secrets, base64
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.database.session import get_db
from backend.app.models.entities import User

oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=False)
def hash_password(password: str) -> str:
    salt=secrets.token_bytes(16)
    digest=hashlib.scrypt(password.encode(),salt=salt,n=2**14,r=8,p=1,dklen=32)
    return "scrypt$"+base64.urlsafe_b64encode(salt).decode()+"$"+base64.urlsafe_b64encode(digest).decode()
def verify_password(password: str, hashed: str) -> bool:
    try:
        scheme,salt,digest=hashed.split("$",2)
        if scheme!="scrypt": return False
        actual=hashlib.scrypt(password.encode(),salt=base64.urlsafe_b64decode(salt),n=2**14,r=8,p=1,dklen=32)
        return hmac.compare_digest(actual,base64.urlsafe_b64decode(digest))
    except (ValueError,TypeError): return False
def create_token(user: User) -> str:
    return jwt.encode({"sub": str(user.id), "role": user.role.name, "exp": datetime.now(timezone.utc)+timedelta(minutes=settings.access_token_minutes)}, settings.secret_key, algorithm="HS256")
def current_user(token: str | None = Depends(oauth2), db: Session = Depends(get_db)) -> User | None:
    if not token: return None
    try: uid = int(jwt.decode(token, settings.secret_key, algorithms=["HS256"])["sub"])
    except (JWTError, ValueError, KeyError): raise HTTPException(401, "Invalid or expired token")
    user = db.get(User, uid)
    if not user or not user.active: raise HTTPException(401, "Account unavailable")
    return user
def require_roles(*roles):
    def check(user: User | None = Depends(current_user)):
        if not user or user.role.name not in roles: raise HTTPException(403, "Insufficient permissions")
        return user
    return check
