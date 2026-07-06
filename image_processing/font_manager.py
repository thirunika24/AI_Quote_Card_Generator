"""Font management utilities for quote card text rendering."""

from __future__ import annotations

from pathlib import Path
from typing import TypeAlias

from PIL import Image, ImageDraw, ImageFont

from config import DEFAULT_FONT_SIZE, FONTS_DIR


FontType: TypeAlias = ImageFont.FreeTypeFont | ImageFont.ImageFont


class FontManager:
    """Loads, validates, measures, wraps, and sizes fonts.

    This class is limited to font management. It does not render text onto
    final images and does not export image files.
    """

    DEFAULT_MIN_FONT_SIZE = 12
    DEFAULT_MAX_FONT_SIZE = DEFAULT_FONT_SIZE

    def __init__(
        self,
        fonts_dir: Path = FONTS_DIR,
        min_font_size: int = DEFAULT_MIN_FONT_SIZE,
        max_font_size: int = DEFAULT_MAX_FONT_SIZE,
    ) -> None:
        """Initialize the font manager.

        Args:
            fonts_dir: Directory containing custom font files.
            min_font_size: Smallest font size allowed when fitting text.
            max_font_size: Largest font size allowed when fitting text.

        Raises:
            ValueError: If font size limits are invalid.
        """

        self.fonts_dir = Path(fonts_dir)
        self.min_font_size = self._validate_font_size(
            min_font_size,
            "minimum font size",
        )
        self.max_font_size = self._validate_font_size(
            max_font_size,
            "maximum font size",
        )

        if self.min_font_size > self.max_font_size:
            raise ValueError(
                "Minimum font size cannot be greater than maximum font size."
            )

    def get_font_path(self, font_name: str) -> Path:
        """Return the absolute path for a font inside the configured font directory.

        Args:
            font_name: Font file name located in the configured fonts directory.

        Returns:
            Absolute path to the requested font.

        Raises:
            ValueError: If the font name is empty or contains path separators.
        """

        if not isinstance(font_name, str) or not font_name.strip():
            raise ValueError("Font name cannot be empty.")

        font_path = Path(font_name.strip())
        if font_path.name != font_name.strip():
            raise ValueError("Font name must be a file name, not a path.")

        return self.fonts_dir / font_path.name

    def font_exists(self, font_name: str) -> bool:
        """Check whether a custom font exists in the configured font directory.

        Args:
            font_name: Font file name to validate.

        Returns:
            True when the font exists and is a file, otherwise False.
        """

        return self.get_font_path(font_name).is_file()

    def validate_font_exists(self, font_name: str) -> Path:
        """Validate that a font exists in the configured font directory.

        Args:
            font_name: Font file name to validate.

        Returns:
            Path to the validated font file.

        Raises:
            FileNotFoundError: If the requested font file does not exist.
            ValueError: If the font name is invalid.
        """

        font_path = self.get_font_path(font_name)
        if not font_path.is_file():
            raise FileNotFoundError(
                f"Font file '{font_name}' was not found in '{self.fonts_dir}'."
            )

        return font_path

    def load_font(
        self,
        font_name: str | None = None,
        font_size: int = DEFAULT_FONT_SIZE,
        *,
        fallback_to_default: bool = True,
    ) -> FontType:
        """Load a custom font or fall back to Pillow's default font.

        Args:
            font_name: Font file name in the configured fonts directory.
            font_size: Font size to load.
            fallback_to_default: Whether to use Pillow's default font when the
                custom font is missing or cannot be loaded.

        Returns:
            A Pillow font instance.

        Raises:
            FileNotFoundError: If the font is missing and fallback is disabled.
            OSError: If the font cannot be loaded and fallback is disabled.
            ValueError: If the font size is invalid.
        """

        validated_size = self._validate_font_size(font_size, "font size")

        if font_name is None or not font_name.strip():
            return self._load_default_font(validated_size)

        try:
            font_path = self.validate_font_exists(font_name)
            return ImageFont.truetype(str(font_path), validated_size)
        except (FileNotFoundError, OSError):
            if fallback_to_default:
                return self._load_default_font(validated_size)
            raise

    def measure_text(
        self,
        text: str,
        font: FontType,
        draw: ImageDraw.ImageDraw | None = None,
    ) -> tuple[int, int]:
        """Measure rendered text width and height.

        Args:
            text: Text to measure.
            font: Pillow font used for measurement.
            draw: Optional Pillow ImageDraw instance for measurement.

        Returns:
            Width and height in pixels.

        Raises:
            ValueError: If text is not a string.
        """

        if not isinstance(text, str):
            raise ValueError("Text must be a string.")

        if not text:
            return 0, 0

        measurement_draw = draw or self._create_measurement_draw()
        bounding_box = measurement_draw.multiline_textbbox((0, 0), text, font=font)

        width = int(bounding_box[2] - bounding_box[0])
        height = int(bounding_box[3] - bounding_box[1])
        return width, height

    def wrap_text(
        self,
        text: str,
        font: FontType,
        max_width: int,
        draw: ImageDraw.ImageDraw | None = None,
    ) -> str:
        """Wrap text into lines that fit within the maximum width.

        Words are preserved and are not split. A single word longer than the
        maximum width is placed on its own line.

        Args:
            text: Text to wrap.
            font: Pillow font used for measurement.
            max_width: Maximum line width in pixels.
            draw: Optional Pillow ImageDraw instance for measurement.

        Returns:
            Wrapped text separated by newline characters.

        Raises:
            ValueError: If text or width values are invalid.
        """

        self._validate_text(text)
        validated_width = self._validate_dimension(max_width, "maximum width")

        words = text.split()
        if not words:
            return ""

        lines: list[str] = []
        current_line = words[0]

        for word in words[1:]:
            candidate_line = f"{current_line} {word}"
            candidate_width, _ = self.measure_text(
                candidate_line,
                font,
                draw,
            )

            if candidate_width <= validated_width:
                current_line = candidate_line
                continue

            lines.append(current_line)
            current_line = word

        lines.append(current_line)
        return "\n".join(lines)

    def calculate_largest_font_size(
        self,
        text: str,
        font_name: str | None,
        max_width: int,
        max_height: int,
        *,
        min_font_size: int | None = None,
        max_font_size: int | None = None,
        fallback_to_default: bool = True,
        draw: ImageDraw.ImageDraw | None = None,
    ) -> int:
        """Calculate the largest font size that fits inside a text box.

        Args:
            text: Text to fit.
            font_name: Font file name in the configured fonts directory.
            max_width: Maximum text box width in pixels.
            max_height: Maximum text box height in pixels.
            min_font_size: Optional minimum font size override.
            max_font_size: Optional maximum font size override.
            fallback_to_default: Whether to use Pillow's default font when the
                custom font is missing or cannot be loaded.
            draw: Optional Pillow ImageDraw instance for measurement.

        Returns:
            Largest font size that fits within the provided dimensions.

        Raises:
            ValueError: If text, dimensions, or font size limits are invalid.
        """

        self._validate_text(text)
        validated_width = self._validate_dimension(max_width, "maximum width")
        validated_height = self._validate_dimension(max_height, "maximum height")
        minimum_size, maximum_size = self._resolve_font_size_limits(
            min_font_size,
            max_font_size,
        )

        best_size = minimum_size
        low = minimum_size
        high = maximum_size

        while low <= high:
            candidate_size = (low + high) // 2
            candidate_font = self.load_font(
                font_name=font_name,
                font_size=candidate_size,
                fallback_to_default=fallback_to_default,
            )
            wrapped_text = self.wrap_text(
                text,
                candidate_font,
                validated_width,
                draw,
            )
            text_width, text_height = self.measure_text(
                wrapped_text,
                candidate_font,
                draw,
            )

            if text_width <= validated_width and text_height <= validated_height:
                best_size = candidate_size
                low = candidate_size + 1
            else:
                high = candidate_size - 1

        return best_size

    def get_wrapped_text_and_font(
        self,
        text: str,
        font_name: str | None,
        max_width: int,
        max_height: int,
        *,
        min_font_size: int | None = None,
        max_font_size: int | None = None,
        fallback_to_default: bool = True,
        draw: ImageDraw.ImageDraw | None = None,
    ) -> tuple[str, FontType]:
        """Return text wrapped to fit the bounds and the selected font.

        Args:
            text: Text to wrap and fit.
            font_name: Font file name in the configured fonts directory.
            max_width: Maximum text box width in pixels.
            max_height: Maximum text box height in pixels.
            min_font_size: Optional minimum font size override.
            max_font_size: Optional maximum font size override.
            fallback_to_default: Whether to use Pillow's default font when the
                custom font is missing or cannot be loaded.
            draw: Optional Pillow ImageDraw instance for measurement.

        Returns:
            A tuple containing wrapped text and the selected Pillow font.

        Raises:
            ValueError: If text, dimensions, or font size limits are invalid.
            FileNotFoundError: If the font is missing and fallback is disabled.
            OSError: If the font cannot be loaded and fallback is disabled.
        """

        selected_font_size = self.calculate_largest_font_size(
            text=text,
            font_name=font_name,
            max_width=max_width,
            max_height=max_height,
            min_font_size=min_font_size,
            max_font_size=max_font_size,
            fallback_to_default=fallback_to_default,
            draw=draw,
        )
        selected_font = self.load_font(
            font_name=font_name,
            font_size=selected_font_size,
            fallback_to_default=fallback_to_default,
        )
        wrapped_text = self.wrap_text(
            text,
            selected_font,
            max_width,
            draw,
        )

        return wrapped_text, selected_font

    @staticmethod
    def _validate_text(text: str) -> None:
        """Validate text input."""

        if not isinstance(text, str):
            raise ValueError("Text must be a string.")

        if not text.strip():
            raise ValueError("Text cannot be empty.")

    @staticmethod
    def _create_measurement_draw() -> ImageDraw.ImageDraw:
        """Create a lightweight draw context for font measurement."""

        measurement_image = Image.new("RGB", (1, 1))
        return ImageDraw.Draw(measurement_image)

    @staticmethod
    def _load_default_font(font_size: int) -> FontType:
        """Load Pillow's default font at the requested size when supported."""

        try:
            return ImageFont.load_default(size=font_size)
        except TypeError:
            return ImageFont.load_default()

    @staticmethod
    def _validate_dimension(value: int, label: str) -> int:
        """Validate a positive pixel dimension."""

        if not isinstance(value, int):
            raise ValueError(f"{label.capitalize()} must be an integer.")

        if value <= 0:
            raise ValueError(f"{label.capitalize()} must be greater than zero.")

        return value

    @staticmethod
    def _validate_font_size(value: int, label: str) -> int:
        """Validate a positive font size."""

        if not isinstance(value, int):
            raise ValueError(f"{label.capitalize()} must be an integer.")

        if value <= 0:
            raise ValueError(f"{label.capitalize()} must be greater than zero.")

        return value

    def _resolve_font_size_limits(
        self,
        min_font_size: int | None,
        max_font_size: int | None,
    ) -> tuple[int, int]:
        """Resolve optional font size overrides against manager defaults."""

        minimum_size = (
            self.min_font_size
            if min_font_size is None
            else self._validate_font_size(min_font_size, "minimum font size")
        )
        maximum_size = (
            self.max_font_size
            if max_font_size is None
            else self._validate_font_size(max_font_size, "maximum font size")
        )

        if minimum_size > maximum_size:
            raise ValueError(
                "Minimum font size cannot be greater than maximum font size."
            )

        return minimum_size, maximum_size
