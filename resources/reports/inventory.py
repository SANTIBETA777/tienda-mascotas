import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "mobile"))

from models import Movimiento, ResumenInventario
from services.movimientos_service import FiltrosMovimiento
from services.reportes_service import ReporteInventario, generar_excel, generar_pdf


def main() -> None:
    exporters = {"xlsx": generar_excel, "pdf": generar_pdf}
    export = exporters[sys.argv[1]]
    payload = json.load(sys.stdin.buffer)
    filters = payload["filters"]
    report = ReporteInventario(
        FiltrosMovimiento(
            producto_id=filters.get("producto_id"),
            tipo=filters.get("tipo"),
            desde=date.fromisoformat(filters["desde"]) if "desde" in filters else None,
            hasta=date.fromisoformat(filters["hasta"]) if "hasta" in filters else None,
        ),
        tuple(Movimiento.from_json(row) for row in payload["rows"]),
        ResumenInventario.from_json(payload["summary"]),
        datetime.now(timezone.utc),
        payload["product"],
    )
    sys.stdout.buffer.write(export(report))


if __name__ == "__main__":
    main()
