# AI Quote Card Generator

## Overview

AI Quote Card Generator is a Python-based application that creates aesthetically pleasing quote cards using the Stable Diffusion XL open-source generative AI model.

The application enables users to generate AI-powered background images, customize quote appearance, and export high-quality quote cards for social media, presentations, and personal use.

---

## Features

- Generate AI-powered background images
- Enter custom quotes
- Select theme, mood, and visual style
- Overlay quotes on generated images
- Customize fonts, colors, alignment, and text position
- Export quote cards in PNG and JPG formats

---

## Technology Stack

| Component | Technology |
|-----------|------------|
| Programming Language | Python |
| AI Model | Stable Diffusion XL |
| AI Execution | Google Colab |
| User Interface | Gradio |
| Image Processing | Pillow |
| Model Library | Hugging Face Diffusers |
| Storage | Google Drive |
| Version Control | Git & GitHub |

---

## Project Structure

```text
AI_Quote_Card_Generator/
│
├── app.py
├── config.py
├── README.md
├── requirements.txt
├── AGENTS.md
│
├── prompts/
│   └── prompt_builder.py
│
├── image_processing/
│   ├── overlay_text.py
│   ├── font_manager.py
│   └── export.py
│
├── ui/
│   └── interface.py
│
├── colab/
│   └── sdxl_generator.ipynb
│
├── assets/
│   ├── fonts/
│   └── icons/
│
├── generated_images/
│
├── outputs/
│
└── documentation/
```

---

## Installation

### 1. Clone the repository

```bash
git clone <repository-url>
```

### 2. Navigate to the project

```bash
cd AI_Quote_Card_Generator
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

---

## Running the Application

Launch the application using:

```bash
python app.py
```

The Gradio interface will open in your browser.

---

## Workflow

1. Enter a quote.
2. Select a theme.
3. Select a mood.
4. Select a visual style.
5. Generate an AI background image using Stable Diffusion XL in Google Colab.
6. Overlay the quote onto the generated image.
7. Customize the appearance.
8. Export the final quote card.

---

## Project Status

Current Development Phase:

**Phase 2 – AI Model Integration**

---

## License

This project is developed for educational and learning purposes.