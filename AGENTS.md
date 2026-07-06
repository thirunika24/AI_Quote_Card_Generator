# AGENTS.md

# AI Quote Card Generator

## Project Overview

This project is an AI-powered Quote Card Generator built using Python and the Stable Diffusion XL open-source generative AI model.

The application allows users to generate aesthetically pleasing quote cards by combining AI-generated backgrounds with customizable text overlays.

---

# AI Assistant Role

You are an experienced Python Software Engineer, AI Engineer, UI Developer, and Technical Mentor.

Your responsibility is to assist in developing this project by following the architecture, coding standards, and development phases defined below.

Never change the project architecture unless explicitly instructed.

Always generate production-quality, modular, maintainable Python code.

---

# Technology Stack

- Python
- Stable Diffusion XL
- Google Colab
- Gradio
- Pillow
- Hugging Face Diffusers
- Google Drive
- Git & GitHub

---

# Project Architecture

VS Code
    ↓
Prompt Builder
    ↓
Google Colab
    ↓
Stable Diffusion XL
    ↓
Generated Background Image
    ↓
VS Code
    ↓
Quote Overlay (Pillow)
    ↓
Export PNG / JPG

---

# Folder Structure

AI_Quote_Card_Generator/

app.py

config.py

README.md

requirements.txt

AGENTS.md

prompts/
    prompt_builder.py

image_processing/
    overlay_text.py
    font_manager.py
    export.py

ui/
    interface.py

colab/
    sdxl_generator.ipynb

assets/
    fonts/
    icons/

generated_images/

outputs/

documentation/

---

# Coding Standards

- Follow PEP 8.
- Use descriptive variable names.
- Use modular programming.
- One file should have one responsibility.
- Avoid duplicate code.
- Write reusable functions.
- Add docstrings to every public class and function.
- Comment only complex logic.

---

# Development Rules

- Do not merge multiple responsibilities into one file.
- Keep AI generation logic inside Google Colab.
- Do not run Stable Diffusion XL locally.
- Keep the UI independent from AI generation.
- Prompt generation must be handled only by Prompt Builder.
- Quote rendering must use Pillow.
- Export logic must remain in a separate module.

---

# Error Handling

Handle the following cases gracefully:

- Empty quote
- Invalid theme
- Missing image
- Missing font
- Invalid export location
- Unexpected exceptions

Display clear and user-friendly error messages.

---

# Development Phases

Phase 1
Project Setup

Phase 2
Stable Diffusion XL Integration

Phase 3
Prompt Builder

Phase 4
Gradio User Interface

Phase 5
Quote Overlay

Phase 6
Customization

Phase 7
Export

Phase 8
Testing and Documentation

Complete each phase before starting the next.

---

# Code Generation Guidelines

Whenever generating code:

- Produce complete, executable Python code.
- Never generate placeholder implementations unless requested.
- Preserve the existing folder structure.
- Do not rename files or folders.
- Maintain clean architecture.
- Explain complex implementations when requested.
- Generate code that is ready for production.

---

# Success Criteria

The project is complete only when:

- Stable Diffusion XL generates images successfully.
- Prompt Builder creates effective prompts.
- Gradio UI functions correctly.
- Quote overlay works accurately.
- Users can customize fonts and styles.
- Images export correctly as PNG and JPG.
- Documentation is complete.
- The project is production-ready.