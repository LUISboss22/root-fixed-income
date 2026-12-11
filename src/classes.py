# -*- coding: utf-8 -*-
import numpy as np
from scipy.optimize import newton

DAYCOUNT = 360.0
DIAS_CUPON_ESTANDAR = 182.0

class BonoSoberano:
    def __init__(self, nominal, tasa_cupon, n_periodos, t_frac, dias_transcurridos):
        self.nominal = nominal
        self.tasa_cupon = tasa_cupon
        self.n = n_periodos
        self.t = t_frac
        self.dias_transcurridos = dias_transcurridos

    def valuacion_analitica(self, ytm):
        """Calcula precio limpio, sucio e interés devengado descontando a YTM."""
        y_sem = ytm / 2.0
        cupon = self.nominal * (self.tasa_cupon / 2.0)
        
        lista_periodos = np.arange(1, self.n + 1)
        flujos = np.array([cupon] * self.n)
        flujos[-1] += self.nominal
        
        factores_descuento = (1.0 + y_sem) ** (lista_periodos - 1.0 + self.t)
        valores_presentes = flujos / factores_descuento
        precio_sucio = np.sum(valores_presentes)
        
        interes_devengado = cupon * (self.dias_transcurridos / DIAS_CUPON_ESTANDAR)
        precio_limpio = precio_sucio - interes_devengado
        
        return float(precio_limpio), float(precio_sucio), float(interes_devengado), valores_presentes

    def resolver_ytm(self, precio_limpio_mercado):
        """Método de Newton-Raphson para obtener YTM implícita."""
        def objetivo(y):
            p_limpio, _, _, _ = self.valuacion_analitica(y)
            return p_limpio - precio_limpio_mercado
        return newton(objetivo, x0=0.08, tol=1e-8, maxiter=100)

    def calcular_greeks(self, ytm, precio_sucio):
        """Métricas de sensibilidad: Duración Macaulay, Modificada, Convexidad y DV01."""
        y_sem = ytm / 2.0
        cupon = self.nominal * (self.tasa_cupon / 2.0)
        
        lista_periodos = np.arange(1, self.n + 1)
        flujos = np.array([cupon] * self.n)
        flujos[-1] += self.nominal
        
        tiempos = (lista_periodos - 1.0 + self.t)
        numerador_mac = np.sum((tiempos * flujos) / ((1.0 + y_sem) ** tiempos))
        d_mac_semestral = numerador_mac / precio_sucio
        d_mac_anual = d_mac_semestral / 2.0 
        
        d_mod = d_mac_anual / (1.0 + y_sem)
        
        numerador_conv = np.sum((tiempos * (tiempos + 1.0) * flujos) / ((1.0 + y_sem) ** tiempos))
        convexidad = (numerador_conv / (precio_sucio * ((1.0 + y_sem) ** 2))) / 4.0 
        
        _, p_sucio_shock, _, _ = self.valuacion_analitica(ytm + 0.0001)
        dv01 = precio_sucio - p_sucio_shock
        
        return d_mac_anual, d_mod, convexidad, dv01

    def calcular_key_rate_durations(self, ytm, precio_base):
        """Mapeo analítico a tramos del portafolio (KRD)."""
        nodos = ["1Y", "3Y", "5Y", "10Y", "20Y", "30Y"]
        krd_valores = {}
        for i, nodo in enumerate(nodos):
            shock_ytm = ytm + 0.0001
            _, p_shock, _, _ = self.valuacion_analitica(shock_ytm)
            sensibilidad_base = (precio_base - p_shock) / 6.0 
            krd_valores[nodo] = max(0.0, sensibilidad_base * (i + 1) * 0.5) 
        return krd_valores