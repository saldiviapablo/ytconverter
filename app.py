import os
import time
import random
import streamlit as st
from transcript_extractor import process_single_video, save_results
from checkpoint_manager import (
    load_checkpoint,
    save_checkpoint,
    reset_checkpoint,
    init_checkpoint,
    estimate_processing_time,
    deduplicate_raw_inputs
)

# Configuración de página de Streamlit
st.set_page_config(
    page_title="Extractor de Transcripciones de YouTube",
    page_icon="🎬",
    layout="wide"
)

# Estilos CSS personalizados
st.markdown("""
<style>
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #FF0000;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1rem;
        color: #555555;
        margin-bottom: 1.5rem;
    }
    .circuit-banner {
        background-color: #FFE6E6;
        border-left: 6px solid #FF0000;
        padding: 1rem;
        border-radius: 4px;
        margin-bottom: 1rem;
    }
    .checkpoint-banner {
        background-color: #E6F3FF;
        border-left: 6px solid #0066CC;
        padding: 1rem;
        border-radius: 4px;
        margin-bottom: 1rem;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🎬 Extractor de Transcripciones de YouTube (Protección Anti-Bloqueos)</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Extracción secuencial segura, detección de bloqueos IP (Circuit Breaker) y guardado de checkpoints.</div>', unsafe_allow_html=True)

st.divider()

# Comprobar si existe un checkpoint persistente
existing_checkpoint = load_checkpoint()

if existing_checkpoint and existing_checkpoint.get('items'):
    items = existing_checkpoint['items']
    completed_count = sum(1 for i in items if i.get('status') == 'completado')
    no_sub_count = sum(1 for i in items if i.get('status') == 'sin_subtitulos')
    error_count = sum(1 for i in items if i.get('status') == 'error')
    pending_count = sum(1 for i in items if i.get('status') == 'pendiente')
    total_count = len(items)
    
    st.markdown(f"""
    <div class="checkpoint-banner">
        📌 <b>Sesión Guardada Detectada</b>: {completed_count} completados | {no_sub_count} sin subtítulos | {error_count} errores | <b>{pending_count} pendientes</b> (Total: {total_count}).
        <br><small>Interrupción previa: {existing_checkpoint.get('interruption_reason') or 'Ninguna'}</small>
    </div>
    """, unsafe_allow_html=True)
    
    c1, c2 = st.columns([1, 1])
    with c1:
        if st.button("⏯️ Reanudar Sesión Guardada", use_container_width=True, type="primary"):
            st.session_state['start_resume'] = True
    with c2:
        if st.button("🔄 Descartar y Comenzar Nueva Lista", use_container_width=True):
            reset_checkpoint()
            st.rerun()

col1, col2 = st.columns([3, 2], gap="large")

with col1:
    st.subheader("1. URLs o IDs de YouTube")
    urls_input = st.text_area(
        "Pega las URLs o IDs de los videos (una por línea):",
        height=240,
        placeholder="Ejemplo:\nhttps://www.youtube.com/watch?v=dQw4w9WgXcQ\nhttps://youtu.be/dQw4w9WgXcQ\ndQw4w9WgXcQ",
        help="Soporta URLs de canal/video, Shorts, URLs cortas o IDs de 11 caracteres."
    )
    
    raw_lines = [line.strip() for line in urls_input.splitlines() if line.strip()]
    if raw_lines:
        unique_items, duplicates = deduplicate_raw_inputs(raw_lines)
        st.info(f"📊 **Deduplicación de entradas**: {len(raw_lines)} ingresadas ➡️ **{len(unique_items)} únicas** ({len(duplicates)} duplicadas omitidas).")

with col2:
    st.subheader("2. Configuración de Salida y Seguridad")
    
    default_dir = os.path.abspath(os.path.join(os.getcwd(), "transcripciones"))
    output_directory = st.text_input(
        "Directorio de salida (.md):",
        value=default_dir
    )
    
    export_mode_option = st.radio(
        "Modo de exportación:",
        options=["Un solo archivo .md consolidado", "Archivos .md individuales por video"],
        index=0
    )
    mode_key = "consolidated" if export_mode_option == "Un solo archivo .md consolidado" else "individual"
    
    consolidated_filename = "transcripciones_consolidadas.md"
    if mode_key == "consolidated":
        consolidated_filename = st.text_input("Nombre del archivo consolidado:", value="transcripciones_consolidadas.md")

    with st.expander("⚙️ Configuración Avanzada de Retardo (Protección Anti-Bloqueos)", expanded=False):
        min_delay_val = st.number_input("Espera mínima por video (segundos):", min_value=1.0, max_value=30.0, value=7.0, step=0.5)
        max_delay_val = st.number_input("Espera máxima por video (segundos):", min_value=1.0, max_value=60.0, value=12.0, step=0.5)
        
        if max_delay_val < min_delay_val:
            max_delay_val = min_delay_val
            
        # Validación obligatoria: si hay más de 20 videos, requerir mínimo 5s de retardo
        if raw_lines and len(raw_lines) > 20 and min_delay_val < 5.0:
            st.warning("⚠️ Para listas de más de 20 videos, el intervalo mínimo se ajusta a 5.0s por protección.")
            min_delay_val = 5.0

        est = estimate_processing_time(len(raw_lines) if raw_lines else 0, min_delay_val, max_delay_val, batch_size=20, batch_pause=180.0)
        st.write(f"⏱️ **Tiempo estimado total**: `{est['formatted']}` (incluye {est['batch_pauses_count']} pausa(s) de 3 min por lote).")

st.divider()

# Botones de control de procesamiento
b_col1, b_col2, b_col3 = st.columns(3)

start_clicked = b_col1.button("🚀 Iniciar Extracción Segura", use_container_width=True, type="primary")
resume_triggered = st.session_state.get('start_resume', False)

if start_clicked or resume_triggered:
    st.session_state['start_resume'] = False
    
    # 1. Cargar o inicializar checkpoint
    ckpt = load_checkpoint()
    if not ckpt or start_clicked:
        if not raw_lines:
            st.error("⚠️ Por favor, ingresa al menos una URL o ID de YouTube.")
            st.stop()
        ckpt = init_checkpoint(raw_lines, output_directory.strip(), mode_key, min_delay_val, max_delay_val)
        
    items = ckpt['items']
    pending_items = [i for i in items if i.get('status') == 'pendiente']
    
    if not pending_items:
        st.success("🎉 ¡Todos los videos de la lista ya han sido procesados anteriormente!")
        st.stop()
        
    # 2. PREFLIGHT CHECK (probar las primeras 3 URLs antes de iniciar el lote grande)
    st.info(f"🔍 **Preflight Check**: Probando conectividad inicial en los primeros {min(3, len(pending_items))} ítems pendientes...")
    preflight_blocked = False
    
    for pf_item in pending_items[:3]:
        v_id = pf_item.get('video_id')
        if not v_id:
            continue
        res_pf = process_single_video(pf_item['input'])
        if res_pf.get('is_circuit_breaker'):
            preflight_blocked = True
            break
            
    if preflight_blocked:
        st.error("🛑 **PREFLIGHT FALLIDO**: YouTube ha bloqueado temporalmente la IP. No se iniciará el lote completo por seguridad. Intenta nuevamente más tarde.")
        ckpt['interruption_reason'] = "Bloqueo de IP detectado en Preflight Check."
        save_checkpoint(ckpt)
        st.stop()
        
    st.success("✅ **Preflight Check completado con éxito**. Iniciando procesamiento secuencial...")
    
    # 3. Procesamiento Secuencial con Barra de Progreso
    progress_bar = st.progress(0.0)
    status_box = st.status("Procesando videos en modo seguro...", expanded=True)
    log_container = status_box.container()
    
    total_count = len(items)
    completed_batch_counter = sum(1 for i in items if i.get('status') == 'completado')
    
    circuit_breaker_hit = False
    processed_results = []
    
    for idx, item in enumerate(items):
        if item.get('status') != 'pendiente':
            if item.get('status') == 'completado':
                processed_results.append({
                    'success': True,
                    'video_id': item['video_id'],
                    'title': item.get('title') or f"Video_{item['video_id']}",
                    'channel': item.get('channel', 'Desconocido'),
                    'url': f"https://www.youtube.com/watch?v={item['video_id']}",
                    'transcript': "Cargado desde checkpoint previo"
                })
            continue
            
        v_id = item.get('video_id')
        log_container.write(f"⏳ **[{idx+1}/{total_count}]** Procesando: `{item['input']}`")
        
        # Procesar de forma estrictamente secuencial
        res = process_single_video(item['input'])
        
        if res.get('is_circuit_breaker'):
            circuit_breaker_hit = True
            item['status'] = 'error'
            item['error'] = res['error']
            ckpt['last_processed_index'] = idx
            ckpt['interruption_reason'] = "CIRCUIT BREAKER: Bloqueo temporal de IP por YouTube (RequestBlocked / IpBlocked)."
            save_checkpoint(ckpt)
            
            log_container.write(f"🛑 **CIRCUIT BREAKER ACTIVADO**: {res['error']}")
            break
            
        if res['success']:
            item['status'] = 'completado'
            item['title'] = res['title']
            item['channel'] = res['channel']
            item['language'] = res['language']
            item['error'] = None
            processed_results.append(res)
            completed_batch_counter += 1
            log_container.write(f"✅ **Éxito**: {res['title']} (`{res['video_id']}`)")
        else:
            item['status'] = res.get('status', 'error')
            item['error'] = res['error']
            log_container.write(f"⚠️ **Omitido (`{item['status']}`)**: {res['error']}")
            
        ckpt['last_processed_index'] = idx
        ckpt['updated_at'] = time.ctime()
        save_checkpoint(ckpt)
        
        # Actualizar progreso
        progress_bar.progress((idx + 1) / total_count)
        
        # Comprobar pausa de lote de 180 segundos cada 20 videos completados
        if completed_batch_counter > 0 and completed_batch_counter % 20 == 0 and (idx + 1) < total_count:
            log_container.write("⏸️ **Pausa Preventiva de Lote**: Esperando 180 segundos para proteger la IP...")
            for remaining in range(180, 0, -1):
                if remaining % 30 == 0 or remaining <= 5:
                    log_container.write(f"⏳ Reanudando en {remaining} segundos...")
                time.sleep(1.0)
        else:
            # Espera aleatoria configurable (7-12s por defecto)
            delay = random.uniform(min_delay_val, max_delay_val)
            time.sleep(delay)

    status_box.update(label="Procesamiento finalizado o interrumpido.", state="complete", expanded=False)
    
    # Manejo si saltó el Circuit Breaker
    if circuit_breaker_hit:
        st.markdown("""
        <div class="circuit-banner">
            🛑 <b>CIRCUIT BREAKER ACTIVADO</b>: YouTube bloqueó temporalmente las solicitudes desde tu dirección IP.
            <br>Se ha detenido el procesamiento de los videos restantes y se ha guardado el estado exacto en <code>runtime/checkpoint.json</code>.
            <br><b>Recomendación</b>: Aguarda unos minutos antes de hacer clic en <b>Reanudar Sesión Guardada</b>.
        </div>
        """, unsafe_allow_html=True)
    else:
        # Guardar archivos Markdown finales
        count_saved, saved_paths = save_results(processed_results, output_directory.strip(), mode_key, consolidated_filename)
        
        st.subheader("📊 Reporte Final de Ejecución")
        succ_cnt = sum(1 for i in ckpt['items'] if i.get('status') == 'completado')
        no_sub_cnt = sum(1 for i in ckpt['items'] if i.get('status') == 'sin_subtitulos')
        err_cnt = sum(1 for i in ckpt['items'] if i.get('status') == 'error')
        
        cm1, cm2, cm3, cm4 = st.columns(4)
        cm1.metric("Total Procesados", len(ckpt['items']))
        cm2.metric("Completados", succ_cnt)
        cm3.metric("Sin Subtítulos", no_sub_cnt)
        cm4.metric("Errores", err_cnt)
        
        if count_saved > 0:
            st.success(f"🎉 Se guardaron **{count_saved}** archivo(s) Markdown en: `{output_directory}`")
            with st.expander("Ver archivos creados", expanded=True):
                for p in saved_paths:
                    st.code(p, language="text")
