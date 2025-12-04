import os
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re
import time

# Lista de nombres de cooperativas
cooperativas = [
    "29 DE OCTUBRE LTDA",
    "Jep",
    "Cooperativa Andalucia"
    # Agrega más nombres según sea necesario
]

# Encabezados para simular un navegador y evitar bloqueos
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

# Función para buscar el sitio web oficial de la cooperativa
def buscar_sitio_web(nombre):
    query = f"{nombre} sitio oficial"
    url = f"https://html.duckduckgo.com/html/?q={query}"
    try:
        respuesta = requests.get(url, headers=headers)
        soup = BeautifulSoup(respuesta.text, "html.parser")
        links = soup.find_all("a", class_="result__a")
        for link in links:
            href = link.get("href")
            if href and "cooperativa" in href:
                return href
    except Exception as e:
        print(f"Error buscando en DuckDuckGo: {e}")
    return None

# Función para descargar el logotipo
def descargar_logo(nombre, url):
    try:
        respuesta = requests.get(url, headers=headers, timeout=10)
        soup = BeautifulSoup(respuesta.text, "html.parser")
        imagenes = soup.find_all("img")
        for img in imagenes:
            src = img.get("src")
            if src and re.search(r'logo', src, re.IGNORECASE):
                url_imagen = urljoin(url, src)
                carpeta = nombre.replace(" ", "_")
                os.makedirs(carpeta, exist_ok=True)
                ruta_imagen = os.path.join(carpeta, "logo.png")
                img_data = requests.get(url_imagen, headers=headers).content
                with open(ruta_imagen, 'wb') as handler:
                    handler.write(img_data)
                print(f"Logo de {nombre} descargado exitosamente.")
                return
        print(f"No se encontró el logo para {nombre}.")
    except Exception as e:
        print(f"Error al procesar {nombre}: {e}")

# Proceso principal
for cooperativa in cooperativas:
    print(f"Procesando: {cooperativa}")
    sitio_web = buscar_sitio_web(cooperativa)
    if sitio_web:
        descargar_logo(cooperativa, sitio_web)
    else:
        print(f"No se encontró el sitio web para {cooperativa}.")
    time.sleep(2)  # Pausa para evitar ser bloqueado por los servidores
