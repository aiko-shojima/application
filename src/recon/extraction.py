from decimal import Decimal
from pydantic import BaseModel, ConfigDict


class Line(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    name: str
    amount: Decimal
    rate: int | None = None  # None は消費税対象外


class Extraction(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    issuer: str | None
    invoice_number: str | None
    request_number: str | None
    lines: tuple[Line, ...]
    total: Decimal | None
    taxes: dict[int, Decimal]  # 税率 -> 記載された消費税額
