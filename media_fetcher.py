import os
import shutil
import subprocess
import imageio_ffmpeg
import requests
from dotenv import load_dotenv

load_dotenv()

PIXABAY_API_URL = "https://pixabay.com/api/videos/"


def _get_ffmpeg_exe() -> str:
    return shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()


def _generate_fallback_video(output_path: str) -> str:
    """Generate a simple dark gradient vertical video with FFmpeg when no API key is available."""
    cmd = [
        _get_ffmpeg_exe(),
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=#121826:s=1080x1920:d=5",
        "-vf",
        "drawbox=x=0:y=0:w=1080:h=1920:color=#1e293b@0.5:t=fill",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        output_path,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return output_path


def fetch_video(keyword: str, output_path: str = "temp/bg_video.mp4") -> str:
    """Fetch a vertical/HD video from Pixabay API, with fallback to 'abstract background' or local synthetic video."""
    api_key = os.getenv("PIXABAY_API_KEY", "").strip()
    if not api_key or api_key == "tu_clave_aqui":
        print("  [media_fetcher] PIXABAY_API_KEY no configurada. Generando fondo sintético local...")
        return _generate_fallback_video(output_path)

    for query in (keyword, "abstract background"):
        params = {
            "key": api_key,
            "q": query,
            "per_page": 5,
            "safesearch": "true",
        }
        try:
            response = requests.get(PIXABAY_API_URL, params=params, timeout=15)
            response.raise_for_status()
            data = response.json()
            hits = data.get("hits", [])
            if not hits:
                continue

            videos = hits[0].get("videos", {})
            video_info = videos.get("medium") or videos.get("small") or videos.get("large")
            if not video_info or not video_info.get("url"):
                continue

            video_url = video_info["url"]
            with requests.get(video_url, stream=True, timeout=30) as vid_resp:
                vid_resp.raise_for_status()
                with open(output_path, "wb") as f:
                    for chunk in vid_resp.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
            return output_path
        except requests.RequestException as exc:
            print(f"  [media_fetcher] Error consultando Pixabay para '{query}': {exc}")

    print("  [media_fetcher] No se pudo descargar de Pixabay. Generando fondo sintético local...")
    return _generate_fallback_video(output_path)


if __name__ == "__main__":
    path = fetch_video("nature forest", "temp/test_bg.mp4")
    print(f"Video guardado en: {path}")
