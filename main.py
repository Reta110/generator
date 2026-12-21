import argparse
import hashlib
import os
import re
import time
import pandas as pd

from tts_engine import run_tts
from media_fetcher import fetch_videos
from video_builder import build_multi_segment_video
from prompt_builder import build_video_prompt
from ltx_generator import LTXVideoGenerator


def _cleanup_files(paths: list[str]) -> None:
    """Remove temporary files if they exist."""
    for path in paths:
        if os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass


def _split_dialogue_segments(text: str, count: int) -> list[str]:
    """Split dialogue text into segments matching the TTS segment count."""
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", text.strip()) if p.strip()]
    if len(parts) == count:
        return parts
    if not parts:
        return [text] * count
    return [parts[i % len(parts)] for i in range(count)]


def process_batch(
    csv_path: str = "data.csv",
    output_dir: str = "output",
    temp_dir: str = "temp",
    use_video: bool = False,
    style: str = "cinematic",
) -> None:
    """Read CSV and generate vertical videos for each row."""
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(temp_dir, exist_ok=True)

    ltx_gen = LTXVideoGenerator() if use_video else None

    df = pd.read_csv(csv_path)
    total = len(df)
    print(f"Iniciando procesamiento de {total} videos desde {csv_path}...\n")

    for index, row in df.iterrows():
        date_timestamp = int(time.time())
        video_id = f"{date_timestamp}_{index}"
        text = str(row["texto"]).strip()
        keyword = str(row["keyword"]).strip()

        output_path = os.path.join(output_dir, f"video_{video_id}.mp4")
        if os.path.exists(output_path):
            print(f"[{index + 1}/{total}] video_{video_id}.mp4 ya existe. Saltando...")
            continue

        start_time = time.time()
        audio_path = os.path.join(temp_dir, f"audio_{video_id}.mp3")
        srt_path = os.path.join(temp_dir, f"subs_{video_id}.srt")
        bg_paths: list[str] = []

        try:
            print(f"[{index + 1}/{total}] Procesando video_{video_id} (keyword: '{keyword}')...")
            segment_durations = run_tts(text, audio_path, srt_path)
            if use_video and ltx_gen is not None:
                dialogue_segments = _split_dialogue_segments(text, len(segment_durations))
                for seg_text, dur in zip(dialogue_segments, segment_durations):
                    prompt = build_video_prompt(keyword, seg_text, style=style)
                    prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:16]
                    clip_path = os.path.join(temp_dir, f"ltx_{prompt_hash}.mp4")
                    if not os.path.exists(clip_path):
                        print(f"  -> Generando clip LTX-Video ({dur:.1f}s)...")
                        ltx_gen.generate_clip(prompt, dur, clip_path)
                    else:
                        print(f"  -> Usando clip en caché: {clip_path}")
                    bg_paths.append(clip_path)
            else:
                bg_paths = fetch_videos(keyword, len(segment_durations), temp_dir, prefix=f"bg_{video_id}")
            build_multi_segment_video(bg_paths, segment_durations, audio_path, srt_path, output_path)
            elapsed = time.time() - start_time
            print(f"  -> Listo: {output_path} ({len(segment_durations)} segmentos, {elapsed:.2f}s)")
        except Exception as exc:
            print(f"  -> ERROR en video_{video_id}: {exc}")
        finally:
            to_clean = [audio_path, srt_path] if use_video else [audio_path, srt_path, *bg_paths]
            _cleanup_files(to_clean)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generador de videos verticales.")
    parser.add_argument(
        "--use-video",
        action="store_true",
        default=False,
        help="Generar clips de video con LTX-Video en lugar de usar imágenes/videos de Pixabay.",
    )
    parser.add_argument(
        "--style",
        type=str,
        default="cinematic",
        help="Estilo visual para las plantillas de LTX-Video (cinematic, 3d_animation, documentary, minimalist).",
    )
    args = parser.parse_args()
    process_batch(use_video=args.use_video, style=args.style)
