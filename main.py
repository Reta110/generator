import os
import time
import pandas as pd

from tts_engine import run_tts
from media_fetcher import fetch_video
from video_builder import build_video


def _cleanup_files(paths: list[str]) -> None:
    """Remove temporary files if they exist."""
    for path in paths:
        if os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass


def process_batch(csv_path: str = "data.csv", output_dir: str = "output", temp_dir: str = "temp") -> None:
    """Read CSV and generate vertical videos for each row."""
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(temp_dir, exist_ok=True)

    df = pd.read_csv(csv_path)
    total = len(df)
    print(f"Iniciando procesamiento de {total} videos desde {csv_path}...\n")

    for index, row in df.iterrows():
        video_id = str(row["id"]).strip()
        text = str(row["texto"]).strip()
        keyword = str(row["keyword"]).strip()

        output_path = os.path.join(output_dir, f"video_{video_id}.mp4")
        if os.path.exists(output_path):
            print(f"[{index + 1}/{total}] video_{video_id}.mp4 ya existe. Saltando...")
            continue

        start_time = time.time()
        audio_path = os.path.join(temp_dir, f"audio_{video_id}.mp3")
        srt_path = os.path.join(temp_dir, f"subs_{video_id}.srt")
        bg_path = os.path.join(temp_dir, f"bg_{video_id}.mp4")

        try:
            print(f"[{index + 1}/{total}] Procesando video_{video_id} (keyword: '{keyword}')...")
            run_tts(text, audio_path, srt_path)
            fetch_video(keyword, bg_path)
            build_video(bg_path, audio_path, srt_path, output_path)
            elapsed = time.time() - start_time
            print(f"  -> Listo: {output_path} ({elapsed:.2f}s)")
        except Exception as exc:
            print(f"  -> ERROR en video_{video_id}: {exc}")
        finally:
            _cleanup_files([audio_path, srt_path, bg_path])


if __name__ == "__main__":
    process_batch()
