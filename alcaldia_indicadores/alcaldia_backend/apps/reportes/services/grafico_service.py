import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
from io import BytesIO
import base64
from typing import Dict, Any, List
from django.db.models import Count

from apps.archivos.models import RegistroDato
from apps.archivos.services.estadisticas_service import EstadisticasService


class GraficoService:
    """
    Servicio para generación de gráficos
    """

    def __init__(self):
        self.estadisticas_service = EstadisticasService()

    def generar_grafico(
            self,
            tipo_grafico: str,
            filtros: Dict[str, Any],
            titulo: str = 'Gráfico',
            formato: str = 'json'
    ) -> Dict[str, Any]:
        """
        Genera un gráfico según los parámetros especificados
        """
        try:
            # Obtener datos para el gráfico
            datos = self._obtener_datos_grafico(tipo_grafico, filtros)

            if not datos['labels'] or not datos['values']:
                return {
                    'labels': [],
                    'values': [],
                    'title': titulo,
                    'mensaje': 'No hay datos disponibles para graficar'
                }

            # Si se solicita formato base64, generar imagen
            if formato == 'base64':
                imagen_base64 = self._generar_imagen_grafico(
                    datos=datos,
                    tipo_grafico=self._determinar_tipo_chart(tipo_grafico),
                    titulo=titulo
                )
                return {
                    'grafico': imagen_base64,
                    'datos': datos,
                    'title': titulo
                }

            # Retornar solo datos
            return {
                'labels': datos['labels'],
                'values': datos['values'],
                'title': titulo,
                'total_registros': datos.get('total_registros', sum(datos['values']))
            }

        except Exception as e:
            raise Exception(f"Error al generar gráfico: {str(e)}")

    def _obtener_datos_grafico(
            self,
            tipo_grafico: str,
            filtros: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Obtiene los datos para el gráfico según el tipo
        """
        # Usar el servicio de estadísticas para obtener datos
        return self.estadisticas_service.datos_para_grafico(tipo_grafico, filtros)

    def _determinar_tipo_chart(self, tipo_grafico: str) -> str:
        """
        Determina el tipo de gráfico a usar
        """
        if 'dependencia' in tipo_grafico or 'indicador' in tipo_grafico:
            return 'bar'
        elif 'anio' in tipo_grafico or 'tiempo' in tipo_grafico:
            return 'line'
        elif 'distribucion' in tipo_grafico or 'porcentaje' in tipo_grafico:
            return 'pie'
        else:
            return 'bar'

    def _generar_imagen_grafico(
            self,
            datos: Dict[str, Any],
            tipo_grafico: str,
            titulo: str
    ) -> str:
        """
        Genera la imagen del gráfico en formato base64
        """
        plt.figure(figsize=(10, 6))

        if tipo_grafico == 'bar':
            plt.bar(datos['labels'], datos['values'])
            plt.xticks(rotation=45, ha='right')
        elif tipo_grafico == 'line':
            plt.plot(datos['labels'], datos['values'], marker='o')
            plt.grid(True)
            plt.xticks(rotation=45, ha='right')
        elif tipo_grafico == 'pie':
            plt.pie(datos['values'], labels=datos['labels'], autopct='%1.1f%%')
            plt.axis('equal')
        elif tipo_grafico == 'scatter':
            plt.scatter(range(len(datos['labels'])), datos['values'])
            plt.xticks(range(len(datos['labels'])), datos['labels'], rotation=45, ha='right')

        plt.title(titulo)
        if tipo_grafico != 'pie':
            plt.xlabel('Categorías')
            plt.ylabel('Valores')

        plt.tight_layout()

        # Convertir a base64
        buffer = BytesIO()
        plt.savefig(buffer, format='png', dpi=300, bbox_inches='tight')
        buffer.seek(0)

        image_base64 = base64.b64encode(buffer.read()).decode()
        plt.close()

        return f"data:image/png;base64,{image_base64}"

    def generar_grafico_barras(
            self,
            datos: Dict[str, Any],
            titulo: str = 'Gráfico de Barras'
    ) -> str:
        """
        Genera un gráfico de barras
        """
        return self._generar_imagen_grafico(datos, 'bar', titulo)

    def generar_grafico_lineas(
            self,
            datos: Dict[str, Any],
            titulo: str = 'Gráfico de Líneas'
    ) -> str:
        """
        Genera un gráfico de líneas
        """
        return self._generar_imagen_grafico(datos, 'line', titulo)

    def generar_grafico_circular(
            self,
            datos: Dict[str, Any],
            titulo: str = 'Gráfico Circular'
    ) -> str:
        """
        Genera un gráfico circular (pie)
        """
        return self._generar_imagen_grafico(datos, 'pie', titulo)

    def generar_grafico_dispersion(
            self,
            datos: Dict[str, Any],
            titulo: str = 'Gráfico de Dispersión'
    ) -> str:
        """
        Genera un gráfico de dispersión
        """
        return self._generar_imagen_grafico(datos, 'scatter', titulo)

    def obtener_colores_grafico(self, cantidad: int) -> List[str]:
        """
        Genera una lista de colores para el gráfico
        """
        colores_base = [
            '#3498db',  # Azul
            '#e74c3c',  # Rojo
            '#2ecc71',  # Verde
            '#f39c12',  # Naranja
            '#9b59b6',  # Púrpura
            '#1abc9c',  # Turquesa
            '#34495e',  # Gris oscuro
            '#e67e22',  # Naranja oscuro
            '#95a5a6',  # Gris
            '#16a085',  # Verde azulado
        ]

        # Si se necesitan más colores, repetir la lista
        while len(colores_base) < cantidad:
            colores_base.extend(colores_base)

        return colores_base[:cantidad]

    def validar_datos_grafico(self, datos: Dict[str, Any]) -> bool:
        """
        Valida que los datos sean correctos para generar un gráfico
        """
        if not isinstance(datos, dict):
            return False

        if 'labels' not in datos or 'values' not in datos:
            return False

        if not isinstance(datos['labels'], list) or not isinstance(datos['values'], list):
            return False

        if len(datos['labels']) != len(datos['values']):
            return False

        if len(datos['labels']) == 0:
            return False

        return True

    def preparar_datos_para_frontend(
            self,
            datos: Dict[str, Any],
            tipo_grafico: str = 'bar'
    ) -> Dict[str, Any]:
        """
        Prepara los datos en el formato esperado por el frontend (Chart.js)
        """
        if not self.validar_datos_grafico(datos):
            return {
                'labels': [],
                'datasets': [],
                'error': 'Datos inválidos'
            }

        colores = self.obtener_colores_grafico(len(datos['labels']))

        return {
            'labels': datos['labels'],
            'datasets': [{
                'label': datos.get('title', 'Datos'),
                'data': datos['values'],
                'backgroundColor': colores,
                'borderColor': colores,
                'borderWidth': 1
            }]
        }