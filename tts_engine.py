import asyncio
import edge_tts


def _format_srt_time(seconds: float) -> str:
    """Format seconds into SRT timestamp HH:MM:SS,mmm."""
    ms = int(round((seconds % 1) * 1000))
    total_seconds = int(seconds)
    s = total_seconds % 60
    m = (total_seconds // 60) % 60
    h = total_seconds // 3600
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


async def generate_voice_and_subtitles(
    text: str,
    output_audio_path: str,
    output_srt_path: str,
    voice: str = "es-ES-AlvaroNeural",
    words_per_cue: int = 3,
) -> None:
    """Generate MP3 audio and grouped SRT subtitles using edge-tts."""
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


def run_tts(
    text: str,
    output_audio_path: str,
    output_srt_path: str,
    voice: str = "es-ES-AlvaroNeural",
) -> None:
    """Synchronous wrapper for generate_voice_and_subtitles."""
    asyncio.run(generate_voice_and_subtitles(text, output_audio_path, output_srt_path, voice))


if __name__ == "__main__":
    sample_text = "La disciplina supera al talento cuando el talento no se esfuerza cada día más."
    run_tts(sample_text, "temp/test_audio.mp3", "temp/test_subs.srt")
    print("Audio y subtítulos de prueba generados en temp/")
