from datetime import datetime

from pydantic import BaseModel


class UserSessionSchema(BaseModel):
    id: int
    user_id: int
    device_id: str
    token: str
    expire_at: datetime