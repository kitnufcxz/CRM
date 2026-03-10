from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel


class UserRole(str, Enum):
    admin = "admin"
    user = "user"


class TaskStatus(str, Enum):
    pending = "pending"
    completed = "completed"
    failed = "failed"


class ParsedItemStatus(str, Enum):
    active = "active"
    reserved = "reserved"
    sold = "sold"


class UserBase(BaseModel):
    telegram_id: str
    username: Optional[str] = None


class UserCreate(UserBase):
    role: UserRole = UserRole.user


class UserOut(UserBase):
    id: int
    role: UserRole
    created_at: datetime

    class Config:
        from_attributes = True


class VintedProfileBase(BaseModel):
    profile_url: str
    profile_name: Optional[str] = None


class VintedProfileCreate(VintedProfileBase):
    pass


class VintedProfileOut(VintedProfileBase):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class ItemImageCreate(BaseModel):
    image_url: str


class ItemImageOut(ItemImageCreate):
    id: int

    class Config:
        from_attributes = True


class ItemBase(BaseModel):
    title: str
    description: Optional[str] = None
    price: float


class ItemCreate(ItemBase):
    images: List[ItemImageCreate] = []


class ItemOut(ItemBase):
    id: int
    created_by: Optional[int]
    created_at: datetime
    images: List[ItemImageOut] = []

    class Config:
        from_attributes = True


class TaskBase(BaseModel):
    item_id: int
    user_id: int


class TaskCreate(TaskBase):
    pass


class TaskOut(BaseModel):
    id: int
    item_id: int
    user_id: int
    status: TaskStatus
    assigned_at: datetime
    completed_at: Optional[datetime]
    item: ItemOut

    class Config:
        from_attributes = True


class ParsedItemOut(BaseModel):
    id: int
    profile_id: int
    title: str
    price: float
    status: ParsedItemStatus
    url: str

    class Config:
        from_attributes = True


class SaleCreate(BaseModel):
    user_id: Optional[int]
    item_title: str
    price: float


class SaleOut(BaseModel):
    id: int
    user_id: Optional[int]
    item_title: str
    price: float
    sold_at: datetime

    class Config:
        from_attributes = True


class UserStatsOut(BaseModel):
    user_id: int
    username: Optional[str]
    vinted_profiles_count: int
    completed_tasks: int
    failed_tasks: int
    sales_count: int


class TelegramAuthIn(BaseModel):
    telegram_id: str
    username: Optional[str] = None


class TelegramAuthOut(BaseModel):
    user: UserOut
    is_admin: bool

