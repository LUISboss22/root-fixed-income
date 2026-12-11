# -*- coding: utf-8 -*-
import requests

def obtener_datos_banxico(api_key: str, serie_id: str, fecha_str: str):
    """
    Extrae series económicas o financieras de la API de Banxico de forma segura.
    UDI: SP68257 | Fondeo: SF61395 | Curva de Rendimientos (ej. 10Y): VV43126
    """
    if not api_key:
        if serie_id == "SP68257":
            return 8.25, "Modo de simulación (Sin API Key)"
        return 0.105, "Modo de simulación (Sin API Key)"
        
    headers = {"Bmx-Token": api_key}
    url = f"https://www.banxico.org.mx/SieAPIRest/service/v1/series/{serie_id}/datos/{fecha_str}/{fecha_str}"
    
    try:
        r = requests.get(url, headers=headers, timeout=12)
        if r.status_code != 200:
            fallback = 8.25 if serie_id == "SP68257" else 0.105
            return fallback, f"Error HTTP {r.status_code}. Usando valor de simulación."
        j = r.json()
        dato = j["bmx"]["series"][0]["datos"][0]["dato"]
        valor = float(dato)
        
        # Data Quality - Validar que las tasas de interés sean strictly >= 0%
        if ("SF" in serie_id or "VV" in serie_id) and valor < 0:
            return 0.0, "Dato fuera de límites (tasa negativa). Forzado a 0.0."
            
        return valor, None
    except Exception as e:
        fallback = 8.25 if serie_id == "SP68257" else 0.105
        return fallback, f"Error de comunicación/mapeo. Usando valor simulado. ({str(e)})"