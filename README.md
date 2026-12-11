TODO:

Arquitectura del PMV
Entrada (input.csv): Archivo con columnas id, texto, keyword_visual.

Motor de Voz (edge-tts): Genera el archivo .mp3 y captura los tiempos exactos de cada palabra/frase (SubMaker) para crear automáticamente el archivo de subtítulos .srt sin necesidad de usar Whisper.

Motor Visual (Pixabay API): Busca un video vertical (orientation=vertical) usando keyword_visual y lo descarga en local.

Motor de Renderizado (FFmpeg directo vía subprocess): Mucho más rápido y estable que MoviePy. Recorta o hace bucle al video base para igualar la duración del audio, escala a 1080x1920, incrusta los subtítulos estilizados y exporta el .mp4.

En lugar de una sola imagen o video para todo el guion, divides el diálogo en frases o bloques (por ejemplo, cada 3–5 segundos o por oración) y asignas una imagen/clip distinto a cada segmento:

Cómo sincronizarlo sin complicarte:

Divide el texto en frases o segmentos cortos (por puntos, comas o bloques de palabras).

Calcula la duración aproximada de cada segmento según el audio generado por edge-tts (o reparte proporcionalmente según el número de caracteres/palabras respecto a la duración total del .mp3).

Descarga varias imágenes o clips de Pixabay (usando keywords distintas separadas por | en el CSV, por ejemplo city night|rain window|coffee cup, o extrayendo los primeros N resultados de Pixabay).

Une los segmentos en FFmpeg usando un archivo concat o xfade (transiciones suaves) y al final superpones el audio completo y los subtítulos .srt.
