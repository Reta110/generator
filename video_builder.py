import os
import shutil
import subprocess
import imageio_ffmpeg


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def _is_image(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in IMAGE_EXTENSIONS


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

    loop_args = ["-loop", "1"] if _is_image(video_path) else ["-stream_loop", "-1"]
    cmd = [
        _get_ffmpeg_exe(),
        "-y",
        *loop_args,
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


def build_multi_segment_video(
    video_paths: list[str],
    segment_durations: list[float],
    audio_path: str,
    srt_path: str,
    output_path: str,
    transition_duration: float = 0.4,
) -> str:
    """Assemble vertical 1080x1920 video from multiple clips with xfade transitions, audio, and SRT subtitles."""
    if not video_paths:
        raise ValueError("video_paths cannot be empty")
    if len(video_paths) == 1:
        return build_video(video_paths[0], audio_path, srt_path, output_path)

    escaped_srt = srt_path.replace("\\", "/").replace(":", "\\:")
    subtitles_filter = (
        f"subtitles='{escaped_srt}':force_style='"
        "FontName=Arial,FontSize=16,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00000000,Outline=2,Shadow=1,Alignment=2,MarginV=60'"
    )

    cmd = [_get_ffmpeg_exe(), "-y"]
    n = len(video_paths)
    # Ensure transition_duration is smaller than the shortest segment
    min_dur = min(segment_durations)
    td = min(transition_duration, max(0.1, min_dur * 0.4))

    filter_parts: list[str] = []
    clip_durations: list[float] = []

    for i, (vpath, dur) in enumerate(zip(video_paths, segment_durations)):
        # Add overlap for xfade on all clips except the last
        clip_dur = dur + (td if i < n - 1 else 0.0)
        clip_durations.append(clip_dur)
        loop_args = ["-loop", "1"] if _is_image(vpath) else ["-stream_loop", "-1"]
        cmd.extend([*loop_args, "-t", f"{clip_dur:.3f}", "-i", vpath])
        filter_parts.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,fps=30,setsar=1,format=yuv420p[v{i}]"
        )

    # Audio input is at index n
    cmd.extend(["-i", audio_path])

    # Chain xfade transitions
    prev_label = "v0"
    offset = 0.0
    for i in range(1, n):
        offset += clip_durations[i - 1] - td
        out_label = f"xf{i}" if i < n - 1 else "vmerged"
        filter_parts.append(
            f"[{prev_label}][v{i}]xfade=transition=fade:duration={td:.3f}:offset={offset:.3f}[{out_label}]"
        )
        prev_label = out_label

    filter_parts.append(f"[{prev_label}]{subtitles_filter}[vout]")
    filter_complex = ";".join(filter_parts)

    cmd.extend([
        "-filter_complex",
        filter_complex,
        "-map",
        "[vout]",
        "-map",
        f"{n}:a",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-shortest",
        output_path,
    ])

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
