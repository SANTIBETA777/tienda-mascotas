import base64
import re
import tempfile
import unittest
import zlib
from datetime import date, datetime
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock, Mock, call, patch

from openpyxl import load_workbook

from models import Pagina, Producto, User
from services.api_client import ApiClient, ApiConnectionError, ApiHttpError, ApiResponse, ApiResponseError
from services.movimientos_service import FiltrosMovimiento, MovimientosService
from services.offline import LocalCopies, OfflineApiClient
from services.productos_service import ProductosService
from services.reportes_service import ReportesService
from services.resumen_service import ResumenService
from test_movimientos_service import movimiento_json
from test_productos_service import producto_json
from ui.screens.historial import HistorialScreen


def pagina(movimientos, *, actual=1, ultima=1, total=None):
    return ApiResponse(200, {
        "data": movimientos,
        "meta": {"current_page": actual, "last_page": ultima, "total": len(movimientos) if total is None else total},
    })


def resumen():
    return ApiResponse(200, {"data": {
        "total_categorias": 4, "total_productos": 8, "productos_disponibles": 6, "productos_agotados": 2,
        "total_unidades": 42, "valor_total_inventario": "1451200.55",
        "total_movimientos_entrada": 75, "total_movimientos_salida": 60,
    }})


def servicio(cliente):
    movimientos = MovimientosService(cliente)
    return ReportesService(movimientos, ResumenService(cliente, movimientos))


class ReportesTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.cliente = Mock(spec=ApiClient)
        self.reportes = servicio(self.cliente)

    def contenido_pdf(self, archivo):
        self.assertTrue(archivo.startswith(b"%PDF-"))
        self.assertTrue(archivo.rstrip().endswith(b"%%EOF"))
        xref = re.search(rb"startxref\s+(\d+)", archivo)
        self.assertIsNotNone(xref)
        self.assertTrue(archivo[int(xref[1]):].startswith(b"xref"))
        flujos = re.findall(rb"stream\r?\n(.*?)endstream", archivo, re.DOTALL)
        return [zlib.decompress(base64.a85decode(flujo.strip(), adobe=True)) for flujo in flujos]

    async def test_excel_aplica_filtros_todas_las_paginas_y_formatos(self):
        filtros = FiltrosMovimiento(9, "salida", date(2026, 12, 1), date(2026, 12, 10))
        primero = movimiento_json() | {
            "id": 12, "tipo": "salida", "cantidad": 3, "producto_nombre": "=1+2",
            "created_at": "2026-12-10T14:30:00-05:00", "motivo": "Revisión",
        }
        segundo = primero | {"id": 11, "cantidad": 7}
        self.cliente.request.side_effect = [
            pagina([primero], ultima=2, total=2), pagina([segundo], actual=2, ultima=2, total=2), resumen(),
        ]

        archivo = await self.reportes.exportar("xlsx", filtros, "Alimento")
        params = {"producto_id": 9, "tipo": "salida", "desde": "2026-12-01", "hasta": "2026-12-10", "per_page": 100}
        self.cliente.request.assert_has_awaits([
            call("GET", "movimientos-inventario", params=params | {"page": 1}),
            call("GET", "movimientos-inventario", params=params | {"page": 2}), call("GET", "resumen"),
        ])
        libro = load_workbook(BytesIO(archivo))
        self.addCleanup(libro.close)
        self.assertEqual(libro.sheetnames, ["Indicadores", "Historial"])
        historial = libro["Historial"]
        self.assertEqual(historial.freeze_panes, "A2")
        self.assertEqual(historial.auto_filter.ref, "A1:F3")
        self.assertEqual(list(historial.values)[1:3], [
            (12, datetime(2026, 12, 10, 19, 30), "=1+2", "Salida", 3, "Revisión"),
            (11, datetime(2026, 12, 10, 19, 30), "=1+2", "Salida", 7, "Revisión"),
        ])
        self.assertEqual(historial["C2"].data_type, "s")
        self.assertEqual(historial["E2"].number_format, "#,##0")
        indicadores = libro["Indicadores"]
        self.assertEqual(indicadores["B4"].value, "Alimento")
        valores = dict(fila for fila in indicadores.values if len(fila) == 2)
        self.assertEqual(valores["Unidades de salida"], 10)
        self.assertEqual(valores["Balance de unidades"], -10)
        self.assertEqual(valores["Valor del inventario"], 1451200.55)
        monto = next(fila[1] for fila in indicadores if fila[0].value == "Valor del inventario")
        self.assertIn("0.00", monto.number_format)

    async def test_pdf_valido_con_filtros_tramos_y_encabezados_repetidos(self):
        filtros = FiltrosMovimiento(tipo="entrada")
        base = movimiento_json() | {"tipo": "entrada", "cantidad": 25, "producto_nombre": "Alimento <Premium>"}
        movimientos = [base | {"id": i, "motivo": f"Ingreso {i} para control de inventario"} for i in range(1, 78)]
        self.cliente.request.side_effect = [pagina(movimientos), resumen()]
        archivo = await self.reportes.exportar("pdf", filtros)
        flujos = self.contenido_pdf(archivo)
        self.assertGreater(len(flujos), 1)
        self.assertTrue(all(b"Cantidad" in flujo for flujo in flujos))
        self.assertIn(b"Tipo: Entrada", flujos[0])
        self.assertIn(b"1.925", flujos[0])
        self.assertIn(b"1.451.200,55", flujos[0])
        self.assertRegex(flujos[0], rb"\(Alimento <\) Tj \(Premium\) Tj \(>\)")
        self.assertIn(b"Ingreso 77", flujos[-1])
        self.assertIn(rb"P\341gina 2", flujos[1])

    async def test_archivos_vacios_informan_y_conservan_el_resumen_general(self):
        for formato in ("xlsx", "pdf"):
            with self.subTest(formato=formato):
                self.cliente.request.side_effect = [pagina([]), resumen()]
                archivo = await self.reportes.exportar(formato, FiltrosMovimiento())
                if formato == "xlsx":
                    libro = load_workbook(BytesIO(archivo))
                    self.addCleanup(libro.close)
                    self.assertIn("No hay movimientos", libro["Historial"]["A2"].value)
                    self.assertEqual(libro["Indicadores"]["B8"].value, 0)
                else:
                    self.assertIn(b"No hay movimientos", self.contenido_pdf(archivo)[0])

    async def test_paginacion_incompleta_o_duplicada_impide_exportar(self):
        movimiento = movimiento_json()
        for pagina_final in (pagina([], actual=2, ultima=2, total=2),
                             pagina([movimiento], actual=2, ultima=2, total=2),
                             pagina([movimiento], actual=1, ultima=2, total=2)):
            self.cliente.request.reset_mock(side_effect=True)
            self.cliente.request.side_effect = [pagina([movimiento], ultima=2, total=2), pagina_final]
            with self.assertRaises(ApiResponseError):
                await self.reportes.exportar("pdf", FiltrosMovimiento())
            self.assertEqual(self.cliente.request.await_count, 2)

    async def test_movimiento_fuera_de_los_filtros_impide_exportar(self):
        self.cliente.request.return_value = pagina([movimiento_json() | {"tipo": "salida"}])
        with self.assertRaises(ApiResponseError):
            await self.reportes.exportar("xlsx", FiltrosMovimiento(tipo="entrada"))
        self.cliente.request.assert_awaited_once()

    async def test_exportacion_sin_red_no_utiliza_copia_parcial(self):
        with tempfile.TemporaryDirectory() as carpeta:
            cliente = OfflineApiClient(LocalCopies(Path(carpeta) / "prueba.sqlite3"))
            cliente.set_token("token-de-prueba")
            await cliente.bind(User(1, "Prueba", "empleado@example.invalid", "empleado"))
            movimientos = MovimientosService(cliente)
            cliente._send = Mock(return_value=pagina([movimiento_json()]))
            await movimientos.listar(FiltrosMovimiento(), per_page=100)
            cliente._send.side_effect = ApiConnectionError()
            with self.assertRaises(ApiConnectionError):
                await servicio(cliente).exportar("xlsx", FiltrosMovimiento())
            self.assertEqual(len((await movimientos.listar(FiltrosMovimiento(), per_page=100)).registros), 1)


class ExportacionHistorialTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.usuario = User(2, "Empleado", "empleado@example.invalid", "empleado")
        self.producto = Producto.from_json(producto_json())
        productos = Mock(spec=ProductosService)
        productos.opciones.return_value = (self.producto,)
        movimientos = Mock(spec=MovimientosService)
        movimientos.listar.return_value = Pagina((), 1, 1, 0)
        self.reportes = Mock(spec=ReportesService)
        self.reportes.exportar.return_value = b"reporte-simulado"
        self.selector = Mock(save_file=AsyncMock(return_value="reporte.pdf"))
        self.error = AsyncMock(return_value=False)
        with patch("ui.screens.historial.ft.FilePicker", return_value=self.selector):
            self.historial = HistorialScreen(
                Mock(), productos, movimientos, False, self.error, Mock(),
                reportes=self.reportes, usuario_actual=lambda: self.usuario,
            )
        await self.historial.load()

    async def test_empleado_puede_exportar_con_filtros_seleccionados(self):
        self.historial.producto.value = str(self.producto.id)
        self.historial.tipo.value = "entrada"
        await self.historial.export_pdf()
        self.reportes.exportar.assert_awaited_once_with(
            "pdf", FiltrosMovimiento(self.producto.id, "entrada"), self.producto.nombre,
        )
        self.assertEqual(self.selector.save_file.call_args.kwargs["src_bytes"], b"reporte-simulado")
        self.assertEqual(self.selector.save_file.call_args.kwargs["allowed_extensions"], ["pdf"])
        self.assertFalse(self.historial.busy)

    async def test_rango_invalido_y_permiso_denegado_no_abren_selector(self):
        self.historial._dates = {"desde": date(2026, 12, 10), "hasta": date(2026, 12, 1)}
        await self.historial.export_excel()
        self.assertTrue(self.historial.date_error.visible)
        self.reportes.exportar.assert_not_awaited()
        self.historial._dates["hasta"] = None
        error = ApiHttpError(403, None)
        self.reportes.exportar.side_effect = error
        await self.historial.export_excel()
        self.error.assert_awaited_once_with(error)
        self.assertIn("permiso", self.historial.status.text.value)
        self.selector.save_file.assert_not_awaited()

    async def test_guardado_fallido_informa_y_rehabilita_pantalla(self):
        self.selector.save_file.side_effect = OSError("Directorio de prueba")
        await self.historial.export_excel()
        self.assertIn("No se pudo guardar", self.historial.status.text.value)
        self.assertFalse(self.historial.body.disabled)

    async def test_cambio_de_sesion_durante_exportacion_no_abre_selector(self):
        async def exportar(*_args):
            self.usuario = User(3, "Otra cuenta", "otro@example.invalid", "administrador")
            return b"reporte-de-la-primera-cuenta"

        self.reportes.exportar.side_effect = exportar
        await self.historial.export_pdf()
        self.selector.save_file.assert_not_awaited()
        self.assertFalse(self.historial.busy)
