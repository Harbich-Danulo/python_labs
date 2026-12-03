# ЗВІТ
## про виконання лабораторної роботи №10
### «Production Python: Docker, CI/CD та захист проєкту»
**з дисципліни «Спеціалізовані мови програмування (Python)»**
**Варіант №9: «Облік спортивних результатів»**

Виконав: студент 3 курсу, групи ФЕП-31с **Гарбіч Данило**  
Перевірив: професор **Свелеба Сергій Андрійович**  
Львів — 2026

---

## 1. Титульна сторінка
Наведена вище (повна версія з оформленням за стандартом ДСТУ розміщена у файлах `report.html`, `report.pdf` та `Звіт_Лабораторна_10_Гарбіч.pdf`).

## 2. Тема лабораторної роботи
**Лабораторна робота №10:** «Production Python: Docker, CI/CD та захист проєкту».

## 3. Мета роботи
Ознайомитися з інженерними підходами підготовки Python-проєкту до production-oriented використання. Навчитися оформлювати Python-проєкт як installable package у форматах wheel (`.whl`) та sdist (`.tar.gz`) за допомогою `pyproject.toml`, конфігурувати застосунок через environment variables і `pydantic-settings`, виключати секрети з коду та системи контролю версій, створювати оптимізований multi-stage `Dockerfile` із non-root користувачем і `HEALTHCHECK`, налаштовувати CI/CD пайплайн у GitHub Actions з автоматичним лінтингом (`ruff`), статичною перевіркою типів (`mypy`), тестуванням (`pytest` із порогом покриття `coverage >= 80%`), збіркою пакета й образу Docker, а також підготувати фінальну документацію і сценарій захисту проєкту.

## 4. Номер варіанта
**Варіант №9:** «Облік спортивних результатів» (production package/module: `sport-results` / `sport_results`).

## 5. Короткий опис проєкту
Система **`sport-results`** завершує наскрізну еволюцію навчального проєкту Варіанта №9 від базової модульної структури (`Lab_01`) до production-ready мікросервісу:
- **Доменні сутності (`Lab_01`–`Lab_04`, `Lab_07`):** `Sport`, `Athlete`, `Result`.
- **Persistence Layer (`Lab_07`):** SQLAlchemy 2.0 ORM із репозиторіями та міграціями Alembic (`001_initial_schema`).
- **Оптимізація та кешування (`Lab_09`):** векторизоване обчислення статистик на базі NumPy (`compute_statistics_numpy`) і потокобезпечний реєстр версій `AnalyticsVersionRegistry` з `@lru_cache` та миттєвою інвалідацією кешу при змінах.
- **Асинхронний REST API (`Lab_08`, `Lab_10`):** FastAPI-сервіс з ендпоінтами `/athletes`, `/sports`, `/results`, `/sports/{sport_id}/ranking`, `/sports/{sport_id}/statistics`, `/sports/rankings/batch` та `GET /health`.
- **Production-інфраструктура (`Lab_10`):** `pydantic-settings`, структуроване логування, пакування у `wheel`/`sdist`, multi-stage `Dockerfile` з `appuser`, `docker-compose.yml` та GitHub Actions CI/CD.

## 6–33. Технічні артефакти проєкту
Усі конфігураційні, кодові, тестові, міграційні та інфраструктурні файли розміщено у `C:\labs\Python\lab`: `pyproject.toml`, `README.md`, `LICENSE`, `.env.example`, `.gitignore`, `.dockerignore`, `Dockerfile`, `docker-compose.yml`, `alembic.ini`, `.github/workflows/ci.yml`, `src/sport_results/*`, `tests/*`, `migrations/*`, `benchmarks/benchmark.py`, `dist/*`.

## 34. Відповіді на контрольні запитання (1–70)
Повний академічний перелік відповідей на всі 70 контрольних запитань наведено у файлі `report.html` та згенерованих PDF-звітах (`report.pdf`, `Звіт_Лабораторна_10_Гарбіч.pdf`).

## 35. Висновок
Проєкт варіанта №9 **«Облік спортивних результатів»** успішно підготовлено до фінального захисту як production-oriented Python-пакет **`sport-results`** (`1.0.0`) із повним набором тестів, лінтингом, типізацією, збіркою `wheel`/`sdist`, Docker-конфігурацією та CI/CD пайплайном.
