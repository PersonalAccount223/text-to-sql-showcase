from dataclasses import dataclass
from typing import Any


@dataclass
class ColumnInfo:
    id: str
    name: str | None = None
    type: str | None = None
    role: str | None = None
    examples: list[Any] | None = None
    description: str | None = None
    alias: list[str] | None = None
    table_id: str | None = None
