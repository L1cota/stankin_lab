"""Telegram command handlers."""

import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation
from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import FSInputFile, Message

from .cbr import CbrClient, CbrError
from .config import EXPORTS_DIR
from .storage import UserSettings

router = Router()
HELP = (
    "Команды бота:\n"
    "/rates [USD EUR CNY] — актуальные курсы Банка России\n"
    "/rate USD [дд.мм.гггг] — курс одной валюты, сегодня или на дату\n"
    "/convert 100 USD EUR — перевод суммы по официальному курсу\n"
    "/setdefault EUR — сохранить валюту по умолчанию\n"
    "/archive USD 01.01.2026 11.12.2026 — получить CSV-архив\n"
    "/help — эта справка\n\n"
    "Курс Банка России справочный и может отличаться от курса обмена в банке."
)


def _parse_date(value: str):
    return datetime.strptime(value, "%d.%m.%Y").date()


def _format(value: Decimal) -> str:
    return f"{value:,.4f}".replace(",", " ").replace(".", ",")


def _user_id(message: Message) -> int:
    return message.from_user.id if message.from_user else 0


def setup_handlers(client: CbrClient, settings: UserSettings) -> Router:
    @router.message(CommandStart())
    async def start(message: Message) -> None:
        code = settings.get_default_currency(_user_id(message))
        await message.answer(
            f"Привет! Я показываю курсы валют Банка России.\n"
            f"Ваша валюта по умолчанию: {code}.\n\n{HELP}"
        )

    @router.message(Command("help"))
    async def help_command(message: Message) -> None:
        await message.answer(HELP)

    @router.message(Command("rates"))
    async def rates(message: Message) -> None:
        parts = (message.text or "").split()[1:]
        codes = (
            [part.upper() for part in parts]
            if parts
            else list(dict.fromkeys([settings.get_default_currency(_user_id(message)), "USD", "EUR", "CNY"]))
        )
        try:
            table = await client.get_rates()
            lines = [f"Курсы Банка России на {table.date}:"]
            for code in codes:
                rate = table.rates.get(code)
                if rate is None:
                    lines.append(f"{code}: код не найден")
                else:
                    lines.append(f"{code} — {_format(rate.value)} ₽ за 1 {code}")
            await message.answer("\n".join(lines))
        except CbrError as error:
            await message.answer(str(error))

    @router.message(Command("rate"))
    async def one_rate(message: Message) -> None:
        parts = (message.text or "").split()
        if len(parts) not in (2, 3):
            await message.answer("Формат: /rate USD или /rate USD 10.12.2026")
            return
        code = parts[1].upper()
        try:
            on_date = _parse_date(parts[2]) if len(parts) == 3 else None
            table = await client.get_rates(on_date)
            rate = table.rates.get(code)
            if rate is None:
                await message.answer(f"Валюта {code} не найдена. Проверьте код ISO, например USD.")
                return
            await message.answer(
                f"{rate.name} ({code}) на {table.date}: "
                f"{_format(rate.value)} ₽ за 1 {code}."
            )
        except ValueError:
            await message.answer("Дата должна быть в формате дд.мм.гггг.")
        except CbrError as error:
            await message.answer(str(error))

    @router.message(Command("convert"))
    async def convert(message: Message) -> None:
        parts = (message.text or "").split()
        if len(parts) not in (4, 5):
            await message.answer("Формат: /convert 100 USD EUR [дд.мм.гггг]")
            return
        try:
            amount = Decimal(parts[1].replace(",", "."))
            if amount <= 0:
                raise InvalidOperation
            source, target = parts[2].upper(), parts[3].upper()
            on_date = _parse_date(parts[4]) if len(parts) == 5 else None
            table = await client.get_rates(on_date)
            source_rate = Decimal("1") if source == "RUB" else table.rates[source].value
            target_rate = Decimal("1") if target == "RUB" else table.rates[target].value
            result = amount * source_rate / target_rate
            await message.answer(
                f"{_format(amount)} {source} ≈ {_format(result)} {target}\n"
                f"По официальным курсам на {table.date}."
            )
        except (InvalidOperation, ValueError):
            await message.answer("Проверьте сумму и дату. Пример: /convert 100 USD EUR")
        except KeyError:
            await message.answer("Неизвестный код валюты. Пример кода: USD, EUR, CNY или RUB.")
        except CbrError as error:
            await message.answer(str(error))

    @router.message(Command("setdefault"))
    async def set_default(message: Message) -> None:
        parts = (message.text or "").split()
        if len(parts) != 2:
            await message.answer("Формат: /setdefault USD")
            return
        code = parts[1].upper()
        try:
            table = await client.get_rates()
            if code != "RUB" and code not in table.rates:
                await message.answer(f"Код {code} не найден в справочнике Банка России.")
                return
            settings.set_default_currency(_user_id(message), code)
            await message.answer(f"Валюта по умолчанию сохранена: {code}.")
        except CbrError as error:
            await message.answer(str(error))

    @router.message(Command("archive"))
    async def archive(message: Message) -> None:
        parts = (message.text or "").split()
        if len(parts) != 4:
            await message.answer("Формат: /archive USD 01.01.2026 11.12.2026")
            return
        code = parts[1].upper()
        try:
            start_date, end_date = _parse_date(parts[2]), _parse_date(parts[3])
            rows = await client.get_history(code, start_date, end_date)
            if not rows:
                await message.answer("За указанный период записей не найдено.")
                return
            EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
            file_path = EXPORTS_DIR / f"{code}_{start_date:%Y%m%d}_{end_date:%Y%m%d}.csv"
            with file_path.open("w", encoding="utf-8-sig", newline="") as csv_file:
                writer = csv.writer(csv_file, delimiter=";")
                writer.writerow(["date", "currency", "rate_rub"])
                writer.writerows((day, code, str(value).replace(".", ",")) for day, value in rows)
            await message.answer_document(
                FSInputFile(file_path),
                caption=f"Архив курса {code} за период {start_date:%d.%m.%Y}–{end_date:%d.%m.%Y}.",
            )
        except ValueError:
            await message.answer("Дата должна быть в формате дд.мм.гггг.")
        except CbrError as error:
            await message.answer(str(error))

    return router

