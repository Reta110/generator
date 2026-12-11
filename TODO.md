TODO:

Arquitectura del PMV
Entrada (input.csv): Archivo con columnas id, texto, keyword_visual.

Motor de Voz (edge-tts): Genera el archivo .mp3 y captura los tiempos exactos de cada palabra/frase (SubMaker) para crear automáticamente el archivo de subtítulos .srt sin necesidad de usar Whisper.

Motor Visual (Pixabay API): Busca un video vertical (orientation=vertical) usando keyword_visual y lo descarga en local.

Motor de Renderizado (FFmpeg directo vía subprocess): Mucho más rápido y estable que MoviePy. Recorta o hace bucle al video base para igualar la duración del audio, escala a 1080x1920, incrusta los subtítulos estilizados y exporta el .mp4.

Fase 1: Preparación del Entorno (Pasos manuales previos)
Antes de ejecutar el código, asegúrate de tener esto listo en tu máquina:

Obtener API Key de Pixabay (2 minutos):

Crea una cuenta gratuita en pixabay.com.

Ve a la documentación oficial de su API ([pixabay.com/api/docs/](https://pixabay.com/api/docs/)) y copia tu API Key que aparece en la sección de parámetros.

Instalar FFmpeg a nivel de sistema:

macOS: brew install ffmpeg

Windows: winget install Gyan.FFmpeg

Linux (Ubuntu/Debian): sudo apt update && sudo apt install ffmpeg -y

Verificación: Ejecuta ffmpeg -version en tu terminal.

Crear estructura de carpetas del proyecto:

Bash
mkdir video-factory-mvp && cd video-factory-mvp
python3 -m venv venv
source venv/bin/activate # En Windows: venv\Scripts\activate
mkdir -p output temp
Fase 2: Tareas para Antigravity (Prompts de Ejecución)
Copia y pega estas tareas secuencialmente en Antigravity para que construya, configure y pruebe el sistema paso a paso con mínima margen de error.

Tarea 1: Inicialización de dependencias y configuración
Prompt para Antigravity:
"Crea un archivo requirements.txt con las librerías edge-tts, requests, python-dotenv y pandas. Crea también un archivo .env.example y un .env con la variable PIXABAY_API_KEY=tu_clave_aqui. Instala las dependencias en el entorno virtual activo y crea un archivo data.csv de prueba con 3 filas y las columnas: id,texto,keyword. Usa textos cortos de 15 palabras en español y keywords en inglés (ej. nature forest, ocean waves, city night)."

Tarea 2: Módulo generador de Voz y Subtítulos (tts_engine.py)
Prompt para Antigravity:
"Crea un módulo tts_engine.py usando edge-tts de forma asíncrona (asyncio). Debe recibir un texto, un output_audio_path (.mp3) y un output_srt_path (.srt). Usa la voz es-ES-AlvaroNeural (o es-MX-JorgeNeural). Utiliza edge_tts.Communicate y edge_tts.SubMaker para capturar los eventos WordBoundary y generar un archivo .srt válido agrupando las palabras cada 3 o 4 palabras máximo para que los subtítulos sean dinámicos y fáciles de leer en formato vertical. Incluye un bloque if **name** == '**main**': para probarlo de forma aislada."

Tarea 3: Módulo descargador de recursos visuales (media_fetcher.py)
Prompt para Antigravity:
"Crea un módulo media_fetcher.py que consuma la API de Pixabay Videos ([https://pixabay.com/api/videos/](https://pixabay.com/api/videos/)) usando la PIXABAY_API_KEY del .env. Debe buscar videos usando el parámetro q=keyword, filtrando por calidad HD/medium para que la descarga sea rápida. Si no encuentra resultados para la keyword, debe hacer un fallback automático buscando abstract background. Descarga el archivo .mp4 en la carpeta temp/ y retorna la ruta local. Incluye manejo de errores HTTP y prueba aislada en main."

Tarea 4: Motor de ensamblaje con FFmpeg (video_builder.py)
Prompt para Antigravity:
"Crea un módulo video_builder.py que use subprocess para ejecutar ffmpeg directamente (sin MoviePy). Debe recibir video_path, audio_path, srt_path y output_path. El comando FFmpeg debe:

Hacer loop infinito al video (-stream_loop -1) y cortarlo exactamente cuando termine el audio (-shortest).

Escalar y recortar el video (crop) a formato vertical estricto 1080x1920 (9:16).

Quemar los subtítulos usando el filtro subtitles de libass con estilo moderno: fuente Arial o Sans, tamaño 16, texto blanco (&H00FFFFFF), borde negro grueso (Outline=2), sombra y centrado verticalmente (Alignment=10 o margen inferior MarginV=60).

Exportar en libx264, -pix_fmt yuv420p y audio aac."

Tarea 5: Orquestador principal por lotes (main.py)
Prompt para Antigravity:
"Crea main.py para orquestar todo el flujo leyendo data.csv. Por cada fila:

Verifica si output/video\_{id}.mp4 ya existe (si existe, sáltalo para permitir reanudar procesos interrumpidos).

Llama a tts_engine para crear audio y subtítulos en temp/.

Llama a media_fetcher para obtener el clip de fondo en temp/.

Llama a video*builder para renderizar output/video*{id}.mp4.

Limpia los archivos temporales de esa iteración y registra el progreso en consola con tiempos de ejecución. Envuelve cada fila en un try/except para que si un video falla, el lote de 50 continúe sin detenerse."
