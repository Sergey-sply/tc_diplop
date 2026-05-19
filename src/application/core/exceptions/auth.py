
class UserAlreadyExist(Exception):
    def __init__(self, email: str):
        super().__init__(f"Email already registered, email: {email}")
        self.email = email


class UserNotExist(Exception):
    def __init__(self, email: str):
        super().__init__(f"User not exist, email: {email}")
        self.email = email

class InvalidLoginData(Exception): ...

class RefreshTokenNotExist(Exception): ...
class RefreshTokenExpired(Exception): ...

class AccessTokenExpired(Exception): ...
class AccessTokenInvalid(Exception): ...