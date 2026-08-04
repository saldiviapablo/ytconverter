import os
import json
import time
from datetime import datetime
from typing import List, Dict, Tuple, Optional
from transcript_extractor import extract_video_id

RUNTIME_DIR = os.path.abspath(os.path.join(os.getcwd(), "runtime"))
CHECKPOINT_PATH = os.path.join(RUNTIME_DIR, "checkpoint.json")

def ensure_runtime_dir():
    if not os.path.exists(RUNTIME_DIR):
        os.makedirs(RUNTIME_DIR, exist_ok=True)

def deduplicate_raw_inputs(raw_lines: List[str]) -> Tuple[List[Dict], List[Dict]]:
    """
    Elimina URLs duplicadas basándose en el video_id extraído.
    Retorna (items_unicos, items_duplicados).
    """
    seen_ids = set()
    unique_items = []
    duplicates = []
    
    for index, line in enumerate(raw_lines):
        clean_line = line.strip()
        if not clean_line:
            continue
        v_id = extract_video_id(clean_line)
        if not v_id:
            # Mantener elementos inválidos para reportar su error individualmente
            unique_items.append({
                'original_index': index,
                'input': clean_line,
                'video_id': None,
                'status': 'error',
                'error': 'Formato de URL o ID de YouTube inválido.'
            })
            continue
            
        if v_id in seen_ids:
            duplicates.append({
                'original_index': index,
                'input': clean_line,
                'video_id': v_id
            })
        else:
            seen_ids.add(v_id)
            unique_items.append({
                'original_index': index,
                'input': clean_line,
                'video_id': v_id,
                'status': 'pendiente',
                'title': None,
                'channel': None,
                'language': None,
                'generated_file': None,
                'error': None,
                'timestamp': None
            })
            
    return unique_items, duplicates

def load_checkpoint() -> Optional[Dict]:
    """Carga el estado del checkpoint desde runtime/checkpoint.json si existe."""
    if not os.path.exists(CHECKPOINT_PATH):
        return None
    try:
        with open(CHECKPOINT_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None

def save_checkpoint(data: Dict):
    """Guarda atómicamente el estado del checkpoint en runtime/checkpoint.json."""
    ensure_runtime_dir()
    temp_path = CHECKPOINT_PATH + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(temp_path, CHECKPOINT_PATH)

def reset_checkpoint():
    """Elimina el archivo de checkpoint actual para iniciar una sesión desde cero."""
    if os.path.exists(CHECKPOINT_PATH):
        try:
            os.remove(CHECKPOINT_PATH)
        except Exception:
            pass

def init_checkpoint(raw_lines: List[str], output_dir: str, mode: str, min_delay: float, max_delay: float) -> Dict:
    """Inicializa un nuevo checkpoint a partir de una lista de entradas."""
    unique_items, duplicates = deduplicate_raw_inputs(raw_lines)
    
    checkpoint_data = {
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat(),
        'output_dir': output_dir,
        'mode': mode,
        'min_delay': min_delay,
        'max_delay': max_delay,
        'total_items': len(unique_items),
        'duplicates_count': len(duplicates),
        'last_processed_index': -1,
        'interruption_reason': None,
        'items': unique_items
    }
    
    save_checkpoint(checkpoint_data)
    return checkpoint_data

def estimate_processing_time(
    pending_count: int,
    min_delay: float = 7.0,
    max_delay: float = 12.0,
    batch_size: int = 20,
    batch_pause: float = 180.0
) -> Dict:
    """
    Calcula el tiempo promedio estimado de procesamiento en segundos y minutos formateados.
    """
    if pending_count <= 0:
        return {
            'total_seconds': 0,
            'formatted': "0 segundos",
            'batch_pauses_count': 0
        }
        
    avg_delay = (min_delay + max_delay) / 2.0
    est_item_time = avg_delay + 1.5  # 1.5s estimado de red/transcripción
    total_processing_seconds = pending_count * est_item_time
    
    # Calcular cantidad de pausas de lote (cada batch_size videos completados)
    num_batch_pauses = (pending_count - 1) // batch_size if pending_count > batch_size else 0
    total_pause_seconds = num_batch_pauses * batch_pause
    
    total_seconds = total_processing_seconds + total_pause_seconds
    
    minutes = int(total_seconds // 60)
    seconds = int(total_seconds % 60)
    hours = int(minutes // 60)
    minutes_rem = int(minutes % 60)
    
    if hours > 0:
        fmt = f"~{hours}h {minutes_rem}m {seconds}s"
    elif minutes > 0:
        fmt = f"~{minutes}m {seconds}s"
    else:
        fmt = f"~{seconds}s"
        
    return {
        'total_seconds': total_seconds,
        'formatted': fmt,
        'batch_pauses_count': num_batch_pauses
    }
