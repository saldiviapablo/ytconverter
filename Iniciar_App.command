#!/usr/bin/env bash

# Cambiar al directorio donde se encuentra este script .command
cd "$(dirname "$0")" || exit 1

echo "=================================================="
echo "🚀 Iniciando Extractor de Transcripciones de YouTube"
echo "=================================================="
echo ""

# Exportar rutas comunes en macOS para asegurar la detección de Python/Streamlit al abrir desde Finder
export PATH="/usr/local/bin:/opt/homebrew/bin:$HOME/.local/bin:$PATH"

# Ejecutar la aplicación Streamlit
python3 -m streamlit run app.py
