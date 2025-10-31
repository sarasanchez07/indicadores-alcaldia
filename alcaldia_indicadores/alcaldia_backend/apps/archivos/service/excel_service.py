import pandas as pd
import openpyxl
from typing import Tuple, Dict, List, Any
from django.core.files.uploadedfile import UploadedFile
from django.conf import settings
import os
import logging

logger = logging.getLogger(__name__)


class ExcelService:
    """
    Servicio para procesar archivos Excel
    """

    @staticmethod
    def validar_archivo(archivo: UploadedFile) -> Tuple[bool, str]:
        """
        Valida que el archivo sea un Excel válido

        Returns:
            Tuple[bool, str]: (válido, mensaje)
        """
        try:
            # Verificar tamaño (10MB máximo)
            max_size = getattr(settings, 'MAX_UPLOAD_SIZE', 10 * 1024 * 1024)
            if archivo.size > max_size:
                max_mb = max_size / (1024 * 1024)
                return False, f"El archivo es demasiado grande. Máximo: {max_mb:.1f}MB"

            # Verificar extensión
            ext = os.path.splitext(archivo.name)[1].lower()
            allowed_extensions = getattr(settings, 'ALLOWED_EXTENSIONS', ['.xlsx', '.xls'])

            if ext not in allowed_extensions:
                return False, f"Extensión no permitida. Solo: {', '.join(allowed_extensions)}"

            return True, "Archivo válido"

        except Exception as e:
            logger.error(f"Error al validar archivo: {str(e)}")
            return False, f"Error al validar archivo: {str(e)}"

    @staticmethod
    def leer_excel(archivo_path: str) -> Tuple[bool, pd.DataFrame, str]:
        """
        Lee un archivo Excel y retorna un DataFrame

        Returns:
            Tuple[bool, pd.DataFrame, str]: (éxito, dataframe, mensaje)
        """
        try:
            # Intentar leer con pandas
            try:
                df = pd.read_excel(archivo_path, engine='openpyxl')
            except Exception:
                # Si falla, intentar con xlrd para archivos .xls
                df = pd.read_excel(archivo_path, engine='xlrd')

            # Limpiar nombres de columnas
            df.columns = [str(col).strip() for col in df.columns]

            # Remover filas completamente vacías
            df = df.dropna(how='all')

            return True, df, "Archivo leído exitosamente"

        except Exception as e:
            logger.error(f"Error al leer Excel: {str(e)}")
            return False, None, f"Error al leer archivo: {str(e)}"

    @staticmethod
    def extraer_metadatos(df: pd.DataFrame) -> Dict[str, Any]:
        """
        Extrae metadatos del DataFrame

        Returns:
            Dict con metadatos (anio, dependencia, etc.)
        """
        metadatos = {
            'anio': None,
            'dependencia': None
        }

        try:
            columnas_lower = [col.lower() for col in df.columns]

            # Buscar columna de año
            for col_name in ['año', 'anio', 'year', 'fecha']:
                if col_name in columnas_lower:
                    idx = columnas_lower.index(col_name)
                    col_original = df.columns[idx]
                    try:
                        # Extraer el año más común
                        year_values = pd.to_numeric(df[col_original], errors='coerce').dropna()
                        if not year_values.empty:
                            metadatos['anio'] = int(year_values.mode().iloc[0])
                            break
                    except:
                        pass

            # Buscar columna de dependencia
            for col_name in ['dependencia', 'area', 'secretaria', 'oficina']:
                if col_name in columnas_lower:
                    idx = columnas_lower.index(col_name)
                    col_original = df.columns[idx]
                    try:
                        # Usar la dependencia más común
                        dep_values = df[col_original].dropna()
                        if not dep_values.empty:
                            metadatos['dependencia'] = str(dep_values.mode().iloc[0])[:200]
                            break
                    except:
                        pass

        except Exception as e:
            logger.warning(f"Error al extraer metadatos: {str(e)}")

        return metadatos

    @staticmethod
    def convertir_fila_a_dict(row: pd.Series, columnas: List[str]) -> Dict[str, Any]:
        """
        Convierte una fila de DataFrame a diccionario
        manejando valores NaN
        """
        datos_fila = {}

        for col in columnas:
            value = row[col]

            if pd.isna(value):
                datos_fila[col] = None
            elif isinstance(value, (int, float)):
                datos_fila[col] = value
            else:
                datos_fila[col] = str(value)

        return datos_fila

    @staticmethod
    def procesar_dataframe(df: pd.DataFrame) -> Tuple[bool, List[Dict], str]:
        """
        Procesa un DataFrame y retorna lista de diccionarios

        Returns:
            Tuple[bool, List[Dict], str]: (éxito, registros, mensaje)
        """
        try:
            registros = []
            columnas = list(df.columns)

            for index, row in df.iterrows():
                datos_fila = ExcelService.convertir_fila_a_dict(row, columnas)

                registros.append({
                    'numero_fila': index + 1,  # +1 para coincidir con Excel
                    'datos': datos_fila
                })

            mensaje = f"Se procesaron {len(registros)} registros exitosamente"
            return True, registros, mensaje

        except Exception as e:
            logger.error(f"Error al procesar DataFrame: {str(e)}")
            return False, [], f"Error al procesar datos: {str(e)}"

    @staticmethod
    def obtener_columnas(df: pd.DataFrame) -> List[str]:
        """
        Obtiene la lista de columnas del DataFrame
        """
        return list(df.columns)

    @staticmethod
    def obtener_info_basica(df: pd.DataFrame) -> Dict[str, int]:
        """
        Obtiene información básica del DataFrame
        """
        return {
            'total_filas': len(df),
            'total_columnas': len(df.columns)
        }