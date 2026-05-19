import bcrypt

from src.application.ports.services.security.password import PasswordProcessorPort


class PasswordProcessor(PasswordProcessorPort):
    def hash_password(self, password: str) -> str:
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    def verify_password(self, password: str, hashed_password: str) -> bool:
        return bcrypt.checkpw(password.encode(), hashed_password.encode())