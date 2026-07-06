"""Prompt generation utilities for SDXL quote card backgrounds."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar


@dataclass(frozen=True)
class PromptResult:
    """Container for generated positive and negative prompts.

    Attributes:
        positive_prompt: High-quality SDXL prompt for image generation.
        negative_prompt: Reusable SDXL prompt describing unwanted output.
    """

    positive_prompt: str
    negative_prompt: str


class PromptBuilder:
    """Builds validated SDXL prompts for quote card backgrounds.

    The builder is intentionally limited to prompt generation. It does not
    perform image generation, user interface work, image processing, or file
    operations.
    """

    THEMES: ClassVar[dict[str, str]] = {
        "nature": "a breathtaking natural landscape with organic textures",
        "mountains": "majestic mountain peaks with atmospheric depth",
        "forest": "a serene forest scene with layered foliage and soft light",
        "ocean": "a vast ocean scene with dynamic waves and horizon depth",
        "city": "a sophisticated cityscape with architectural detail",
        "space": "an expansive cosmic scene with stars, nebulae, and depth",
        "fantasy": "an imaginative fantasy environment with magical ambience",
        "abstract": "an elegant abstract background with refined composition",
    }

    STYLES: ClassVar[dict[str, str]] = {
        "cinematic": "cinematic composition, dramatic depth, film still quality",
        "realistic": "photorealistic rendering, natural detail, lifelike texture",
        "digital art": "polished digital art, rich detail, concept art quality",
        "watercolor": "delicate watercolor texture, soft pigment transitions",
        "oil painting": "expressive oil painting, visible brushwork, painterly detail",
        "anime": "high-end anime background art, clean shapes, refined color",
        "minimalist": "minimalist composition, clean negative space, elegant balance",
    }

    MOODS: ClassVar[dict[str, str]] = {
        "peaceful": "peaceful atmosphere, calm visual rhythm, gentle lighting",
        "motivational": "uplifting energy, inspiring atmosphere, confident tone",
        "dramatic": "dramatic atmosphere, bold contrast, powerful visual tension",
        "dreamy": "dreamy ambience, soft glow, ethereal visual quality",
        "dark": "dark moody atmosphere, controlled shadows, cinematic intensity",
        "hopeful": "hopeful feeling, warm highlights, optimistic atmosphere",
        "mysterious": "mysterious ambience, subtle haze, intriguing depth",
    }

    ASPECT_RATIOS: ClassVar[dict[str, str]] = {
        "1:1": "square composition, balanced center framing",
        "9:16": "vertical portrait composition, strong mobile wallpaper framing",
        "16:9": "wide landscape composition, cinematic horizontal framing",
    }

    QUALITY_KEYWORDS: ClassVar[tuple[str, ...]] = (
        "masterpiece",
        "ultra detailed",
        "high quality",
        "professional lighting",
        "sharp focus",
    )

    NEGATIVE_KEYWORDS: ClassVar[tuple[str, ...]] = (
        "low quality",
        "blurry",
        "watermark",
        "logo",
        "text",
        "cropped",
        "deformed",
        "bad anatomy",
        "extra limbs",
        "oversaturated",
    )

    def build_prompts(
        self,
        theme: str,
        style: str,
        mood: str,
        aspect_ratio: str,
    ) -> PromptResult:
        """Build positive and negative SDXL prompts from validated inputs.

        Args:
            theme: Visual subject category for the background.
            style: Artistic style used to render the background.
            mood: Emotional tone of the generated image.
            aspect_ratio: Target composition ratio guidance.

        Returns:
            A PromptResult containing positive and negative prompts.

        Raises:
            ValueError: If any input is empty or unsupported.
        """

        theme_prompt = self._validate_choice(theme, self.THEMES, "theme")
        style_prompt = self._validate_choice(style, self.STYLES, "style")
        mood_prompt = self._validate_choice(mood, self.MOODS, "mood")
        ratio_prompt = self._validate_choice(
            aspect_ratio,
            self.ASPECT_RATIOS,
            "aspect ratio",
            allow_empty=False,
        )

        positive_prompt = self._build_positive_prompt(
            theme_prompt=theme_prompt,
            style_prompt=style_prompt,
            mood_prompt=mood_prompt,
            aspect_ratio_prompt=ratio_prompt,
        )

        return PromptResult(
            positive_prompt=positive_prompt,
            negative_prompt=self.build_negative_prompt(),
        )

    def build_positive_prompt(
        self,
        theme: str,
        style: str,
        mood: str,
        aspect_ratio: str,
    ) -> str:
        """Build a validated positive SDXL prompt.

        Args:
            theme: Visual subject category for the background.
            style: Artistic style used to render the background.
            mood: Emotional tone of the generated image.
            aspect_ratio: Target composition ratio guidance.

        Returns:
            A high-quality SDXL positive prompt.

        Raises:
            ValueError: If any input is empty or unsupported.
        """

        return self.build_prompts(
            theme=theme,
            style=style,
            mood=mood,
            aspect_ratio=aspect_ratio,
        ).positive_prompt

    def build_negative_prompt(self) -> str:
        """Build a reusable SDXL negative prompt.

        Returns:
            A comma-separated negative prompt string.
        """

        return ", ".join(self.NEGATIVE_KEYWORDS)

    @classmethod
    def supported_options(cls) -> dict[str, tuple[str, ...]]:
        """Return supported prompt option names for UI or validation display.

        Returns:
            Supported themes, styles, moods, and aspect ratios.
        """

        return {
            "themes": tuple(cls._display_name(option) for option in cls.THEMES),
            "styles": tuple(cls._display_name(option) for option in cls.STYLES),
            "moods": tuple(cls._display_name(option) for option in cls.MOODS),
            "aspect_ratios": tuple(cls.ASPECT_RATIOS),
        }

    @classmethod
    def _build_positive_prompt(
        cls,
        theme_prompt: str,
        style_prompt: str,
        mood_prompt: str,
        aspect_ratio_prompt: str,
    ) -> str:
        """Assemble the positive prompt from validated prompt fragments."""

        prompt_parts = (
            theme_prompt,
            style_prompt,
            mood_prompt,
            aspect_ratio_prompt,
            "designed as a clean background suitable for quote card typography",
            *cls.QUALITY_KEYWORDS,
        )
        return ", ".join(prompt_parts)

    @classmethod
    def _validate_choice(
        cls,
        value: str,
        supported_values: dict[str, str],
        field_name: str,
        *,
        allow_empty: bool = True,
    ) -> str:
        """Validate a user-provided option against supported values."""

        if not isinstance(value, str):
            raise ValueError(f"{cls._display_name(field_name)} must be a string.")

        normalized_value = cls._normalize(value)
        if not normalized_value and allow_empty:
            raise ValueError(f"{cls._display_name(field_name)} cannot be empty.")

        if not normalized_value:
            raise ValueError(
                f"Invalid {field_name}. Supported values are: "
                f"{cls._format_supported_values(supported_values)}."
            )

        if normalized_value not in supported_values:
            raise ValueError(
                f"Invalid {field_name}: {value!r}. Supported values are: "
                f"{cls._format_supported_values(supported_values)}."
            )

        return supported_values[normalized_value]

    @staticmethod
    def _normalize(value: str) -> str:
        """Normalize a prompt option for case-insensitive matching."""

        return " ".join(value.strip().lower().split())

    @staticmethod
    def _display_name(value: str) -> str:
        """Convert a normalized option name into display-friendly title case."""

        return value.title()

    @classmethod
    def _format_supported_values(cls, values: dict[str, str]) -> str:
        """Format supported option names for clear validation errors."""

        return ", ".join(cls._display_name(value) for value in values)
