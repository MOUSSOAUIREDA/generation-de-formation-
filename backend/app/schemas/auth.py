
from pydantic import BaseModel, EmailStr, Field, ConfigDict


# Informations nécessaires pour créer un compte
class UserCreate(BaseModel):
    first_name: str = Field(min_length=2, max_length=100)
    last_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


# Informations nécessaires pour se connecter
class UserLogin(BaseModel):
    email: EmailStr
    password: str


# Informations retournées au client
class UserResponse(BaseModel):
    id: str
    first_name: str
    last_name: str
    email: EmailStr
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# Réponse après une connexion réussie
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
