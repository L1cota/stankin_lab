"""Small client for the official XML services of the Bank of Russia."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
import xml.etree.ElementTree as ET

import httpx

BASE_URL = "https://www.cbr.ru/scripts/"


class CbrError(Exception):
    """Raised when the Bank of Russia API cannot provide usable data."""


@dataclass(frozen=True)
class Rate:
    code: str
    name: str
    value: Decimal
    nominal: int
    currency_id: str


@dataclass(frozen=True)
class RateTable:
    date: str
    rates: dict[str, Rate]


def _decimal(value: str) -> Decimal:
    try:
        return Decimal(value.strip().replace(",", "."))
    except InvalidOperation as error:
        raise CbrError("Банк России вернул некорректное значение курса.") from error


def _date_parameter(value: date) -> str:
    return value.strftime("%d/%m/%Y")


class CbrClient:
    """Fetches current rates and a currency's historical rate series."""

    async def _get_xml(self, endpoint: str, params: dict[str, str] | None = None):
        try:
            async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
                response = await client.get(f"{BASE_URL}{endpoint}", params=params)
                response.raise_for_status()
        except httpx.HTTPError as error:
            raise CbrError("Не удалось связаться с сайтом Банка России. Попробуйте позже.") from error

        try:
            return ET.fromstring(response.content)
        except ET.ParseError as error:
            raise CbrError("Не удалось разобрать ответ Банка России.") from error

    async def get_rates(self, on_date: date | None = None) -> RateTable:
        params = {"date_req": _date_parameter(on_date)} if on_date else None
        root = await self._get_xml("XML_daily.asp", params)
        rates: dict[str, Rate] = {}

        for item in root.findall("Valute"):
            code = (item.findtext("CharCode") or "").upper()
            if not code:
                continue
            nominal = int(item.findtext("Nominal") or "1")
            value = _decimal(item.findtext("Value") or "0")
            rates[code] = Rate(
                code=code,
                name=item.findtext("Name") or code,
                value=value / nominal,
                nominal=nominal,
                currency_id=item.attrib.get("ID", ""),
            )

        if not rates:
            raise CbrError("В ответе Банка России нет курсов валют.")
        return RateTable(root.attrib.get("Date", ""), rates)

    async def get_history(self, code: str, start: date, end: date) -> list[tuple[str, Decimal]]:
        if start > end:
            raise CbrError("Начальная дата должна быть раньше конечной.")

        table = await self.get_rates()
        rate = table.rates.get(code.upper())
        if rate is None:
            raise CbrError(f"Код {code.upper()} не найден в текущем справочнике Банка России.")

        params = {
            "date_req1": _date_parameter(start),
            "date_req2": _date_parameter(end),
            "VAL_NM_RQ": rate.currency_id,
        }
        root = await self._get_xml("XML_dynamic.asp", params)
        records: list[tuple[str, Decimal]] = []

        for item in root.findall("Record"):
            date_text = item.attrib.get("Date", "")
            nominal = int(item.findtext("Nominal") or "1")
            value = _decimal(item.findtext("Value") or "0") / nominal
            records.append((date_text, value))
        return records

