import logging
import platform
from typing import Literal

import uvicorn

from src.api.core.setup import create_fastapi_app
from src.infrastructure.core.settings import settings


app = create_fastapi_app()

def configure_webserver() -> uvicorn.Server:

    loop: Literal["auto", "uvloop"]
    if platform.system().lower() == "linux":
        try:
            import uvloop

            uvloop.install()
            loop = "uvloop"
        except ModuleNotFoundError:
            loop = "auto"
    else:
        loop = "auto"
    # ===============================

    server = uvicorn.Server(
        uvicorn.Config(
            app,
            host=settings.DOMAIN_HOST,
            port=settings.DOMAIN_PORT,
            workers=settings.WORKERS,
            reload=False,
            forwarded_allow_ips="*",
            proxy_headers=True,
            server_header=False,
            date_header=False,
            log_level=logging.DEBUG,
            loop=loop,
        ),
    )
    return server

if __name__ == '__main__':
    server = configure_webserver()
    server.run()