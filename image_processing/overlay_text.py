"""Text rendering utilities for quote card images."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from PIL import Image, ImageColor, ImageDraw

from config import DEFAULT_FONT_COLOR, DEFAULT_FONT_SIZE
from image_processing.font_manager import FontManager, FontType


TextAlignment = Literal["left", "center", "right"]
ColorValue = str | tuple[int, int, int] | tuple[int, int, int, int]


class QuoteOverlay:
    """Renders quote and author text onto a background image.

    This class is responsible only for drawing text on an image. It does not
    export images, run Stable Diffusion, or create any user interface.
    """

    SUPPORTED_ALIGNMENTS: tuple[TextAlignment, ...] = (
        "left",
        "center",
        "right",
    )

    def __init__(
        self,
        font_manager: FontManager | None = None,
        default_font_name: str | None = None,
    ) -> None:
        """Initialize the quote overlay renderer.

        Args:
            font_manager: Optional FontManager instance for loading and sizing
                fonts.
            default_font_name: Optional default custom font file name.
        """

        self.font_manager = font_manager or FontManager()
        self.default_font_name = default_font_name

    def load_background_image(self, image_path: str | Path) -> Image.Image:
        """Load a background image from disk.

        Args:
            image_path: Path to the image file.

        Returns:
            Loaded PIL Image copied into memory.

        Raises:
            FileNotFoundError: If the image file does not exist.
            ValueError: If the image path is invalid.
            OSError: If Pillow cannot open the image.
        """

        if image_path is None:
            raise ValueError("Image path cannot be empty.")

        path = Path(image_path)
        if not path.is_file():
            raise FileNotFoundError(f"Background image was not found: '{path}'.")

        try:
            with Image.open(path) as image:
                return image.copy()
        except OSError as error:
            raise OSError(f"Unable to load background image: '{path}'.") from error

    def render(
        self,
        image_path: str | Path,
        quote: str,
        author: str | None = None,
        *,
        font_name: str | None = None,
        author_font_name: str | None = None,
        alignment: TextAlignment = "center",
        text_color: ColorValue = DEFAULT_FONT_COLOR,
        shadow_color: ColorValue | None = "#000000",
        shadow_offset: tuple[int, int] = (2, 2),
        stroke_color: ColorValue | None = "#000000",
        stroke_width: int = 1,
        padding: int = 96,
        line_spacing: int = 12,
        author_spacing: int = 32,
        min_font_size: int = 18,
        max_font_size: int = DEFAULT_FONT_SIZE,
        author_min_font_size: int = 14,
        author_max_font_size: int | None = None,
    ) -> Image.Image:
        """Render a quote and optional author onto a background image.

        Args:
            image_path: Path to the background image.
            quote: Quote text to render.
            author: Optional author text rendered below the quote.
            font_name: Optional quote font file name from the fonts directory.
            author_font_name: Optional author font file name from the fonts
                directory.
            alignment: Text alignment: left, center, or right.
            text_color: Main text color.
            shadow_color: Optional shadow color. Use None to disable shadow.
            shadow_offset: Pixel offset for text shadow.
            stroke_color: Optional stroke color. Use None to disable stroke.
            stroke_width: Text stroke width in pixels.
            padding: Minimum horizontal and vertical image padding in pixels.
            line_spacing: Spacing between wrapped text lines in pixels.
            author_spacing: Spacing between quote and author in pixels.
            min_font_size: Minimum quote font size.
            max_font_size: Maximum quote font size.
            author_min_font_size: Minimum author font size.
            author_max_font_size: Maximum author font size. Defaults to half of
                the quote maximum font size.

        Returns:
            A new PIL Image object containing the rendered text.

        Raises:
            FileNotFoundError: If the background image is missing.
            ValueError: If quote, alignment, colors, spacing, or sizing values
                are invalid.
            RuntimeError: If an unexpected rendering error occurs.
        """

        self._validate_quote(quote)
        self._validate_alignment(alignment)
        self._validate_non_negative_int(stroke_width, "stroke width")
        self._validate_non_negative_int(line_spacing, "line spacing")
        self._validate_non_negative_int(author_spacing, "author spacing")
        self._validate_positive_int(padding, "padding")
        self._validate_shadow_offset(shadow_offset)

        selected_font_name = font_name or self.default_font_name
        selected_author_font_name = author_font_name or selected_font_name
        selected_author_max_size = author_max_font_size or max(max_font_size // 2, 1)

        try:
            base_image = self.load_background_image(image_path)
            rendered_image = base_image.convert("RGBA")
            draw = ImageDraw.Draw(rendered_image)

            text_color_rgba = self._normalize_color(text_color, "text color")
            shadow_color_rgba = self._normalize_optional_color(
                shadow_color,
                "shadow color",
            )
            stroke_color_rgba = self._normalize_optional_color(
                stroke_color,
                "stroke color",
            )

            max_text_width = max(rendered_image.width - (padding * 2), 1)
            quote_box_height = max(rendered_image.height - (padding * 2), 1)

            quote_block = self._prepare_text_block(
                text=quote.strip(),
                font_name=selected_font_name,
                max_width=max_text_width,
                max_height=quote_box_height,
                min_font_size=min_font_size,
                max_font_size=max_font_size,
                line_spacing=line_spacing,
                draw=draw,
            )

            author_block = None
            normalized_author = self._normalize_author(author)
            if normalized_author:
                author_block = self._prepare_text_block(
                    text=normalized_author,
                    font_name=selected_author_font_name,
                    max_width=max_text_width,
                    max_height=max(quote_box_height // 4, 1),
                    min_font_size=author_min_font_size,
                    max_font_size=selected_author_max_size,
                    line_spacing=line_spacing,
                    draw=draw,
                )

            quote_x = self._calculate_x_position(
                image_width=rendered_image.width,
                text_width=quote_block.width,
                padding=padding,
                alignment=alignment,
            )
            quote_y = self._calculate_quote_y_position(
                image_height=rendered_image.height,
                quote_height=quote_block.height,
                author_height=author_block.height if author_block else 0,
                author_spacing=author_spacing if author_block else 0,
                padding=padding,
            )

            self._draw_text(
                draw=draw,
                position=(quote_x, quote_y),
                text=quote_block.text,
                font=quote_block.font,
                fill=text_color_rgba,
                alignment=alignment,
                line_spacing=line_spacing,
                shadow_color=shadow_color_rgba,
                shadow_offset=shadow_offset,
                stroke_color=stroke_color_rgba,
                stroke_width=stroke_width,
            )

            if author_block:
                author_x = self._calculate_x_position(
                    image_width=rendered_image.width,
                    text_width=author_block.width,
                    padding=padding,
                    alignment=alignment,
                )
                author_y = quote_y + quote_block.height + author_spacing
                self._draw_text(
                    draw=draw,
                    position=(author_x, author_y),
                    text=author_block.text,
                    font=author_block.font,
                    fill=text_color_rgba,
                    alignment=alignment,
                    line_spacing=line_spacing,
                    shadow_color=shadow_color_rgba,
                    shadow_offset=shadow_offset,
                    stroke_color=stroke_color_rgba,
                    stroke_width=stroke_width,
                )

            return self._restore_image_mode(rendered_image, base_image.mode)
        except (FileNotFoundError, OSError, ValueError):
            raise
        except Exception as error:
            raise RuntimeError("Unexpected error while rendering text.") from error

    def _prepare_text_block(
        self,
        text: str,
        font_name: str | None,
        max_width: int,
        max_height: int,
        min_font_size: int,
        max_font_size: int,
        line_spacing: int,
        draw: ImageDraw.ImageDraw,
    ) -> "_TextBlock":
        """Fit and wrap text for rendering."""

        font_size = self.font_manager.calculate_largest_font_size(
            text=text,
            font_name=font_name,
            max_width=max_width,
            max_height=max_height,
            min_font_size=min_font_size,
            max_font_size=max_font_size,
            draw=draw,
        )
        font = self.font_manager.load_font(font_name=font_name, font_size=font_size)
        wrapped_text = self.font_manager.wrap_text(
            text=text,
            font=font,
            max_width=max_width,
            draw=draw,
        )
        width, height = self._measure_multiline_text(
            draw=draw,
            text=wrapped_text,
            font=font,
            line_spacing=line_spacing,
        )

        return _TextBlock(text=wrapped_text, font=font, width=width, height=height)

    def _draw_text(
        self,
        draw: ImageDraw.ImageDraw,
        position: tuple[int, int],
        text: str,
        font: FontType,
        fill: tuple[int, int, int, int],
        alignment: TextAlignment,
        line_spacing: int,
        shadow_color: tuple[int, int, int, int] | None,
        shadow_offset: tuple[int, int],
        stroke_color: tuple[int, int, int, int] | None,
        stroke_width: int,
    ) -> None:
        """Draw multiline text with optional shadow and stroke."""

        text_anchor = "la"
        stroke_fill = stroke_color if stroke_color is not None else fill

        if shadow_color is not None:
            shadow_position = (
                position[0] + shadow_offset[0],
                position[1] + shadow_offset[1],
            )
            draw.multiline_text(
                xy=shadow_position,
                text=text,
                font=font,
                fill=shadow_color,
                spacing=line_spacing,
                align=alignment,
                anchor=text_anchor,
                stroke_width=stroke_width,
                stroke_fill=stroke_fill,
            )

        draw.multiline_text(
            xy=position,
            text=text,
            font=font,
            fill=fill,
            spacing=line_spacing,
            align=alignment,
            anchor=text_anchor,
            stroke_width=stroke_width,
            stroke_fill=stroke_fill,
        )

    @staticmethod
    def _measure_multiline_text(
        draw: ImageDraw.ImageDraw,
        text: str,
        font: FontType,
        line_spacing: int,
    ) -> tuple[int, int]:
        """Measure multiline text with the configured line spacing."""

        bounding_box = draw.multiline_textbbox(
            xy=(0, 0),
            text=text,
            font=font,
            spacing=line_spacing,
        )
        width = int(bounding_box[2] - bounding_box[0])
        height = int(bounding_box[3] - bounding_box[1])
        return width, height

    @classmethod
    def _calculate_x_position(
        cls,
        image_width: int,
        text_width: int,
        padding: int,
        alignment: TextAlignment,
    ) -> int:
        """Calculate the x coordinate for the selected alignment."""

        if alignment == "left":
            return padding

        if alignment == "right":
            return max(image_width - padding - text_width, padding)

        return max((image_width - text_width) // 2, padding)

    @staticmethod
    def _calculate_quote_y_position(
        image_height: int,
        quote_height: int,
        author_height: int,
        author_spacing: int,
        padding: int,
    ) -> int:
        """Center the quote visually while keeping the text group in bounds."""

        quote_center_y = (image_height - quote_height) // 2
        total_height = quote_height + author_spacing + author_height
        maximum_y = max(image_height - padding - total_height, padding)
        return min(max(quote_center_y, padding), maximum_y)

    @staticmethod
    def _restore_image_mode(image: Image.Image, original_mode: str) -> Image.Image:
        """Return the rendered image in the original image mode when possible."""

        if original_mode == "RGBA":
            return image

        return image.convert(original_mode)

    @classmethod
    def _validate_alignment(cls, alignment: TextAlignment) -> None:
        """Validate text alignment."""

        if alignment not in cls.SUPPORTED_ALIGNMENTS:
            supported = ", ".join(cls.SUPPORTED_ALIGNMENTS)
            raise ValueError(
                f"Invalid alignment '{alignment}'. Supported values: {supported}."
            )

    @staticmethod
    def _validate_quote(quote: str) -> None:
        """Validate quote text."""

        if not isinstance(quote, str) or not quote.strip():
            raise ValueError("Quote cannot be empty.")

    @staticmethod
    def _normalize_author(author: str | None) -> str:
        """Normalize optional author text."""

        if author is None:
            return ""

        if not isinstance(author, str):
            raise ValueError("Author must be a string.")

        normalized_author = author.strip()
        if not normalized_author:
            return ""

        return f"- {normalized_author}"

    @staticmethod
    def _normalize_color(
        color: ColorValue,
        label: str,
    ) -> tuple[int, int, int, int]:
        """Convert a Pillow-compatible color to RGBA."""

        if isinstance(color, tuple):
            if len(color) == 3:
                red, green, blue = color
                alpha = 255
            elif len(color) == 4:
                red, green, blue, alpha = color
            else:
                raise ValueError(
                    f"Invalid {label}: color tuples must have 3 or 4 values."
                )

            rgba = (red, green, blue, alpha)
            if not all(isinstance(channel, int) for channel in rgba):
                raise ValueError(f"Invalid {label}: color channels must be integers.")

            if not all(0 <= channel <= 255 for channel in rgba):
                raise ValueError(
                    f"Invalid {label}: color channels must be between 0 and 255."
                )

            return rgba

        try:
            return ImageColor.getcolor(color, "RGBA")
        except (TypeError, ValueError) as error:
            raise ValueError(f"Invalid {label}: {color!r}.") from error

    @classmethod
    def _normalize_optional_color(
        cls,
        color: ColorValue | None,
        label: str,
    ) -> tuple[int, int, int, int] | None:
        """Convert an optional color to RGBA."""

        if color is None:
            return None

        return cls._normalize_color(color, label)

    @staticmethod
    def _validate_positive_int(value: int, label: str) -> None:
        """Validate a positive integer."""

        if not isinstance(value, int):
            raise ValueError(f"{label.capitalize()} must be an integer.")

        if value <= 0:
            raise ValueError(f"{label.capitalize()} must be greater than zero.")

    @staticmethod
    def _validate_non_negative_int(value: int, label: str) -> None:
        """Validate a non-negative integer."""

        if not isinstance(value, int):
            raise ValueError(f"{label.capitalize()} must be an integer.")

        if value < 0:
            raise ValueError(f"{label.capitalize()} cannot be negative.")

    @staticmethod
    def _validate_shadow_offset(value: tuple[int, int]) -> None:
        """Validate the text shadow offset."""

        if not isinstance(value, tuple) or len(value) != 2:
            raise ValueError("Shadow offset must be a tuple of two integers.")

        if not all(isinstance(offset, int) for offset in value):
            raise ValueError("Shadow offset values must be integers.")


@dataclass(frozen=True)
class _TextBlock:
    """Prepared text block ready for drawing."""

    text: str
    font: FontType
    width: int
    height: int
