import pandas as pd
from io import BytesIO
from typing import Dict, Any, Tuple, Optional
from django.core.files.base import ContentFile
from django.utils import timezone
from django.db.models import Q
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt

from ..models import ReporteGenerado
from apps.archivos.models import ArchivoExcel, RegistroDato
from apps.authentication.models import CustomUser


class ReporteService:
    """
    Servicio para gestión de reportes
    """

    def __init__(self, usuario):
        self.usuario = usuario

    def obtener_reportes_usuario(self, tipo_reporte: Optional[str] = None):
        """
        Obtiene los reportes del usuario
        """
        queryset = ReporteGenerado.objects.all()

        # Filtrar por usuario si no es admin
        if not self.usuario.role == 'admin':
            queryset = queryset.filter(usuario_generador=self.usuario)

        # Filtrar por tipo si se especifica
        if tipo_reporte:
            queryset = queryset.filter(tipo_reporte=tipo_reporte)

        return queryset.order_by('-fecha_generacion')

    def obtener_reporte(self, reporte_id: int) -> ReporteGenerado:
        """
        Obtiene un reporte específico
        """
        queryset = self.obtener_reportes_usuario()
        return queryset.get(id=reporte_id)

    def eliminar_reporte(self, reporte_id: int) -> bool:
        """
        Elimina un reporte
        """
        try:
            reporte = self.obtener_reporte(reporte_id)

            # Verificar permisos
            if reporte.usuario_generador != self.usuario and self.usuario.role != 'admin':
                raise PermissionError("No tienes permisos para eliminar este reporte")

            # Eliminar archivo físico si existe
            if reporte.archivo_generado:
                reporte.archivo_generado.delete()

            reporte.delete()
            return True

        except Exception as e:
            raise Exception(f"Error al eliminar reporte: {str(e)}")

    def generar_reporte_pdf(
            self,
            titulo: str,
            descripcion: str = '',
            filtros: Dict[str, Any] = None,
            incluir_graficos: bool = True
    ) -> ReporteGenerado:
        """
        Genera un reporte en formato PDF
        """
        try:
            filtros = filtros or {}

            # Aplicar filtros y obtener datos
            registros = self._aplicar_filtros(filtros)

            # Generar PDF
            pdf_file = self._crear_pdf(
                titulo=titulo,
                descripcion=descripcion,
                registros=registros,
                incluir_graficos=incluir_graficos,
                filtros=filtros
            )

            # Guardar reporte en BD
            reporte = self._guardar_reporte(
                titulo=titulo,
                descripcion=descripcion,
                tipo_reporte='pdf',
                archivo=pdf_file,
                filtros=filtros,
                registros=registros
            )

            return reporte

        except Exception as e:
            raise Exception(f"Error al generar reporte PDF: {str(e)}")

    def generar_reporte_excel(
            self,
            titulo: str,
            descripcion: str = '',
            filtros: Dict[str, Any] = None
    ) -> ReporteGenerado:
        """
        Genera un reporte en formato Excel
        """
        try:
            filtros = filtros or {}

            # Aplicar filtros y obtener datos
            registros = self._aplicar_filtros(filtros)

            # Generar Excel
            excel_file = self._crear_excel(
                titulo=titulo,
                registros=registros,
                filtros=filtros
            )

            # Guardar reporte en BD
            reporte = self._guardar_reporte(
                titulo=titulo,
                descripcion=descripcion,
                tipo_reporte='excel',
                archivo=excel_file,
                filtros=filtros,
                registros=registros
            )

            return reporte

        except Exception as e:
            raise Exception(f"Error al generar reporte Excel: {str(e)}")

    def _aplicar_filtros(self, filtros: Dict[str, Any]):
        """
        Aplica filtros a los registros
        """
        queryset = RegistroDato.objects.select_related('archivo')

        if 'archivo_ids' in filtros and filtros['archivo_ids']:
            queryset = queryset.filter(archivo_id__in=filtros['archivo_ids'])

        if 'anio' in filtros and filtros['anio']:
            queryset = queryset.filter(anio=filtros['anio'])

        if 'dependencia' in filtros and filtros['dependencia']:
            queryset = queryset.filter(dependencia__icontains=filtros['dependencia'])

        if 'indicador' in filtros and filtros['indicador']:
            queryset = queryset.filter(indicador__icontains=filtros['indicador'])

        return queryset

    def _crear_pdf(
            self,
            titulo: str,
            descripcion: str,
            registros,
            incluir_graficos: bool,
            filtros: Dict[str, Any]
    ) -> ContentFile:
        """
        Crea el archivo PDF
        """
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4)
        story = []

        # Estilos
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=30,
            alignment=TA_CENTER
        )

        # Título
        story.append(Paragraph(titulo, title_style))
        story.append(Spacer(1, 12))

        # Descripción
        if descripcion:
            story.append(Paragraph(descripcion, styles['Normal']))
            story.append(Spacer(1, 12))

        # Información del reporte
        info_data = [
            ['Generado por:', self.usuario.get_full_name()],
            ['Fecha:', timezone.now().strftime('%d/%m/%Y %H:%M')],
            ['Total registros:', str(registros.count())],
        ]

        if filtros.get('anio'):
            info_data.append(['Año:', str(filtros['anio'])])
        if filtros.get('dependencia'):
            info_data.append(['Dependencia:', filtros['dependencia']])

        info_table = Table(info_data, colWidths=[2 * inch, 3 * inch])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))

        story.append(info_table)
        story.append(Spacer(1, 20))

        # Tabla de datos (primeros 100 registros)
        if registros.exists():
            story.append(Paragraph("Datos del Reporte", styles['Heading2']))
            story.append(Spacer(1, 12))

            datos_limitados = registros[:100]
            headers = ['Archivo', 'Año', 'Dependencia', 'Indicador']
            data = [headers]

            for registro in datos_limitados:
                row = [
                    registro.archivo.nombre_archivo[:30] + '...' if len(
                        registro.archivo.nombre_archivo) > 30 else registro.archivo.nombre_archivo,
                    str(registro.anio) if registro.anio else '',
                    registro.dependencia[:30] + '...' if registro.dependencia and len(
                        registro.dependencia) > 30 else registro.dependencia or '',
                    registro.indicador[:40] + '...' if registro.indicador and len(
                        registro.indicador) > 40 else registro.indicador or ''
                ]
                data.append(row)

            table = Table(data, colWidths=[2 * inch, 0.8 * inch, 1.5 * inch, 2 * inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 8),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))

            story.append(table)

            if registros.count() > 100:
                story.append(Spacer(1, 12))
                story.append(Paragraph(
                    f"Mostrando los primeros 100 registros de {registros.count()} total.",
                    styles['Normal']
                ))

        # Construir PDF
        doc.build(story)
        buffer.seek(0)

        return ContentFile(buffer.read())

    def _crear_excel(
            self,
            titulo: str,
            registros,
            filtros: Dict[str, Any]
    ) -> ContentFile:
        """
        Crea el archivo Excel
        """
        datos_excel = []

        for registro in registros:
            fila = {
                'Archivo': registro.archivo.nombre_archivo,
                'Número Fila': registro.numero_fila,
                'Año': registro.anio,
                'Dependencia': registro.dependencia,
                'Indicador': registro.indicador,
                'Valor': registro.valor,
                'Fecha Subida': registro.archivo.fecha_subida,
                'Usuario Subida': registro.archivo.usuario_subida.get_full_name()
            }

            # Agregar datos JSON como columnas adicionales
            if registro.datos:
                for key, value in registro.datos.items():
                    if key not in fila:
                        fila[f"Data_{key}"] = value

            datos_excel.append(fila)

        # Crear DataFrame
        df = pd.DataFrame(datos_excel)

        # Guardar en memoria
        buffer = BytesIO()
        with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Datos', index=False)

            # Agregar hoja de resumen
            resumen_data = {
                'Métrica': ['Total Registros', 'Archivos Incluidos', 'Dependencias Únicas', 'Años Únicos'],
                'Valor': [
                    registros.count(),
                    len(set(r.archivo.id for r in registros)),
                    len(set(r.dependencia for r in registros if r.dependencia)),
                    len(set(r.anio for r in registros if r.anio))
                ]
            }

            pd.DataFrame(resumen_data).to_excel(writer, sheet_name='Resumen', index=False)

        buffer.seek(0)
        return ContentFile(buffer.read())

    def _guardar_reporte(
            self,
            titulo: str,
            descripcion: str,
            tipo_reporte: str,
            archivo: ContentFile,
            filtros: Dict[str, Any],
            registros
    ) -> ReporteGenerado:
        """
        Guarda el reporte en la base de datos
        """
        reporte = ReporteGenerado.objects.create(
            titulo=titulo,
            descripcion=descripcion,
            tipo_reporte=tipo_reporte,
            filtros_aplicados=filtros,
            usuario_generador=self.usuario
        )

        # Guardar archivo generado
        filename = f"reporte_{reporte.id}_{timezone.now().strftime('%Y%m%d_%H%M%S')}.{tipo_reporte}"
        reporte.archivo_generado.save(filename, archivo)

        # Relacionar archivos incluidos
        if 'archivo_ids' in filtros:
            archivos = ArchivoExcel.objects.filter(id__in=filtros['archivo_ids'])
            reporte.archivos_incluidos.set(archivos)

        # Guardar datos clave del último registro
        if registros.exists():
            ultimo = registros.last()
            reporte.datos = {
                "Dependencia": ultimo.dependencia,
                "Funcionario": getattr(ultimo, "funcionario", ""),
                "Valor": str(ultimo.valor) if ultimo.valor else "",
                "Unidad": getattr(ultimo, "unidad", ""),
                "Fecha de reporte": str(getattr(ultimo, "fecha_reporte", "")),
                "Observaciones": getattr(ultimo, "observaciones", "")
            }
            reporte.save()

        return reporte

    def obtener_estadisticas(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas de reportes
        """
        queryset = self.obtener_reportes_usuario()

        return {
            'total_reportes': queryset.count(),
            'reportes_pdf': queryset.filter(tipo_reporte='pdf').count(),
            'reportes_excel': queryset.filter(tipo_reporte='excel').count(),
            'reportes_grafico': queryset.filter(tipo_reporte='grafico').count(),
            'reportes_ultimo_mes': queryset.filter(
                fecha_generacion__gte=timezone.now() - timezone.timedelta(days=30)
            ).count(),
            'usuarios_activos': queryset.values(
                'usuario_generador'
            ).distinct().count() if self.usuario.role == 'admin' else 1
        }

    def obtener_datos_dashboard(self) -> Dict[str, Any]:
        """
        Obtiene datos para el dashboard
        """
        total_funcionarios = CustomUser.objects.filter(role='funcionario').count()
        total_reportes = ReporteGenerado.objects.count()
        ultimo_reporte = ReporteGenerado.objects.order_by('-fecha_generacion').first()

        if ultimo_reporte:
            ultimo_data = {
                "indicador": ultimo_reporte.titulo,
                "dependencia": ultimo_reporte.datos.get("Dependencia", ""),
                "funcionario": ultimo_reporte.datos.get("Funcionario", ""),
                "valor": ultimo_reporte.datos.get("Valor", ""),
                "unidad": ultimo_reporte.datos.get("Unidad", ""),
                "fecha_reporte": str(ultimo_reporte.datos.get("Fecha de reporte", "")),
                "observaciones": ultimo_reporte.datos.get("Observaciones", "")
            }
        else:
            ultimo_data = None

        return {
            "total_funcionarios": total_funcionarios,
            "total_reportes": total_reportes,
            "ultimo_reporte": ultimo_data
        }

    @staticmethod
    def obtener_content_type(tipo_reporte: str) -> str:
        """
        Obtiene el content type según el tipo de reporte
        """
        content_types = {
            'pdf': 'application/pdf',
            'excel': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'csv': 'text/csv',
            'json': 'application/json'
        }
        return content_types.get(tipo_reporte, 'application/octet-stream')