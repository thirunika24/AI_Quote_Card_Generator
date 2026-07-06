"""Gradio user interface for the AI Quote Card Generator.

This module builds the application UI around the existing project helpers for
prompt generation, background rendering, font management, and image export.
Stable Diffusion XL is intentionally not integrated here because it runs in
Google Colab.
"""

from __future__ import annotations
import json
import logging
from pathlib import Path
from typing import Any

import gradio as gr
from PIL import Image

from config import (
    DEFAULT_EXPORT_FORMAT,
    DEFAULT_FONT_COLOR,
    DEFAULT_FONT_SIZE,
    DEFAULT_OUTPUT_FILENAME,
    FONTS_DIR,
    GENERATED_IMAGES_DIR,
    SUPPORTED_ASPECT_RATIOS,
    SUPPORTED_THEMES,
    ensure_project_directories,
)
from image_processing.export import ImageExporter
from image_processing.font_manager import FontManager
from image_processing.overlay_text import QuoteOverlay
from prompts.prompt_builder import PromptBuilder, PromptResult


LOGGER = logging.getLogger(__name__)

PROMPT_BUILDER = PromptBuilder()
FONT_MANAGER = FontManager()
QUOTE_OVERLAY = QuoteOverlay(font_manager=FONT_MANAGER)
IMAGE_EXPORTER = ImageExporter()

PROMPT_OPTIONS = PROMPT_BUILDER.supported_options()
SUPPORTED_THEME_CHOICES: tuple[str, ...] = tuple(
    PROMPT_OPTIONS.get(
        "themes",
        tuple(theme.replace("_", " ").title() for theme in SUPPORTED_THEMES),
    )
)
SUPPORTED_STYLE_CHOICES: tuple[str, ...] = tuple(
    PROMPT_OPTIONS.get("styles", tuple())
)
SUPPORTED_MOOD_CHOICES: tuple[str, ...] = tuple(PROMPT_OPTIONS.get("moods", tuple()))
SUPPORTED_ASPECT_RATIO_CHOICES: tuple[str, ...] = tuple(
    PROMPT_OPTIONS.get("aspect_ratios", tuple(SUPPORTED_ASPECT_RATIOS.keys()))
)
SUPPORTED_ALIGNMENT_CHOICES: tuple[str, ...] = tuple(
    str(alignment) for alignment in QuoteOverlay.SUPPORTED_ALIGNMENTS
)

DEFAULT_FONT_CHOICE = "Pillow Default"
NO_BACKGROUND_IMAGE_VALUE = "No generated images available"
SUPPORTED_FONT_EXTENSIONS: tuple[str, ...] = (".ttf", ".otf", ".ttc", ".otc")
SUPPORTED_IMAGE_EXTENSIONS: tuple[str, ...] = (".png", ".jpg", ".jpeg", ".webp")

CSS = """
.gradio-container {
    background:
        radial-gradient(circle at top left, rgba(41, 128, 185, 0.14), transparent 30%),
        radial-gradient(circle at top right, rgba(46, 204, 113, 0.12), transparent 24%),
        linear-gradient(180deg, #07121f 0%, #0d1726 48%, #101826 100%);
}

.app-shell {
    max-width: 1260px;
    margin: 0 auto;
    padding: 24px 0 36px;
}

.hero-panel,
.section-card {
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 20px;
    background: rgba(11, 19, 32, 0.82);
    box-shadow: 0 22px 60px rgba(0, 0, 0, 0.24);
    backdrop-filter: blur(14px);
    padding: 18px 18px 6px;
}

.hero-panel h1,
.hero-panel p,
.section-card h2,
.section-card p,
.section-card label {
    color: #eef4ff !important;
}

.section-card {
    margin-top: 18px;
}

.section-card .wrap {
    gap: 14px;
}

.gr-button {
    border-radius: 999px !important;
}

.gr-button.primary {
    background: linear-gradient(135deg, #1f6feb, #18a999) !important;
}
"""

def _list_available_font_files() -> tuple[str, ...]:
    """Return font files available in the project's fonts directory.

    Returns:
        Font file names relative to ``assets/fonts``.
    """

    if not FONTS_DIR.exists():
        return tuple()

    font_files = sorted(
        (
            path.name
            for path in FONTS_DIR.iterdir()
            if path.is_file() and path.suffix.lower() in SUPPORTED_FONT_EXTENSIONS
        ),
        key=str.lower,
    )
    return tuple(font_files)


def _list_generated_image_files() -> tuple[str, ...]:
    """Return image files available in ``generated_images``.

    Returns:
        Image file paths relative to ``generated_images``.
    """

    if not GENERATED_IMAGES_DIR.exists():
        return tuple()

    image_files = sorted(
        (
            path.relative_to(GENERATED_IMAGES_DIR).as_posix()
            for path in GENERATED_IMAGES_DIR.rglob("*")
            if path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS
        ),
        key=str.lower,
    )
    return tuple(image_files)


def _build_background_choices() -> tuple[str, ...]:
    """Build dropdown choices for generated background images.

    Returns:
        A tuple of dropdown values.
    """

    image_choices = _list_generated_image_files()
    if image_choices:
        return image_choices
    return (NO_BACKGROUND_IMAGE_VALUE,)


def _build_font_choices() -> tuple[str, ...]:
    """Build dropdown choices for font selection.

    Returns:
        A tuple of dropdown values, including the default Pillow font option.
    """

    font_choices = _list_available_font_files()
    return (DEFAULT_FONT_CHOICE, *font_choices)


INITIAL_BACKGROUND_CHOICES = _build_background_choices()
INITIAL_FONT_CHOICES = _build_font_choices()


def _normalize_optional_text(value: str | None) -> str | None:
    """Normalize optional text input.

    Args:
        value: Raw text from a Gradio component.

    Returns:
        A stripped string or ``None`` when the input is empty.
    """

    if value is None:
        return None

    normalized_value = value.strip()
    return normalized_value or None


def _validate_required_text(value: str | None, label: str) -> str:
    """Validate that required text input is not empty.

    Args:
        value: Raw text from a Gradio component.
        label: Human-readable field name for error messages.

    Returns:
        The stripped text value.

    Raises:
        gr.Error: If the value is empty.
    """
    normalized_value = _normalize_optional_text(value)
    if normalized_value is None:
        raise gr.Error(f"Please enter a {label}.")
    return normalized_value


def _validate_positive_int(value: int | float | str, label: str) -> int:
    """Validate that a value is a positive integer.

    Args:
        value: Raw numeric value from a Gradio component.
        label: Human-readable field name for error messages.

    Returns:
        The validated integer value.

    Raises:
        gr.Error: If the value is invalid or not positive.
    """

    try:
        validated_value = int(value)
    except (TypeError, ValueError) as error:
        raise gr.Error(f"{label.capitalize()} must be an integer.") from error

    if validated_value <= 0:
        raise gr.Error(f"{label.capitalize()} must be greater than zero.")

    return validated_value


def _resolve_generated_image_path(selection: str | None) -> Path:
    """Resolve a dropdown value to a generated image path.

    Args:
        selection: Selected relative path from ``generated_images``.

    Returns:
        The resolved absolute image path.

    Raises:
        gr.Error: If the selection is empty, invalid, or missing.
    """

    normalized_selection = _normalize_optional_text(selection)
    if normalized_selection is None or normalized_selection == NO_BACKGROUND_IMAGE_VALUE:
        raise gr.Error("Please select a background image from generated_images.")

    candidate_path = (GENERATED_IMAGES_DIR / normalized_selection).resolve()
    generated_root = GENERATED_IMAGES_DIR.resolve()
    if not candidate_path.is_relative_to(generated_root):
        raise gr.Error("Please select a valid background image from the folder.")

    if not candidate_path.is_file():
        raise gr.Error(
            f"The selected background image was not found: {normalized_selection}."
        )

    return candidate_path


def _resolve_font_name(selection: str | None) -> str | None:
    """Resolve the selected font name.

    Args:
        selection: Font dropdown value.

    Returns:
        The font file name or ``None`` for the Pillow default font.

    Raises:
        gr.Error: If the font selection is invalid.
    """

    normalized_selection = _normalize_optional_text(selection)
    if normalized_selection is None or normalized_selection == DEFAULT_FONT_CHOICE:
        return None

    if not FONT_MANAGER.font_exists(normalized_selection):
        raise gr.Error(
            f"Font file '{normalized_selection}' was not found in assets/fonts."
        )

    return normalized_selection


def _build_prompt_result(
    theme: str,
    style: str,
    mood: str,
    aspect_ratio: str,
) -> PromptResult:
    """Build prompt text using the project prompt builder.

    Args:
        theme: Selected prompt theme.
        style: Selected prompt style.
        mood: Selected prompt mood.
        aspect_ratio: Selected aspect ratio.

    Returns:
        The generated positive and negative prompts.

    Raises:
        gr.Error: If prompt generation fails.
    """

    try:
        return PROMPT_BUILDER.build_prompts(
            theme=theme,
            style=style,
            mood=mood,
            aspect_ratio=aspect_ratio,
        )
    except ValueError as error:
        raise gr.Error(str(error)) from error
    except Exception as error:  # pragma: no cover - defensive UI boundary.
        LOGGER.exception("Unexpected error while generating prompts.")
        raise gr.Error("An unexpected error occurred while generating prompts.") from error


def _render_quote_card(
    quote: str,
    author: str | None,
    background_selection: str | None,
    font_selection: str | None,
    font_size: int | float | str,
    text_color: str,
    alignment: str,
    *,
    preview_mode: bool,
) -> tuple[Image.Image | None, Image.Image | None, str]:
    """Render a quote card preview or final card.

    Args:
        quote: Quote text to render.
        author: Optional author text.
        background_selection: Selected background image from generated_images.
        font_selection: Selected font file name.
        font_size: Requested font size.
        text_color: Text color value.
        alignment: Text alignment.
        preview_mode: Whether errors should be returned as messages instead of
            raising ``gr.Error``.

    Returns:
        A tuple of preview image, stored rendered image, and status message.
    """

    try:
        validated_quote = _validate_required_text(quote, "quote")
        validated_background = _resolve_generated_image_path(background_selection)
        validated_font_size = _validate_positive_int(font_size, "font size")
        selected_font_name = _resolve_font_name(font_selection)
        validated_author = _normalize_optional_text(author)

        rendered_image = QUOTE_OVERLAY.render(
            image_path=validated_background,
            quote=validated_quote,
            author=validated_author,
            font_name=selected_font_name,
            author_font_name=selected_font_name,
            alignment=alignment,
            text_color=text_color,
            max_font_size=validated_font_size,
            author_max_font_size=max(14, validated_font_size // 2),
        )
    except gr.Error:
        if preview_mode:
            return None, None, "Enter a quote and select a background image to preview."
        raise
    except Exception as error:  # pragma: no cover - defensive UI boundary.
        LOGGER.exception("Unexpected error while rendering a quote card.")
        if preview_mode:
            return None, None, "Unable to render the preview right now."
        raise gr.Error("Unable to render the quote card.") from error

    if rendered_image is None:
        if preview_mode:
            return None, None, "Unable to render the preview right now."
        raise gr.Error("Unable to render the quote card.")

    return rendered_image, rendered_image, "Quote card rendered successfully."


def generate_prompt_callback(
    quote: str,
    author: str | None,
    theme: str,
    style: str,
    mood: str,
    aspect_ratio: str,
) -> tuple[str, str]:
    """Generate positive and negative background prompts."""

    _validate_required_text(quote, "quote")
    author = _normalize_optional_text(author)

    prompt_result = _build_prompt_result(
        theme,
        style,
        mood,
        aspect_ratio,
    )

    project_root = Path(__file__).resolve().parent.parent
    prompt_file = project_root / "latest_prompt.json"

    prompt_data = {
        "quote": quote,
        "author": author,
        "positive_prompt": prompt_result.positive_prompt,
        "negative_prompt": prompt_result.negative_prompt,
        "theme": theme,
        "style": style,
        "mood": mood,
        "aspect_ratio": aspect_ratio,
    }

    with open(prompt_file, "w", encoding="utf-8") as file:
        json.dump(prompt_data, file, indent=4, ensure_ascii=False)

    return (
        prompt_result.positive_prompt,
        prompt_result.negative_prompt,
    )

def refresh_generated_images_callback(
    quote: str,
    author: str | None,
    background_selection: str | None,
    font_selection: str | None,
    font_size: int | float | str,
    text_color: str,
    alignment: str,
) -> tuple[object, Image.Image | None, Image.Image | None, str]:
    """Refresh the background image list and optionally re-render the preview.

    Args:
        quote: Quote text to reuse for preview rendering.
        author: Optional author text to reuse for preview rendering.
        background_selection: Current background selection.
        font_selection: Current font selection.
        font_size: Current font size.
        text_color: Current text color.
        alignment: Current text alignment.

    Returns:
        A dropdown update for the background list, the preview image, the stored
        rendered image, and a status message.
    """

    updated_choices = _build_background_choices()
    current_value = _normalize_optional_text(background_selection)
    selected_value = (
        current_value
        if current_value in updated_choices
        else updated_choices[0]
    )

    preview_image, rendered_image, preview_status = _render_quote_card(
        quote=quote,
        author=author,
        background_selection=selected_value,
        font_selection=font_selection,
        font_size=font_size,
        text_color=text_color,
        alignment=alignment,
        preview_mode=True,
    )

    if updated_choices == (NO_BACKGROUND_IMAGE_VALUE,):
        status_message = (
            "No generated images were found in generated_images/. "
            "Run the Colab SDXL notebook and refresh again."
        )
    else:
        status_message = (
            f"Found {len(updated_choices)} background image(s) in generated_images/."
        )

    if preview_status and preview_image is not None:
        status_message = preview_status
    elif preview_image is None and preview_status:
        status_message = f"{status_message} {preview_status}".strip()

    return (
        gr.update(choices=list(updated_choices), value=selected_value),
        preview_image,
        rendered_image,
        status_message,
    )


def render_quote_card_callback(
    quote: str,
    author: str | None,
    background_selection: str | None,
    font_selection: str | None,
    font_size: int | float | str,
    text_color: str,
    alignment: str,
) -> tuple[Image.Image | None, Image.Image | None, str]:
    """Render a quote card for live preview or manual generation.

    Args:
        quote: Quote text to render.
        author: Optional author text.
        background_selection: Selected background image.
        font_selection: Selected font file name.
        font_size: Requested font size.
        text_color: Text color value.
        alignment: Text alignment.

    Returns:
        A tuple of preview image, stored rendered image, and status message.
    """

    return _render_quote_card(
        quote=quote,
        author=author,
        background_selection=background_selection,
        font_selection=font_selection,
        font_size=font_size,
        text_color=text_color,
        alignment=alignment,
        preview_mode=False,
    )


def export_quote_card_callback(
    rendered_image: Image.Image | None,
    filename: str | None,
    export_format: str,
) -> tuple[Path | None, str]:
    """Export the current quote card to disk.

    Args:
        rendered_image: The rendered PIL image stored in state.
        filename: Requested export filename.
        export_format: Requested export format.

    Returns:
        The exported file path and a success message.

    Raises:
        gr.Error: If no image is available or export fails.
    """

    if rendered_image is None:
        raise gr.Error("Please render a quote card before exporting.")

    normalized_filename = _normalize_optional_text(filename) or DEFAULT_OUTPUT_FILENAME

    try:
        exported_path = IMAGE_EXPORTER.export_image(
            image=rendered_image,
            filename=normalized_filename,
            export_format=export_format,
        )
    except ValueError as error:
        raise gr.Error(str(error)) from error
    except Exception as error:  # pragma: no cover - defensive UI boundary.
        LOGGER.exception("Unexpected error while exporting quote card.")
        raise gr.Error("Unable to export the quote card.") from error

    return str(exported_path), f"Exported successfully: {exported_path.name}"


def export_png_callback(
    rendered_image: Image.Image | None,
    filename: str | None,
) -> tuple[Path | None, str]:
    """Export the quote card as PNG.

    Args:
        rendered_image: The rendered PIL image stored in state.
        filename: Requested export filename.

    Returns:
        The exported file path and a success message.
    """

    return export_quote_card_callback(rendered_image, filename, "PNG")


def export_jpg_callback(
    rendered_image: Image.Image | None,
    filename: str | None,
) -> tuple[Path | None, str]:
    """Export the quote card as JPG.

    Args:
        rendered_image: The rendered PIL image stored in state.
        filename: Requested export filename.

    Returns:
        The exported file path and a success message.
    """

    return export_quote_card_callback(rendered_image, filename, "JPG")


def clear_callback() -> tuple[object, ...]:
    """Reset the UI to its default state.

    Returns:
        Component updates for the full interface.
    """

    return (
        "",
        "",
        SUPPORTED_THEME_CHOICES[0] if SUPPORTED_THEME_CHOICES else None,
        SUPPORTED_STYLE_CHOICES[0] if SUPPORTED_STYLE_CHOICES else None,
        SUPPORTED_MOOD_CHOICES[0] if SUPPORTED_MOOD_CHOICES else None,
        SUPPORTED_ASPECT_RATIO_CHOICES[0] if SUPPORTED_ASPECT_RATIO_CHOICES else None,
        "",
        "",
        INITIAL_BACKGROUND_CHOICES[0],
        DEFAULT_FONT_CHOICE,
        DEFAULT_FONT_SIZE,
        DEFAULT_FONT_COLOR,
        SUPPORTED_ALIGNMENT_CHOICES[0] if SUPPORTED_ALIGNMENT_CHOICES else "center",
        None,
        None,
        "",
        DEFAULT_OUTPUT_FILENAME,
        None,
        "",
    )


def build_interface() -> gr.Blocks:
    """Build the Gradio interface for the application.

    Returns:
        A configured Gradio Blocks instance.
    """

    ensure_project_directories()

    with gr.Blocks(title="AI Quote Card Generator",) as interface:
        with gr.Column(elem_classes=["app-shell"]):
            with gr.Column(elem_classes=["hero-panel"]):
                gr.Markdown("# AI Quote Card Generator")
                gr.Markdown(
                    "Build SDXL prompts in the browser, then overlay your quote on "
                    "a generated background and export the finished card."
                )

            with gr.Column(elem_classes=["section-card"]):
                gr.Markdown("## Section 1 - Prompt Generation")
                gr.Markdown(
                    "Quote and author are used for the final card overlay. Theme, "
                    "style, mood, and aspect ratio drive the background prompt."
                )

                with gr.Row():
                    quote_input = gr.Textbox(
                        label="Quote",
                        placeholder="Write the quote you want on the card",
                        lines=4,
                    )
                    author_input = gr.Textbox(
                        label="Author",
                        placeholder="Optional author name",
                        lines=2,
                    )

                with gr.Row():
                    theme_input = gr.Dropdown(
                        choices=list(SUPPORTED_THEME_CHOICES),
                        value=SUPPORTED_THEME_CHOICES[0] if SUPPORTED_THEME_CHOICES else None,
                        label="Theme",
                    )
                    style_input = gr.Dropdown(
                        choices=list(SUPPORTED_STYLE_CHOICES),
                        value=SUPPORTED_STYLE_CHOICES[0] if SUPPORTED_STYLE_CHOICES else None,
                        label="Style",
                    )
                    mood_input = gr.Dropdown(
                        choices=list(SUPPORTED_MOOD_CHOICES),
                        value=SUPPORTED_MOOD_CHOICES[0] if SUPPORTED_MOOD_CHOICES else None,
                        label="Mood",
                    )
                    aspect_ratio_input = gr.Dropdown(
                        choices=list(SUPPORTED_ASPECT_RATIO_CHOICES),
                        value=(
                            SUPPORTED_ASPECT_RATIO_CHOICES[0]
                            if SUPPORTED_ASPECT_RATIO_CHOICES
                            else None
                        ),
                        label="Aspect Ratio",
                    )

                with gr.Row():
                    generate_prompt_button = gr.Button(
                        "Generate Prompt",
                        variant="primary",
                    )
                    clear_button = gr.Button("Clear", variant="secondary")

                with gr.Row():
                    positive_prompt_output = gr.Textbox(
                        label="Positive Prompt",
                        lines=7,
                        interactive=False,
                    )
                    negative_prompt_output = gr.Textbox(
                        label="Negative Prompt",
                        lines=7,
                        interactive=False,
                    )

            with gr.Column(elem_classes=["section-card"]):
                gr.Markdown("## Section 2 - Quote Card")

                with gr.Row():
                    background_image_input = gr.Dropdown(
                        choices=list(INITIAL_BACKGROUND_CHOICES),
                        value=INITIAL_BACKGROUND_CHOICES[0],
                        label="Background Image",
                    )
                    refresh_background_button = gr.Button(
                        "Refresh Image List",
                        variant="secondary",
                    )

                with gr.Row():
                    quote_font_input = gr.Dropdown(
                        choices=list(INITIAL_FONT_CHOICES),
                        value=DEFAULT_FONT_CHOICE,
                        label="Font",
                    )
                    font_size_input = gr.Slider(
                        minimum=12,
                        maximum=160,
                        value=DEFAULT_FONT_SIZE,
                        step=1,
                        label="Font Size",
                    )
                    text_color_input = gr.Textbox(
                        label="Text Color",
                        value=DEFAULT_FONT_COLOR,
                        placeholder="#FFFFFF",
                    )
                    alignment_input = gr.Dropdown(
                        choices=list(SUPPORTED_ALIGNMENT_CHOICES),
                        value=(
                            SUPPORTED_ALIGNMENT_CHOICES[0]
                            if SUPPORTED_ALIGNMENT_CHOICES
                            else "center"
                        ),
                        label="Alignment",
                    )

                with gr.Row():
                    render_button = gr.Button(
                        "Generate Quote Card",
                        variant="primary",
                    )

                with gr.Row():
                    rendered_image_output = gr.Image(
                        label="Live Preview",
                        type="pil",
                        height=520,
                    )
                    preview_status_output = gr.Textbox(
                        label="Preview Status",
                        interactive=False,
                        lines=4,
                    )

                rendered_image_state = gr.State(None)

            with gr.Column(elem_classes=["section-card"]):
                gr.Markdown("## Section 3 - Export")

                with gr.Row():
                    export_filename_input = gr.Textbox(
                        label="Export Filename",
                        value=DEFAULT_OUTPUT_FILENAME,
                        placeholder="quote_card",
                    )

                with gr.Row():
                    export_png_button = gr.Button(
                        "Export PNG",
                        variant="primary",
                    )
                    export_jpg_button = gr.Button(
                        "Export JPG",
                        variant="primary",
                    )

                with gr.Row():
                    exported_file_output = gr.File(label="Exported File")
                    export_status_output = gr.Textbox(
                        label="Export Status",
                        interactive=False,
                        lines=3,
                    )

        prompt_inputs = [
            quote_input,
            author_input,
            theme_input,
            style_input,
            mood_input,
            aspect_ratio_input,
        ]

        card_inputs = [
            quote_input,
            author_input,
            background_image_input,
            quote_font_input,
            font_size_input,
            text_color_input,
            alignment_input,
        ]

        generate_prompt_button.click(
            fn=generate_prompt_callback,
            inputs=prompt_inputs,
            outputs=[positive_prompt_output, negative_prompt_output],
        )

        clear_button.click(
            fn=clear_callback,
            outputs=[
                quote_input,
                author_input,
                theme_input,
                style_input,
                mood_input,
                aspect_ratio_input,
                positive_prompt_output,
                negative_prompt_output,
                background_image_input,
                quote_font_input,
                font_size_input,
                text_color_input,
                alignment_input,
                rendered_image_output,
                rendered_image_state,
                preview_status_output,
                export_filename_input,
                exported_file_output,
                export_status_output,
            ],
        )

        refresh_background_button.click(
            fn=refresh_generated_images_callback,
            inputs=card_inputs,
            outputs=[
                background_image_input,
                rendered_image_output,
                rendered_image_state,
                preview_status_output,
            ],
        )

        render_button.click(
            fn=render_quote_card_callback,
            inputs=card_inputs,
            outputs=[
                rendered_image_output,
                rendered_image_state,
                preview_status_output,
            ],
        )

        quote_input.input(
            fn=render_quote_card_callback,
            inputs=card_inputs,
            outputs=[
                rendered_image_output,
                rendered_image_state,
                preview_status_output,
            ],
        )
        author_input.input(
            fn=render_quote_card_callback,
            inputs=card_inputs,
            outputs=[
                rendered_image_output,
                rendered_image_state,
                preview_status_output,
            ],
        )
        background_image_input.change(
            fn=render_quote_card_callback,
            inputs=card_inputs,
            outputs=[
                rendered_image_output,
                rendered_image_state,
                preview_status_output,
            ],
        )
        quote_font_input.change(
            fn=render_quote_card_callback,
            inputs=card_inputs,
            outputs=[
                rendered_image_output,
                rendered_image_state,
                preview_status_output,
            ],
        )
        font_size_input.change(
            fn=render_quote_card_callback,
            inputs=card_inputs,
            outputs=[
                rendered_image_output,
                rendered_image_state,
                preview_status_output,
            ],
        )
        text_color_input.change(
            fn=render_quote_card_callback,
            inputs=card_inputs,
            outputs=[
                rendered_image_output,
                rendered_image_state,
                preview_status_output,
            ],
        )
        alignment_input.change(
            fn=render_quote_card_callback,
            inputs=card_inputs,
            outputs=[
                rendered_image_output,
                rendered_image_state,
                preview_status_output,
            ],
        )

        export_png_button.click(
            fn=export_png_callback,
            inputs=[rendered_image_state, export_filename_input],
            outputs=[exported_file_output, export_status_output],
        )
        export_jpg_button.click(
            fn=export_jpg_callback,
            inputs=[rendered_image_state, export_filename_input],
            outputs=[exported_file_output, export_status_output],
        )

    return interface


if __name__ == "__main__":
    build_interface().launch(css=CSS)
