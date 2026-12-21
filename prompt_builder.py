from collections import defaultdict
import json
import os
import re

TEMPLATES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompt_templates.json")


def load_templates(templates_path: str = TEMPLATES_PATH) -> dict:
    """Load visual style prompt templates from JSON file."""
    with open(templates_path, "r", encoding="utf-8") as f:
        return json.load(f)


def _clean_text(text: str) -> str:
    """Normalize whitespace and strip stray punctuation."""
    if not text:
        return ""
    cleaned = re.sub(r"\s+", " ", text).strip()
    return cleaned.strip(" .,;:")


def build_video_prompt(keyword: str, dialogue_segment: str, style: str = "cinematic") -> str:
    """Combine keyword and dialogue segment with the selected visual style template."""
    templates = load_templates()
    template = templates.get(style, templates.get("cinematic", "{subject} {action}"))

    subject = _clean_text(keyword) or "a compelling visual scene"
    segment_clean = _clean_text(dialogue_segment)

    if segment_clean:
        action = f"in a scene illustrating: {segment_clean}"
    else:
        action = "in dynamic motion"

    format_args = defaultdict(str, subject=subject, action=action)
    prompt = template.format_map(format_args)
    return re.sub(r"\s+", " ", prompt).strip()
