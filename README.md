# Extractor de Transcripciones de YouTube a Markdown 🎬

Aplicación Web local desarrollada con **Python** y **Streamlit** para extraer y procesar transcripciones (subtítulos) de listas de videos de YouTube y guardarlas en archivos formato Markdown (`.md`).

---

## 🌟 Características

- **Soporte flexible de entradas**: Acepta URLs completas (`youtube.com/watch?v=...`), enlaces cortos (`youtu.be/...`), Shorts, o IDs directos de 11 caracteres.
- **Diferentes modos de exportación**:
  - **Un solo archivo .md consolidado**: Une todas las transcripciones extraídas en un solo documento.
  - **Archivos .md individuales por video**: Crea un archivo `.md` independiente por video, sanitizando el título para el sistema operativo.
- **Prevención de Rate-Limiting**: Pausa preventiva automática (`time.sleep`) entre peticiones para evitar bloqueos por parte of YouTube.
- **Sanitización de Archivos**: Limpieza automática de caracteres prohibidos (`/ \ : * ? " < > |`) en los títulos de los archivos para compatibilidad con Windows y macOS.
- **Barra de Progreso y Logs en Tiempo Real**: Visualización interactiva del avance video a video.
- **Manejo de Errores Tolerante y Detallado**: Diferenciación de errores de red, transcripciones desactivadas y bloqueos externos de YouTube (`RequestBlocked`, `IpBlocked`).

---

## 🚀 Ejecución en Windows

### Inicio Rápido (Recomendado)

1. **Instalar Python en Windows**:
   - Descarga Python 3.10 o superior (preferentemente Python 3.14) desde [python.org](https://www.python.org/downloads/).
   - **MUY IMPORTANTE**: Durante el instalador, marca la casilla **"Add Python to PATH"** antes de presionar Instalar.

2. **Iniciar la Aplicación**:
   - Haz doble clic sobre el archivo **`Iniciar_App_Windows.bat`** en la raíz del proyecto.
   - En la primera ejecución, el script creará automáticamente el entorno virtual local (`.venv`) e instalará las dependencias necesarias.
   - La aplicación web se abrirá automáticamente en tu navegador predeterminado en: `http://localhost:8501`.

3. **Ubicación de Salida**:
   - Las transcripciones generadas se guardan de forma predeterminada en la carpeta `transcripciones/` dentro de la raíz del proyecto.

4. **Cerrar la Aplicación**:
   - Presiona `Ctrl + C` en la ventana de la consola o simplemente cierra la ventana del símbolo del sistema.

### Instalación Manual u Opcional en Windows

Si deseas preparar el entorno virtual antes de iniciar la app, haz doble clic en **`Instalar_Windows.bat`**.

---

## 🚀 Ejecución en macOS

### Opción 1: Lanzador Directo en macOS (Recomendado)
Haz doble clic sobre el archivo **`Iniciar_App.command`** ubicado en la raíz del proyecto para abrir la aplicación automáticamente en tu navegador.

### Opción 2: Ejecución desde la Terminal (macOS / Linux)

1. **Instalar dependencias**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Iniciar la aplicación**:
   ```bash
   streamlit run app.py
   ```

La aplicación estará disponible por defecto en: `http://localhost:8501`

---

## ❓ Solución de Problemas (Windows)

- **"Python no encontrado" / No se reconoce 'py' o 'python'**:
  - Asegúrate de haber instalado Python y haber seleccionado la opción **"Add Python to PATH"**. Si ya lo instalaste, reinicia tu computadora o la ventana de comandos.
- **Error al instalar dependencias**:
  - Verifica tu conexión a Internet. Ejecuta `Instalar_Windows.bat` para ver el detalle del error de instalación.
- **Puerto 8501 ocupado**:
  - Si otra aplicación usa el puerto 8501, Streamlit te preguntará si deseas usar otro puerto (ej. 8502). También puedes ejecutar desde consola: `".venv\Scripts\python.exe" -m streamlit run app.py --server.port 8502`.
- **Antivirus o Firewall bloquea el acceso**:
  - Si aparece una alerta de firewall de Windows al abrir Streamlit, selecciona "Permitir acceso en redes privadas".
- **Transcripciones desactivadas / No subtítulos**:
  - Si el creador del video desactivó manualmente los subtítulos o YouTube no generó transcripción automática, la app indicará que no hay subtítulos disponibles para ese video específico.
- **Bloqueo temporal por parte de YouTube (`RequestBlocked` / `IpBlocked`)**:
  - Si realizas demasiadas peticiones continuas, YouTube puede bloquear temporalmente tu dirección IP. Aguarda unos minutos o cambia de red/conexión antes de reintentar.

---

## 🛠️ Estructura del Proyecto

- `Iniciar_App_Windows.bat`: Script ejecutable de Windows para instalar/verificar e iniciar la app mediante doble clic.
- `Instalar_Windows.bat`: Script instalador opcional para Windows.
- `Iniciar_App.command`: Script ejecutable de macOS para iniciar la app desde Finder.
- `app.py`: Interfaz de usuario interactiva desarrollada en Streamlit.
- `transcript_extractor.py`: Lógica de extracción de transcripciones con API moderna, metadatos, sanitización y exportación.
- `requirements.txt`: Dependencias con versiones probadas (`streamlit`, `youtube-transcript-api`, `yt-dlp`).
