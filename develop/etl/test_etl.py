import csv
import tempfile
import unittest
from pathlib import Path

from etl import EXPECTED_COLUMNS, iter_rows, validate_header
from transform import SourceConsistency, normalize_row, parse_schedule


def valid_payload() -> dict[str, str]:
    return {
        "inscripcion_id": "00000000-0000-4000-8000-000000000001",
        "institucion": "Institucion de prueba",
        "institucion_slug": "institucion-prueba",
        "alumno_matricula": "MAT-TEST-1",
        "alumno_nombre": "Alumno de prueba",
        "alumno_email": "alumno@example.test",
        "area": "Tecnologia",
        "curso_clave": "TEC-TEST",
        "curso": "Curso de prueba",
        "grupo_codigo": "GRP-TEST",
        "periodo": "2026-1",
        "profesor": "Profesor de prueba",
        "ubicacion": "",
        "horario": "Lun 08:00-10:00; Mié 08:00-10:00",
        "cupo_maximo": "10",
        "cupo_ocupado_grupo": "2",
        "precio_grupo": "120.00",
        "estado_inscripcion": "apartada",
        "resultado": "aprobado",
        "motivo_baja": "",
        "apartada_hasta": "",
        "fecha_inscripcion": "2026-01-02T10:00:00-06:00",
        "pago_id": "00000000-0000-4000-8000-000000000002",
        "pasarela": "manual",
        "metodo": "efectivo",
        "pasarela_tx_id": "",
        "referencia_pago": "",
        "monto": "120.00",
        "monto_reembolsado": "0.00",
        "estado_pago": "pagado",
        "fecha_vencimiento": "",
        "fecha_pago": "2026-01-02T10:05:00-06:00",
    }


class CsvContractTests(unittest.TestCase):
    def write_csv(self, columns: list[str], rows: list[list[str]]) -> Path:
        temporary_file = tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8-sig", newline="", delete=False
        )
        self.addCleanup(Path(temporary_file.name).unlink, missing_ok=True)
        with temporary_file:
            writer = csv.writer(temporary_file)
            writer.writerow(columns)
            writer.writerows(rows)
        return Path(temporary_file.name)

    def test_accepts_expected_header_and_streams_rows(self) -> None:
        columns = list(EXPECTED_COLUMNS)
        values = ["valor"] * len(columns)
        path = self.write_csv(columns, [values])

        validate_header(path)

        rows = list(iter_rows(path))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], 2)
        self.assertEqual(rows[0][1]["alumno_nombre"], "valor")

    def test_rejects_repeated_header_columns(self) -> None:
        columns = list(EXPECTED_COLUMNS)
        columns[-1] = columns[0]
        path = self.write_csv(columns, [])

        with self.assertRaisesRegex(ValueError, "repetidas"):
            validate_header(path)

    def test_rejects_missing_header_columns(self) -> None:
        path = self.write_csv(list(EXPECTED_COLUMNS[:-1]), [])

        with self.assertRaisesRegex(ValueError, "no coincide"):
            validate_header(path)

    def test_rejects_rows_with_wrong_field_count(self) -> None:
        path = self.write_csv(list(EXPECTED_COLUMNS), [["valor"]])

        with self.assertRaisesRegex(ValueError, "Fila 2"):
            list(iter_rows(path))


class TransformationTests(unittest.TestCase):
    def test_normalizes_schedule_state_and_cash_method(self) -> None:
        row = normalize_row(valid_payload(), 2)

        self.assertEqual(
            row.schedule,
            [
                {"dia": "lunes", "inicio": "08:00", "fin": "10:00"},
                {"dia": "miércoles", "inicio": "08:00", "fin": "10:00"},
            ],
        )
        self.assertEqual(row.enrollment_status, "apartado")
        self.assertEqual(row.payment_method, "efectivo")

    def test_rejects_unknown_schedule_and_refund_over_amount(self) -> None:
        with self.assertRaisesRegex(ValueError, "horario"):
            parse_schedule("Dom 08:00-10:00", 2)

        payload = valid_payload()
        payload["monto_reembolsado"] = "121.00"
        with self.assertRaisesRegex(ValueError, "excede monto"):
            normalize_row(payload, 2)

    def test_rejects_duplicate_ids_and_conflicting_group_attributes(self) -> None:
        first = normalize_row(valid_payload(), 2)
        consistency = SourceConsistency()
        consistency.add(first, 2)

        with self.assertRaisesRegex(ValueError, "inscripcion_id"):
            consistency.add(first, 3)

        changed_payload = valid_payload()
        changed_payload["inscripcion_id"] = (
            "00000000-0000-4000-8000-000000000003"
        )
        changed_payload["pago_id"] = "00000000-0000-4000-8000-000000000004"
        changed_payload["ubicacion"] = "Aula 2"
        changed = normalize_row(changed_payload, 4)
        with self.assertRaisesRegex(ValueError, "inconsistentes"):
            consistency.add(changed, 4)


if __name__ == "__main__":
    unittest.main()
