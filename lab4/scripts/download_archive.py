"""Download a compact annual archive of official CBR currency rates."""

import argparse
import asyncio
import csv
from datetime import date, datetime
from pathlib import Path

from currency_bot.cbr import CbrClient, CbrError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_DIR = PROJECT_ROOT / "data" / "archive"
CURRENCIES = ("USD", "EUR", "CNY")


async def download(start: date, end: date) -> Path:
    client = CbrClient()
    rows: list[tuple[str, str, str]] = []
    for code in CURRENCIES:
        history = await client.get_history(code, start, end)
        rows.extend((day, code, str(value).replace(".", ",")) for day, value in history)

    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    output = ARCHIVE_DIR / f"cbr_rates_{start:%Y%m%d}_{end:%Y%m%d}.csv"
    rows.sort(key=lambda row: (datetime.strptime(row[0], "%d.%m.%Y").date(), row[1]))
    with output.open("w", encoding="utf-8-sig", newline="") as csv_file:
        writer = csv.writer(csv_file, delimiter=";")
        writer.writerow(["date", "currency", "rate_rub"])
        writer.writerows(rows)
    return output


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="start", type=date.fromisoformat, default=date(date.today().year, 1, 1))
    parser.add_argument("--to", dest="end", type=date.fromisoformat, default=date.today())
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    if args.start > args.end:
        raise SystemExit("Начальная дата должна быть раньше конечной.")
    try:
        output = await download(args.start, args.end)
    except CbrError as error:
        raise SystemExit(str(error)) from error
    print(f"Архив сохранён: {output}")


if __name__ == "__main__":
    asyncio.run(main())

