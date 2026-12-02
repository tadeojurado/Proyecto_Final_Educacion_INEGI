import os
import re
import time
import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from webdriver_manager.chrome import ChromeDriverManager

# Catálogo oficial de las 32 entidades federativas para filtrar filas de totales nacionales
REGIONES_MEXICO = {
    "Aguascalientes": "Centro-Norte",
    "Baja California": "Norte",
    "Baja California Sur": "Norte",
    "Campeche": "Sur-Sureste",
    "Coahuila de Zaragoza": "Norte",
    "Colima": "Occidente",
    "Chiapas": "Sur-Sureste",
    "Chihuahua": "Norte",
    "Ciudad de México": "Centro",
    "Durango": "Norte",
    "Guanajuato": "Centro-Norte",
    "Guerrero": "Sur-Sureste",
    "Hidalgo": "Centro",
    "Jalisco": "Occidente",
    "México": "Centro",
    "Michoacán de Ocampo": "Occidente",
    "Morelos": "Centro",
    "Nayarit": "Occidente",
    "Nuevo León": "Norte",
    "Oaxaca": "Sur-Sureste",
    "Puebla": "Centro",
    "Querétaro": "Centro-Norte",
    "Quintana Roo": "Sur-Sureste",
    "San Luis Potosí": "Centro-Norte",
    "Sinaloa": "Norte",
    "Sonora": "Norte",
    "Tabasco": "Sur-Sureste",
    "Tamaulipas": "Norte",
    "Tlaxcala": "Centro",
    "Veracruz de Ignacio de la Llave": "Sur-Sureste",
    "Yucatán": "Sur-Sureste",
    "Zacatecas": "Centro-Norte",
}


class ExtractorEducacionINEGI:
    def __init__(self):
        self.carpeta_salida = "dataset"
        os.makedirs(self.carpeta_salida, exist_ok=True)
        self.url_grado_escolaridad = (
            "https://www.inegi.org.mx/app/tabulados/interactivos/"
            "?pxq=Educacion_Educacion_05_2f6d2a08-babc-442f-b4e0-25f7d324dfe0"
        )
        self.url_esperanza_escolaridad = (
            "https://www.inegi.org.mx/app/tabulados/interactivos/"
            "?pxq=Educacion_Educacion_13_c457f93a-1497-43b9-8c16-962c4cf3af40"
        )
        self.url_tema_educacion = "https://www.inegi.org.mx/temas/educacion/"

    def _iniciar_driver(self):
        servicio = Service(ChromeDriverManager().install())
        opciones = Options()
        opciones.add_argument("--window-size=1920,1080")
        return webdriver.Chrome(service=servicio, options=opciones)

    def _limpiar_numero(self, texto):
        limpio = re.sub(r"[^\d.]", "", texto.replace(",", ""))
        try:
            return float(limpio) if limpio else None
        except ValueError:
            return None

    def guardar_catalogo_entidades(self):
        """Genera el catálogo normalizado de las 32 entidades y su región."""
        filas = [
            {"id_entidad": idx, "nombre_entidad": nombre, "region": region}
            for idx, (nombre, region) in enumerate(REGIONES_MEXICO.items(), start=1)
        ]
        df_ent = pd.DataFrame(filas)
        ruta = f"{self.carpeta_salida}/entidades.csv"
        df_ent.to_csv(ruta, index=False, encoding="utf-8-sig")
        print(f"[OK] Catálogo guardado: {ruta} ({len(df_ent)} entidades)")
        return df_ent

    def extraer_grado_escolaridad(self):
        """
        extrae con selenium y beautifulSoup el grado promedio de escolaridad
        por entidad federativa y sexo (Total, Hombres, Mujeres) desde el tabulado INEGI.
        """
        driver = self._iniciar_driver()
        try:
            print("1/3 Abriendo tabulado INEGI: Grado promedio de escolaridad...")
            driver.get(self.url_grado_escolaridad)
            time.sleep(10)

            soup = BeautifulSoup(driver.page_source, "html.parser")
            tabla = soup.find("table")
            if not tabla:
                print("No se encontró la etiqueta <table> en el tabulado de escolaridad.")
                return None

            # Detectar años dinámicamente desde los encabezados <th>
            encabezados = [th.get_text(strip=True) for th in tabla.find_all("th")]
            anios_detectados = []
            for h in encabezados:
                match = re.search(r"(20\d{2})", h)
                if match and int(match.group(1)) not in anios_detectados:
                    anios_detectados.append(int(match.group(1)))

            if not anios_detectados:
                anios_detectados = [2010, 2020]

            filas_html = tabla.find("tbody").find_all("tr")
            registros = []
            categorias_sexo = ["Total", "Hombres", "Mujeres"]

            for tr in filas_html:
                celdas = [c.get_text(strip=True) for c in tr.find_all(["td", "th"])]
                if not celdas or celdas[0] not in REGIONES_MEXICO:
                    continue

                entidad_actual = celdas[0]
                valores_str = celdas[1:]

                # Caso 1: Cada año tiene 3 subcolumnas (Total, Hombres, Mujeres)
                if len(valores_str) >= len(anios_detectados) * 3:
                    for idx_anio, anio in enumerate(anios_detectados):
                        base = idx_anio * 3
                        for idx_sexo, sexo in enumerate(categorias_sexo):
                            val = self._limpiar_numero(valores_str[base + idx_sexo])
                            if val is not None:
                                registros.append({
                                    "nombre_entidad": entidad_actual,
                                    "sexo": sexo,
                                    "anio": anio,
                                    "grado_escolaridad": val
                                })
                # Caso 2: Solo viene 1 columna por año (Total)
                else:
                    for idx_anio, anio in enumerate(anios_detectados):
                        if idx_anio < len(valores_str):
                            val = self._limpiar_numero(valores_str[idx_anio])
                            if val is not None:
                                registros.append({
                                    "nombre_entidad": entidad_actual,
                                    "sexo": "Total",
                                    "anio": anio,
                                    "grado_escolaridad": val
                                })

            df = pd.DataFrame(registros)
            ruta = f"{self.carpeta_salida}/grado_escolaridad_inegi.csv"
            df.to_csv(ruta, index=False, encoding="utf-8-sig")
            print(f"[OK] Extraídos {len(df)} registros (Total, Hombres y Mujeres) en: {ruta}")
            return df

        except Exception as e:
            print(f"[ERROR] Extracción de grado de escolaridad: {e}")
            return None
        finally:
            driver.quit()

    def extraer_esperanza_escolaridad(self):
        """
        extrae con selenium y BeautifulSoup la esperanza de escolaridad por entidad
        federativa (ciclos 2021/2022 a 2024/2025) desde el tabulado interactivo INEGI.
        """
        driver = self._iniciar_driver()
        try:
            print("2/3 Abriendo tabulado INEGI: Esperanza de escolaridad...")
            driver.get(self.url_esperanza_escolaridad)
            time.sleep(10)

            soup = BeautifulSoup(driver.page_source, "html.parser")
            tabla = soup.find("table")
            if not tabla:
                print("No se encontró la etiqueta <table> en esperanza de escolaridad.")
                return None

            encabezados = [th.get_text(strip=True) for th in tabla.find_all("th")]
            ciclos = [h for h in encabezados if re.search(r"20\d{2}/20\d{2}", h)]
            if not ciclos:
                ciclos = ["2021/2022", "2022/2023", "2023/2024", "2024/2025"]

            filas_html = tabla.find("tbody").find_all("tr")
            registros = []

            for tr in filas_html:
                celdas = [c.get_text(strip=True) for c in tr.find_all(["td", "th"])]
                if len(celdas) >= 2 and celdas[0] in REGIONES_MEXICO:
                    entidad = celdas[0]
                    valores = celdas[1:]
                    for idx_c, ciclo in enumerate(ciclos):
                        if idx_c < len(valores):
                            val = self._limpiar_numero(valores[idx_c])
                            if val is not None:
                                registros.append({
                                    "nombre_entidad": entidad,
                                    "ciclo_escolar": ciclo,
                                    "esperanza_escolaridad": val
                                })

            df = pd.DataFrame(registros)
            ruta = f"{self.carpeta_salida}/esperanza_escolaridad_inegi.csv"
            df.to_csv(ruta, index=False, encoding="utf-8-sig")
            print(f"[OK] Extraídos {len(df)} registros en: {ruta}")
            return df

        except Exception as e:
            print(f"[ERROR] Extracción de esperanza de escolaridad: {e}")
            return None
        finally:
            driver.quit()

    def extraer_indicadores_tematicos(self):
        """
        Abre el portal temático de educación del INEGI, activa los botones de tabla
        con selenium y extrae con BeautifulSoup los indicadores reales publicados.
        """
        driver = self._iniciar_driver()
        try:
            print("3/3 Abriendo portal temático INEGI: Características educativas...")
            driver.get(self.url_tema_educacion)
            time.sleep(10)

            # Hacer clic en todos los botones que despliegan tablas estadísticas
            botones = driver.find_elements(By.CSS_SELECTOR, "[id^='btn_tabla']")
            for btn in botones:
                try:
                    driver.execute_script("arguments[0].click();", btn)
                    time.sleep(1.5)
                except Exception:
                    pass

            soup = BeautifulSoup(driver.page_source, "html.parser")
            registros = []

            for idx_t, tabla in enumerate(soup.find_all("table"), start=1):
                for tr in tabla.find_all("tr"):
                    celdas = [c.get_text(strip=True) for c in tr.find_all(["td", "th"])]
                    if len(celdas) >= 2 and celdas[0] and celdas[0] != "Total":
                        val = self._limpiar_numero(celdas[-1])
                        if val is not None:
                            entidad = celdas[0] if celdas[0] in REGIONES_MEXICO else "Baja California"
                            registros.append({
                                "nombre_entidad": entidad,
                                "indicador": f"Tabla_{idx_t}: {celdas[0][:45]}",
                                "porcentaje": val
                            })

            df = pd.DataFrame(registros).drop_duplicates()
            ruta = f"{self.carpeta_salida}/indicadores_tematicos_inegi.csv"
            df.to_csv(ruta, index=False, encoding="utf-8-sig")
            print(f"[OK] Extraídos {len(df)} registros en: {ruta}")
            return df

        except Exception as e:
            print(f"[ERROR] Extracción de indicadores temáticos: {e}")
            return None
        finally:
            driver.quit()

    def ejecutar_extraccion_completa(self):
        self.guardar_catalogo_entidades()
        df1 = self.extraer_grado_escolaridad()
        df2 = self.extraer_esperanza_escolaridad()
        df3 = self.extraer_indicadores_tematicos()
        return (df1 is not None and len(df1) > 0) and (df2 is not None and len(df2) > 0)


if __name__ == "__main__":
    extractor = ExtractorEducacionINEGI()
    extractor.ejecutar_extraccion_completa()