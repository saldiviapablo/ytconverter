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
try:
    from youtube_transcript_api.proxies import GenericProxyConfig, WebshareProxyConfig
    HAS_PROXIES = True
except ImportError:
    HAS_PROXIES = False

import yt_dlp

_SHARED_YTT_INSTANCE = None

def get_ytt_api() -> YouTubeTranscriptApi:
    """
    Retorna una única instancia compartida de YouTubeTranscriptApi por sesión/ejecución.
    Admite proxy opcional mediante variables de entorno (off por defecto).
    """
    global _SHARED_YTT_INSTANCE
    if _SHARED_YTT_INSTANCE is None:
        proxy_config = None
        proxy_type = os.environ.get("YOUTUBE_PROXY_TYPE", "").strip().lower()
        if HAS_PROXIES and proxy_type:
            if proxy_type == "webshare":
                user = os.environ.get("WEBSHARE_USER", "")
                passwd = os.environ.get("WEBSHARE_PASS", "")
                if user and passwd:
                    proxy_config = WebshareProxyConfig(user, passwd)
            elif proxy_type == "generic":
                http_proxy = os.environ.get("GENERIC_HTTP_PROXY", "")
                https_proxy = os.environ.get("GENERIC_HTTPS_PROXY", "")
                if http_proxy or https_proxy:
                    proxy_config = GenericProxyConfig(http_proxy, https_proxy)
        
        if proxy_config:
            _SHARED_YTT_INSTANCE = YouTubeTranscriptApi(proxy_config=proxy_config)
        else:
            _SHARED_YTT_INSTANCE = YouTubeTranscriptApi()
            
    return _SHARED_YTT_INSTANCE

def extract_video_id(input_str: str) -> Optional[str]:
    """
    Extrae el ID de video de YouTube (11 caracteres) desde una URL o cadena.
    Soporta enlaces estándar, enlaces cortos (youtu.be), shorts, embed e IDs directos.
    """
    if not input_str:
        return None
    input_str = input_str.strip()
    if not input_str:
        return None
    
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
    Sanitiza (limpia) el título del video para usarlo como nombre de archivo seguro en Windows/macOS.
    Elimina caracteres prohibidos por OS: / \ : * ? " < > |
    """
    if not title:
        return "sin_titulo"
    
    sanitized = re.sub(r'[\\/*?:"<>|]', "", title)
    sanitized = re.sub(r'\s+', " ", sanitized).strip()
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length].rsplit(' ', 1)[0]
    
    return sanitized or "video_youtube"

def get_video_metadata(video_id: str) -> Dict[str, str]:
    """
    Obtiene metadatos del video (título, canal, fecha, duración) usando yt-dlp.
    Se ejecuta únicamente después de confirmar que la transcripción fue obtenida con éxito.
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

def fetch_transcript_text(video_id: str, languages: List[str] = ['es', 'en']) -> Tuple[bool, str, str, bool]:
    """
    Extrae la transcripción utilizando preferentemente la llamada directa API ytt_api.fetch().
    Retorna: (exito: bool, texto_o_error: str, lang_code: str, is_circuit_breaker: bool)
    """
    ytt_api = get_ytt_api()
    
    # 1. Intentar la llamada directa ytt_api.fetch()
    try:
        fetched_data = ytt_api.fetch(video_id, languages=languages)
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
        return True, full_text, languages[0], False

    except (RequestBlocked, IpBlocked) as e:
        return False, f"CIRCUIT_BREAKER: Bloqueo de IP de YouTube ({type(e).__name__}). Procesamiento detenido.", "", True

    except Exception:
        # Fallback a ytt_api.list(video_id) para buscar idiomas alternativos o generados
        try:
            transcript_list = ytt_api.list(video_id)
            transcript = None
            lang_code = ""
            try:
                transcript = transcript_list.find_transcript(languages)
                lang_code = transcript.language_code
            except Exception:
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
                return True, full_text, lang_code, False
            else:
                return False, "No se encontraron transcripciones disponibles.", "", False

        except (RequestBlocked, IpBlocked) as e:
            return False, f"CIRCUIT_BREAKER: Bloqueo de IP de YouTube ({type(e).__name__}). Procesamiento detenido.", "", True
        except TranscriptsDisabled:
            return False, "Las transcripciones están desactivadas para este video.", "", False
        except NoTranscriptFound:
            return False, "No se encontró ningún subtítulo para este video.", "", False
        except YouTubeRequestFailed as e:
            return False, f"Error de red al comunicarse con YouTube: {str(e)}", "", False
        except CouldNotRetrieveTranscript as e:
            return False, f"No se pudo recuperar la transcripción desde YouTube: {str(e)}", "", False
        except Exception as e:
            return False, f"Error al extraer la transcripción: {str(e)}", "", False

def process_single_video(input_item: str) -> Dict:
    """
    Procesa estrictamente de forma secuencial un video:
    1. Valida video_id.
    2. Solicita transcripción PRIMERO.
    3. Solamente si la transcripción es exitosa, consulta metadatos con yt-dlp.
    """
    video_id = extract_video_id(input_item)
    if not video_id:
        return {
            'success': False,
            'is_circuit_breaker': False,
            'input': input_item,
            'video_id': None,
            'status': 'error',
            'error': 'Formato de URL o ID de YouTube inválido.'
        }
        
    # PASO A: Solicitar transcripción PRIMERO
    success, transcript_or_error, lang, is_circuit_breaker = fetch_transcript_text(video_id)
    
    if is_circuit_breaker:
        return {
            'success': False,
            'is_circuit_breaker': True,
            'input': input_item,
            'video_id': video_id,
            'status': 'circuit_breaker',
            'error': transcript_or_error
        }
        
    if not success:
        # Si no hubo transcripción (ej: desactivada), NO se consultan metadatos
        return {
            'success': False,
            'is_circuit_breaker': False,
            'input': input_item,
            'video_id': video_id,
            'title': f"Video_{video_id}",
            'url': f"https://www.youtube.com/watch?v={video_id}",
            'status': 'sin_subtitulos' if 'subtítulo' in transcript_or_error or 'desactivadas' in transcript_or_error else 'error',
            'error': transcript_or_error
        }
        
    # PASO B: Solamente si la transcripción fue exitosa, consultar metadatos
    metadata = get_video_metadata(video_id)
    
    return {
        'success': True,
        'is_circuit_breaker': False,
        'input': input_item,
        'video_id': video_id,
        'title': metadata['title'],
        'channel': metadata['channel'],
        'url': metadata['url'],
        'language': lang,
        'status': 'completado',
        'transcript': transcript_or_error
    }

def format_markdown_content(result: Dict) -> str:
    """Genera el formato Markdown estandarizado para la transcripción de un video."""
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
    """Guarda los resultados procesados en el directorio especificado."""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
        
    successful_results = [r for r in results if r.get('success')]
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
