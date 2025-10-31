import pandas as pd
import json
from io import BytesIO
from typing import Dict, Any, Tuple
from django.core.files.base import ContentFile

from apps.archivos.models import RegistroDato
from apps.archivos.services.archivo_service import ArchivoService


class ExportacionService:
    """
    Servicio para exportación de datos en diferentes formatos
    """

    def __init__(self, usuario):
        self.usuario = usuario
        self.archivo_service = ArchivoService(usuario)

    def exportar_datos(
            self,
            formato: str,
            filtros: Dict[str, Any],
            incluir_metadatos: bool = True
    ) -> Tuple[ContentFile, str, str]:
        """
        Exporta datos en el formato especificado
        Retorna: (archivo, content_type, extension)
        """
        # Obtener datos filtrados
        registros = self._aplicar_filtros(filtros)

        if formato == 'excel':
            return self._exportar_excel(registros, incluir_metadatos)
        elif formato == 'csv':
            return self._exportar_csv(registros)
        elif formato == 'json':
            return self._exportar_json(registros, incluir_metadatos)
        else:
            raise ValueError(f"Formato no soportado: {formato}")

    def _aplicar_filtros(self, filtros: Dict[str, Any]):
        """
        Aplica filtros a los registros
        """
        queryset = RegistroDato.objects.select_related('archivo')

        if 'archivo_id' in filtros and filtros['archivo_id']:
            queryset = queryset.filter(archivo_id=filtros['archivo_id'])

        if 'anio' in filtros and filtros['anio']:
            queryset = queryset.filter(anio=filtros['anio'])

        if 'dependencia' in filtros and filtros['dependencia']:
            queryset = queryset.filter(dependencia__icontains=filtros['dependencia'])

        if 'indicador' in filtros and filtros['indicador']:
            queryset = queryset.filter(indicador__icontains=filtros['indicador'])

        return queryset

    def _exportar_excel(
            self,
            registros,
            incluir_metadatos: bool
    ) -> Tuple[ContentFile, str, str]:
        """
        Exporta datos a Excel
        """
        # Preparar datos
        datos_excel = []

        for registro in registros:
            fila = {
                'ID': registro.id,
                'Archivo': registro.archivo.nombre_archivo,
                'Número Fila': registro.numero_fila,
                'Año': registro.anio,
                'Dependencia': registro.dependencia,
                'Indicador': registro.indicador,
                'Valor': registro.valor,
                'Fecha Creación': registro.fecha_creacion
            }

            # Agregar datos JSON como columnas
            if registro.datos:
                for key, value in registro.datos.items():
                    if key not in fila:
                        fila[key] = value

            datos_excel.append(fila)

        # Crear DataFrame
        df = pd.DataFrame(datos_excel)

        # Guardar en memoria
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Datos', index=False)

            # Agregar hoja de metadatos si se solicita
            if incluir_metadatos:
                metadatos = self._generar_metadatos(registros)
                df_meta = pd.DataFrame([metadatos])
                df_meta.to_excel(writer, sheet_name='Metadatos', index=False)

        buffer.seek(0)
        archivo = ContentFile(buffer.read())
        content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        extension = 'xlsx'

        return archivo, content_type, extension

    def _exportar_csv(self, registros) -> Tuple[ContentFile, str, str]:
        """
        Exporta datos a CSV
        """
        # Preparar datos
        datos_csv = []

        for registro in registros:
            fila = {
                'ID': registro.id,
                'Archivo': registro.archivo.nombre_archivo,
                'Número Fila': registro.numero_fila,
                'Año': registro.anio,
                'Dependencia': registro.dependencia,
                'Indicador': registro.indicador,
                'Valor': registro.valor,
                'Fecha Creación': registro.fecha_creacion
            }

            # Agregar datos JSON como columnas
            if registro.datos:
                for key, value in registro.datos.items():
                    if key not in fila:
                        fila[key] = value

            datos_csv.append(fila)

        # Crear DataFrame
        df = pd.DataFrame(datos_csv)

        # Guardar en memoria
        buffer = BytesIO()
        df.to_csv(buffer, index=False, encoding='utf-8')
        buffer.seek(0)

        archivo = ContentFile(buffer.read())
        content_type = 'text/csv'
        extension = 'csv'

        return archivo, content_type, extension

    def _exportar_json(
            self,
            registros,
            incluir_metadatos: bool
    ) -> Tuple[ContentFile, str, str]:
        """
        Exporta datos a JSON
        """
        # Preparar datos
        datos_json = []

        for registro in registros:
            dato = {
                'id': registro.id,
                'archivo': {
                    'id': registro.archivo.id,
                    'nombre': registro.archivo.nombre_archivo
                },
                'numero_fila': registro.numero_fila,
                'anio': registro.anio,
                'dependencia': registro.dependencia,
                'indicador': registro.indicador,
                'valor': float(registro.valor) if registro.valor else None,
                'datos': registro.datos,
                'fecha_creacion': registro.fecha_creacion.isoformat()
            }
            datos_json.append(dato)

        # Crear estructura completa
        resultado = {
            'total': len(datos_json),
            'datos': datos_json
        }

        # Agregar metadatos si se solicita
        if incluir_metadatos:
            resultado['metadatos'] = self._generar_metadatos(registros)

        # Convertir a JSON
        json_str = json.dumps(resultado, indent=2, ensure_ascii=False)

        archivo = ContentFile(json_str.encode('utf-8'))
        content_type = 'application/json'
        extension = 'json'

        return archivo, content_type, extension

    def _generar_metadatos(self, registros) -> Dict[str, Any]:
        """
        Genera metadatos sobre los datos exportados
        """
        return {
            'total_registros': registros.count(),
            'archivos_unicos': len(set(r.archivo.id for r in registros)),
            'anos_disponibles': sorted(list(set(
                r.anio for r in registros if r.anio
            ))),
            'dependencias_unicas': len(set(
                r.dependencia for r in registros if r.dependencia
            )),
            'indicadores_unicos': len(set(
                r.indicador for r in registros if r.indicador
            )),
            'usuario_exportacion': self.usuario.get_full_name(),
            'fecha_exportacion': pd.Timestamp.now().isoformat()
        }

    def validar_formato(self, formato: str) -> bool:
        """
        Valida que el formato de exportación sea válido
        """
        formatos_validos = ['excel', 'csv', 'json']
        return formato.lower() in formatos_validos

    def obtener_formatos_disponibles(self) -> list:
        """
        Retorna la lista de formatos de exportación disponibles
        """
        return [
            {
                'formato': 'excel',
                'extension': 'xlsx',
                'descripcion': 'Microsoft Excel',
                'mime_type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            },
            {
                'formato': 'csv',
                'extension': 'csv',
                'descripcion': 'Comma Separated Values',
                'mime_type': 'text/csv'
            },
            {
                'formato': 'json',
                'extension': 'json',
                'descripcion': 'JavaScript Object Notation',
                'mime_type': 'application/json'
            }
        ]