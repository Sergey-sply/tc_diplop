from src.application.ports.services.publisher import TaskPublisherPort
from src.application.schemas.mailing import MailMessage
from src.infrastructure.taskiq.tasks import send_message_to_mail


class TaskiqPublisher(TaskPublisherPort):

    async def send_mail(self, user_id: int, msg: MailMessage) -> None:
        await send_message_to_mail.kiq(user_id=user_id, msg=msg)
