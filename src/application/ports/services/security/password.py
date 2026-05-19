from typing import Protocol


class PasswordProcessorPort(Protocol):
    #@staticmethod
    def hash_password(self, password: str) -> str: ...

    #@staticmethod
    def verify_password(self, password: str, hashed_password: str) -> bool: ...