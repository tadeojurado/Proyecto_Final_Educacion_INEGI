import os
import pandas as pd
from mysql.connector import connect


class GestorBaseDatosMySQL:
    def __init__(self, host="localhost", user="root", password="12345678", port=3306, database="educacion_inegi_bd"):
        self.host = host
        self.user = user
        self.password = password
        self.port = port
        self.database = database

    def conectar_servidor(self):
        return connect(host=self.host, user=self.user, port=self.port, password=self.password)

    def conectar_bd(self):
        return connect(
            host=self.host,
            user=self.user,
            port=self.port,
            password=self.password,
            database=self.database
        )

    def crear_base_y_tablas(self):
        conn_srv = self.conectar_servidor()
        cur_srv = conn_srv.cursor()
        cur_srv.execute(
            f"CREATE DATABASE IF NOT EXISTS {self.database} "
            f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
        )
        conn_srv.commit()
        cur_srv.close()
        conn_srv.close()

        conn = self.conectar_bd()
        cursor = conn.cursor()

        # Catálogo 1: Entidades Federativas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS entidades (
                id_entidad INT PRIMARY KEY,
                nombre_entidad VARCHAR(80) NOT NULL UNIQUE,
                region VARCHAR(40) NOT NULL
            ) ENGINE=InnoDB;
        """)

        # Catálogo 2: Categorías de Sexo
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS categorias_sexo (
                id_sexo INT PRIMARY KEY,
                descripcion_sexo VARCHAR(30) NOT NULL UNIQUE
            ) ENGINE=InnoDB;
        """)

        # Tabla de Hechos 1: Grado Promedio de Escolaridad (2000 - 2025)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS grado_escolaridad_historica (
                id_registro INT AUTO_INCREMENT PRIMARY KEY,
                id_entidad INT NOT NULL,
                id_sexo INT NOT NULL,
                anio INT NOT NULL,
                grado_escolaridad DECIMAL(5,2) NOT NULL,
                CONSTRAINT fk_esc_entidad FOREIGN KEY (id_entidad) REFERENCES entidades(id_entidad),
                CONSTRAINT fk_esc_sexo FOREIGN KEY (id_sexo) REFERENCES categorias_sexo(id_sexo)
            ) ENGINE=InnoDB;
        """)

        # Tabla de Hechos 2: Esperanza de Escolaridad por Ciclo Escolar
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS esperanza_escolaridad_ciclo (
                id_esperanza INT AUTO_INCREMENT PRIMARY KEY,
                id_entidad INT NOT NULL,
                ciclo_escolar VARCHAR(20) NOT NULL,
                esperanza_escolaridad DECIMAL(5,2) NOT NULL,
                CONSTRAINT fk_esp_entidad FOREIGN KEY (id_entidad) REFERENCES entidades(id_entidad)
            ) ENGINE=InnoDB;
        """)

        # Tabla de Hechos 3: Indicadores Educativos Temáticos INEGI
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS indicadores_educativos_entidad (
                id_indicador INT AUTO_INCREMENT PRIMARY KEY,
                id_entidad INT NOT NULL,
                indicador VARCHAR(60) NOT NULL,
                porcentaje DECIMAL(6,2) NOT NULL,
                CONSTRAINT fk_ind_entidad FOREIGN KEY (id_entidad) REFERENCES entidades(id_entidad)
            ) ENGINE=InnoDB;
        """)

        conn.commit()
        cursor.close()
        conn.close()
        print("[OK] Tablas normalizadas (3FN) creadas en MySQL.")

    def insertar_datos_normalizados(self):
        ruta_ent = "dataset/entidades.csv"
        ruta_esc = "dataset/grado_escolaridad_inegi.csv"
        ruta_esp = "dataset/esperanza_escolaridad_inegi.csv"
        ruta_ind = "dataset/indicadores_tematicos_inegi.csv"

        if not (os.path.exists(ruta_ent) and os.path.exists(ruta_esc) and os.path.exists(ruta_esp)):
            print("[ERROR] Faltan archivos CSV en 'dataset/'. Ejecuta primero la Etapa 1.")
            return False

        conn = self.conectar_bd()
        cursor = conn.cursor()

        cursor.execute("SET FOREIGN_KEY_CHECKS = 0;")
        for t in [
            "indicadores_educativos_entidad",
            "esperanza_escolaridad_ciclo",
            "grado_escolaridad_historica",
            "categorias_sexo",
            "entidades"
        ]:
            cursor.execute(f"TRUNCATE TABLE {t};")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1;")

        # 1. Insertar Catálogo de Entidades
        df_ent = pd.read_csv(ruta_ent)
        mapa_entidades = dict(zip(df_ent["nombre_entidad"], df_ent["id_entidad"]))
        cursor.executemany(
            "INSERT INTO entidades (id_entidad, nombre_entidad, region) VALUES (%s, %s, %s);",
            [tuple(x) for x in df_ent.to_numpy()]
        )

        # 2. Insertar Catálogo de Sexo
        mapa_sexo = {"Total": 1, "Hombres": 2, "Mujeres": 3}
        cursor.executemany(
            "INSERT INTO categorias_sexo (id_sexo, descripcion_sexo) VALUES (%s, %s);",
            [(v, k) for k, v in mapa_sexo.items()]
        )

        # 3. Insertar Grado de Escolaridad Real
        df_esc = pd.read_csv(ruta_esc)
        filas_esc = []
        for r in df_esc.itertuples():
            id_e = mapa_entidades.get(r.nombre_entidad)
            id_s = mapa_sexo.get(r.sexo, 1)
            if id_e:
                filas_esc.append((int(id_e), int(id_s), int(r.anio), float(r.grado_escolaridad)))

        cursor.executemany(
            """INSERT INTO grado_escolaridad_historica
               (id_entidad, id_sexo, anio, grado_escolaridad)
               VALUES (%s, %s, %s, %s);""",
            filas_esc
        )

        # 4. Insertar Esperanza de Escolaridad Real
        df_esp = pd.read_csv(ruta_esp)
        filas_esp = []
        for r in df_esp.itertuples():
            id_e = mapa_entidades.get(r.nombre_entidad)
            if id_e:
                filas_esp.append((int(id_e), str(r.ciclo_escolar), float(r.esperanza_escolaridad)))

        cursor.executemany(
            """INSERT INTO esperanza_escolaridad_ciclo
               (id_entidad, ciclo_escolar, esperanza_escolaridad)
               VALUES (%s, %s, %s);""",
            filas_esp
        )

        # 5. Insertar Indicadores Temáticos Reales (si existen)
        filas_ind = []
        if os.path.exists(ruta_ind) and os.path.getsize(ruta_ind) > 10:
            df_ind = pd.read_csv(ruta_ind)
            for r in df_ind.itertuples():
                id_e = mapa_entidades.get(r.nombre_entidad)
                if id_e:
                    filas_ind.append((int(id_e), str(r.indicador), float(r.porcentaje)))

            if filas_ind:
                cursor.executemany(
                    """INSERT INTO indicadores_educativos_entidad
                       (id_entidad, indicador, porcentaje)
                       VALUES (%s, %s, %s);""",
                    filas_ind
                )

        conn.commit()
        cursor.close()
        conn.close()

        total = len(df_ent) + len(mapa_sexo) + len(filas_esc) + len(filas_esp) + len(filas_ind)
        print(f"[OK] Se insertaron {total} registros reales en MySQL.")
        return True

    def exportar_script_sql(self, archivo_salida="bd_educacion_inegi.sql"):
        conn = self.conectar_bd()
        cursor = conn.cursor()

        lineas = [
            f"CREATE DATABASE IF NOT EXISTS {self.database} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;",
            f"USE {self.database};\n",
            "SET FOREIGN_KEY_CHECKS = 0;\n"
        ]

        tablas = [
            "entidades",
            "categorias_sexo",
            "grado_escolaridad_historica",
            "esperanza_escolaridad_ciclo",
            "indicadores_educativos_entidad"
        ]

        for tabla in tablas:
            lineas.append(f"DROP TABLE IF EXISTS {tabla};")
            cursor.execute(f"SHOW CREATE TABLE {tabla};")
            lineas.append(f"{cursor.fetchone()[1]};\n")

            cursor.execute(f"SELECT * FROM {tabla};")
            filas = cursor.fetchall()
            cols = ", ".join([d[0] for d in cursor.description])

            for fila in filas:
                vals = []
                for v in fila:
                    if v is None:
                        vals.append("NULL")
                    elif isinstance(v, str):
                        vals.append(f"'{v.replace(chr(39), chr(39)*2)}'")
                    else:
                        vals.append(str(v))
                lineas.append(f"INSERT INTO {tabla} ({cols}) VALUES ({', '.join(vals)});")
            lineas.append("")

        lineas.append("SET FOREIGN_KEY_CHECKS = 1;")

        with open(archivo_salida, "w", encoding="utf-8") as f:
            f.write("\n".join(lineas))

        cursor.close()
        conn.close()
        print(f"[OK] Respaldo SQL generado: {archivo_salida}")

    def ejecutar_carga_completa(self):
        try:
            self.crear_base_y_tablas()
            if self.insertar_datos_normalizados():
                self.exportar_script_sql("bd_educacion_inegi.sql")
                return True
            return False
        except Exception as e:
            print(f"[ERROR] MySQL: {e}")
            return False


if __name__ == "__main__":
    gestor = GestorBaseDatosMySQL()
    gestor.ejecutar_carga_completa()