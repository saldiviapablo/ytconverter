import os
import streamlit as st
from extractor import process_single_video, save_results

# Configuración de página de Streamlit
st.set_page_config(
    page_title="Extractor de Transcripciones de YouTube",
    page_icon="🎬",
    layout="wide"
)

# Estilos CSS personalizados para una interfaz pulida y moderna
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
    .stButton>button {
        background-color: #FF0000;
        color: white;
        font-weight: 600;
        border-radius: 6px;
        padding: 0.5rem 1.5rem;
        border: none;
    }
    .stButton>button:hover {
        background-color: #CC0000;
        color: white;
    }
    .log-box {
        background-color: #0E1117;
        color: #00FF66;
        font-family: monospace;
        padding: 1rem;
        border-radius: 6px;
        height: 200px;
        overflow-y: auto;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">🎬 Extractor de Transcripciones de YouTube a Markdown</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Convierte listas de videos o URLs de YouTube en archivos .md consolidados o individuales.</div>', unsafe_allow_html=True)

st.divider()

col1, col2 = st.columns([3, 2], gap="large")

with col1:
    st.subheader("1. URLs o IDs de YouTube")
    urls_input = st.text_area(
        "Pega las URLs o IDs de los videos (una por línea):",
        height=220,
        placeholder="Ejemplo:\nhttps://www.youtube.com/watch?v=dQw4w9WgXcQ\nhttps://youtu.be/dQw4w9WgXcQ\ndQw4w9WgXcQ",
        help="Puedes ingresar URLs completas, enlaces cortos (youtu.be), Shorts o IDs de 11 caracteres."
    )

with col2:
    st.subheader("2. Configuración de Salida")
    
    # Directorio predeterminado al directorio actual o subcarpeta 'transcripciones'
    default_dir = os.path.abspath(os.path.join(os.getcwd(), "transcripciones"))
    output_directory = st.text_input(
        "Ruta del directorio donde se guardarán los archivos .md:",
        value=default_dir,
        help="Ruta absoluta o relativa en tu equipo."
    )
    
    export_mode_option = st.radio(
        "Modo de generación de archivos .md:",
        options=[
            "Un solo archivo .md consolidado",
            "Archivos .md individuales por video"
        ],
        index=0
    )
    
    mode_key = "consolidated" if export_mode_option == "Un solo archivo .md consolidado" else "individual"
    
    consolidated_filename = "transcripciones_consolidadas.md"
    if mode_key == "consolidated":
        consolidated_filename = st.text_input(
            "Nombre del archivo consolidado:",
            value="transcripciones_consolidadas.md"
        )

st.divider()

# Botón de inicio de procesamiento
if st.button("🚀 Iniciar Extracción", use_container_width=True):
    # Validaciones iniciales
    raw_lines = [line.strip() for line in urls_input.splitlines() if line.strip()]
    
    if not raw_lines:
        st.error("⚠️ Por favor, ingresa al menos una URL o ID de YouTube.")
    elif not output_directory.strip():
        st.error("⚠️ Por favor, especifica una ruta de directorio válida.")
    else:
        st.info(f"📋 Se procesarán **{len(raw_lines)}** ítem(s)...")
        
        # Elementos de UI para progreso y logs
        progress_bar = st.progress(0.0)
        status_box = st.status("Procesando videos...", expanded=True)
        log_container = status_box.container()
        
        results = []
        logs_text = []
        
        total_items = len(raw_lines)
        
        for index, item in enumerate(raw_lines):
            log_container.write(f"⏳ **[{index+1}/{total_items}]** Procesando: `{item}`")
            
            # Ejecutar procesamiento con delay preventivo
            res = process_single_video(item, delay=0.4)
            results.append(res)
            
            if res['success']:
                log_container.write(f"✅ **Éxito**: {res['title']} (`{res['video_id']}`)")
            else:
                log_container.write(f"❌ **Error en `{item}`**: {res['error']}")
                
            # Actualizar barra de progreso
            progress_bar.progress((index + 1) / total_items)
            
        status_box.update(label="Procesamiento de videos finalizado.", state="complete", expanded=False)
        
        # Guardado de resultados
        count_saved, saved_paths = save_results(
            results,
            output_directory.strip(),
            mode_key,
            consolidated_filename
        )
        
        st.divider()
        st.subheader("📊 Reporte Final de Extracción")
        
        successful_count = sum(1 for r in results if r['success'])
        failed_count = total_items - successful_count
        
        col_m1, col_m2, col_m3 = st.columns(3)
        col_m1.metric("Total Solicitados", total_items)
        col_m2.metric("Procesados con Éxito", successful_count)
        col_m3.metric("Fallidos", failed_count)
        
        if count_saved > 0:
            st.success(f"🎉 Se guardaron **{count_saved}** archivo(s) Markdown en: `{output_directory}`")
            with st.expander("Ver archivos creados", expanded=True):
                for p in saved_paths:
                    st.code(p, language="text")
        else:
            st.warning("No se generó ningún archivo Markdown porque ninguna transcripción pudo ser extraída.")
            
        # Detalles de fallas si las hubo
        if failed_count > 0:
            with st.expander("Ver detalle de errores", expanded=True):
                for r in results:
                    if not r['success']:
                        st.error(f"**Item:** `{r['input']}` — **Error:** {r['error']}")
