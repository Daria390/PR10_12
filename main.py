"""Головний модуль: меню програми аналізу продажів з інтерактивними графіками Bokeh."""
import json
import os
import webbrowser
from pathlib import Path

from dashboard import Dashboard
from data_processor import DataProcessor

# Налаштування за замовчуванням: використовуються, якщо config.json не вдалося прочитати
DEFAULT_CONFIG = {
    "data_file": "data/sales.csv",
    "output_dir": "output",
    "chart_width": 560,
    "chart_height": 380,
    "hist_bins": 20,
}


def load_config(path):
    """Читає налаштування з JSON-файлу. Якщо файлу немає або він пошкоджений — бере стандартні."""
    config = dict(DEFAULT_CONFIG)
    try:
        with open(path, encoding="utf-8") as file:
            config.update(json.load(file))
    except FileNotFoundError:
        print("Файл налаштувань не знайдено, використовую стандартні значення.")
    except ValueError:
        print("Файл налаштувань пошкоджено, використовую стандартні значення.")
    return config


def show_menu():
    """Виводить меню програми."""
    print("\nМеню")
    print("  1. Завантажити дані")
    print("  2. Очистити дані")
    print("  3. Показати статистику")
    print("  4. Фільтри (регіон, період)")
    print("  5. Побудувати інтерактивні графіки")
    print("  6. Зберегти результати")
    print("  0. Вихід")


def main():
    # Усі шляхи рахуємо від папки, де лежить main.py
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    config = load_config("config.json")
    processor = DataProcessor()
    dashboard = Dashboard(config)

    while True:
        show_menu()
        try:
            choice = input("Ваш вибір: ").strip()

            if choice == "1":
                path = input(f"Шлях до файлу [Enter = {config['data_file']}]: ").strip()
                if path == "":
                    path = config["data_file"]
                rows = processor.load(path)
                print("Завантажено рядків:", rows)

            elif choice == "2":
                report = processor.clean()
                print("Очищення виконано:")
                print("  рядків до очищення:       ", report["before"])
                print("  видалено (пропуски):      ", report["missing"])
                print("  видалено (суми <= 0):     ", report["negative"])
                print("  видалено (дублікати):     ", report["duplicates"])
                print("  рядків після очищення:    ", report["after"])

            elif choice == "3":
                result, by_region = processor.statistics()
                print("\nФільтри:", processor.filter_text())
                print("\nЗагальна статистика")
                for name, value in result.items():
                    print(f"  {name}: {round(value, 2)}")
                print("\nПродажі за регіонами")
                print(f"  {'Регіон':<10}{'Кількість':>10}{'Сума':>15}{'Середнє':>12}")
                for region_name, row in by_region.iterrows():
                    print(f"  {region_name:<10}{int(row['Кількість']):>10}{row['Сума']:>15.2f}{row['Середнє']:>12.2f}")

            elif choice == "4":
                print("Поточні фільтри:", processor.filter_text())
                print("Доступні регіони:", ", ".join(processor.get_regions()))
                print("Щоб скинути фільтр, залиште всі поля порожніми.")
                region = input("Регіон (Enter — усі): ")
                start = input("Початкова дата РРРР-ММ-ДД (Enter — без обмеження): ").strip()
                end = input("Кінцева дата РРРР-ММ-ДД (Enter — без обмеження): ").strip()
                processor.set_filter(region, start, end)
                print("Фільтр застосовано. Записів у вибірці:", len(processor.get_data()))

            elif choice == "5":
                print("Побудова графіків...")
                files = dashboard.build(processor.get_data())
                print("Збережено файли:")
                for file_path in files:
                    print("  ", file_path)
                answer = input("Відкрити дашборд у браузері? (т/н): ").strip().lower()
                if answer == "т":
                    webbrowser.open(Path(files[0]).resolve().as_uri())

            elif choice == "6":
                print("1 — CSV, 2 — JSON, 3 — текстовий звіт")
                kind = input("Формат: ").strip()
                folder = config["output_dir"]
                if kind == "1":
                    print("Збережено:", processor.save_csv(os.path.join(folder, "sales_export.csv")))
                elif kind == "2":
                    print("Збережено:", processor.save_json(os.path.join(folder, "sales_export.json")))
                elif kind == "3":
                    print("Збережено:", processor.save_report(os.path.join(folder, "sales_report.txt")))
                else:
                    print("Некоректний вибір. Введіть 1, 2 або 3.")

            elif choice == "0":
                print("Роботу завершено.")
                break

            else:
                print("Некоректний вибір. Введіть число від 0 до 6.")

        except FileNotFoundError as error:
            print("Помилка:", error)
        except ValueError as error:
            print("Помилка:", error)
        except PermissionError:
            print("Помилка: немає доступу до файлу (можливо, він відкритий в іншій програмі).")
        except (KeyboardInterrupt, EOFError):
            print("\nВведення перервано. Роботу завершено.")
            break
        except Exception as error:   # будь-яка інша несподівана помилка
            print("Неочікувана помилка:", error)


if __name__ == "__main__":
    main()
