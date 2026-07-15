#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys

def agregarpath(libreria):
    # Construir la ruta completa del archivo o directorio 'libreria'
    ruta_libreria = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), libreria)
 
    # Validación 1: Verificar si la ruta existe
    if not os.path.exists(ruta_libreria):
        print(f"Error: La ruta {ruta_libreria} no existe.")
        return
 
    # Validación 2: Si es un archivo .zip, añadirlo correctamente
    if ruta_libreria.endswith('.zip'):
        # Asegurarse de que es un archivo .zip
        if os.path.isfile(ruta_libreria):
            sys.path.insert(0, ruta_libreria)
            print(f"El archivo .zip {ruta_libreria} ha sido agregado a sys.path.")
        else:
            print(f"Error: {ruta_libreria} no es un archivo válido.")
        return
 
    # Validación 3: Si es un directorio, verificar que sea un directorio válido
    if os.path.isdir(ruta_libreria):
        sys.path.insert(0, ruta_libreria)
        print(f"La ruta {ruta_libreria} ha sido agregada a sys.path.")
        return
 
    # Si no es un archivo .zip ni un directorio, mostrar error
    print(f"Error: La ruta {ruta_libreria} no es un directorio válido ni un archivo .zip.")

# Añadir la referencia el directorio de librerias
agregarpath('Library')
import os
import json
import glob
from base64 import b64encode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from datetime import datetime
from base64 import b64decode
import configparser
import duckdb

# ------------------------------- | LOAD DOTENV | -------------------------------

from dotenv import load_dotenv
BASE_DIRS = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
dotenv_path = os.path.join(BASE_DIRS, ".envPublication")

print("Buscando .env en:", dotenv_path)
print("Existe:", os.path.exists(dotenv_path))

load_dotenv(dotenv_path)
# ======================
# CONFIGURACIÓN GENERAL
# ======================

ICM_TOKEN = b64decode(os.getenv("API_KEY")).decode("utf-8")
ICM_MODEL = b64decode(os.getenv("model")).decode("utf-8")

BASE_ROOT = "https://api.cloud.varicent.com"
API_BASE  = f"{BASE_ROOT}/api/v1"
MAIL_URL  = f"{API_BASE}/admin/tsapi/sendMail"

HEADERSMAIL = {
    "Authorization": f"Bearer {ICM_TOKEN}",
    "Model": ICM_MODEL,
    "Content-Type": "application/json; charset=utf-8",
    "Connection": "close",
}

# ======================
# FUNCIONES CORE
# ======================
def load_mail_config_ini(path_file):
    """Lee el archivo config.ini y devuelve la sección [EMAIL]."""
    config = configparser.ConfigParser()
    
    if not os.path.exists(path_file):
        print(f"[✘] Error: No se encontró el archivo de configuración en '{path_file}'.")
        return {}

    try:
        config.read(path_file, encoding='utf-8')
        
        if 'EMAIL' in config:
            return config['EMAIL']
        else:
            print("[✘] Error: No se encontró la sección [EMAIL] en el archivo .ini.")
            return {}
    except Exception as e:
        print(f"[✘] Error al leer el archivo config.ini: {e}")
        return {}
    
def split_emails(s: str):
    return [x.strip() for x in s.replace(";", ",").split(",") if x.strip()] if s else []

def http_post_jsonmail(url: str, payload: dict, timeout: int = 300) -> dict:
    """Ejecuta la petición POST a la API de Varicent."""
    data = json.dumps(payload).encode("utf-8")
    req = Request(url, data=data, headers=HEADERSMAIL, method="POST")
    try:
        with urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return json.loads(raw.decode("utf-8") if raw else "{}")
    except HTTPError as e:
        return {"error": f"HTTP {e.code}", "details": e.read().decode("utf-8", errors="ignore")}
    except URLError as e:
        return {"error": "URLError", "details": str(e)}
    except Exception as e:
        return {"error": "Exception", "details": str(e)}

def send_mail(subject: str, body_html: str, to_list: list, cc_list: list = None, attachments: list = None) -> dict:
    """Prepara el payload del correo y llama a la función HTTP."""
    payload = {
        "subject": subject,
        "body": body_html,
        "to": to_list or [],
        "cc": cc_list or [],
        "useHtml": True,
        "attachments": attachments or []
    }
    return http_post_jsonmail(MAIL_URL, payload)



# ======================
# PROCESO DE EJECUCIÓN
# ======================
def get_latest_attachment(file_pattern):
    #publication_dir = os.path.join("root", "Publication")
    publication_dir =r"C:\Users\lpatricio\Documents\Proyectospython\sendReportIncentivesPremiaTransacciones"
    
    # Usamos el patrón que viene del .ini
    search_pattern = os.path.join(publication_dir, file_pattern)
    
    found_files = glob.glob(search_pattern)
    
    if not found_files:
        print(f"[✘] Error: No hay archivos que coincidan con la busqueda '{file_pattern}'.")
        return None, None

    latest_file = max(found_files, key=os.path.getmtime)
    file_name = os.path.basename(latest_file)
    
    print(f"[i] Último archivo detectado: {file_name}")

    with open(latest_file, "rb") as f:
        file_bytes = f.read()
        
    return file_name, file_bytes, latest_file

# ======================
# METODO CONSULTA INFO DUCKDB
# ======================

def consultar(con, sql_query):
    return con.execute(sql_query)


def generar_tabla_html(df, titulo):
    
    encabezados = "".join(
        f"<th style='font-weight: bold; border: 1px solid #000;padding: 2px 7px;white-space: nowrap; vertical-align: bottom;'>{col}</th>"
        for col in df.columns
    )

    filas = ""

    for _, row in df.iterrows():
        filas += "<tr>"

        for valor in row:
            filas += f"<td style='border: 1px solid #000;padding: 2px 7px;;white-space: nowrap; vertical-align: bottom;'>{valor}</td>"

        filas += "</tr>"

    return f"""
    <table style=' border-collapse: collapse;margin: 0 0 18px 0;'>
        <thead>
            <tr>
                <th style='background: #83CAEB;text-align: center;font-weight: bold; border: 1px solid #000;padding: 2px 7px;white-space: nowrap; vertical-align: middle;' colspan="{len(df.columns)}">
                    {titulo}
                </th>
            </tr>
            <tr>
                {encabezados}
            </tr>
        </thead>

        <tbody>
            {filas}
        </tbody>
    </table>
    """

# ======================
# PROCESO DE EJECUCIÓN
# ======================
def proceso_enviar_correo():
    print("[i] Iniciando proceso de envío de correo...")


    #path_ini = os.path.join("root", "Script", "sendReportIncentives", "config_premiatransacciones.ini")
    path_ini =r"C:\Users\lpatricio\Documents\Proyectospython\sendReportIncentivesPremiaTransacciones\config_premiatransacciones.ini"

    cfg = load_mail_config_ini(path_ini)
    
    patron_busqueda = cfg.get("FilePattern")
    file_name, file_bytes, file_route = get_latest_attachment(patron_busqueda)
    
    con = duckdb.connect()


    if not file_name:
        print("[✘] Proceso cancelado: No hay archivo adjunto para enviar.")
        return

    
    if not cfg:
        print("[✘] Proceso cancelado: Faltan parámetros de configuración.")
        return

    con.execute(f"""
    CREATE OR REPLACE VIEW datos AS
    SELECT *
    FROM read_xlsx('{file_route}')
    """)

    registros_xlsx = consultar(con,"SELECT COUNT(*) as Registros FROM datos").fetchone()[0]
    contenido = ""

    if registros_xlsx > 0:
        html_resumen_total = generar_tabla_html(
            consultar(con,"""
        SELECT
            'Transacciones Premia' as Descripcion,
            Periodo,
            TipoTransaccionID,
            COUNT(*) AS Registros,
        '$' || format('{:,.2f}', SUM(MontoIncentivo)) AS Total,
        format('{:,.0f}', SUM(UnidadesAfiliadas)) AS UnidadesAfiliadas        
        FROM datos
        GROUP BY Descripcion,Periodo,TipoTransaccionID
        """).df(),
            "RESUMEN TOTAL"
        )

        html_resumen_plaza = generar_tabla_html(
            consultar(con,"""
        SELECT
            PlazaID,
            COUNT(*) AS Registros,
        '$' || format('{:,.2f}', SUM(MontoIncentivo)) AS Total,
        format('{:,.0f}', SUM(UnidadesAfiliadas)) AS UnidadesAfiliadas        
        FROM datos
        GROUP BY PlazaID
        """).df(),
            "RESUMEN POR PLAZA"
        )

        contenido = f"""
                {html_resumen_total}
                <br><br>
                <table role="presentation" cellspacing="0" cellpadding="0" border="0"><tr valign="top"><td style="padding-right:28px;">
                {html_resumen_plaza} </td></tr>    </table>               
            """
    else: 
        contenido = f"""
                    <p style="color:#FF0000; font-weight:bold;">
                        ⚠️ Alerta: Se ha generado un archivo vacío, favor de revisar la información directamente en ICM. ⚠️
                    </p>

                    <p style="color:#FF0000; font-weight:bold;">
                        🆘 Para mayor apoyo, contacta al equipo de soporte:
                        <a href="mailto:soporteicm@oxxo.com" style="color:#FF0000; font-weight:bold;">
                            soporteicm@oxxo.com
                        </a>. 🆘
                    </p>
             """
        
    to_list = split_emails(cfg.get("ToEmail", ""))
    cc_list = split_emails(cfg.get("CC", ""))
    footer  = cfg.get("Footer", "")

    if not to_list:
        print("[✘] Error: No hay destinatarios ('ToEmail') configurados en el INI.")
        return

    incentive_name = cfg.get("IncentiveName", "Incentivo General")
    subject_base     = cfg.get("Subject", "Reporte Automático: @INCENTIVO")
    body_base        = cfg.get("Body", "")

    subject = subject_base.replace("@INCENTIVO", incentive_name)
    body_content = body_base.replace("@INCENTIVO", incentive_name).replace("@ARCHIVO", file_name).replace("@CONTENIDO",contenido)
    body_html = f"{body_content}{footer}"

    attachments = [{
        "fileName": file_name,
        "content": b64encode(file_bytes).decode("utf-8")
    }]

    print(f"[i] Enviando correo a {to_list} con el archivo '{file_name}'...")
    
    res = send_mail(subject, body_html, to_list, cc_list, attachments=attachments)

    if "error" in res:
        print(f"[✘] Error al enviar el correo: {res}")
    else:
        print("[✔] Correo con adjunto enviado correctamente.")

if __name__ == "__main__":
    proceso_enviar_correo()