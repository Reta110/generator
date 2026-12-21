import math
import os


class LTXVideoGenerator:
    """Lazy-loading video clip generator using Lightricks/LTX-Video via diffusers."""

    MODEL_ID = "Lightricks/LTX-Video"
    FPS = 12
    WIDTH = 256
    HEIGHT = 384

    def __init__(self, model_id: str = MODEL_ID):
        self.model_id = model_id
        self._pipe = None

    def _load_pipeline(self):
        """Lazily load LTXPipeline only when generation is actually requested."""
        if self._pipe is not None:
            return

        import torch
        from diffusers import LTXPipeline

        self._pipe = LTXPipeline.from_pretrained(
            self.model_id,
            dtype=torch.bfloat16,
        )
        self._pipe.enable_model_cpu_offload()
        self._pipe.vae.enable_tiling()

    @staticmethod
    def _compute_num_frames(duration_sec: float, fps: int = FPS) -> int:
        """Compute frame count at 24 fps aligned to LTX-Video's 8*n + 1 rule."""
        raw_frames = max(9, int(round(duration_sec * fps)))
        n = max(1, math.ceil((raw_frames - 1) / 8))
        return 8 * n + 1

    def generate_clip(self, prompt: str, duration_sec: float, output_path: str) -> str:
        """Generate a vertical .mp4 clip for the given prompt and duration."""
        self._load_pipeline()
        from diffusers.utils import export_to_video

        num_frames = self._compute_num_frames(duration_sec, self.FPS)
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        result = self._pipe(
            prompt=prompt,
            width=self.WIDTH,
            height=self.HEIGHT,
            num_frames=num_frames,
            num_inference_steps=8,
        )
        video_frames = result.frames[0]
        export_to_video(video_frames, output_path, fps=self.FPS)
        return output_path
