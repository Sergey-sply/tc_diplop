from dishka import FromDishka
from dishka.integrations.taskiq import inject

from src.application.ports.services.mailing.mail import MailingByMailServicePort
from src.application.schemas.mailing import MailMessage
from src.application.usecases.auth.expire import ExpireSessionUseCase
from src.infrastructure.taskiq.broker import broker


@broker.task(schedule=[{"cron": "*/30 * * * *"}])
@inject
async def expire_session(uc: FromDishka[ExpireSessionUseCase]):
    await uc(500)


@broker.task(task_name="send_message_to_mail")
@inject
async def send_message_to_mail(
    user_id: int,
    msg: MailMessage,
    mail_service: FromDishka[MailingByMailServicePort]
):
    await mail_service.send_mail(user_id, msg)
