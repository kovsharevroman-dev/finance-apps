"""
Отдельное приложение: личный финансовый ежедневник участников.
"""

import json
from datetime import datetime
from io import BytesIO
from pathlib import Path

import streamlit as st
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


ПУТЬ_К_ЕЖЕДНЕВНИКУ = Path("finance_diary.json")


def загрузить_json(путь: Path, запасной_вариант: dict) -> dict:
    """Безопасная загрузка JSON-файла."""
    if not путь.exists():
        return запасной_вариант

    try:
        with путь.open("r", encoding="utf-8") as файл:
            return json.load(файл)
    except (json.JSONDecodeError, OSError):
        return запасной_вариант


def сохранить_json(путь: Path, данные: dict) -> bool:
    """Сохраняет словарь в JSON-файл, возвращает статус успеха."""
    try:
        with путь.open("w", encoding="utf-8") as файл:
            json.dump(данные, файл, ensure_ascii=False, indent=2)
        return True
    except OSError:
        return False


def _подобрать_шрифт_для_pdf() -> str:
    """Регистрирует кириллический шрифт для PDF и возвращает его имя."""
    кандидаты = [
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("C:/Windows/Fonts/tahoma.ttf"),
        Path("C:/Windows/Fonts/calibri.ttf"),
    ]

    for путь in кандидаты:
        if путь.exists():
            имя_шрифта = f"Font_{путь.stem}"
            try:
                pdfmetrics.registerFont(TTFont(имя_шрифта, str(путь)))
                return имя_шрифта
            except Exception:
                continue

    return "Helvetica"


def сформировать_pdf(имя: str, записи: list[dict]) -> bytes:
    """Формирует PDF с итогами ежедневника участника."""
    буфер = BytesIO()
    pdf = canvas.Canvas(буфер, pagesize=A4)
    ширина, высота = A4
    шрифт = _подобрать_шрифт_для_pdf()

    x = 15 * mm
    y = высота - 15 * mm
    шаг = 7 * mm

    def строка(текст: str, размер: int = 11, отступ: float = шаг) -> None:
        nonlocal y
        if y < 20 * mm:
            pdf.showPage()
            pdf.setFont(шрифт, размер)
            y = высота - 15 * mm
        pdf.setFont(шрифт, размер)
        pdf.drawString(x, y, текст)
        y -= отступ

    строка("Личный финансовый ежедневник", размер=16, отступ=9 * mm)
    строка(f"Участник: {имя}")
    строка(f"Дата выгрузки: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    строка(f"Количество записей: {len(записи)}", отступ=8 * mm)

    общий_доход = sum(з.get("доход_за_день", 0.0) for з in записи)
    общие_расходы = sum(з.get("общие_расходы", 0.0) for з in записи)
    общий_баланс = sum(з.get("дневной_баланс", 0.0) for з in записи)

    строка("Итоги:", размер=13)
    строка(f"- Суммарный доход: {общий_доход:,.2f} ₽")
    строка(f"- Суммарные расходы: {общие_расходы:,.2f} ₽")
    строка(f"- Суммарный баланс: {общий_баланс:,.2f} ₽", отступ=8 * mm)

    строка("Записи:", размер=13)
    for номер, запись in enumerate(записи, start=1):
        строка(f"{номер}) Дата: {запись.get('дата_записи', '-')}")
        строка(f"   Доход: {запись.get('доход_за_день', 0.0):,.2f} ₽")
        строка(f"   Обязательные: {запись.get('обязательные_расходы', 0.0):,.2f} ₽")
        строка(f"   Переменные: {запись.get('переменные_расходы', 0.0):,.2f} ₽")
        строка(f"   Накопления: {запись.get('накопления', 0.0):,.2f} ₽")
        строка(f"   Баланс: {запись.get('дневной_баланс', 0.0):,.2f} ₽")
        цель = запись.get("финансовая_цель", "")
        заметка = запись.get("заметка", "")
        if цель:
            строка(f"   Цель: {цель}")
        if заметка:
            строка(f"   Заметка: {заметка}")
        строка("", отступ=4 * mm)

    pdf.save()
    буфер.seek(0)
    return буфер.getvalue()


def основной_экран() -> None:
    """Основной интерфейс отдельного финансового ежедневника."""
    st.set_page_config(page_title="Личный финансовый ежедневник", page_icon="📘", layout="centered")
    st.title("Личный финансовый ежедневник")
    st.caption("Отдельное приложение для заполнения и выгрузки итогов участника в PDF")

    данные = загрузить_json(ПУТЬ_К_ЕЖЕДНЕВНИКУ, {"участники": {}})

    имя = st.text_input("Имя участника", max_chars=50, placeholder="Например, Мария")
    st.divider()

    дата_записи = st.date_input("Дата записи", value=datetime.now().date(), format="DD.MM.YYYY")
    доход_за_день = st.number_input("Доход за день, ₽", min_value=0.0, max_value=5_000_000.0, value=0.0, step=100.0)

    к1, к2 = st.columns(2)
    with к1:
        обязательные_расходы = st.number_input(
            "Обязательные расходы, ₽", min_value=0.0, max_value=5_000_000.0, value=0.0, step=100.0
        )
        накопления = st.number_input("Накопления/инвестиции, ₽", min_value=0.0, max_value=5_000_000.0, value=0.0, step=100.0)
    with к2:
        переменные_расходы = st.number_input(
            "Переменные расходы, ₽", min_value=0.0, max_value=5_000_000.0, value=0.0, step=100.0
        )
        финансовая_цель = st.text_input("Финансовая цель", max_chars=120, placeholder="Например, накопить на обучение")

    заметка = st.text_area("Заметка", max_chars=250, placeholder="Краткий итог дня")

    общие_расходы = обязательные_расходы + переменные_расходы + накопления
    дневной_баланс = доход_за_день - общие_расходы
    доля_накоплений = (накопления / доход_за_день * 100) if доход_за_день > 0 else 0.0

    st.info(
        f"Баланс дня: {дневной_баланс:,.2f} ₽ | Общие расходы: {общие_расходы:,.2f} ₽ | "
        f"Доля накоплений: {доля_накоплений:.1f}%"
    )

    if st.button("Сохранить запись", use_container_width=True):
        if not имя.strip():
            st.warning("Введите имя участника.")
        else:
            участники = данные.setdefault("участники", {})
            записи = участники.setdefault(имя.strip(), [])
            записи.append(
                {
                    "дата_записи": дата_записи.strftime("%Y-%m-%d"),
                    "доход_за_день": round(доход_за_день, 2),
                    "обязательные_расходы": round(обязательные_расходы, 2),
                    "переменные_расходы": round(переменные_расходы, 2),
                    "накопления": round(накопления, 2),
                    "общие_расходы": round(общие_расходы, 2),
                    "дневной_баланс": round(дневной_баланс, 2),
                    "доля_накоплений_проценты": round(доля_накоплений, 1),
                    "финансовая_цель": финансовая_цель.strip(),
                    "заметка": заметка.strip(),
                    "сохранено": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                }
            )

            if сохранить_json(ПУТЬ_К_ЕЖЕДНЕВНИКУ, данные):
                st.success("Запись сохранена в finance_diary.json")
            else:
                st.error("Не удалось сохранить запись в файл.")

    if имя.strip():
        личные_записи = данные.get("участники", {}).get(имя.strip(), [])
        if личные_записи:
            st.markdown(f"**Записей участника:** {len(личные_записи)}")
            pdf_bytes = сформировать_pdf(имя.strip(), личные_записи)
            st.download_button(
                "Скачать итог в PDF",
                data=pdf_bytes,
                file_name=f"финансовый_ежедневник_{имя.strip()}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )


if __name__ == "__main__":
    основной_экран()

