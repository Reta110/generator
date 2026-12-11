Ya una sola foto se ve aburrida y estática, si no un video que llame la atención. Se busca dividir el texto en frases o segmentos cortos (por puntos, comas o bloques de palabras).

Calcula la duración aproximada de cada segmento según el audio generado por edge-tts (o reparte proporcionalmente según el número de caracteres/palabras respecto a la duración total del .mp3).

Descarga varias imágenes o clips de Pixabay (usando keywords distintas separadas por | en el CSV, por ejemplo city night|rain window|coffee cup, o extrayendo los primeros N resultados de Pixabay).
o palabras que estén en el texto.

Une los segmentos en FFmpeg usando un archivo concat o xfade (transiciones suaves) y al final superpones el audio completo y los subtítulos .srt.
