import asyncio
import re
import edge_tts


def _format_srt_time(seconds: float) -> str:
    """Format seconds into SRT timestamp HH:MM:SS,mmm."""
    ms = int(round((seconds % 1) * 1000))
    total_seconds = int(seconds)
    s = total_seconds % 60
    m = (total_seconds // 60) % 60
    h = total_seconds // 3600
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def split_text_into_segments(text: str, max_words: int = 6) -> list[str]:
    """Split text into short phrases by punctuation, then into word blocks if needed."""
    raw_clauses = [c.strip() for c in re.split(r"[.,;!?]+", text) if c.strip()]
    segments: list[str] = []
    for clause in raw_clauses:
        words = clause.split()
        if len(words) <= max_words:
            segments.append(clause)
        else:
            for i in range(0, len(words), max_words):
                segments.append(" ".join(words[i : i + max_words]))
    return segments or [text.strip()]


def _compute_segment_durations(
    segments: list[str],
    word_events: list[dict],
) -> list[float]:
    """Compute duration for each text segment using WordBoundary events, with proportional fallback."""
    if not word_events:
        total_chars = sum(len(s) for s in segments) or 1
        # Fallback: ~0.06s per char
        return [max(1.5, len(s) * 0.06) for s in segments]

    total_duration = max(word_events[-1]["end"], 1.0)
    total_words = len(word_events)
    seg_word_counts = [max(1, len(s.split())) for s in segments]
    sum_seg_words = sum(seg_word_counts)

    # Map segments sequentially onto word_events when counts match closely
    if sum_seg_words == total_words:
        durations: list[float] = []
        cursor = 0
        for idx, count in enumerate(seg_word_counts):
            start_t = word_events[cursor]["start"] if idx > 0 else 0.0
            end_idx = min(cursor + count - 1, total_words - 1)
            end_t = word_events[end_idx]["end"] if idx < len(seg_word_counts) - 1 else total_duration
            durations.append(max(0.8, end_t - start_t))
            cursor += count
        return durations

    # Proportional distribution by character count
    total_chars = sum(len(s) for s in segments) or 1
    return [max(0.8, total_duration * (len(s) / total_chars)) for s in segments]


async def generate_voice_and_subtitles(
    text: str,
    output_audio_path: str,
    output_srt_path: str,
    voice: str = "es-ES-AlvaroNeural",
    words_per_cue: int = 3,
    max_words_per_segment: int = 6,
) -> list[float]:
    """Generate MP3 audio and grouped SRT subtitles using edge-tts, returning segment durations."""
    communicate = edge_tts.Communicate(text, voice, boundary="WordBoundary")
    word_events = []

    with open(output_audio_path, "wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_sec = chunk["offset"] / 10_000_000
                duration_sec = chunk["duration"] / 10_000_000
                word_events.append({
                    "text": chunk["text"],
                    "start": start_sec,
                    "end": start_sec + duration_sec,
                })

    srt_lines = []
    for idx in range(0, len(word_events), words_per_cue):
        group = word_events[idx : idx + words_per_cue]
        cue_index = (idx // words_per_cue) + 1
        start_time = _format_srt_time(group[0]["start"])
        end_time = _format_srt_time(group[-1]["end"])
        cue_text = " ".join(w["text"] for w in group)
        srt_lines.append(f"{cue_index}\n{start_time} --> {end_time}\n{cue_text}\n")

    with open(output_srt_path, "w", encoding="utf-8") as srt_file:
        srt_file.write("\n".join(srt_lines))

    segments = split_text_into_segments(text, max_words=max_words_per_segment)
    return _compute_segment_durations(segments, word_events)


def run_tts(
    text: str,
    output_audio_path: str,
    output_srt_path: str,
    voice: str = "es-ES-AlvaroNeural",
    max_words_per_segment: int = 6,
) -> list[float]:
    """Synchronous wrapper for generate_voice_and_subtitles."""
    return asyncio.run(
        generate_voice_and_subtitles(
            text,
            output_audio_path,
            output_srt_path,
            voice,
            max_words_per_segment=max_words_per_segment,
        )
    )


if __name__ == "__main__":
    sample_text = "La disciplina supera al talento cuando el talento no se esfuerza cada día más."
    run_tts(sample_text, "temp/test_audio.mp3", "temp/test_subs.srt")
    print("Audio y subtítulos de prueba generados en temp/")
