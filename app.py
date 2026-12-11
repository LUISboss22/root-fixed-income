# -*- coding: utf-8 -*-
from datetime import date, datetime, timedelta
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.interpolate import CubicSpline, interp1d
from scipy.optimize import brentq
import streamlit as st

# ==========================================================
# CONFIGURACIÓN GENERAL & CONSTANTES
# ==========================================================
st.set_page_config(
    page_title="Dashboard de Renta Fija — Curva Cero & Portafolio",
    page_icon="🇲🇽",
    layout="wide",
)
st.title("🇲🇽 Dashboard de Renta Fija — CETES & Bonos M")
st.caption(
    "Construcción de curva cupón cero (bootstrapping + interpolación), "
    "precios limpios/sucios, YTM, Duración, Convexidad, DV01 y estrés de portafolio."
)
st.markdown("---")

DAYCOUNT = 360.0  # Convención estándar de tasas/cupones en mercado mexicano
DIAS_CUPON_MBONO = 182  # Pago semestral estándar en Bonos M


# ==========================================================
# MÓDULO 1. INSUMOS DE MERCADO (CETES & BONOS M)
# ==========================================================
def get_insumos_cetes_default() -> pd.DataFrame:
    """Insumos base de CETES (referencia 24/11/2026, nominal 10 MXN)."""
    return pd.DataFrame(
        [
            {
                "fecha_valuacion": "2026-11-24",
                "instrumento": "CETE",
                "id_instrumento": "CETES_28D",
                "fecha_vencimiento": "2026-12-17",
                "dias_x_vencer": 23,
                "tasa_rendimiento_pct": 6.250000,
                "precio_limpio": 9.960240,
                "precio_sucio": 9.960240,
                "nominal": 10.0,
                "num_titulos": 5000,
            },
            {
                "fecha_valuacion": "2026-11-24",
                "instrumento": "CETE",
                "id_instrumento": "CETES_91D",
                "fecha_vencimiento": "2027-02-18",
                "dias_x_vencer": 86,
                "tasa_rendimiento_pct": 6.502700,
                "precio_limpio": 9.847050,
                "precio_sucio": 9.847050,
                "nominal": 10.0,
                "num_titulos": 4000,
            },
            {
                "fecha_valuacion": "2026-11-24",
                "instrumento": "CETE",
                "id_instrumento": "CETES_182D",
                "fecha_vencimiento": "2027-05-13",
                "dias_x_vencer": 170,
                "tasa_rendimiento_pct": 6.650000,
                "precio_limpio": 9.695500,
                "precio_sucio": 9.695500,
                "nominal": 10.0,
                "num_titulos": 3000,
            },
            {
                "fecha_valuacion": "2026-11-24",
                "instrumento": "CETE",
                "id_instrumento": "CETES_364D",
                "fecha_vencimiento": "2027-11-11",
                "dias_x_vencer": 352,
                "tasa_rendimiento_pct": 6.879900,
                "precio_limpio": 9.369600,
                "precio_sucio": 9.369600,
                "nominal": 10.0,
                "num_titulos": 2500,
            },
            {
                "fecha_valuacion": "2026-11-24",
                "instrumento": "CETE",
                "id_instrumento": "CETES_2A",
                "fecha_vencimiento": "2028-09-28",
                "dias_x_vencer": 674,
                "tasa_rendimiento_pct": 7.750000,
                "precio_limpio": 8.732850,
                "precio_sucio": 8.732850,
                "nominal": 10.0,
                "num_titulos": 2000,
            },
        ]
    )


def get_insumos_mbonos_default() -> pd.DataFrame:
    """Insumos base de Bonos M (referencia 25/11/2026, nominal 100 MXN)."""
    return pd.DataFrame(
        [
            {
                "fecha_valuacion": "2026-11-25",
                "instrumento": "BONO_M",
                "id_instrumento": "M_280230",
                "fecha_vencimiento": "2030-02-28",
                "dias_x_vencer": 1191,
                "tasa_cupon_pct": 8.50,
                "frec_pagos": 2,
                "precio_limpio": 101.329263,
                "precio_sucio": 103.288985,
                "nominal": 100.0,
                "num_titulos": 1000,
            },
            {
                "fecha_valuacion": "2026-11-25",
                "instrumento": "BONO_M",
                "id_instrumento": "M_150432",
                "fecha_vencimiento": "2032-04-15",
                "dias_x_vencer": 1968,
                "tasa_cupon_pct": 8.00,
                "frec_pagos": 2,
                "precio_limpio": 97.329283,
                "precio_sucio": 98.084839,
                "nominal": 100.0,
                "num_titulos": 1200,
            },
            {
                "fecha_valuacion": "2026-11-25",
                "instrumento": "BONO_M",
                "id_instrumento": "M_210236",
                "fecha_vencimiento": "2036-02-21",
                "dias_x_vencer": 3375,
                "tasa_cupon_pct": 8.00,
                "frec_pagos": 2,
                "precio_limpio": 92.253786,
                "precio_sucio": 94.098230,
                "nominal": 100.0,
                "num_titulos": 800,
            },
            {
                "fecha_valuacion": "2026-11-25",
                "instrumento": "BONO_M",
                "id_instrumento": "M_131142",
                "fecha_vencimiento": "2042-11-13",
                "dias_x_vencer": 5832,
                "tasa_cupon_pct": 7.75,
                "frec_pagos": 2,
                "precio_limpio": 83.731273,
                "precio_sucio": 87.477106,
                "nominal": 100.0,
                "num_titulos": 600,
            },
            {
                "fecha_valuacion": "2026-11-25",
                "instrumento": "BONO_M",
                "id_instrumento": "M_290455",
                "fecha_vencimiento": "2055-04-29",
                "dias_x_vencer": 10382,
                "tasa_cupon_pct": 8.00,
                "frec_pagos": 2,
                "precio_limpio": 81.828118,
                "precio_sucio": 85.694785,
                "nominal": 100.0,
                "num_titulos": 500,
            },
        ]
    )


# ==========================================================
# MÓDULO 2. ESTRUCTURA TEMPORAL Y GENERACIÓN DE FLUJOS
# ==========================================================
def _setup_periodos_bono(dias_vencer: int, dias_cupon: int = DIAS_CUPON_MBONO):
    """Calcula períodos restantes, días transcurridos y tiempos en unidades de cupón."""
    dias_vencer = max(1, int(dias_vencer))
    periodos_restantes = int(np.ceil(dias_vencer / dias_cupon))
    residuo = dias_vencer % dias_cupon

    if residuo == 0:
        fraccion_primer_cupon = 1.0
        dias_transcurridos = 0
    else:
        fraccion_primer_cupon = residuo / dias_cupon
        dias_transcurridos = dias_cupon - residuo

    tiempos_cupon = np.array(
        [fraccion_primer_cupon + i for i in range(periodos_restantes)], dtype=float
    )
    dias_flujos = tiempos_cupon * dias_cupon
    return periodos_restantes, dias_transcurridos, tiempos_cupon, dias_flujos


def generar_flujos_bono(
    valor_nominal: float, tasa_cupon: float, dias_cupon: int, periodos: int
) -> np.ndarray:
    """Genera el vector de flujos de efectivo (cupones + principal al vencimiento)."""
    pago_cupon = valor_nominal * (tasa_cupon / 100.0) * (dias_cupon / DAYCOUNT)
    flujos = np.full(periodos, pago_cupon, dtype=float)
    flujos[-1] += valor_nominal
    return flujos


# ==========================================================
# MÓDULO 3. PRICING ENGINE (CETES Y BONOS M)
# ==========================================================
def valuar_cetes(
    dias_vencer: int,
    tasa: float,
    es_descuento: bool = False,
    valor_nominal: float = 10.0,
) -> dict:
    """Valúa un CETE a partir de tasa de rendimiento o descuento."""
    t = max(dias_vencer, 1) / DAYCOUNT
    tasa_dec = tasa / 100.0

    if es_descuento:
        precio = valor_nominal * (1.0 - tasa_dec * t)
        tasa_descuento = tasa
        tasa_rendimiento = (((valor_nominal / precio) - 1.0) / t) * 100.0
    else:
        precio = valor_nominal / (1.0 + tasa_dec * t)
        tasa_rendimiento = tasa
        tasa_descuento = ((tasa_dec / (1.0 + tasa_dec * t))) * 100.0

    return {
        "precio_limpio": float(precio),
        "precio_sucio": float(precio),
        "interes_devengado": 0.0,
        "tasa_descuento": float(tasa_descuento),
        "tasa_rendimiento": float(tasa_rendimiento),
    }


def valuar_mbono_desde_yield(
    valor_nominal: float,
    tasa_cupon: float,
    ytm: float,
    dias_vencer: int,
    dias_cupon: int = DIAS_CUPON_MBONO,
) -> dict:
    """Valúa un Bono M dado su YTM anualizado (base 360)."""
    periodos, dias_transcurridos, tiempos, dias_flujos = _setup_periodos_bono(
        dias_vencer, dias_cupon
    )
    flujos = generar_flujos_bono(valor_nominal, tasa_cupon, dias_cupon, periodos)

    y_periodo = (ytm / 100.0) * (dias_cupon / DAYCOUNT)
    descuento = 1.0 / ((1.0 + y_periodo) ** tiempos)
    valores_presentes = flujos * descuento

    precio_sucio = float(np.sum(valores_presentes))
    interes_devengado = float(
        valor_nominal * (tasa_cupon / 100.0) * (dias_transcurridos / DAYCOUNT)
    )
    precio_limpio = precio_sucio - interes_devengado

    return {
        "precio_limpio": precio_limpio,
        "precio_sucio": precio_sucio,
        "interes_devengado": interes_devengado,
        "tiempos": tiempos,
        "dias_flujos": dias_flujos,
        "flujos": flujos,
        "valores_presentes": valores_presentes,
        "y_periodo": y_periodo,
    }


def solve_ytm_from_dirty_price(
    valor_nominal: float,
    tasa_cupon: float,
    precio_sucio_objetivo: float,
    dias_vencer: int,
    dias_cupon: int = DIAS_CUPON_MBONO,
) -> float:
    """Resuelve la YTM (%) que iguala el valor presente de los flujos al precio sucio."""
    def objective(y):
        res = valuar_mbono_desde_yield(
            valor_nominal, tasa_cupon, y, dias_vencer, dias_cupon
        )
        return res["precio_sucio"] - precio_sucio_objetivo

    try:
        return float(brentq(objective, 0.01, 60.0, maxiter=200))
    except Exception:
        lo, hi = 0.01, 60.0
        for _ in range(100):
            mid = 0.5 * (lo + hi)
            if objective(mid) > 0:
                lo = mid
            else:
                hi = mid
        return float(0.5 * (lo + hi))


# ==========================================================
# MÓDULO 4. CURVA CUPÓN CERO (BOOTSTRAPPING + INTERPOLACIÓN)
# ==========================================================
def _interpolar_tasas_cero(
    dias_nodos: np.ndarray, tasas_nodos_pct: np.ndarray, metodo: str
):
    """Devuelve una función que interpola/extrapola la tasa cero (%) para un arreglo de días."""
    orden = np.argsort(dias_nodos)
    d_ord = dias_nodos[orden].astype(float)
    r_ord = tasas_nodos_pct[orden].astype(float)

    # Eliminar duplicados exactos de plazo conservando el primero
    d_uniq, idx_uniq = np.unique(d_ord, return_index=True)
    r_uniq = r_ord[idx_uniq]

    def eval_curva(dias_eval):
        arr = np.atleast_1d(np.asarray(dias_eval, dtype=float))
        if len(d_uniq) == 1:
            out = np.full_like(arr, r_uniq[0], dtype=float)
            return out[0] if np.ndim(dias_eval) == 0 else out

        if metodo == "Cúbica (Spline)" and len(d_uniq) >= 3:
            cs = CubicSpline(d_uniq, r_uniq, bc_type="natural")
            val = cs(arr)
            # Extrapolación plana en extremos para evitar oscilaciones
            val = np.where(arr < d_uniq[0], r_uniq[0], val)
            val = np.where(arr > d_uniq[-1], r_uniq[-1], val)
        elif metodo == "Log-Linear (Factor Descuento)":
            # Interpolación lineal sobre log(DF) implícito de cada nodo
            t_nodos = d_uniq / DAYCOUNT
            df_nodos = 1.0 / (1.0 + (r_uniq / 100.0) * t_nodos)
            log_df_nodos = np.log(np.clip(df_nodos, 1e-8, 1.0))
            f_log = interp1d(
                d_uniq,
                log_df_nodos,
                kind="linear",
                bounds_error=False,
                fill_value=(log_df_nodos[0], log_df_nodos[-1]),
            )
            t_arr = np.maximum(arr, 1.0) / DAYCOUNT
            df_interp = np.exp(f_log(arr))
            val = ((1.0 / df_interp) - 1.0) / t_arr * 100.0
        else:
            # Interpolación Lineal estándar sobre tasas cero
            f_lin = interp1d(
                d_uniq,
                r_uniq,
                kind="linear",
                bounds_error=False,
                fill_value=(r_uniq[0], r_uniq[-1]),
            )
            val = f_lin(arr)

        return float(val[0]) if np.ndim(dias_eval) == 0 else val

    return eval_curva


def construir_curva_cero_bootstrap(
    df_cetes: pd.DataFrame, df_mbonos: pd.DataFrame, metodo_interp: str = "Lineal"
):
    """
    Construye la curva cupón cero combinando CETES (nodos cortos/medios)
    y Bonos M (nodos de mayor plazo) mediante bootstrapping secuencial.
    """
    nodos_dias = []
    nodos_tasas_cero = []
    nodos_fuente = []
    nodos_id = []

    # 1. Nodos directos de CETES (instrumentos cupón cero)
    cetes_sorted = df_cetes.sort_values("dias_x_vencer").copy()
    for _, row in cetes_sorted.iterrows():
        dias = int(row["dias_x_vencer"])
        t = dias / DAYCOUNT
        precio_sucio = float(row["precio_sucio"])
        nominal = float(row["nominal"])
        # Tasa cero anualizada simple (ACT/360) consistente con descuento de CETES
        tasa_cero_pct = (((nominal / precio_sucio) - 1.0) / t) * 100.0
        nodos_dias.append(dias)
        nodos_tasas_cero.append(tasa_cero_pct)
        nodos_fuente.append("CETE (Directo)")
        nodos_id.append(row["id_instrumento"])

    # 2. Bootstrapping secuencial con Bonos M
    bonos_sorted = df_mbonos.sort_values("dias_x_vencer").copy()
    for _, row in bonos_sorted.iterrows():
        dias_mat = int(row["dias_x_vencer"])
        cupon_pct = float(row["tasa_cupon_pct"])
        precio_sucio_obs = float(row["precio_sucio"])
        nominal = float(row["nominal"])
        frec_pagos = int(row.get("frec_pagos", 2))
        dias_cupon = int(round(364 / frec_pagos)) if frec_pagos == 2 else 365

        periodos, _, _, dias_flujos = _setup_periodos_bono(dias_mat, dias_cupon)
        flujos = generar_flujos_bono(nominal, cupon_pct, dias_cupon, periodos)

        # Descontar flujos intermedios (anteriores al vencimiento del bono) usando curva actual
        fn_curva_actual = _interpolar_tasas_cero(
            np.array(nodos_dias), np.array(nodos_tasas_cero), metodo_interp
        )

        vp_intermedios = 0.0
        if len(flujos) > 1:
            d_inter = dias_flujos[:-1]
            f_inter = flujos[:-1]
            r_inter = fn_curva_actual(d_inter)
            df_inter = 1.0 / (1.0 + (r_inter / 100.0) * (d_inter / DAYCOUNT))
            vp_intermedios = float(np.sum(f_inter * df_inter))

        flujo_final = float(flujos[-1])
        vp_objetivo_final = precio_sucio_obs - vp_intermedios
        t_final = dias_mat / DAYCOUNT

        if vp_objetivo_final > 0 and t_final > 0:
            tasa_cero_bono = (((flujo_final / vp_objetivo_final) - 1.0) / t_final) * 100.0
        else:
            tasa_cero_bono = float(fn_curva_actual(dias_mat))

        nodos_dias.append(dias_mat)
        nodos_tasas_cero.append(float(tasa_cero_bono))
        nodos_fuente.append("Bono M (Bootstrapped)")
        nodos_id.append(row["id_instrumento"])

    df_nodos = pd.DataFrame(
        {
            "id_instrumento": nodos_id,
            "fuente": nodos_fuente,
            "dias": nodos_dias,
            "anios": np.array(nodos_dias, dtype=float) / 365.0,
            "tasa_cero_pct": nodos_tasas_cero,
        }
    ).sort_values("dias").reset_index(drop=True)

    fn_curva_final = _interpolar_tasas_cero(
        df_nodos["dias"].to_numpy(),
        df_nodos["tasa_cero_pct"].to_numpy(),
        metodo_interp,
    )

    return df_nodos, fn_curva_final


def valuar_bono_con_curva(
    valor_nominal: float,
    tasa_cupon: float,
    dias_vencer: int,
    fn_curva_cero,
    shift_bps: float = 0.0,
    dias_cupon: int = DIAS_CUPON_MBONO,
) -> dict:
    """Valúa un Bono M descontando sus flujos con la curva cero interpolada (+ shock en bps)."""
    periodos, dias_transcurridos, _, dias_flujos = _setup_periodos_bono(
        dias_vencer, dias_cupon
    )
    flujos = generar_flujos_bono(valor_nominal, tasa_cupon, dias_cupon, periodos)

    tasas_cero_flujos = np.maximum(0.01, fn_curva_cero(dias_flujos) + (shift_bps / 100.0))
    t_anios_360 = dias_flujos / DAYCOUNT
    factores_desc = 1.0 / (1.0 + (tasas_cero_flujos / 100.0) * t_anios_360)
    vps = flujos * factores_desc

    precio_sucio_curva = float(np.sum(vps))
    interes_devengado = float(
        valor_nominal * (tasa_cupon / 100.0) * (dias_transcurridos / DAYCOUNT)
    )
    precio_limpio_curva = precio_sucio_curva - interes_devengado
    tasa_cero_venc = float(
        max(0.01, fn_curva_cero(float(dias_vencer)) + (shift_bps / 100.0))
    )
    df_venc = float(
        1.0 / (1.0 + (tasa_cero_venc / 100.0) * (dias_vencer / DAYCOUNT))
    )

    return {
        "tasa_cero_venc_pct": tasa_cero_venc,
        "factor_descuento_venc": df_venc,
        "precio_limpio_curva": precio_limpio_curva,
        "precio_sucio_curva": precio_sucio_curva,
        "interes_devengado": interes_devengado,
    }


# ==========================================================
# MÓDULO 5. RIESGO Y TABLA MAESTRA DE VALUACIÓN
# ==========================================================
def calcular_riesgo_bono(res_pricing: dict, dias_cupon: int = DIAS_CUPON_MBONO) -> dict:
    """Calcula Duración Macaulay, Duración Modificada, Convexidad y DV01."""
    tiempos = res_pricing["tiempos"]
    vp = res_pricing["valores_presentes"]
    precio_sucio = res_pricing["precio_sucio"]
    y_periodo = res_pricing["y_periodo"]

    t_anios = (tiempos * dias_cupon) / 365.0
    dt = dias_cupon / 365.0

    dur_mac = float(np.sum(t_anios * vp) / precio_sucio) if precio_sucio > 0 else 0.0
    dur_mod = dur_mac / (1.0 + y_periodo)
    convexidad = (
        float(
            np.sum(vp * t_anios * (t_anios + dt))
            / (precio_sucio * ((1.0 + y_periodo) ** 2))
        )
        if precio_sucio > 0
        else 0.0
    )
    dv01 = precio_sucio * dur_mod * 0.0001

    return {
        "duracion_macaulay": dur_mac,
        "duracion_modificada": dur_mod,
        "convexidad": convexidad,
        "dv01": float(dv01),
    }


def construir_tabla_maestra(
    df_cetes: pd.DataFrame,
    df_mbonos: pd.DataFrame,
    fn_curva_cero,
    escenarios_bps: list[int],
) -> pd.DataFrame:
    """Consolida CETES y Bonos M en una tabla maestra con pricing, curva, riesgo y P&L."""
    filas = []

    # Procesar CETES
    for _, row in df_cetes.iterrows():
        dias = int(row["dias_x_vencer"])
        nominal = float(row["nominal"])
        num_tit = float(row.get("num_titulos", 0))
        p_limpio_obs = float(row["precio_limpio"])
        p_sucio_obs = float(row["precio_sucio"])
        ytm_pct = float(row["tasa_rendimiento_pct"])

        t_360 = dias / DAYCOUNT
        t_365 = dias / 365.0

        # En CETE cupón cero, duración de Macaulay ≈ plazo en años y duración modificada ≈ t / (1 + y*t)
        dur_mac = t_365
        dur_mod = t_365 / (1.0 + (ytm_pct / 100.0) * t_360)
        convexidad = 2.0 * (t_365**2) / ((1.0 + (ytm_pct / 100.0) * t_360) ** 2)
        dv01_unit = p_sucio_obs * dur_mod * 0.0001

        tasa_cero_curva = float(fn_curva_cero(float(dias)))
        df_curva = 1.0 / (1.0 + (tasa_cero_curva / 100.0) * t_360)
        p_curva = nominal * df_curva

        valor_pos = num_tit * p_sucio_obs
        dv01_pos = num_tit * dv01_unit

        fila = {
            "id_instrumento": row["id_instrumento"],
            "tipo": "CETE",
            "fecha_vencimiento": row["fecha_vencimiento"],
            "dias_x_vencer": dias,
            "anios": round(t_365, 2),
            "cupon_pct": 0.0,
            "precio_limpio_obs": p_limpio_obs,
            "precio_sucio_obs": p_sucio_obs,
            "cupon_corrido": 0.0,
            "ytm_pct": ytm_pct,
            "tasa_cero_curva_pct": tasa_cero_curva,
            "factor_descuento": df_curva,
            "precio_sucio_curva": p_curva,
            "dur_macaulay": dur_mac,
            "dur_modificada": dur_mod,
            "convexidad": convexidad,
            "dv01_unitario": dv01_unit,
            "num_titulos": num_tit,
            "valor_portafolio_mxn": valor_pos,
            "dv01_portafolio_mxn": dv01_pos,
        }

        for bp in escenarios_bps:
            dy = bp / 10000.0
            # Variación porcentual por Duración + Convexidad
            var_pct = (-dur_mod * dy) + (0.5 * convexidad * (dy**2))
            fila[f"pnl_{bp:+d}bps_mxn"] = valor_pos * var_pct

        filas.append(fila)

    # Procesar Bonos M
    for _, row in df_mbonos.iterrows():
        dias = int(row["dias_x_vencer"])
        nominal = float(row["nominal"])
        cupon_pct = float(row["tasa_cupon_pct"])
        frec_pagos = int(row.get("frec_pagos", 2))
        dias_cupon = int(round(364 / frec_pagos)) if frec_pagos == 2 else 365
        num_tit = float(row.get("num_titulos", 0))
        p_limpio_obs = float(row["precio_limpio"])
        p_sucio_obs = float(row["precio_sucio"])
        cupon_corrido = max(0.0, p_sucio_obs - p_limpio_obs)

        ytm_pct = solve_ytm_from_dirty_price(
            nominal, cupon_pct, p_sucio_obs, dias, dias_cupon
        )
        res_y = valuar_mbono_desde_yield(nominal, cupon_pct, ytm_pct, dias, dias_cupon)
        riesgos = calcular_riesgo_bono(res_y, dias_cupon)
        res_curva = valuar_bono_con_curva(
            nominal, cupon_pct, dias, fn_curva_cero, shift_bps=0.0, dias_cupon=dias_cupon
        )

        valor_pos = num_tit * p_sucio_obs
        dv01_pos = num_tit * riesgos["dv01"]

        fila = {
            "id_instrumento": row["id_instrumento"],
            "tipo": "BONO_M",
            "fecha_vencimiento": row["fecha_vencimiento"],
            "dias_x_vencer": dias,
            "anios": round(dias / 365.0, 2),
            "cupon_pct": cupon_pct,
            "precio_limpio_obs": p_limpio_obs,
            "precio_sucio_obs": p_sucio_obs,
            "cupon_corrido": cupon_corrido,
            "ytm_pct": ytm_pct,
            "tasa_cero_curva_pct": res_curva["tasa_cero_venc_pct"],
            "factor_descuento": res_curva["factor_descuento_venc"],
            "precio_sucio_curva": res_curva["precio_sucio_curva"],
            "dur_macaulay": riesgos["duracion_macaulay"],
            "dur_modificada": riesgos["duracion_modificada"],
            "convexidad": riesgos["convexidad"],
            "dv01_unitario": riesgos["dv01"],
            "num_titulos": num_tit,
            "valor_portafolio_mxn": valor_pos,
            "dv01_portafolio_mxn": dv01_pos,
        }

        for bp in escenarios_bps:
            res_shock = valuar_bono_con_curva(
                nominal,
                cupon_pct,
                dias,
                fn_curva_cero,
                shift_bps=float(bp),
                dias_cupon=dias_cupon,
            )
            delta_precio_unit = res_shock["precio_sucio_curva"] - res_curva["precio_sucio_curva"]
            fila[f"pnl_{bp:+d}bps_mxn"] = num_tit * delta_precio_unit

        filas.append(fila)

    return pd.DataFrame(filas).sort_values("dias_x_vencer").reset_index(drop=True)


# ==========================================================
# MÓDULO 6. INTERFAZ STREAMLIT (SIDEBAR & TABS)
# ==========================================================
st.sidebar.title("🔧 Configuración de Curva & Estrés")
metodo_interp = st.sidebar.selectbox(
    "Método de Interpolación Curva Cero",
    ["Lineal", "Cúbica (Spline)", "Log-Linear (Factor Descuento)"],
    index=0,
)

escenarios_sel = st.sidebar.multiselect(
    "Escenarios de Shock (pbs)",
    options=[-100, -50, -25, 25, 50, 100, 200],
    default=[-100, -50, 50, 100, 200],
)
escenarios_ordenados = sorted(escenarios_sel) if escenarios_sel else [-50, 50, 100]

st.sidebar.markdown("---")
fuente_datos = st.sidebar.radio(
    "Origen de Insumos",
    ["Tablas de Referencia (Capturas)", "Subir CSV / Editar en App"],
    index=0,
)

if fuente_datos == "Subir CSV / Editar en App":
    up_cetes = st.sidebar.file_uploader("CSV Insumos CETES", type=["csv"])
    up_bonos = st.sidebar.file_uploader("CSV Insumos Bonos M", type=["csv"])
    df_cetes_base = pd.read_csv(up_cetes) if up_cetes else get_insumos_cetes_default()
    df_bonos_base = pd.read_csv(up_bonos) if up_bonos else get_insumos_mbonos_default()
else:
    df_cetes_base = get_insumos_cetes_default()
    df_bonos_base = get_insumos_mbonos_default()

tab_curva, tab_maestra, tab_calculadora = st.tabs(
    [
        "📈 Curva Cero & Escenarios de Portafolio",
        "🗂️ Tabla Maestra & Insumos",
        "🧮 Calculadora Individual (Precio ↔ Tasa)",
    ]
)

# Construcción de curva y tabla maestra
df_nodos, fn_curva = construir_curva_cero_bootstrap(
    df_cetes_base, df_bonos_base, metodo_interp
)
df_maestra = construir_tabla_maestra(
    df_cetes_base, df_bonos_base, fn_curva, escenarios_ordenados
)

# ----------------------------------------------------------
# TAB 1: CURVA CUPÓN CERO Y ESTRÉS DE PORTAFOLIO
# ----------------------------------------------------------
with tab_curva:
    st.subheader("Construcción de Curva Cupón Cero (Bootstrapping + Interpolación)")

    max_dias = int(df_nodos["dias"].max()) if not df_nodos.empty else 3650
    grid_dias = np.linspace(1, max_dias, 250)
    grid_anios = grid_dias / 365.0
    grid_tasas = fn_curva(grid_dias)

    fig_curva = go.Figure()
    fig_curva.add_trace(
        go.Scatter(
            x=grid_anios,
            y=grid_tasas,
            mode="lines",
            name=f"Curva Cero ({metodo_interp})",
        )
    )
    fig_curva.add_trace(
        go.Scatter(
            x=df_nodos["anios"],
            y=df_nodos["tasa_cero_pct"],
            mode="markers+text",
            text=df_nodos["id_instrumento"],
            textposition="top center",
            name="Nodos (CETES / Bonos M)",
        )
    )
    fig_curva.update_layout(
        template="plotly_dark",
        xaxis_title="Plazo (Años)",
        yaxis_title="Tasa Cupón Cero Anualizada (%)",
        hovermode="x unified",
    )
    st.plotly_chart(fig_curva, use_container_width=True)

    st.markdown("---")
    st.subheader("Métricas del Portafolio y Variación ante Escenarios de Tasas")

    valor_total = float(df_maestra["valor_portafolio_mxn"].sum())
    dv01_total = float(df_maestra["dv01_portafolio_mxn"].sum())
    dur_mod_pond = (
        float(
            (df_maestra["valor_portafolio_mxn"] * df_maestra["dur_modificada"]).sum()
            / valor_total
        )
        if valor_total > 0
        else 0.0
    )
    conv_pond = (
        float(
            (df_maestra["valor_portafolio_mxn"] * df_maestra["convexidad"]).sum()
            / valor_total
        )
        if valor_total > 0
        else 0.0
    )

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Valor de Mercado Portafolio", f"${valor_total:,.2f} MXN")
    k2.metric("DV01 Total Portafolio", f"${dv01_total:,.2f} MXN / pb")
    k3.metric("Duración Modificada Pond.", f"{dur_mod_pond:.2f} años")
    k4.metric("Convexidad Pond.", f"{conv_pond:.2f}")

    # Resumen por escenario
    res_escenarios = []
    for bp in escenarios_ordenados:
        col_pnl = f"pnl_{bp:+d}bps_mxn"
        pnl_val = float(df_maestra[col_pnl].sum())
        pnl_pct = (pnl_val / valor_total * 100.0) if valor_total > 0 else 0.0
        res_escenarios.append(
            {
                "Escenario (pbs)": f"{bp:+d} pbs",
                "Variación Portafolio (MXN)": pnl_val,
                "Variación (%)": pnl_pct,
                "Valor Post-Shock (MXN)": valor_total + pnl_val,
            }
        )
    df_esc = pd.DataFrame(res_escenarios)

    c_tbl, c_bar = st.columns([1.1, 1.0])
    with c_tbl:
        st.dataframe(
            df_esc.style.format(
                {
                    "Variación Portafolio (MXN)": "${:,.2f}",
                    "Variación (%)": "{:+.2f}%",
                    "Valor Post-Shock (MXN)": "${:,.2f}",
                }
            ),
            use_container_width=True,
            hide_index=True,
        )
    with c_bar:
        fig_pnl = go.Figure(
            data=[
                go.Bar(
                    x=df_esc["Escenario (pbs)"],
                    y=df_esc["Variación Portafolio (MXN)"],
                )
            ]
        )
        fig_pnl.update_layout(
            template="plotly_dark",
            xaxis_title="Escenario",
            yaxis_title="P&L Estimado (MXN)",
        )
        st.plotly_chart(fig_pnl, use_container_width=True)

# ----------------------------------------------------------
# TAB 2: TABLA MAESTRA E INSUMOS EDITABLES
# ----------------------------------------------------------
with tab_maestra:
    st.subheader("Tabla Maestra de Valuación y Riesgo")
    cols_mostrar = [
        "id_instrumento",
        "tipo",
        "dias_x_vencer",
        "cupon_pct",
        "precio_limpio_obs",
        "precio_sucio_obs",
        "cupon_corrido",
        "ytm_pct",
        "tasa_cero_curva_pct",
        "precio_sucio_curva",
        "dur_modificada",
        "convexidad",
        "dv01_unitario",
        "num_titulos",
        "valor_portafolio_mxn",
        "dv01_portafolio_mxn",
    ] + [f"pnl_{bp:+d}bps_mxn" for bp in escenarios_ordenados]

    st.dataframe(
        df_maestra[cols_mostrar].style.format(
            {
                "cupon_pct": "{:.2f}%",
                "precio_limpio_obs": "{:.4f}",
                "precio_sucio_obs": "{:.4f}",
                "cupon_corrido": "{:.4f}",
                "ytm_pct": "{:.2f}%",
                "tasa_cero_curva_pct": "{:.2f}%",
                "precio_sucio_curva": "{:.4f}",
                "dur_modificada": "{:.2f}",
                "convexidad": "{:.2f}",
                "dv01_unitario": "{:.6f}",
                "num_titulos": "{:,.0f}",
                "valor_portafolio_mxn": "${:,.2f}",
                "dv01_portafolio_mxn": "${:,.2f}",
                **{f"pnl_{bp:+d}bps_mxn": "${:,.2f}" for bp in escenarios_ordenados},
            }
        ),
        use_container_width=True,
        hide_index=True,
    )

    with st.expander("Ver / Ajustar Insumos Base (CETES y Bonos M)"):
        st.markdown("**Insumos CETES**")
        st.dataframe(df_cetes_base, use_container_width=True, hide_index=True)
        st.markdown("**Insumos Bonos M**")
        st.dataframe(df_bonos_base, use_container_width=True, hide_index=True)

# ----------------------------------------------------------
# TAB 3: CALCULADORA INDIVIDUAL (PRECIO ↔ TASA)
# ----------------------------------------------------------
with tab_calculadora:
    st.subheader("Valuación Puntual por Instrumento")
    inst_sel = st.selectbox("Instrumento", ["Bono M", "CETE"])

    if inst_sel == "Bono M":
        c1, c2, c3 = st.columns(3)
        with c1:
            cupon_u = st.number_input("Cupón Anual (%)", 0.0, 25.0, 8.50, 0.25)
            dias_u = st.number_input("Días por Vencer", 1, 15000, 1191, 1)
        with c2:
            nominal_u = st.number_input("Nominal (MXN)", 1.0, 1_000_000.0, 100.0, 10.0)
            modo_u = st.selectbox("Modo", ["YTM → Precio", "Precio Sucio → YTM"])
        with c3:
            if modo_u == "YTM → Precio":
                ytm_u = st.number_input("YTM (%)", 0.01, 40.0, 7.80, 0.05)
            else:
                psucio_u = st.number_input("Precio Sucio Objetivo", 1.0, 500.0, 103.288985, 0.01)
                ytm_u = solve_ytm_from_dirty_price(
                    nominal_u, cupon_u, psucio_u, dias_u, DIAS_CUPON_MBONO
                )

        res_u = valuar_mbono_desde_yield(
            nominal_u, cupon_u, ytm_u, dias_u, DIAS_CUPON_MBONO
        )
        riesgo_u = calcular_riesgo_bono(res_u, DIAS_CUPON_MBONO)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Precio Limpio", f"{res_u['precio_limpio']:.6f}")
        m2.metric("Precio Sucio", f"{res_u['precio_sucio']:.6f}")
        m3.metric("Cupón Corrido", f"{res_u['interes_devengado']:.6f}")
        m4.metric("YTM", f"{ytm_u:.4f}%")

        r1, r2, r3, r4 = st.columns(4)
        r1.metric("Duración Macaulay", f"{riesgo_u['duracion_macaulay']:.4f} años")
        r2.metric("Duración Modificada", f"{riesgo_u['duracion_modificada']:.4f}")
        r3.metric("Convexidad", f"{riesgo_u['convexidad']:.4f}")
        r4.metric("DV01", f"{riesgo_u['dv01']:.6f}")
    else:
        c1, c2 = st.columns(2)
        with c1:
            dias_c = st.number_input("Días por Vencer (CETE)", 1, 730, 28, 1)
            nominal_c = st.number_input("Nominal CETE (MXN)", 1.0, 100_000.0, 10.0, 1.0)
        with c2:
            tasa_c = st.number_input("Tasa de Rendimiento (%)", 0.01, 40.0, 6.25, 0.05)
            es_desc_c = st.checkbox("Ingresar como tasa de descuento", value=False)

        res_c = valuar_cetes(dias_c, tasa_c, es_desc_c, nominal_c)
        m1, m2, m3 = st.columns(3)
        m1.metric("Precio CETE", f"{res_c['precio_sucio']:.6f} MXN")
        m2.metric("Tasa Rendimiento", f"{res_c['tasa_rendimiento']:.4f}%")
        m3.metric("Tasa Descuento Eq.", f"{res_c['tasa_descuento']:.4f}%")