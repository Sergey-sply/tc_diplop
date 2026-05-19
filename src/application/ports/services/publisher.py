from asyncio import Protocol

from src.application.schemas.mailing import MailMessage


class TaskPublisherPort(Protocol):

    async def send_mail(self, user_id: int, msg: MailMessage) -> None: ...