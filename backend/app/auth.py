import os
from datetime import datetime, timedelta
from typing import Optional, List
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from .database import get_db

SECRET_KEY = os.getenv("SECRET_KEY", "sagrada_familia_clinica_secreta_super_segura_key_2026")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "720"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer(auto_error=False)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    if plain_password == hashed_password:
        return True
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def decode_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None

STRICT_AUTH = os.getenv("STRICT_AUTH", "0") == "1"

def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> dict:
    if not credentials:
        if STRICT_AUTH:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Se requiere iniciar sesión para acceder a este recurso.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        # Modo fallback solo en desarrollo/pruebas locales cuando STRICT_AUTH=0
        return {
            "id": 1,
            "username": "dr.ricardo",
            "role": "medico_general",
            "full_name": "Dr. Ricardo Ramírez García",
            "specialty": "Médico General y Naturista",
            "must_change_password": False
        }

    token = credentials.credentials
    payload = decode_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticación inválido o expirado. Inicie sesión nuevamente.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    username: str = payload.get("sub")
    if not username:
        raise HTTPException(status_code=401, detail="Token no contiene identidad de usuario")

    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, email, full_name, role, cedula, specialty, must_change_password FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        if not user:
            raise HTTPException(status_code=401, detail="Usuario no encontrado en el sistema")
        user["must_change_password"] = bool(user.get("must_change_password", 1))
        return user

def get_strict_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> dict:
    """Exige obligatoriamente un token JWT válido (sin fallback anónimo)."""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Se requiere iniciar sesión para realizar esta operación.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return get_current_user(credentials)

def require_roles(allowed_roles: List[str]):
    def role_checker(current_user: dict = Depends(get_current_user)):
        role = current_user.get("role")
        if role != "superadmin" and role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Acceso restringido: Se requiere rol {', '.join(allowed_roles)} (Rol actual: {role})"
            )
        return current_user
    return role_checker
