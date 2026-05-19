import aiosmtplib
from email.message import EmailMessage

from src.application.ports.services.mailing.mail import MailingByMailServicePort
from src.application.schemas.mailing import MailMessage
from src.infrastructure.core.settings import settings


class MailingByMailService(MailingByMailServicePort):

    def __init__(self):
        self.sender = settings.mail_sender
        self.mail_password = settings.mail_password
        self.hostname = "smtp.gmail.com"
        self.port = 587

    async def send_mail(self, user_id: int, msg: MailMessage) -> None:
        email_msg = EmailMessage()
        email_msg["From"] = self.sender
        email_msg["To"] = msg.to
        email_msg["Subject"] = msg.subject
        email_msg.set_content(msg.content)

        await aiosmtplib.send(
            email_msg,
            hostname=self.hostname,
            port=self.port,
            username=self.sender,
            password=self.mail_password,
        )
