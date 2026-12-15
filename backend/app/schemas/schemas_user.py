from pydantic import BaseModel, EmailStr, Field, ConfigDict

class UserCreate(BaseModel):
    username:str = Field(min_length=3, max_length=20)
    email: EmailStr
    password: str = Field(min_length=8)

class GoogleAuthRequest(BaseModel):
    id_token: str
    
class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_id: int
    username: str
    email: str
    role: str
    is_active: bool