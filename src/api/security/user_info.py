from typing import Annotated

from fastapi import Header, Request, Depends, HTTPException
from pydantic import BaseModel
from starlette import status


class UserRequestInfo(BaseModel):
    device_id: str
    ip: str


async def get_user_request_info(
    request: Request,
    x_device_id: str = Header(None, alias="X-Device-ID")
):
    if not x_device_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="X-Device-ID required"
        )
    ip = request.client.host
    return UserRequestInfo(
        device_id=x_device_id,
        ip=ip
    )

RequestClient = Annotated[UserRequestInfo, Depends(get_user_request_info)]