"""
Отдельное приложение: личный финансовый ежедневник участников.
"""

import json
from datetime import datetime
from io import BytesIO
from pathlib import Path
from urllib.request import urlretrieve

import streamlit as st
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


ПУТЬ_К_ЕЖЕДНЕВНИКУ = Path("finance_diary.json")
ПАПКА_ШРИФТОВ = Path("fonts")
ПУТЬ_К_NOTO = ПАПКА_ШРИФТОВ / "NotoSans-Regular.ttf"
URL_NOTO = (
    "https://raw.githubusercontent.com/googlefonts/noto-fonts/"
    "main/hinted/ttf/NotoSans/NotoSans-Regular.ttf"
)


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
    # Если в среде нет системного шрифта, пробуем скачать Noto Sans локально.
    if not ПУТЬ_К_NOTO.exists():
        try:
            ПАПКА_ШРИФТОВ.mkdir(parents=True, exist_ok=True)
            urlretrieve(URL_NOTO, ПУТЬ_К_NOTO)
        except Exception:
            # Остаёмся на локальных кандидатах ниже.
            pass

    кандидаты = [
        # Локально скачанный кроссплатформенный шрифт.
        ПУТЬ_К_NOTO,
        # Linux (Streamlit Community Cloud)
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"),
        Path("/home/appuser/.fonts/NotoSans-Regular.ttf"),
        # Windows (локальный запуск)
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

    # Крайний резерв: базовый шрифт (может не поддерживать кириллицу).
    return "Helvetica"


def _поддерживает_кириллицу(имя_шрифта: str) -> bool:
    """Проверяет, есть ли у шрифта глифы для кириллицы."""
    тест = "АБВГД абвгд Ёё Яя"
    try:
        шрифт = pdfmetrics.getFont(имя_шрифта)
        face = getattr(шрифт, "face", None)
        if face is None or not hasattr(face, "charToGlyph"):
            return False
        return all(ord(ch) in face.charToGlyph for ch in тест if ch != " ")
    except Exception:
        return False


def сформировать_pdf(имя: str, записи: list[dict]) -> bytes:
    """Формирует PDF с итогами ежедневника участника."""
    буфер = BytesIO()
    pdf = canvas.Canvas(буфер, pagesize=A4)
    ширина, высота = A4
    шрифт = _подобрать_шрифт_для_pdf()

    if not _поддерживает_кириллицу(шрифт):
        # Пытаемся ещё раз после потенциальной загрузки Noto.
        шрифт = _подобрать_шрифт_для_pdf()

    if not _поддерживает_кириллицу(шрифт):
        # Если в среде нет кириллического TTF, конвертируем текст в безопасный ASCII,
        # чтобы вместо квадратиков пользователь видел читаемый текст.
        карта = {
            "А": "A", "Б": "B", "В": "V", "Г": "G", "Д": "D", "Е": "E", "Ё": "E", "Ж": "Zh", "З": "Z", "И": "I", "Й": "Y",
            "К": "K", "Л": "L", "М": "M", "Н": "N", "О": "O", "П": "P", "Р": "R", "С": "S", "Т": "T", "У": "U", "Ф": "F",
            "Х": "Kh", "Ц": "Ts", "Ч": "Ch", "Ш": "Sh", "Щ": "Sch", "Ъ": "", "Ы": "Y", "Ь": "", "Э": "E", "Ю": "Yu", "Я": "Ya",
            "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "zh", "з": "z", "и": "i", "й": "y",
            "к": "k", "л": "l", "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f",
            "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
            "№": "No", "₽": "RUB",
        }

        def _ascii(текст: str) -> str:
            return "".join(карта.get(ch, ch) for ch in текст)
    else:
        def _ascii(текст: str) -> str:
            return текст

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

    строка(_ascii("Личный финансовый ежедневник"), размер=16, отступ=9 * mm)
    строка(_ascii(f"Участник: {имя}"))
    строка(_ascii(f"Дата выгрузки: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"))
    строка(_ascii(f"Количество записей: {len(записи)}"), отступ=8 * mm)

    общий_доход = sum(з.get("доход_за_день", 0.0) for з in записи)
    общие_расходы = sum(з.get("общие_расходы", 0.0) for з in записи)
    общий_баланс = sum(з.get("дневной_баланс", 0.0) for з in записи)

    строка(_ascii("Итоги:"), размер=13)
    строка(_ascii(f"- Суммарный доход: {общий_доход:,.2f} ₽"))
    строка(_ascii(f"- Суммарные расходы: {общие_расходы:,.2f} ₽"))
    строка(_ascii(f"- Суммарный баланс: {общий_баланс:,.2f} ₽"), отступ=8 * mm)

    строка(_ascii("Записи:"), размер=13)
    for номер, запись in enumerate(записи, start=1):
        строка(_ascii(f"{номер}) Дата: {запись.get('дата_записи', '-')}"))
        строка(_ascii(f"   Доход: {запись.get('доход_за_день', 0.0):,.2f} ₽"))
        строка(_ascii(f"   Обязательные: {запись.get('обязательные_расходы', 0.0):,.2f} ₽"))
        строка(_ascii(f"   Переменные: {запись.get('переменные_расходы', 0.0):,.2f} ₽"))
        строка(_ascii(f"   Накопления: {запись.get('накопления', 0.0):,.2f} ₽"))
        строка(_ascii(f"   Баланс: {запись.get('дневной_баланс', 0.0):,.2f} ₽"))
        цель = запись.get("финансовая_цель", "")
        заметка = запись.get("заметка", "")
        if цель:
            строка(_ascii(f"   Цель: {цель}"))
        if заметка:
            строка(_ascii(f"   Заметка: {заметка}"))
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

