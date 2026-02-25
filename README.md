# Django Finance Tracker (персональный финансовый учет)

Функции:
- Регистрация/вход/выход
- Категории доходов и расходов (только свои)
- Операции (доход/расход): добавить/редактировать/удалить (только свои)
- Дашборд с диаграммами и графиками (Chart.js)

## Быстрый старт

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate

pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Откройте: http://127.0.0.1:8000/

## Примечания
- База данных: SQLite (по умолчанию).
- Все запросы в приложении фильтруются по `request.user`, так что пользователь видит **только свои** категории и операции.
