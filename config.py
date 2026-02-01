import os


class Config:
    # Ключ API из кабинета МТС Exolve
    # В реальности лучше брать из os.environ.get('EXOLVE_API_KEY')
    EXOLVE_API_KEY = "your_api_key_here"

    # Секретный токен для защиты вебхука от поддельных запросов
    WEBHOOK_SECRET = "my-super-secret-token"

    # Время жизни сессии (сколько минут номер закреплен за пользователем)
    ALLOCATION_MINUTES = 15

    # Название базы данных
    DB_NAME = 'calltracker.db'