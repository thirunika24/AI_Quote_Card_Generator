"""Application configuration for the AI Quote Card Generator.

This module centralizes filesystem paths and user-facing defaults used across
the project. It intentionally contains no Stable Diffusion or rendering logic.
"""

from pathlib import Path


PROJECT_ROOT: Path = Path(__file__).resolve().parent

ASSETS_DIR: Path = PROJECT_ROOT / "assets"
FONTS_DIR: Path = ASSETS_DIR / "fonts"
ICONS_DIR: Path = ASSETS_DIR / "icons"
GENERATED_IMAGES_DIR: Path = PROJECT_ROOT / "generated_images"
OUTPUTS_DIR: Path = PROJECT_ROOT / "outputs"
DOCUMENTATION_DIR: Path = PROJECT_ROOT / "documentation"

DEFAULT_EXPORT_FORMAT: str = "PNG"
SUPPORTED_EXPORT_FORMATS: tuple[str, ...] = ("PNG", "JPG", "JPEG")

DEFAULT_IMAGE_SIZE: tuple[int, int] = (1024, 1024)
SUPPORTED_ASPECT_RATIOS: dict[str, tuple[int, int]] = {
    "1:1": (1, 1),
    "9:16": (9, 16),
    "16:9": (16, 9),
}

DEFAULT_FONT_SIZE: int = 64
DEFAULT_FONT_COLOR: str = "#FFFFFF"

SUPPORTED_THEMES: tuple[str, ...] = (
    "nature",
    "mountains",
    "forest",
    "ocean",
    "city",
    "space",
    "fantasy",
    "abstract",
)

DEFAULT_OUTPUT_FILENAME: str = "quote_card"

REQUIRED_DIRECTORIES: tuple[Path, ...] = (
    ASSETS_DIR,
    FONTS_DIR,
    ICONS_DIR,
    GENERATED_IMAGES_DIR,
    OUTPUTS_DIR,
    DOCUMENTATION_DIR,
)


def ensure_project_directories() -> None:
    """Create required project directories if they are missing.

    Returns:
        None.
    """
    for directory_path in REQUIRED_DIRECTORIES:
        directory_path.mkdir(parents=True, exist_ok=True)


ensure_project_directories()
