from pydantic import BaseModel, EmailStr, Field



class UserCreate(BaseModel):
    username:str = Field(min_length=3, max_length=20)
    email: EmailStr
    password: str = Field(min_length=8)


class GoogleAuthRequest(BaseModel):
    id_token: str
    
class UserResponse(BaseModel):
    username: str
    email: str 
