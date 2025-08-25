import requests
from bs4 import BeautifulSoup
import sqlite3
import time

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (HTML, like Gecko) Chrome/109.0.0.0 Safari/537.36"
} 

def create_database():
    """Создаем базу данных и таблицу"""
    try:
        # Подключаемся к базе данных (файл создастся автоматически)
        conn = sqlite3.connect('tenders.db')
        cursor = conn.cursor()
        
        # Создаем таблицу если ее нет
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS tenders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            number TEXT,
            title TEXT,
            price TEXT,
            customer TEXT,
            end_date TEXT,
            link TEXT,
            page INTEGER,
            created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        ''')
        
        # Сохраняем изменения
        conn.commit()
        print("База данных создана успешно!")
        
    except Exception as e:
        print(f"Ошибка при создании базы данных: {e}")
    
    finally:
        # Всегда закрываем соединение
        if conn:
            conn.close()

def save_to_sqlite(tenders):
    """Сохраняем тендеры в SQLite"""
    try:
        # Подключаемся к базе
        conn = sqlite3.connect('tenders.db')
        cursor = conn.cursor()
        
        # Вставляем данные
        for tender in tenders:
            cursor.execute('''
            INSERT INTO tenders (number, title, price, customer, end_date, link, page)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                tender['number'],
                tender['title'],
                tender['price'],
                tender['customer'],
                tender['end_date'],
                tender['link'],
                tender['page']
            ))
        
        # Сохраняем изменения
        conn.commit()
        print(f"Успешно сохранено {len(tenders)} тендеров в базу данных!")
        
    except Exception as e:
        print(f"Ошибка при сохранении в базу: {e}")
    
    finally:
        # Всегда закрываем соединение
        if conn:
            conn.close()

def show_database_stats():
    """Показываем статистику базы данных"""
    try:
        conn = sqlite3.connect('tenders.db')
        cursor = conn.cursor()
        
        # Считаем общее количество записей
        cursor.execute("SELECT COUNT(*) FROM tenders")
        total = cursor.fetchone()[0]
        
        # Считаем количество страниц
        cursor.execute("SELECT COUNT(DISTINCT page) FROM tenders")
        pages = cursor.fetchone()[0]
        
        # Показываем последние 3 записи
        cursor.execute("SELECT * FROM tenders ORDER BY id DESC LIMIT 3")
        last_records = cursor.fetchall()
        
        print(f"\n=== СТАТИСТИКА БАЗЫ ДАННЫХ ===")
        print(f"Всего тендеров: {total}")
        print(f"Обработано страниц: {pages}")
        
        print("\nПоследние 3 тендера:")
        for record in last_records:
            print(f"ID: {record[0]}, Название: {record[2][:30]}...")
            
    except Exception as e:
        print(f"Ошибка при получении статистики: {e}")
    
    finally:
        if conn:
            conn.close()

def simple_parser():
    print("=== ПАРСЕР ROSTENDER.INFO С SQLite ===")
    
    # Сначала создаем базу данных
    create_database()
    
    # Список для хранения данных
    all_data = []
    
    # Парсим первые 3 страницы (для примера)
    for page in range(1, 4):
        print(f"Обрабатываю страницу {page}...")
        
        # URL страницы
        url = f"https://rostender.info/extsearch?page={page}"
        
        # Отправляем запрос с заголовками
        try:
            response = requests.get(url, headers=headers, timeout=10)
            
            # Проверяем ответ
            if response.status_code == 200:
                # Парсим HTML
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Ищем все карточки с тендерами
                cards = soup.find_all('div', class_='tender-row__wrapper')
                
                print(f"Найдено карточек: {len(cards)}")
                
                for card in cards:
                    try:
                        # Пытаемся найти заголовок
                        title_elem = card.find('a', class_='description')
                        title = title_elem.get('title') if title_elem else "Название не найдено"
                        
                        # Пытаемся найти цену
                        price_div = card.find('div', class_='starting-price__price')
                        price = price_div.text.strip() if price_div else "Цена не указана"
                        
                        # Пытаемся найти заказчика
                        customer_div = card.find('a', class_='list-branches__link')
                        customer = customer_div.text.strip() if customer_div else "Заказчик не указан"
                        
                        # Пытаемся найти номер тендера
                        number_elem = card.find('span', class_='tender-row__number')
                        number = number_elem.text.strip() if number_elem else "Номер не указан"
                        
                        # Пытаемся найти дату окончания
                        date_elem = card.find('div', class_='tender-row__date')
                        end_date = date_elem.text.strip() if date_elem else "Дата не указана"
                        
                        # Пытаемся найти ссылку
                        link_elem = card.find('a', class_='description')
                        link = "https://rostender.info" + link_elem['href'] if link_elem and link_elem.get('href') else "Ссылка не найдена"
                        
                        # Сохраняем данные
                        tender_data = {
                            'number': number,
                            'title': title,
                            'price': price,
                            'customer': customer,
                            'end_date': end_date,
                            'link': link,
                            'page': page
                        }
                        
                        all_data.append(tender_data)
                        print(f"  - Добавлен тендер: {title[:50]}...")
                        
                    except Exception as e:
                        print(f"  Ошибка при парсинге карточки: {e}")
                        continue
            
            else:
                print(f"Ошибка при загрузке страницы {page}: {response.status_code}")
                
        except requests.RequestException as e:
            print(f"Ошибка сети: {e}")
            continue
        
        # Делаем паузу между запросами
        time.sleep(2)
    
    # Сохраняем в базу данных
    if all_data:
        save_to_sqlite(all_data)
        show_database_stats()
    else:
        print("Не удалось собрать ни одного тендера")

# Запускаем
if __name__ == "__main__":
    simple_parser()