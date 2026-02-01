import time
import sqlite3
import csv
import io
import requests
from flask import Flask, request, jsonify, render_template

from config import Config
from db_init import init_db

app = Flask(__name__)
app.config.from_object(Config)

# Инициализируем БД при старте приложения
init_db()


def get_exolve_numbers():
    """
    Получаем список уже купленных номеров.
    В продакшене здесь должен быть запрос к GET https://api.exolve.ru/numbering/v1/GetNumbers
    """
    # Заглушка (Mock) пула номеров
    return ["79110001122", "79110001123", "79110001124"]


def buy_number_from_exolve():
    """
    АВТОПОКУПКА: Если пул переполнен, арендуем новый номер.
    """
    print("⚠️ Пул исчерпан! Инициируем покупку номера (Auto-scaling)...")

    # --- REAL CODE EXAMPLE ---
    # headers = {"Authorization": f"Bearer {app.config['EXOLVE_API_KEY']}"}

    # 1. Поиск номера (Москва)
    # url_search = "https://api.exolve.ru/numbering/v1/SearchNumbers"
    # params = {"region": "Moscow", "limit": 1}
    # resp = requests.get(url_search, headers=headers, params=params).json()
    # available_number = resp['numbers'][0]

    # 2. Покупка
    # url_buy = "https://api.exolve.ru/numbering/v1/BuyNumber"
    # requests.post(url_buy, headers=headers, json={"number": available_number})

    # return available_number
    # -------------------------

    # Заглушка, чтобы не тратить деньги при тесте
    return "79998887766"


def get_available_number():
    """Ротация: ищем освободившийся номер"""
    pool = get_exolve_numbers()

    conn = sqlite3.connect(app.config['DB_NAME'])
    cursor = conn.cursor()

    # Кто занят последние N минут?
    threshold = int(time.time()) - (app.config['ALLOCATION_MINUTES'] * 60)
    cursor.execute("SELECT phone_number FROM allocations WHERE allocated_at > ?", (threshold,))
    busy_numbers = {row[0] for row in cursor.fetchall()}
    conn.close()

    for phone in pool:
        if phone not in busy_numbers:
            return phone

    return None


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/assign_number', methods=['POST'])
def assign_number():
    """Выдача подменного номера посетителю"""
    data = request.json
    yclid = data.get('yclid')
    if not yclid:
        return jsonify({"error": "Missing yclid"}), 400

    conn = sqlite3.connect(app.config['DB_NAME'])
    cursor = conn.cursor()

    # Окно "липкости" (Stickiness)
    threshold = int(time.time()) - (app.config['ALLOCATION_MINUTES'] * 60)

    # 1. Проверяем, был ли этот пользователь недавно (чтобы вернуть тот же номер)
    cursor.execute("""
        SELECT phone_number FROM allocations
        WHERE yclid = ? AND allocated_at > ?
    """, (yclid, threshold))
    existing = cursor.fetchone()

    if existing:
        conn.close()
        return jsonify({"phone": existing[0]})

    # 2. Ротация: Ищем свободный
    phone = get_available_number()

    # 3. Автомасштабирование: Если свободных нет — покупаем!
    if not phone:
        phone = buy_number_from_exolve()

    # Записываем выдачу
    if phone:
        cursor.execute("INSERT INTO allocations (phone_number, yclid, allocated_at) VALUES (?, ?, ?)",
                       (phone, yclid, int(time.time())))
        conn.commit()

    conn.close()
    return jsonify({"phone": phone})


@app.route('/webhook/call', methods=['POST'])
def incoming_call():
    """Вебхук от МТС Exolve при входящем звонке"""
    # 1. Security Check
    token = request.args.get('token')
    if token != app.config['WEBHOOK_SECRET']:
        return "Forbidden", 403

    data = request.json
    # В реальном Webhook Exolve номер получателя лежит в поле destination или call_to
    target_number = data.get('destination')
    call_time = int(time.time())

    if not target_number:
        return "No destination", 400

    conn = sqlite3.connect(app.config['DB_NAME'])
    cursor = conn.cursor()

    # Ищем владельца номера (Session Window = 1 час, чтобы учесть задержку перед звонком)
    search_window = 3600
    cursor.execute("""
        SELECT yclid FROM allocations
        WHERE phone_number = ? AND allocated_at > ?
        ORDER BY allocated_at DESC LIMIT 1
    """, (target_number, call_time - search_window))

    row = cursor.fetchone()

    if row:
        yclid = row[0]
        cursor.execute("INSERT INTO conversions (yclid, call_time) VALUES (?, ?)", (yclid, call_time))
        conn.commit()
        print(f"✅ Успешная атрибуция! Звонок на {target_number} -> Yclid: {yclid}")
    else:
        print(f"⚠️ Звонок на {target_number} без пары (прямой заход или истекла сессия).")

    conn.close()
    return "OK", 200


@app.route('/admin/export_csv')
def export_csv():
    """Экспорт для Яндекс.Метрики"""
    conn = sqlite3.connect(app.config['DB_NAME'])
    cursor = conn.cursor()

    # Выбираем только неэкспортированные конверсии (можно убрать условие, если надо выгружать всё)
    cursor.execute("SELECT yclid, call_time FROM conversions WHERE exported = 0")
    rows = cursor.fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    # Заголовки, требуемые Яндексом
    writer.writerow(['Yclid', 'Target', 'DateTime', 'Price'])

    for row in rows:
        yclid, timestamp = row
        # Target 'CALL' должен быть создан в Метрике
        writer.writerow([yclid, 'CALL', timestamp, 0])

    # Помечаем как выгруженные (опционально)
    # cursor.execute("UPDATE conversions SET exported = 1 WHERE exported = 0")
    # conn.commit()

    conn.close()
    return output.getvalue(), 200, {'Content-Type': 'text/csv',
                                    'Content-Disposition': 'attachment; filename=calls_export.csv'}


if __name__ == '__main__':
    app.run(debug=True, port=5000)