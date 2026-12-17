from pydantic import BaseModel, EmailStr, Field
from typing import Literal

class RegisterBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=10, max_length=128)
class LoginBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
class KeyBody(BaseModel):
    label: str = Field(default="Default key", min_length=1, max_length=60)
class MessageBody(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1, max_length=24000)
class ChatBody(BaseModel):
    model: str | None = None
    messages: list[MessageBody] = Field(min_length=1, max_length=100)
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=700, ge=1, le=8192)
    strategy: Literal["auto", "single", "ensemble"] = "auto"
    stream: bool = False
class ConversationBody(BaseModel):
    title: str = Field(default="New chat", min_length=1, max_length=120)
class MessageSaveBody(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=24000)
