import os
import shutil
import subprocess
import imageio_ffmpeg


def _get_ffmpeg_exe() -> str:
    return shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()


def build_video(
    video_path: str,
    audio_path: str,
    srt_path: str,
    output_path: str,
) -> str:
    """Assemble vertical 1080x1920 video with looped background, audio, and burned-in subtitles via FFmpeg."""
    # Escape path for FFmpeg subtitles filter
    escaped_srt = srt_path.replace("\\", "/").replace(":", "\\:")

    vf_filter = (
        "scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,"
        f"subtitles='{escaped_srt}':force_style='"
        "FontName=Arial,FontSize=16,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,Outline=2,Shadow=1,Alignment=2,MarginV=60'"
    )

    cmd = [
        _get_ffmpeg_exe(),
        "-y",
        "-stream_loop",
        "-1",
        "-i",
        video_path,
        "-i",
        audio_path,
        "-vf",
        vf_filter,
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-shortest",
        output_path,
    ]

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"FFmpeg error ({exc.returncode}): {exc.stderr[-500:]}") from exc
    return output_path


if __name__ == "__main__":
    build_video(
        "temp/test_bg.mp4",
        "temp/test_audio.mp3",
        "temp/test_subs.srt",
        "output/test_video.mp4",
    )
    print("Video de prueba renderizado en output/test_video.mp4")
