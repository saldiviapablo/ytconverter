import re
import os
import time
from typing import List, Dict, Tuple, Optional
from youtube_transcript_api import (
    YouTubeTranscriptApi,
    TranscriptsDisabled,
    NoTranscriptFound,
    CouldNotRetrieveTranscript,
    RequestBlocked,
    IpBlocked,
    YouTubeRequestFailed
)
import yt_dlp

def extract_video_id(input_str: str) -> Optional[str]:
    """
    Extrae el ID de video de YouTube (11 caracteres) desde una URL o cadena.
    Soporta enlaces estándar, enlaces cortos (youtu.be), shorts, embed e IDs directos.
    """
    input_str = input_str.strip()
    if not input_str:
        return None
    
    # Patrones comunes de URL de YouTube
    patterns = [
        r'(?:v=|\/)([0-9A-Za-z_-]{11})(?:[&?\/]|$)',
        r'youtu\.be\/([0-9A-Za-z_-]{11})',
        r'shorts\/([0-9A-Za-z_-]{11})',
        r'embed\/([0-9A-Za-z_-]{11})',
        r'^([0-9A-Za-z_-]{11})$'
    ]
    
    for pattern in patterns:
        match = re.search(pattern, input_str)
        if match:
            return match.group(1)
            
    return None

def sanitize_filename(title: str, max_length: int = 100) -> str:
    r"""
    Sanitiza (limpia) el título del video para usarlo como nombre de archivo seguro.
    Elimina caracteres prohibidos por OS: / \ : * ? " < > |
    """
    if not title:
        return "sin_titulo"
    
    # Reemplazar caracteres prohibidos por guion bajo o espacio
    sanitized = re.sub(r'[\\/*?:"<>|]', "", title)
    # Reemplazar múltiples espacios por un solo espacio
    sanitized = re.sub(r'\s+', " ", sanitized).strip()
    # Truncar si es demasiado largo para evitar nombres de archivo excesivos
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length].rsplit(' ', 1)[0]
    
    return sanitized or "video_youtube"

def get_video_metadata(video_id: str) -> Dict[str, str]:
    """
    Obtiene metadatos del video (título, canal, fecha, duración) usando yt-dlp.
    Con fallback en caso de error de red o timeout.
    """
    url = f"https://www.youtube.com/watch?v={video_id}"
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'skip_download': True,
        'extract_flat': False,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                'title': info.get('title', f"Video_{video_id}"),
                'channel': info.get('uploader', info.get('channel', 'Desconocido')),
                'upload_date': info.get('upload_date', 'N/A'),
                'duration': str(info.get('duration', 0)),
                'url': url
            }
    except Exception:
        return {
            'title': f"Video_{video_id}",
            'channel': "Desconocido",
            'upload_date': "N/A",
            'duration': "N/A",
            'url': url
        }

def fetch_transcript_text(video_id: str, languages: List[str] = ['es', 'en']) -> Tuple[bool, str, str]:
    """
    Extrae la transcripción de un video usando la API moderna de youtube_transcript_api.
    Retorna: (exito: bool, texto_transcripcion_o_mensaje_error: str, idioma_obtenido: str)
    """
    try:
        ytt_api = YouTubeTranscriptApi()
        # Intentar obtener la lista de transcripciones disponibles usando la instancia moderna
        transcript_list = ytt_api.list(video_id)
        
        # Intentar obtener transcripción en el idioma preferido o traducida
        transcript = None
        lang_code = ""
        
        try:
            transcript = transcript_list.find_transcript(languages)
            lang_code = transcript.language_code
        except Exception:
            # Fallback a transcripción generada automáticamente o cualquier idioma disponible
            for tr in transcript_list:
                transcript = tr
                lang_code = tr.language_code
                break
        
        if transcript:
            fetched_data = transcript.fetch()
            lines = []
            if hasattr(fetched_data, 'to_raw_data'):
                raw_items = fetched_data.to_raw_data()
                lines = [item['text'] for item in raw_items if isinstance(item, dict) and 'text' in item]
            elif isinstance(fetched_data, list):
                for item in fetched_data:
                    if hasattr(item, 'text'):
                        lines.append(item.text)
                    elif isinstance(item, dict) and 'text' in item:
                        lines.append(item['text'])
            else:
                for item in fetched_data:
                    if hasattr(item, 'text'):
                        lines.append(item.text)
                    elif isinstance(item, dict) and 'text' in item:
                        lines.append(item['text'])
            
            full_text = "\n".join(lines)
            return True, full_text, lang_code
        else:
            return False, "No se encontraron transcripciones disponibles.", ""

    except RequestBlocked:
        return False, "Bloqueo externo de YouTube (RequestBlocked): Las solicitudes desde esta IP han sido bloqueadas por YouTube.", ""
    except IpBlocked:
        return False, "Bloqueo externo de YouTube (IpBlocked): Dirección IP bloqueada temporalmente por YouTube.", ""
    except TranscriptsDisabled:
        return False, "Las transcripciones están desactivadas para este video.", ""
    except NoTranscriptFound:
        return False, "No se encontró ningún subtítulo para este video.", ""
    except YouTubeRequestFailed as e:
        return False, f"Error de red al comunicarse con YouTube (YouTubeRequestFailed): {str(e)}", ""
    except CouldNotRetrieveTranscript as e:
        return False, f"No se pudo recuperar la transcripción desde YouTube: {str(e)}", ""
    except Exception as e:
        return False, f"Error al extraer la transcripción: {str(e)}", ""

def process_single_video(input_item: str, delay: float = 0.4) -> Dict:
    """
    Procesa un ítem (URL o ID de YouTube), incluyendo un delay preventivo contra rate limit.
    """
    # Pausa ligera entre peticiones para prevenir rate limit de YouTube
    if delay > 0:
        time.sleep(delay)
        
    video_id = extract_video_id(input_item)
    if not video_id:
        return {
            'success': False,
            'input': input_item,
            'video_id': None,
            'error': 'Formato de URL o ID de YouTube inválido.'
        }
        
    metadata = get_video_metadata(video_id)
    success, transcript_or_error, lang = fetch_transcript_text(video_id)
    
    if not success:
        return {
            'success': False,
            'input': input_item,
            'video_id': video_id,
            'title': metadata['title'],
            'url': metadata['url'],
            'error': transcript_or_error
        }
        
    return {
        'success': True,
        'input': input_item,
        'video_id': video_id,
        'title': metadata['title'],
        'channel': metadata['channel'],
        'url': metadata['url'],
        'language': lang,
        'transcript': transcript_or_error
    }

def format_markdown_content(result: Dict) -> str:
    """
    Genera el formato Markdown estandarizado para la transcripción de un video.
    """
    md = []
    md.append(f"# {result['title']}")
    md.append("")
    md.append(f"- **URL**: {result['url']}")
    md.append(f"- **ID del Video**: `{result['video_id']}`")
    md.append(f"- **Canal**: {result['channel']}")
    md.append(f"- **Idioma del Subtítulo**: {result.get('language', 'desconocido')}")
    md.append("")
    md.append("## Transcripción")
    md.append("")
    md.append(result['transcript'])
    md.append("")
    md.append("---")
    md.append("")
    return "\n".join(md)

def save_results(results: List[Dict], output_dir: str, mode: str, consolidated_filename: str = "transcripciones_consolidadas.md") -> Tuple[int, List[str]]:
    """
    Guarda los resultados procesados en la carpeta indicada según el modo elegido.
    Retorna (cantidad_archivos_guardados, lista_de_rutas_creadas).
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
        
    successful_results = [r for r in results if r['success']]
    if not successful_results:
        return 0, []
        
    saved_files = []
    
    if mode == "consolidated":
        if not consolidated_filename.endswith(".md"):
            consolidated_filename += ".md"
        file_path = os.path.join(output_dir, consolidated_filename)
        
        content_blocks = []
        content_blocks.append("# Transcripciones Consolidadas de YouTube\n")
        content_blocks.append(f"*Total de videos procesados con éxito: {len(successful_results)}*\n\n---\n")
        
        for res in successful_results:
            content_blocks.append(format_markdown_content(res))
            
        with open(file_path, "w", encoding="utf-8") as f:
            f.write("\n".join(content_blocks))
        saved_files.append(file_path)
        
    else:  # individual files per video
        for res in successful_results:
            clean_title = sanitize_filename(res['title'])
            filename = f"{clean_title}_{res['video_id']}.md"
            file_path = os.path.join(output_dir, filename)
            
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(format_markdown_content(res))
            saved_files.append(file_path)
            
    return len(saved_files), saved_files
