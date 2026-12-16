"""Single-port production server serving the prebuilt Reflex frontend + backend."""

import os

from reflex_base import constants
from reflex_base.environment import environment
from reflex.utils import exec as rx_exec


def main() -> None:
    port = int(os.getenv("PORT", "10000"))
    host = os.getenv("HOST", "0.0.0.0")
    os.environ.setdefault("GRANIAN_WORKERS", "1")
    environment.REFLEX_ENV_MODE.set(constants.Env.PROD)
    environment.REFLEX_SKIP_COMPILE.set(True)
    environment.REFLEX_MOUNT_FRONTEND_COMPILED_APP.set(True)
    rx_exec.run_backend_prod(
        host,
        port,
        constants.LogLevel.INFO,
        mount_frontend_compiled_app=True,
    )


if __name__ == "__main__":
    main()
