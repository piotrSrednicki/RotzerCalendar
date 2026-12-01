"""Shared application constants."""

from typing import Final

APP_PORT: Final[int] = 8000
DEFAULT_OAUTH_REDIRECT_URL: Final[str] = f"http://localhost:{APP_PORT}/oauth_callback"

FOLDER_NAME: Final[str] = "Karta_Rotzera_NPR"
MIN_COMPARISON_CYCLES: Final[int] = 2
MAX_COMPARISON_CYCLES: Final[int] = 3

BACKGROUND_COLOR: Final[str] = "#F8F6F0"
TEXT_COLOR: Final[str] = "#26332B"
SAGE_COLOR: Final[str] = "#526B5B"
TERRACOTTA_COLOR: Final[str] = "#C87968"
