MEME_ANALYSIS_PROMPT = """Analyze this meme image and provide:

1. **OCR**: Extract ALL visible text from the image exactly as written. Include text from any captions, labels, speech bubbles, watermarks, etc. If there is no text, respond with an empty string.

2. **Description**: Describe the meme in a way that would help someone find it later by searching. Include:
   - The meme format/template name if recognizable (e.g., "Drake format", "Distracted Boyfriend", "Woman yelling at cat")
   - Key visual elements (characters, objects, expressions, settings)
   - The joke or context being conveyed
   - Emotional tone (funny, sarcastic, relatable, etc.)

Respond in this exact JSON format:
{
  "ocr": "extracted text here",
  "description": "searchable description here"
}

Only respond with the JSON, no other text."""
