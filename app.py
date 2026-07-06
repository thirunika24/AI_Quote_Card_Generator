"""Application entry point for the AI Quote Card Generator."""

from __future__ import annotations

import logging

from ui.interface import build_interface


LOGGER = logging.getLogger(__name__)

SERVER_NAME = "127.0.0.1"
SERVER_PORT = 7860
LAUNCH_BROWSER = True


def configure_logging() -> None:
    """Configure application logging.

    Returns:
        None.
    """

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def launch_app(
    server_name: str = SERVER_NAME,
    server_port: int = SERVER_PORT,
    launch_browser: bool = LAUNCH_BROWSER,
) -> None:
    """Build and launch the Gradio application.

    Args:
        server_name: Hostname or IP address used by the Gradio server.
        server_port: Port used by the Gradio server.
        launch_browser: Whether Gradio should open the app in a browser.

    Raises:
        RuntimeError: If the application fails to start.

    Returns:
        None.
    """

    try:
        interface = build_interface()
        LOGGER.info(
            "Starting AI Quote Card Generator at http://%s:%s",
            server_name,
            server_port,
        )
        interface.launch(
            server_name=server_name,
            server_port=server_port,
            inbrowser=launch_browser,
        )
    except Exception as error:
        LOGGER.exception("Failed to start the AI Quote Card Generator.")
        raise RuntimeError("Unable to start the application.") from error


def main() -> None:
    """Run the application.

    Returns:
        None.
    """

    configure_logging()
    launch_app()


if __name__ == "__main__":
    main()
