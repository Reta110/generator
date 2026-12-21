Tarea 1: Crear el sistema de plantillas de guion visual (prompt_builder.py)
Prompt para Antigravity:
"Crea un archivo prompt_templates.json con 4 plantillas de estilo visual en inglés diseñadas para LTX-Video (cinematic, 3d_animation, documentary, minimalist). Cada plantilla debe tener placeholders {subject} y {action} y especificar iluminación, lente y movimiento de cámara (ej. slow dolly zoom, smooth tracking shot). Luego crea un módulo prompt_builder.py con una función build_video_prompt(keyword, dialogue_segment, style='cinematic') que combine la keyword o segmento con la plantilla seleccionada y devuelva un prompt limpio optimizado para generación de video."

Tarea 2: Crear el generador de clips con LTX-Video (ltx_generator.py)
Prompt para Antigravity:
"Crea un módulo ltx_generator.py usando diffusers (LTXPipeline de Hugging Face, modelo Lightricks/LTX-Video) y torch. Implementa una clase LTXVideoGenerator con carga perezosa (lazy loading, para que no cargue el modelo en RAM/VRAM si no se usa el flag). Debe tener un método generate_clip(prompt, duration_sec, output_path) que:

Calcule num_frames en base a 24 fps ajustado a la regla 8\*n + 1 que exige LTX-Video.

Genere el video en resolución vertical compatible (512x768 o 576x1024, múltiplos de 32) usando bfloat16 y enable_model_cpu_offload() para optimizar memoria VRAM.

Exporte el resultado a .mp4 en output_path y devuelva la ruta."

Tarea 3: Integrar el flag CLI y el enrutador en main.py y video_builder.py
Prompt para Antigravity:
"Actualiza main.py usando argparse para aceptar los argumentos --use-video (booleano, por defecto False) y --style (string, por defecto 'cinematic').

Si --use-video es False: mantén intacto el flujo actual de múltiples imágenes de Pixabay.

Si --use-video es True: por cada segmento del diálogo, llama a prompt_builder.py para construir el guion visual, genera el clip .mp4 con LTXVideoGenerator (guardándolo en caché en temp/ por hash del prompt para no regenerar si reintentas) y pásale la lista de clips .mp4 a video_builder.py.
Actualiza video_builder.py para que acepte indistintamente una lista de imágenes o una lista de videos .mp4, escalándolos todos a 1080x1920 antes de concatenarlos y quemar los subtítulos."
