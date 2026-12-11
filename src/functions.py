# -*- coding: utf-8 -*-
import numpy as np
import pandas as pd
from src.classes import BonoSoberano

DAYCOUNT = 360.0
DIAS_CUPON_ESTANDAR = 182.0

def validar_consistencia_temporal(fecha_val, fecha_venc):
    if fecha_venc <= fecha_val:
        raise ValueError("Error de Consistencia Temporal: La Fecha de Vencimiento debe ser estrictamente mayor a la Fecha de Valuación.")

def calcular_estructura_temporal(fecha_val, fecha_venc):
    validar_consistencia_temporal(fecha_val, fecha_venc)
    dias_al_vencimiento = (fecha_venc - fecha_val).days
    
    rem = dias_al_vencimiento % DIAS_CUPON_ESTANDAR
    dias_al_primer_cupon = DIAS_CUPON_ESTANDAR if rem == 0 else rem
        
    dias_transcurridos = DIAS_CUPON_ESTANDAR - dias_al_primer_cupon
    t = dias_transcurridos / DIAS_CUPON_ESTANDAR
    n_periodos = int(np.ceil(dias_al_vencimiento / DIAS_CUPON_ESTANDAR))
    
    return dias_al_vencimiento, n_periodos, t, dias_transcurridos

def valuar_cetes(dias_vencer: int, tasa: float, es_descuento: bool, valor_nominal: float = 10.0) -> dict:
    t = dias_vencer / DAYCOUNT
    tasa_dec = tasa / 100.0 if tasa > 1.0 else tasa
    
    if es_descuento:
        precio = valor_nominal * (1.0 - tasa_dec * t)
        tasa_descuento = tasa_dec * 100.0
        tasa_rendimiento = ((valor_nominal / precio) - 1.0) / t * 100.0
    else:
        precio = valor_nominal / (1.0 + tasa_dec * t)
        tasa_rendimiento = tasa_dec * 100.0
        tasa_descuento = (tasa_dec / (1.0 + tasa_dec * t)) * 100.0
        
    return {
        "precio": precio,
        "tasa_descuento": tasa_descuento,
        "tasa_rendimiento": tasa_rendimiento
    }

def simular_stress_testing(ytm, nominal, tasa_cupon, n, t, dias_transcurridos, tipo_ins, dias_cete=28):
    shocks_bps = [-100, -50, -25, -1, 1, 25, 50, 100]
    resultados = []
    
    if tipo_ins == "CETES":
        res_base = valuar_cetes(dias_cete, ytm * 100.0, es_descuento=False, valor_nominal=nominal)
        p_base = res_base["precio"]
    else:
        bono = BonoSoberano(nominal, tasa_cupon, n, t, dias_transcurridos)
        _, p_base, _, _ = bono.valuacion_analitica(ytm)
        
    for shock in shocks_bps:
        ytm_nuevo = max(0.0, ytm + (shock / 10000.0))
        
        if tipo_ins == "CETES":
            res_s = valuar_cetes(dias_cete, ytm_nuevo * 100.0, es_descuento=False, valor_nominal=nominal)
            p_s = res_s["precio"]
        else:
            _, p_s, _, _ = bono.valuacion_analitica(ytm_nuevo)
            
        pnl_monetario = p_s - p_base
        pnl_porcentual = (pnl_monetario / p_base) * 100.0
        
        resultados.append({
            "Shock (bps)": f"{'+' if shock > 0 else ''}{shock} bp",
            "Nueva Tasa (YTM)": f"{ytm_nuevo*100:.4f}%",
            "Precio Revaluado ($)": round(p_s, 4),
            "P&L Monetario ($)": round(pnl_monetario, 4),
            "Variación (%)": round(pnl_porcentual, 4)
        })
    return pd.DataFrame(resultados).set_index("Shock (bps)")