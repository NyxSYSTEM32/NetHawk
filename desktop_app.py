import threading
import webview
from app import app, init_monitors
import time

def start_server():
    # Запускаємо наш веб-сервер Flask у фоні
    app.run(host='127.0.0.1', port=5000, use_reloader=False)

def main():
    # 1. Запускаємо фоновий моніторинг інтернету
    init_monitors()
    
    # 2. Запускаємо сервер Flask
    threading.Thread(target=start_server, daemon=True).start()
    
    # Даємо серверу секунду на запуск
    time.sleep(1)
    
    # 3. Створюємо нативне десктопне вікно, яке показує наш сайт
    window = webview.create_window(
        title="NetHawk Monitoring",
        url="http://127.0.0.1:5000",
        width=650,
        height=750,
        min_size=(600, 600)
    )
    
    # Запускаємо вікно. Коли ти його закриєш — зупиниться і програма
    webview.start()

if __name__ == "__main__":
    main()
