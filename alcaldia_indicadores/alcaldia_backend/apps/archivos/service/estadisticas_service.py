from django.db.models import Count, Q
from django.core.paginator import Paginator
from typing import Dict, List, Any, Optional
import logging

from ..models import ArchivoExcel, RegistroDato

logger = logging.getLogger(__name__)


class EstadisticasService:
    """
    Servicio para generar estadísticas y datos de gráficos
    """

    @staticmethod
    def obtener_estadisticas_generales() -> Dict:
        """
        Obtiene estadísticas generales del sistema
        """
        try:
            total_archivos = ArchivoExcel.objects.count()
            total_registros = RegistroDato.objects.count()
            archivos_procesados = ArchivoExcel.objects.filter(procesado=True).count()

            # Obtener dependencias y años únicos
            dependencias = RegistroDato.objects.values_list(
                'dependencia', flat=True
            ).distinct()
            dependencias_disponibles = [dep for dep in dependencias if dep]

            anos = RegistroDato.objects.values_list('anio', flat=True).distinct()
            anos_disponibles = [ano for ano in anos if ano]

            return {
                'total_archivos': total_archivos,
                'total_registros': total_registros,
                'archivos_procesados': archivos_procesados,
                'dependencias_unicas': len(dependencias_disponibles),
                'anos_disponibles': sorted(anos_disponibles),
                'dependencias_disponibles': sorted(dependencias_disponibles)
            }

        except Exception as e:
            logger.error(f"Error al obtener estadísticas: {str(e)}")
            return {
                'total_archivos': 0,
                'total_registros': 0,
                'archivos_procesados': 0,
                'dependencias_unicas': 0,
                'anos_disponibles': [],
                'dependencias_disponibles': []
            }

    @staticmethod
    def resumen_archivo(archivo_id: int) -> Dict:
        """
        Genera un resumen estadístico de un archivo específico
        """
        try:
            archivo = ArchivoExcel.objects.get(id=archivo_id)
            registros = RegistroDato.objects.filter(archivo=archivo)

            resumen = {
                'nombre_archivo': archivo.nombre_archivo,
                'total_registros': registros.count(),
                'fecha_subida': archivo.fecha_subida,
                'columnas_disponibles': archivo.columnas_disponibles,
                'anos_disponibles': list(
                    registros.values_list('anio', flat=True).distinct()
                ),
                'dependencias_disponibles': list(
                    registros.values_list('dependencia', flat=True).distinct()
                ),
                'indicadores_disponibles': list(
                    registros.values_list('indicador', flat=True).distinct()
                )
            }

            # Limpiar valores None
            for key in ['anos_disponibles', 'dependencias_disponibles', 'indicadores_disponibles']:
                resumen[key] = [item for item in resumen[key] if item is not None]

            return resumen

        except ArchivoExcel.DoesNotExist:
            raise
        except Exception as e:
            logger.error(f"Error al obtener resumen: {str(e)}")
            return {}

    @staticmethod
    def obtener_valores_unicos(campo: str, archivo_id: Optional[int] = None) -> List[str]:
        """
        Obtiene valores únicos de un campo específico
        """
        try:
            queryset = RegistroDato.objects.all()

            if archivo_id:
                queryset = queryset.filter(archivo_id=archivo_id)

            # Campos extraídos directamente
            if campo in ['anio', 'dependencia', 'indicador']:
                valores = queryset.values_list(campo, flat=True).distinct()
                return [str(v) for v in valores if v is not None]

            # Buscar en el campo JSON
            registros = queryset.values_list('datos', flat=True)
            valores_unicos = set()

            for datos in registros:
                if isinstance(datos, dict):
                    # Buscar case-insensitive
                    for key, value in datos.items():
                        if key.lower() == campo.lower() and value is not None:
                            valores_unicos.add(str(value))

            return sorted(list(valores_unicos))

        except Exception as e:
            logger.error(f"Error al obtener valores únicos: {str(e)}")
            return []

    @staticmethod
    def filtrar_registros(filtros: Dict) -> 'QuerySet':
        """
        Filtra registros según los criterios especificados
        """
        from apps.archivos.models import RegistroDato

        queryset = RegistroDato.objects.select_related('archivo')

        # Usar último archivo si no se especifica
        if 'archivo_id' not in filtros:
            ultimo_archivo = ArchivoExcel.objects.order_by('-fecha_subida').first()
            if ultimo_archivo:
                filtros['archivo_id'] = ultimo_archivo.id

        # Filtros básicos
        if 'archivo_id' in filtros:
            queryset = queryset.filter(archivo_id=filtros['archivo_id'])

        if 'anio' in filtros:
            queryset = queryset.filter(anio=filtros['anio'])

        if 'dependencia' in filtros:
            queryset = queryset.filter(dependencia__icontains=filtros['dependencia'])

        if 'indicador' in filtros:
            queryset = queryset.filter(indicador__icontains=filtros['indicador'])

        # Búsqueda por texto en campos JSON
        if 'busqueda_texto' in filtros:
            busqueda = filtros['busqueda_texto']
            campo = busqueda.get('campo')
            valor = busqueda.get('valor')

            if campo and valor:
                # Búsqueda case-insensitive que contiene el texto
                queryset = queryset.filter(
                    datos__has_key=campo
                ).extra(
                    where=["LOWER(datos->>%s) LIKE LOWER(%s)"],
                    params=[campo, f'%{valor}%']
                )

        return queryset

    @staticmethod
    def datos_para_grafico(tipo_grafico: str, filtros: Dict) -> Dict:
        """
        Genera datos para gráficos con filtros
        """
        try:
            # Obtener registros filtrados
            registros = EstadisticasService.filtrar_registros(filtros)

            # Extraer nombre del campo del tipo de gráfico
            campo = tipo_grafico.replace('por_', '').replace('_', ' ')

            # Agrupar por campos estándar o dinámicos
            if campo in ['dependencia', 'anio', 'indicador']:
                # Campos estándar
                conteo = registros.values(campo).annotate(
                    total=Count('id')
                ).order_by('-total')

                labels = [str(c[campo]) for c in conteo if c[campo]]
                values = [c['total'] for c in conteo if c[campo]]

            else:
                # Campos dinámicos del JSON
                json_agrupado = {}

                for r in registros:
                    if r.datos and isinstance(r.datos, dict):
                        # Buscar el campo (case-insensitive)
                        valor = None

                        if campo in r.datos:
                            valor = r.datos[campo]
                        else:
                            # Buscar case-insensitive
                            for key, val in r.datos.items():
                                if key.lower() == campo.lower():
                                    valor = val
                                    break

                        if valor is not None:
                            # Convertir a string
                            if isinstance(valor, (list, dict)):
                                valor = str(valor)
                            elif isinstance(valor, (int, float)):
                                valor = str(valor)
                            else:
                                valor = str(valor).strip()

                            if valor:  # Solo contar valores no vacíos
                                json_agrupado[valor] = json_agrupado.get(valor, 0) + 1

                # Ordenar y limitar a top 20
                items_ordenados = sorted(
                    json_agrupado.items(),
                    key=lambda x: x[1],
                    reverse=True
                )[:20]

                labels = [str(item[0]) for item in items_ordenados]
                values = [item[1] for item in items_ordenados]

            return {
                'labels': labels,
                'values': values,
                'title': f"Registros por {campo.title()}",
                'total_registros': sum(values) if values else 0
            }

        except Exception as e:
            logger.error(f"Error al generar datos de gráfico: {str(e)}")
            return {
                'labels': [],
                'values': [],
                'title': 'Error',
                'total_registros': 0
            }

    @staticmethod
    def buscar_registros(
            termino: str = '',
            filtros: Dict = None,
            page: int = 1,
            page_size: int = 20
    ) -> Dict:
        """
        Búsqueda avanzada de registros con paginación
        """
        try:
            # Construir queryset
            queryset = RegistroDato.objects.select_related('archivo')

            # Aplicar filtros básicos
            if filtros:
                queryset = EstadisticasService.filtrar_registros(filtros)

            # Búsqueda por término
            if termino:
                queryset = queryset.filter(
                    Q(indicador__icontains=termino) |
                    Q(dependencia__icontains=termino) |
                    Q(archivo__nombre_archivo__icontains=termino)
                )

            # Paginación
            paginator = Paginator(queryset, page_size)
            registros_paginados = paginator.get_page(page)

            # Serializar datos manualmente
            resultados = []
            for registro in registros_paginados:
                resultados.append({
                    'id': registro.id,
                    'archivo_id': registro.archivo.id,
                    'archivo_nombre': registro.archivo.nombre_archivo,
                    'numero_fila': registro.numero_fila,
                    'datos': registro.datos,
                    'anio': registro.anio,
                    'dependencia': registro.dependencia,
                    'indicador': registro.indicador,
                    'valor': float(registro.valor) if registro.valor else None
                })

            return {
                'resultados': resultados,
                'total': paginator.count,
                'paginas': paginator.num_pages,
                'pagina_actual': page,
                'tiene_siguiente': registros_paginados.has_next(),
                'tiene_anterior': registros_paginados.has_previous()
            }

        except Exception as e:
            logger.error(f"Error en búsqueda: {str(e)}")
            return {
                'resultados': [],
                'total': 0,
                'paginas': 0,
                'pagina_actual': page,
                'tiene_siguiente': False,
                'tiene_anterior': False
            }