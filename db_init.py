import sqlite3
from config import Config


def init_db():
    conn = sqlite3.connect(Config.DB_NAME)
    cursor = conn.cursor()

    # Таблица активных выдач номеров
    # phone_number: номер телефона (7999...)
    # yclid: идентификатор клика Яндекс
    # allocated_at: время выдачи (Unix timestamp)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS allocations (
            phone_number TEXT,
            yclid TEXT,
            allocated_at INTEGER
        )
    ''')

    # Таблица успешных звонков (конверсий)
    # exported: 0 - не выгружено, 1 - выгружено
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS conversions (
            yclid TEXT,
            call_time INTEGER,
            exported INTEGER DEFAULT 0
        )
    ''')

    conn.commit()
    conn.close()
    print(f"База данных {Config.DB_NAME} инициализирована.")


if __name__ == '__main__':
    init_db()