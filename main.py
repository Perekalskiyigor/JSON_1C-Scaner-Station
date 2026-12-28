
import time
import threading
from flask import Flask, jsonify, request

app = Flask(__name__)
app.json.ensure_ascii = False

# ==========================================
# Настройки станции
# ==========================================

STATION_ID = "station-01"
PORT = 7930

camera_connected = True
recognition_ready = True

# Блокировка параллельного распознавания
recognition_lock = threading.Lock()

# Хранилище выполненных запросов
completed_requests = {}


# ==========================================
# Формирование ответа с ошибкой
# ==========================================

def error_response(request_id, code, message, http_status):

    response = {
        "request_id": request_id,
        "station_id": STATION_ID,
        "success": False,
        "data": None,
        "processing_time_ms": 0,
        "error": {
            "code": code,
            "message": message
        }
    }

    return jsonify(response), http_status


# ==========================================
# Функция распознавания
# ==========================================

def run_recognition():

    print("[CAMERA] Начало распознавания")

    # Имитация работы камеры
    time.sleep(2)

    result = {
        "qr_codes": [
            "082200826118313",
            "082200826118317"
        ],
        "linear_codes": [
            "082210826073037"
        ],
        "picture_render": "render_test.jpg"
    }

    print("[CAMERA] Распознавание завершено")

    return result


# ==========================================
# GET /health
# Проверка готовности станции
# ==========================================

@app.route("/health", methods=["GET"])
def health():

    ready = camera_connected and recognition_ready

    response = {
        "station_id": STATION_ID,
        "status": "ok" if ready else "not_ready",
        "camera_connected": camera_connected,
        "recognition_ready": recognition_ready
    }

    return jsonify(response), 200 if ready else 503


# ==========================================
# POST /api/v1/recognize
# Запуск распознавания
# ==========================================

@app.route("/api/v1/recognize", methods=["POST"])
def recognize():

    start_time = time.perf_counter()

    # 1. Получаем JSON от 1С
    data = request.get_json(silent=True)

    # 2. Проверяем формат JSON
    if not isinstance(data, dict):
        return error_response(
            None,
            "INVALID_JSON",
            "Некорректный JSON",
            400
        )

    request_id = data.get("request_id")
    station_id = data.get("station_id")

    print(f"[1C] Получен запрос: {request_id}")

    # 3. Проверяем обязательные поля
    if (
        not isinstance(request_id, str)
        or not request_id.strip()
        or not isinstance(station_id, str)
        or not station_id.strip()
    ):
        return error_response(
            request_id if isinstance(request_id, str) else None,
            "INVALID_JSON",
            "Некорректные обязательные поля",
            400
        )

    # 4. Проверяем идентификатор станции
    if station_id != STATION_ID:
        return error_response(
            request_id,
            "STATION_MISMATCH",
            "Неверный идентификатор станции",
            409
        )

    # 5. Проверяем, свободна ли станция
    if not recognition_lock.acquire(blocking=False):
        return error_response(
            request_id,
            "SERVICE_BUSY",
            "Станция выполняет другой запрос",
            409
        )

    try:

        # 6. Проверяем повторный запрос
        if request_id in completed_requests:

            print(f"[SERVER] Повторный запрос: {request_id}")

            return jsonify(
                completed_requests[request_id]
            ), 200

        # 7. Проверяем готовность оборудования
        if not camera_connected or not recognition_ready:
            return error_response(
                request_id,
                "NOT_READY",
                "Станция не готова к распознаванию",
                503
            )

        # 8. Запускаем распознавание
        try:

            result = run_recognition()

        except Exception as e:

            print(f"[CAMERA] Ошибка: {e}")

            return error_response(
                request_id,
                "RECOGNITION_FAILED",
                "Ошибка распознавания",
                500
            )

        # 9. Формируем успешный ответ
        response = {
            "request_id": request_id,
            "station_id": STATION_ID,
            "success": True,
            "data": result,
            "processing_time_ms": 0,
            "error": None
        }

        # 10. Вычисляем время выполнения
        response["processing_time_ms"] = int(
            (time.perf_counter() - start_time) * 1000
        )

        http_response = jsonify(response)

        # 11. Сохраняем результат запроса
        completed_requests[request_id] = response

        print(
            f"[1C] Отправлен результат: {request_id} | "
            f"{response['processing_time_ms']} ms"
        )

        return http_response, 200

    except Exception as e:

        print(f"[SERVER] Внутренняя ошибка: {e}")

        return error_response(
            request_id,
            "INTERNAL_ERROR",
            "Внутренняя ошибка сервера",
            500
        )

    finally:

        # Освобождаем станцию при любом результате
        recognition_lock.release()


# ==========================================
# Запуск HTTP-сервера
# ==========================================

if __name__ == "__main__":

    print(f"[SERVER] Станция: {STATION_ID}")
    print(f"[SERVER] Запуск HTTP-сервера на порту {PORT}")

    app.run(
        host="0.0.0.0",
        port=PORT,
        threaded=True,
        debug=False
    )
