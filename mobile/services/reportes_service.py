"""Reportes de inventario generados con las lecturas autorizadas de la API v1."""

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from io import BytesIO
from typing import Literal
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.platypus.doctemplate import LayoutError

from models import Movimiento, ResumenInventario
from services.api_client import ApiResponseError
from services.movimientos_service import FiltrosMovimiento, MovimientosService
from services.offline import require_live_reads
from services.resumen_service import ResumenService
from validators import validate_rango_fechas

type FormatoReporte = Literal["xlsx", "pdf"]
type Indicador = tuple[str, int | Decimal]

_HEADERS = ("ID", "Fecha (UTC)", "Producto", "Tipo", "Cantidad", "Motivo")
_TITLE = "Tienda de Mascotas | Reporte de inventario"
_PRIMARY = "175653"
_BAND = "EDF5F4"
_EMPTY = "No hay movimientos que coincidan con los filtros."
_QUANTITY_FORMAT = "#,##0"
_MONEY_FORMAT = '"$" #,##0.00'


class ReporteError(Exception):
    """No se pudo generar un archivo de reporte."""


@dataclass(frozen=True)
class ReporteInventario:
    filtros: FiltrosMovimiento
    movimientos: tuple[Movimiento, ...]
    resumen: ResumenInventario
    generado: datetime
    producto: str | None = None

    def detalle_filtros(self) -> tuple[tuple[str, str], ...]:
        filtros = self.filtros
        return (
            ("Desde (UTC)", filtros.desde.isoformat() if filtros.desde else "Sin límite"),
            ("Hasta (UTC)", filtros.hasta.isoformat() if filtros.hasta else "Sin límite"),
            ("Producto", self.producto or (f"#{filtros.producto_id}" if filtros.producto_id else "Todos")),
            ("Tipo", filtros.tipo.capitalize() if filtros.tipo else "Todos"),
            ("Generado (UTC)", self.generado.strftime("%Y-%m-%d %H:%M:%S")),
        )

    def indicadores(self) -> tuple[tuple[str, tuple[Indicador, ...]], ...]:
        entradas = [movimiento.cantidad for movimiento in self.movimientos if movimiento.tipo == "entrada"]
        salidas = [movimiento.cantidad for movimiento in self.movimientos if movimiento.tipo == "salida"]
        resumen = self.resumen
        return (
            ("Movimientos filtrados", (
                ("Movimientos", len(self.movimientos)),
                ("Movimientos de entrada", len(entradas)),
                ("Movimientos de salida", len(salidas)),
                ("Unidades de entrada", sum(entradas)),
                ("Unidades de salida", sum(salidas)),
                ("Balance de unidades", sum(entradas) - sum(salidas)),
            )),
            ("Resumen general del sistema (sin filtros)", (
                ("Categorías", resumen.total_categorias),
                ("Productos", resumen.total_productos),
                ("Productos disponibles", resumen.productos_disponibles),
                ("Productos agotados", resumen.productos_agotados),
                ("Unidades en inventario", resumen.total_unidades),
                ("Valor del inventario", resumen.valor_total_inventario),
                ("Movimientos de entrada históricos", resumen.total_movimientos_entrada),
                ("Movimientos de salida históricos", resumen.total_movimientos_salida),
            )),
        )


class ReportesService:
    def __init__(self, movimientos: MovimientosService, resumen: ResumenService) -> None:
        self._movimientos = movimientos
        self._resumen = resumen

    async def recopilar(self, filtros: FiltrosMovimiento, producto: str | None = None) -> ReporteInventario:
        if validate_rango_fechas(filtros.desde, filtros.hasta):
            raise ValueError("El rango de fechas es inválido.")

        movimientos: dict[int, Movimiento] = {}
        with require_live_reads():
            primera = await self._movimientos.listar(filtros, per_page=100)
            for pagina in range(1, primera.ultima + 1):
                resultado = primera if pagina == 1 else await self._movimientos.listar(
                    filtros, page=pagina, per_page=100,
                )
                if (resultado.actual, resultado.ultima, resultado.total) != (pagina, primera.ultima, primera.total):
                    raise ApiResponseError(200)
                for movimiento in resultado.registros:
                    if movimiento.id in movimientos or not _coincide(movimiento, filtros):
                        raise ApiResponseError(200)
                    movimientos[movimiento.id] = movimiento
            if primera.total is None or len(movimientos) != primera.total:
                raise ApiResponseError(200)
            resumen = await self._resumen.consultar()

        return ReporteInventario(filtros, tuple(movimientos.values()), resumen, datetime.now(timezone.utc), producto)

    async def exportar(
        self, formato: FormatoReporte, filtros: FiltrosMovimiento, producto: str | None = None,
    ) -> bytes:
        reporte = await self.recopilar(filtros, producto)
        generar = generar_excel if formato == "xlsx" else generar_pdf
        try:
            return await asyncio.to_thread(generar, reporte)
        except (OSError, ValueError, LayoutError) as error:
            raise ReporteError("No se pudo generar el archivo.") from error


def _fecha(movimiento: Movimiento) -> datetime | None:
    return movimiento.created_at.astimezone(timezone.utc).replace(tzinfo=None) if movimiento.created_at else None


def _coincide(movimiento: Movimiento, filtros: FiltrosMovimiento) -> bool:
    if filtros.producto_id is not None and movimiento.producto_id != filtros.producto_id:
        return False
    if filtros.tipo is not None and movimiento.tipo != filtros.tipo:
        return False
    fecha = _fecha(movimiento)
    return (
        (filtros.desde is None or (fecha is not None and fecha.date() >= filtros.desde))
        and (filtros.hasta is None or (fecha is not None and fecha.date() <= filtros.hasta))
    )


def _fila_movimiento(movimiento: Movimiento) -> tuple[int, datetime | None, str, str, int, str]:
    return (
        movimiento.id, _fecha(movimiento), movimiento.producto_nombre, movimiento.tipo.capitalize(),
        movimiento.cantidad, movimiento.motivo,
    )


def _fila_excel(hoja, valores, *, encabezado: bool = False) -> None:
    celdas = []
    for valor in valores:
        texto = isinstance(valor, str)
        if texto:
            valor = ILLEGAL_CHARACTERS_RE.sub("", valor).replace("\ufffe", "").replace("\uffff", "")
        celda = WriteOnlyCell(hoja, value=valor)
        if texto:
            celda.data_type = "s"
        if encabezado:
            celda.font = Font(bold=True, color="FFFFFF")
            celda.fill = PatternFill("solid", fgColor=_PRIMARY)
        elif isinstance(valor, datetime):
            celda.number_format = "yyyy-mm-dd hh:mm:ss"
        elif isinstance(valor, Decimal):
            celda.number_format = _MONEY_FORMAT
        elif isinstance(valor, int):
            celda.number_format = _QUANTITY_FORMAT
        if texto:
            celda.alignment = Alignment(vertical="center", wrap_text=True)
        celdas.append(celda)
    hoja.append(celdas)


def generar_excel(reporte: ReporteInventario) -> bytes:
    libro = Workbook(write_only=True)
    libro.properties.title = _TITLE
    resumen = libro.create_sheet("Indicadores")
    resumen.column_dimensions["A"].width = 48
    resumen.column_dimensions["B"].width = 35
    _fila_excel(resumen, (_TITLE,), encabezado=True)
    for fila in reporte.detalle_filtros():
        _fila_excel(resumen, fila)
    for titulo, indicadores in reporte.indicadores():
        _fila_excel(resumen, (titulo, "Valor"), encabezado=True)
        for indicador in indicadores:
            _fila_excel(resumen, indicador)

    historial = libro.create_sheet("Historial")
    historial.freeze_panes = "A2"
    for indice, ancho in enumerate((10, 23, 34, 13, 15, 58), start=1):
        historial.column_dimensions[get_column_letter(indice)].width = ancho
    historial.auto_filter.ref = f"A1:F{len(reporte.movimientos) + 1}"
    _fila_excel(historial, _HEADERS, encabezado=True)
    for movimiento in reporte.movimientos:
        _fila_excel(historial, _fila_movimiento(movimiento))
    if not reporte.movimientos:
        _fila_excel(historial, (_EMPTY,))
    with BytesIO() as archivo:
        libro.save(archivo)
        return archivo.getvalue()


def _formato_numero(valor: int | Decimal) -> str:
    if isinstance(valor, Decimal):
        miles, fraccion = f"{valor:,.2f}".split(".")
        return f"$ {miles.replace(',', '.')},{fraccion}"
    return f"{valor:,}".replace(",", ".")


def generar_pdf(reporte: ReporteInventario) -> bytes:
    estilos = getSampleStyleSheet()
    texto = ParagraphStyle("Texto", parent=estilos["Normal"], fontSize=9, leading=12)
    numero = ParagraphStyle("Número", parent=texto, alignment=TA_RIGHT)
    encabezado = ParagraphStyle(
        "Encabezado", parent=texto, textColor=colors.white, fontName="Helvetica-Bold",
    )

    def parrafo(valor: object, estilo: ParagraphStyle = texto) -> Paragraph:
        limpio = ILLEGAL_CHARACTERS_RE.sub("", str(valor)).replace("\ufffe", "").replace("\uffff", "")
        return Paragraph(escape(limpio).replace("\n", "<br/>"), estilo)

    estilo_tabla = TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(f"#{_PRIMARY}")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor(f"#{_BAND}")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ])
    contenido = [Paragraph(_TITLE, estilos["Title"])]
    detalle = [[parrafo(f"{nombre}: {valor}") for nombre, valor in reporte.detalle_filtros()[:4]]]
    contenido.extend((Table(detalle, colWidths=(165, 165, 257, 165)), Spacer(1, 10)))
    columnas = []
    for titulo, indicadores in reporte.indicadores():
        filas = [[parrafo(titulo, encabezado), parrafo("Valor", encabezado)]]
        filas.extend([parrafo(nombre), parrafo(_formato_numero(valor), numero)] for nombre, valor in indicadores)
        columnas.append(Table(filas, colWidths=(257, 110), style=estilo_tabla))
    contenido.append(Table([columnas], colWidths=(376, 376), style=TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")])))
    contenido.append(Paragraph("Historial de movimientos", estilos["Heading2"]))

    if reporte.movimientos:
        filas = [[parrafo(nombre, encabezado) for nombre in _HEADERS]]
        for movimiento in reporte.movimientos:
            identifier, fecha, producto, tipo, cantidad, motivo = _fila_movimiento(movimiento)
            filas.append([
                parrafo(identifier, numero), parrafo(fecha.isoformat(sep=" ", timespec="seconds") if fecha else "—"),
                parrafo(producto), parrafo(tipo), parrafo(_formato_numero(cantidad), numero), parrafo(motivo),
            ])
        contenido.append(LongTable(
            filas, colWidths=(49, 123, 166, 59, 65, 290), repeatRows=1, style=estilo_tabla, splitInRow=1,
        ))
    else:
        contenido.append(parrafo(_EMPTY))

    def pie(pagina, documento) -> None:
        pagina.setFont("Helvetica", 9)
        pagina.setFillColor(colors.HexColor(f"#{_PRIMARY}"))
        pagina.drawString(36, 22, f"Tienda de Mascotas  |  {reporte.generado:%Y-%m-%d %H:%M:%S} UTC")
        pagina.drawRightString(documento.pagesize[0] - 36, 22, f"Página {pagina.getPageNumber()}")

    with BytesIO() as archivo:
        documento = SimpleDocTemplate(
            archivo, pagesize=landscape(A4), title=_TITLE, author="Tienda de Mascotas",
            topMargin=28, bottomMargin=42, leftMargin=36, rightMargin=36,
        )
        documento.build(contenido, onFirstPage=pie, onLaterPages=pie)
        return archivo.getvalue()
