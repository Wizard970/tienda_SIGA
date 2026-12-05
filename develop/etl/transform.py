import re
from dataclasses import dataclass
from datetime import datetime, time
from decimal import Decimal, InvalidOperation
from typing import Any
from uuid import UUID


_WEEKDAYS = {
    "Lun": "lunes",
    "Mar": "martes",
    "Mié": "miércoles",
    "Jue": "jueves",
    "Vie": "viernes",
    "Sáb": "sábado",
}
_SCHEDULE_PART = re.compile(
    r"^(Lun|Mar|Mié|Jue|Vie|Sáb) "
    r"([0-2]\d:[0-5]\d)-([0-2]\d:[0-5]\d)$"
)
_ENROLLMENT_STATES = {
    "apartada": "apartado",
    "activa": "activa",
    "suspendida": "suspendido",
    "cancelada": "cancelada",
    "baja": "baja",
    "expirada": "expirada",
}
_PAYMENT_STATES = {"pendiente", "pagado", "fallido", "vencido", "reembolsado"}
_PAYMENT_METHODS = {"tarjeta", "spei", "oxxo", "efectivo"}
_FIELD_LIMITS = {
    "institucion": 150,
    "institucion_slug": 150,
    "alumno_matricula": 50,
    "alumno_nombre": 160,
    "alumno_email": 150,
    "area": 100,
    "curso_clave": 30,
    "curso": 150,
    "grupo_codigo": 30,
    "periodo": 50,
    "profesor": 150,
    "ubicacion": 100,
    "resultado": 30,
    "pasarela": 30,
    "pasarela_tx_id": 150,
    "referencia_pago": 60,
}


def _required(payload: dict[str, str], field: str, row_number: int) -> str:
    value = payload.get(field, "").strip()
    if not value:
        raise ValueError(f"Fila {row_number}, columna {field}: valor requerido vacío.")
    limit = _FIELD_LIMITS.get(field)
    if limit is not None and len(value) > limit:
        raise ValueError(
            f"Fila {row_number}, columna {field}: excede el máximo de {limit} caracteres."
        )
    return value


def _optional(payload: dict[str, str], field: str, row_number: int) -> str | None:
    value = payload.get(field, "").strip()
    if not value:
        return None
    limit = _FIELD_LIMITS.get(field)
    if limit is not None and len(value) > limit:
        raise ValueError(
            f"Fila {row_number}, columna {field}: excede el máximo de {limit} caracteres."
        )
    return value


def _uuid(payload: dict[str, str], field: str, row_number: int) -> UUID:
    value = _required(payload, field, row_number)
    try:
        return UUID(value)
    except ValueError as exc:
        raise ValueError(f"Fila {row_number}, columna {field}: UUID inválido.") from exc


def _timestamp(
    payload: dict[str, str], field: str, row_number: int, required: bool = False
) -> datetime | None:
    value = _required(payload, field, row_number) if required else _optional(
        payload, field, row_number
    )
    if value is None:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(
            f"Fila {row_number}, columna {field}: fecha/hora ISO inválida."
        ) from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(
            f"Fila {row_number}, columna {field}: se requiere zona horaria."
        )
    return parsed


def _integer(payload: dict[str, str], field: str, row_number: int) -> int:
    value = _required(payload, field, row_number)
    try:
        return int(value)
    except ValueError as exc:
        raise ValueError(f"Fila {row_number}, columna {field}: entero inválido.") from exc


def _money(payload: dict[str, str], field: str, row_number: int) -> Decimal:
    value = _required(payload, field, row_number)
    try:
        amount = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"Fila {row_number}, columna {field}: importe inválido.") from exc
    if not amount.is_finite() or amount < 0:
        raise ValueError(
            f"Fila {row_number}, columna {field}: importe fuera de rango."
        )
    if amount.as_tuple().exponent < -2 or amount >= Decimal("100000000"):
        raise ValueError(
            f"Fila {row_number}, columna {field}: no cabe en DECIMAL(10,2)."
        )
    return amount


def parse_schedule(value: str, row_number: int) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for item in value.split(";"):
        match = _SCHEDULE_PART.fullmatch(item.strip())
        if match is None:
            raise ValueError(
                f"Fila {row_number}, columna horario: formato de horario inválido."
            )
        day, start_text, end_text = match.groups()
        try:
            start = time.fromisoformat(start_text)
            end = time.fromisoformat(end_text)
        except ValueError as exc:
            raise ValueError(
                f"Fila {row_number}, columna horario: hora inválida."
            ) from exc
        if start >= end:
            raise ValueError(
                f"Fila {row_number}, columna horario: la hora final debe ser posterior."
            )
        entries.append(
            {"dia": _WEEKDAYS[day], "inicio": start_text, "fin": end_text}
        )
    if not entries:
        raise ValueError(f"Fila {row_number}, columna horario: horario vacío.")
    return entries


@dataclass(frozen=True)
class NormalizedRow:
    inscription_id: UUID
    institution: str
    institution_slug: str
    student_registration: str
    student_name: str
    student_email: str
    area: str
    course_key: str
    course_name: str
    group_code: str
    period: str
    professor: str
    location: str | None
    schedule: list[dict[str, str]]
    capacity: int
    occupied: int
    price: Decimal
    enrollment_status: str
    result: str | None
    cancellation_reason: str | None
    reserved_until: datetime | None
    enrolled_at: datetime
    payment_id: UUID
    gateway: str
    payment_method: str
    gateway_transaction_id: str | None
    payment_reference: str | None
    amount: Decimal
    refunded_amount: Decimal
    payment_status: str
    payment_due_at: datetime | None
    paid_at: datetime | None

    def copy_values(self) -> tuple[Any, ...]:
        return (
            self.inscription_id,
            self.institution,
            self.institution_slug,
            self.student_registration,
            self.student_name,
            self.student_email,
            self.area,
            self.course_key,
            self.course_name,
            self.group_code,
            self.period,
            self.professor,
            self.location,
            self.schedule,
            self.capacity,
            self.occupied,
            self.price,
            self.enrollment_status,
            self.result,
            self.cancellation_reason,
            self.reserved_until,
            self.enrolled_at,
            self.payment_id,
            self.gateway,
            self.payment_method,
            self.gateway_transaction_id,
            self.payment_reference,
            self.amount,
            self.refunded_amount,
            self.payment_status,
            self.payment_due_at,
            self.paid_at,
        )


def normalize_row(payload: dict[str, str], row_number: int) -> NormalizedRow:
    enrollment_source = _required(payload, "estado_inscripcion", row_number)
    if enrollment_source not in _ENROLLMENT_STATES:
        raise ValueError(
            f"Fila {row_number}, columna estado_inscripcion: categoría desconocida."
        )

    payment_status = _required(payload, "estado_pago", row_number)
    if payment_status not in _PAYMENT_STATES:
        raise ValueError(
            f"Fila {row_number}, columna estado_pago: categoría desconocida."
        )

    payment_method = _required(payload, "metodo", row_number)
    if payment_method not in _PAYMENT_METHODS:
        raise ValueError(f"Fila {row_number}, columna metodo: categoría desconocida.")

    capacity = _integer(payload, "cupo_maximo", row_number)
    occupied = _integer(payload, "cupo_ocupado_grupo", row_number)
    if capacity <= 0 or occupied < 0 or occupied > capacity:
        raise ValueError(
            f"Fila {row_number}, columna cupo_ocupado_grupo: capacidad inválida."
        )

    amount = _money(payload, "monto", row_number)
    refunded = _money(payload, "monto_reembolsado", row_number)
    if refunded > amount:
        raise ValueError(
            f"Fila {row_number}, columna monto_reembolsado: excede monto."
        )

    schedule_text = _required(payload, "horario", row_number)
    return NormalizedRow(
        inscription_id=_uuid(payload, "inscripcion_id", row_number),
        institution=_required(payload, "institucion", row_number),
        institution_slug=_required(payload, "institucion_slug", row_number),
        student_registration=_required(payload, "alumno_matricula", row_number),
        student_name=_required(payload, "alumno_nombre", row_number),
        student_email=_required(payload, "alumno_email", row_number),
        area=_required(payload, "area", row_number),
        course_key=_required(payload, "curso_clave", row_number),
        course_name=_required(payload, "curso", row_number),
        group_code=_required(payload, "grupo_codigo", row_number),
        period=_required(payload, "periodo", row_number),
        professor=_required(payload, "profesor", row_number),
        location=_optional(payload, "ubicacion", row_number),
        schedule=parse_schedule(schedule_text, row_number),
        capacity=capacity,
        occupied=occupied,
        price=_money(payload, "precio_grupo", row_number),
        enrollment_status=_ENROLLMENT_STATES[enrollment_source],
        result=_optional(payload, "resultado", row_number),
        cancellation_reason=_optional(payload, "motivo_baja", row_number),
        reserved_until=_timestamp(payload, "apartada_hasta", row_number),
        enrolled_at=_timestamp(payload, "fecha_inscripcion", row_number, required=True),
        payment_id=_uuid(payload, "pago_id", row_number),
        gateway=_required(payload, "pasarela", row_number),
        payment_method=payment_method,
        gateway_transaction_id=_optional(payload, "pasarela_tx_id", row_number),
        payment_reference=_optional(payload, "referencia_pago", row_number),
        amount=amount,
        refunded_amount=refunded,
        payment_status=payment_status,
        payment_due_at=_timestamp(payload, "fecha_vencimiento", row_number),
        paid_at=_timestamp(payload, "fecha_pago", row_number),
    )


class SourceConsistency:
    def __init__(self) -> None:
        self._inscription_ids: set[UUID] = set()
        self._payment_ids: set[UUID] = set()
        self._institutions: dict[str, str] = {}
        self._courses: dict[tuple[str, str], tuple[str, str]] = {}
        self._students: dict[tuple[str, str], tuple[str, str]] = {}
        self._groups: dict[tuple[str, str, str], tuple[Any, ...]] = {}
        self._active_enrollments: set[tuple[str, str, str, str]] = set()

    def add(self, row: NormalizedRow, row_number: int) -> None:
        if row.inscription_id in self._inscription_ids:
            raise ValueError(f"Fila {row_number}, columna inscripcion_id: duplicado.")
        if row.payment_id in self._payment_ids:
            raise ValueError(f"Fila {row_number}, columna pago_id: duplicado.")
        self._inscription_ids.add(row.inscription_id)
        self._payment_ids.add(row.payment_id)

        self._check(
            self._institutions,
            row.institution_slug,
            row.institution,
            "institucion_slug",
            row_number,
        )
        self._check(
            self._courses,
            (row.institution_slug, row.course_key),
            (row.area, row.course_name),
            "curso_clave",
            row_number,
        )
        self._check(
            self._students,
            (row.institution_slug, row.student_registration),
            (row.student_name, row.student_email),
            "alumno_matricula",
            row_number,
        )
        self._check(
            self._groups,
            (row.institution_slug, row.period, row.group_code),
            (
                row.course_key,
                row.professor,
                row.location,
                tuple(
                    (item["dia"], item["inicio"], item["fin"])
                    for item in row.schedule
                ),
                row.capacity,
                row.occupied,
                row.price,
            ),
            "grupo_codigo",
            row_number,
        )

        if row.enrollment_status in {"apartado", "activa", "suspendido"}:
            key = (
                row.institution_slug,
                row.student_registration,
                row.period,
                row.group_code,
            )
            if key in self._active_enrollments:
                raise ValueError(
                    f"Fila {row_number}, columna estado_inscripcion: "
                    "inscripción vigente duplicada para alumno y grupo."
                )
            self._active_enrollments.add(key)

    @staticmethod
    def _check(
        seen: dict[Any, Any],
        key: Any,
        value: Any,
        field: str,
        row_number: int,
    ) -> None:
        previous = seen.get(key)
        if previous is not None and previous != value:
            raise ValueError(
                f"Fila {row_number}, columna {field}: valores inconsistentes "
                "para la misma clave."
            )
        seen[key] = value
