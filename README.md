# Extractor de Transcripciones de YouTube a Markdown 🎬

Aplicación Web local desarrollada con **Python** y **Streamlit** para extraer y procesar transcripciones (subtítulos) de listas de videos de YouTube y guardarlas en archivos formato Markdown (`.md`).

## 🌟 Características

- **Soporte flexible de entradas**: Acepta URLs completas (`youtube.com/watch?v=...`), enlaces cortos (`youtu.be/...`), Shorts, o IDs directos de 11 caracteres.
- **Diferentes modos de exportación**:
  - **Un solo archivo .md consolidado**: Une todas las transcripciones extraídas en un solo documento.
  - **Archivos .md individuales por video**: Crea un archivo `.md` independiente por video, sanitizando el título para el sistema operativo.
- **Prevención de Rate-Limiting**: Pausa preventiva automática (`time.sleep`) entre peticiones para evitar bloqueos por parte de YouTube.
- **Sanitización de Archivos**: Limpieza automática de caracteres prohibidos (`/ \ : * ? " < > |`) en los títulos de los archivos.
- **Barra de Progreso y Logs en Tiempo Real**: Visualización interactiva del avance video a video.
- **Manejo de Errores Tolerante**: Si un video falla o carece de subtítulos, la aplicación continúa con los siguientes y presenta un **Reporte Final** detallado.

---

## 🚀 Instalación y Ejecución

### Opción 1: Lanzador Directo en macOS (Recomendado)
Haz doble clic sobre el archivo **`Iniciar_App.command`** ubicado en la raíz del proyecto para abrir la aplicación automáticamente en tu navegador.

### Opción 2: Ejecución desde la Terminal

1. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Iniciar la aplicación**:
   ```bash
   streamlit run app.py
   ```
   o ejecutando el script lanzador:
   ```bash
   ./Iniciar_App.command
   ```

La aplicación estará disponible por defecto en: `http://localhost:8501`

---

## 🛠️ Estructura del Proyecto

- `Iniciar_App.command`: Script ejecutable de macOS para iniciar la app con doble clic desde Finder.
- `app.py`: Interfaz de usuario interactiva desarrollada en Streamlit.
- `extractor.py`: Lógica de extracción de transcripciones, obtención de metadatos, sanitización de títulos, formato Markdown y guardado de archivos.
- `requirements.txt`: Dependencias del proyecto (`streamlit`, `youtube-transcript-api`, `yt-dlp`).
