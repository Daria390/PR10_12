"""Модуль обробки даних: завантаження, очищення, фільтрація, статистика, збереження."""
import os

import numpy as np
import pandas as pd

# Назви стовпців у файлі з даними
DATE = "date"
REGION = "region"
SALES = "sales"
QUANTITY = "quantity"


class DataProcessor:
    """Клас для підготовки та аналізу даних про продажі. Атрибути з підкресленням (_raw, _clean, ...) приховані від зовнішнього коду: працювати з ними можна лише через методи класу (інкапсуляція)."""

    def __init__(self):
        self._raw = None      # дані після завантаження
        self._clean = None    # дані після очищення
        self._region = ""     # фільтр за регіоном
        self._start = None    # фільтр: початкова дата
        self._end = None      # фільтр: кінцева дата

    # Допоміжні методи
    def _check_clean(self):
        """Перевіряє, що дані вже очищені."""
        if self._clean is None:
            raise ValueError("Спочатку очистіть дані (пункт 2).")

    def _prepare_folder(self, path):
        """Створює папку для файлу, якщо її ще немає."""
        folder = os.path.dirname(path)
        if folder != "":
            os.makedirs(folder, exist_ok=True)

    # Етап 1: завантаження
    def load(self, path):
        """Читає файл CSV або JSON. Повертає кількість рядків."""
        if not os.path.exists(path):
            raise FileNotFoundError(f"Файл не знайдено: {path}")

        extension = os.path.splitext(path)[1].lower()
        if extension not in (".csv", ".json"):
            raise ValueError("Підтримуються лише файли .csv та .json")

        try:
            if extension == ".csv":
                data = pd.read_csv(path)
            else:
                data = pd.read_json(path)
        except Exception as error:
            raise ValueError(f"Не вдалося прочитати файл (некоректний формат): {error}")

        if data.empty:
            raise ValueError("Файл не містить даних.")

        # Перевіряємо, що в таблиці є всі потрібні стовпці
        for column in (DATE, REGION, SALES, QUANTITY):
            if column not in data.columns:
                raise ValueError(f"У файлі немає обов'язкового стовпця: {column}")

        self._raw = data
        self._clean = None
        return len(data)

    # Етап 2: очищення
    def clean(self):
        """Очищує дані. Повертає словник зі звітом: скільки рядків видалено на кожному кроці."""
        if self._raw is None:
            raise ValueError("Спочатку завантажте дані (пункт 1).")

        data = self._raw.copy()
        report = {"before": len(data)}

        # 1. Перетворюємо типи: некоректні значення стають порожніми
        data[DATE] = pd.to_datetime(data[DATE], format="%Y-%m-%d", errors="coerce")
        data[SALES] = pd.to_numeric(data[SALES], errors="coerce")
        data[QUANTITY] = pd.to_numeric(data[QUANTITY], errors="coerce")

        # 2. Видаляємо рядки з пропусками
        count = len(data)
        data = data.dropna(subset=[DATE, REGION, SALES, QUANTITY])
        report["missing"] = count - len(data)

        # 3. Назви регіонів: прибираємо пробіли, перша літера велика
        data[REGION] = data[REGION].astype(str).str.strip().str.capitalize()

        # 4. Видаляємо суми, які не більші за нуль
        count = len(data)
        data = data[data[SALES] > 0]
        report["negative"] = count - len(data)

        # 5. Видаляємо дублікати
        count = len(data)
        data = data.drop_duplicates()
        report["duplicates"] = count - len(data)

        if data.empty:
            raise ValueError("Після очищення не залишилось даних. Перевірте формат дат (РРРР-ММ-ДД).")

        self._clean = data.sort_values(DATE).reset_index(drop=True)
        report["after"] = len(self._clean)

        # Після нового очищення старі фільтри скидаємо
        self._region = ""
        self._start = None
        self._end = None
        return report

    # Фільтрація
    def get_regions(self):
        """Повертає відсортований список регіонів."""
        self._check_clean()
        return sorted(self._clean[REGION].unique())

    def set_filter(self, region, start, end):
        """Встановлює фільтр за регіоном і датами. Порожній рядок означає "без обмеження"."""
        self._check_clean()
        region = region.strip().capitalize()
        if region != "" and region not in self.get_regions():
            raise ValueError(f"Регіон '{region}' відсутній. Доступні: {', '.join(self.get_regions())}")

        start_date = None
        end_date = None
        try:
            if start != "":
                start_date = pd.to_datetime(start, format="%Y-%m-%d")
            if end != "":
                end_date = pd.to_datetime(end, format="%Y-%m-%d")
        except ValueError:
            raise ValueError("Некоректна дата. Використовуйте формат РРРР-ММ-ДД, наприклад 2025-03-31.")

        if start_date is not None and end_date is not None and start_date > end_date:
            raise ValueError("Початкова дата не може бути пізнішою за кінцеву.")

        self._region = region
        self._start = start_date
        self._end = end_date

    def filter_text(self):
        """Повертає поточні фільтри у вигляді рядка."""
        region = self._region if self._region != "" else "усі"
        start = self._start.strftime("%Y-%m-%d") if self._start is not None else "—"
        end = self._end.strftime("%Y-%m-%d") if self._end is not None else "—"
        return f"регіон: {region}; період: {start} … {end}"

    def get_data(self):
        """Повертає очищені дані з урахуванням фільтрів."""
        self._check_clean()
        data = self._clean
        if self._region != "":
            data = data[data[REGION] == self._region]
        if self._start is not None:
            data = data[data[DATE] >= self._start]
        if self._end is not None:
            data = data[data[DATE] <= self._end]
        return data.copy()

    # Етап 3: статистика
    def statistics(self):
        """Повертає словник із загальною статистикою та таблицю підсумків за регіонами."""
        data = self.get_data()
        if data.empty:
            raise ValueError("Після застосування фільтрів не залишилось даних.")

        values = data[SALES].to_numpy()
        result = {
            "Кількість продажів": len(values),
            "Загальна сума": np.sum(values),
            "Середній чек": np.mean(values),
            "Медіана": np.median(values),
            "Стандартне відхилення": np.std(values),
            "Мінімум": np.min(values),
            "Максимум": np.max(values),
        }

        # Групування: для кожного регіону рахуємо кількість, суму та середнє
        by_region = data.groupby(REGION)[SALES].agg(["count", "sum", "mean"]).round(2)
        by_region.columns = ["Кількість", "Сума", "Середнє"]
        return result, by_region

    # Етап 4: збереження
    def save_csv(self, path):
        """Зберігає відфільтровані дані у CSV."""
        data = self.get_data()
        if data.empty:
            raise ValueError("Немає даних для збереження.")
        self._prepare_folder(path)
        data.to_csv(path, index=False, encoding="utf-8-sig")
        return path

    def save_json(self, path):
        """Зберігає відфільтровані дані у JSON."""
        data = self.get_data()
        if data.empty:
            raise ValueError("Немає даних для збереження.")
        self._prepare_folder(path)
        data.to_json(path, orient="records", force_ascii=False, indent=2, date_format="iso")
        return path

    def save_report(self, path):
        """Зберігає статистику у текстовий файл."""
        result, by_region = self.statistics()
        self._prepare_folder(path)
        lines = ["ЗВІТ ПО ПРОДАЖАХ", "Фільтри: " + self.filter_text(), "", "Загальна статистика:"]
        for name, value in result.items():
            lines.append(f"  {name}: {round(value, 2)}")
        lines.append("")
        lines.append("Продажі за регіонами:")
        lines.append(f" {'Регіон':<10}{'Кількість':>10}{'Сума':>15}{'Середнє':>12}")
        for region_name, row in by_region.iterrows():
            lines.append(f" {region_name:<10}{int(row['Кількість']):>10}{row['Сума']:>15.2f}{row['Середнє']:>12.2f}")
        with open(path, "w", encoding="utf-8") as file:
            file.write("\n".join(lines))
        return path

