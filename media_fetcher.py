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


def _generate_fallback_video(output_path: str, color: str = "#121826") -> str:
    """Generate a simple dark gradient vertical video with FFmpeg when no API key is available."""
    cmd = [
        _get_ffmpeg_exe(),
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"color=c={color}:s=1080x1920:d=5",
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


def _download_video(url: str, output_path: str) -> None:
    with requests.get(url, stream=True, timeout=30) as vid_resp:
        vid_resp.raise_for_status()
        with open(output_path, "wb") as f:
            for chunk in vid_resp.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)


def _fetch_pixabay_hits(api_key: str, query: str, per_page: int = 10) -> list[str]:
    """Return a list of video URLs from Pixabay for a given query."""
    params = {
        "key": api_key,
        "q": query,
        "per_page": max(5, min(per_page, 20)),
        "safesearch": "true",
    }
    try:
        response = requests.get(PIXABAY_API_URL, params=params, timeout=15)
        response.raise_for_status()
        hits = response.json().get("hits", [])
        urls: list[str] = []
        for hit in hits:
            videos = hit.get("videos", {})
            video_info = videos.get("medium") or videos.get("small") or videos.get("large")
            if video_info and video_info.get("url"):
                urls.append(video_info["url"])
        return urls
    except requests.RequestException as exc:
        print(f"  [media_fetcher] Error consultando Pixabay para '{query}': {exc}")
        return []


def fetch_videos(
    keyword: str,
    count: int,
    output_dir: str = "temp",
    prefix: str = "bg",
) -> list[str]:
    """Fetch `count` distinct video clips from Pixabay (supports `|`-separated keywords)."""
    os.makedirs(output_dir, exist_ok=True)
    fallback_colors = ["#121826", "#1a1f36", "#16242d", "#241b2f", "#182925"]
    api_key = os.getenv("PIXABAY_API_KEY", "").strip()

    if not api_key or api_key == "tu_clave_aqui":
        print("  [media_fetcher] PIXABAY_API_KEY no configurada. Generando fondos sintéticos locales...")
        return [
            _generate_fallback_video(
                os.path.join(output_dir, f"{prefix}_{i}.mp4"),
                color=fallback_colors[i % len(fallback_colors)],
            )
            for i in range(count)
        ]

    queries = [q.strip() for q in keyword.split("|") if q.strip()] or ["abstract background"]
    hits_by_query: dict[str, list[str]] = {}
    for q in queries:
        urls = _fetch_pixabay_hits(api_key, q, per_page=max(5, count))
        if not urls:
            urls = _fetch_pixabay_hits(api_key, "abstract background", per_page=max(5, count))
        hits_by_query[q] = urls

    # Track index per query so repeated queries pick different clips
    query_cursors = {q: 0 for q in queries}
    output_paths: list[str] = []

    for i in range(count):
        q = queries[i % len(queries)]
        urls = hits_by_query.get(q, [])
        out_path = os.path.join(output_dir, f"{prefix}_{i}.mp4")

        downloaded = False
        if urls:
            url = urls[query_cursors[q] % len(urls)]
            query_cursors[q] += 1
            try:
                _download_video(url, out_path)
                downloaded = True
            except requests.RequestException as exc:
                print(f"  [media_fetcher] Error descargando clip {i} ('{q}'): {exc}")

        if not downloaded:
            _generate_fallback_video(out_path, color=fallback_colors[i % len(fallback_colors)])

        output_paths.append(out_path)

    return output_paths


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
