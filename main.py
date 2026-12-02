# ==============================================================================
# Proyecto Final - Meta 4.1: Desigualdad Educativa y Rezago Escolar en México
# Integrantes: Jurado Rodríguez José Javier Tadeo
#              Omar Antonio Porto Martínez
# Materia: Programación para la Extracción de Datos
# Profesor: Flores Parra Josué Miguel
# ==============================================================================

import time
import etapa_uno as e1
import etapa_dos as e2
import etapa_tres as e3


def menu():
    while True:
        print("\n" + "=" * 75)
        print("   SISTEMA ETL - DESIGUALDAD EDUCATIVA Y REZAGO ESCOLAR (INEGI)")
        print("=" * 75)
        print("1. Etapa 1: Extracción de datos del INEGI (Web Scraping -> CSV)")
        print("2. Etapa 2: Creación de BD Normalizada en MySQL, Carga y Exportación .sql")
        print("3. Etapa 3: Abrir Dashboard Interactivo (Streamlit + Plotly)")
        print("4. Salir")
        print("-" * 75)

        opc = input("Selecciona una opción (1-4): ").strip()

        if opc == "1":
            print("\n[ETAPA 1] Iniciando extracción de datos educativos del INEGI...")
            extractor = e1.ExtractorEducacionINEGI()
            exito = extractor.ejecutar_extraccion_completa()
            if exito:
                print("[OK] Extracción finalizada. Archivos guardados en 'dataset/'.")
            else:
                print("[AVISO] Revisa los mensajes anteriores de extracción.")

        elif opc == "2":
            print("\n[ETAPA 2] Conectando a MySQL, normalizando tablas e insertando datos...")
            gestor = e2.GestorBaseDatosMySQL()
            if gestor.ejecutar_carga_completa():
                print("[OK] Base de datos normalizada lista y archivo 'bd_educacion_inegi.sql' generado.")
            else:
                print("[ERROR] No se pudo completar la carga en MySQL. Verifica tu usuario/contraseña.")

        elif opc == "3":
            print("\n[ETAPA 3] Iniciando servidor local de Streamlit...")
            e3.main()

        elif opc == "4":
            print("\nCerrando sistema ETL. ¡Hasta pronto!")
            break
        else:
            print("Opción no válida. Por favor ingresa un número del 1 al 4.")
            time.sleep(1.5)


if __name__ == "__main__":
    menu()