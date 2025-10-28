import sqlite3
import os
import json
from datetime import datetime

def check_all_databases():
    print("🔍 ПОЛНАЯ ПРОВЕРКА БАЗ ДАННЫХ")
    print("=" * 60)
    
    # 1. Проверка основной базы управления
    print("\n📊 1. ОСНОВНАЯ БАЗА УПРАВЛЕНИЯ (management.db)")
    print("-" * 50)
    
    try:
        conn = sqlite3.connect('data/management.db')
        cursor = conn.cursor()
        
        # Компании
        cursor.execute("SELECT id, name, description, created_at FROM companies")
        companies = cursor.fetchall()
        print(f"🏢 Компании в базе: {len(companies)}")
        for company in companies:
            print(f"   - ID: {company[0]}, Название: '{company[1]}', Описание: '{company[2]}'")
        
        # Пользователи
        cursor.execute("SELECT id, username, role, is_active FROM users")
        users = cursor.fetchall()
        print(f"👥 Пользователи в базе: {len(users)}")
        for user in users:
            print(f"   - ID: {user[0]}, Логин: '{user[1]}', Роль: {user[2]}, Активен: {user[3]}")
        
        # API ключи парсеров
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='parser_api_keys'")
        if cursor.fetchone():
            cursor.execute("SELECT id, name, is_active, usage_count FROM parser_api_keys")
            api_keys = cursor.fetchall()
            print(f"🔑 API ключи парсеров: {len(api_keys)}")
            for key in api_keys:
                print(f"   - ID: {key[0]}, Название: '{key[1]}', Активен: {key[2]}, Использований: {key[3]}")
        else:
            print("🔑 API ключи парсеров: таблица не существует")
        
        conn.close()
    except Exception as e:
        print(f"❌ Ошибка проверки основной базы: {e}")

    # 2. Проверка файловой структуры компаний
    print("\n📁 2. ФАЙЛОВАЯ СТРУКТУРА КОМПАНИЙ")
    print("-" * 50)
    
    companies_dir = 'data/companies'
    if not os.path.exists(companies_dir):
        print("❌ Папка companies не существует")
        return
    
    total_companies = 0
    total_databases = 0
    total_reviews = 0
    
    for company_folder in os.listdir(companies_dir):
        company_path = os.path.join(companies_dir, company_folder)
        if os.path.isdir(company_path):
            total_companies += 1
            print(f"\n🏢 Компания: {company_folder}")
            
            # Проверяем конфиг
            config_path = os.path.join(company_path, 'config.json')
            if os.path.exists(config_path):
                try:
                    with open(config_path, 'r', encoding='utf-8') as f:
                        config = json.load(f)
                    print(f"   ✅ config.json: {config.get('name', 'N/A')}")
                except Exception as e:
                    print(f"   ❌ Ошибка чтения config.json: {e}")
            else:
                print("   ❌ config.json: отсутствует")
            
            # Проверяем базы данных
            company_dbs = 0
            company_reviews = 0
            
            for file in os.listdir(company_path):
                if file.endswith('.db'):
                    company_dbs += 1
                    total_databases += 1
                    db_path = os.path.join(company_path, file)
                    
                    try:
                        db_conn = sqlite3.connect(db_path)
                        db_cursor = db_conn.cursor()
                        
                        # Проверяем таблицу reviews
                        db_cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='reviews'")
                        if db_cursor.fetchone():
                            db_cursor.execute("SELECT COUNT(*) FROM reviews")
                            reviews_count = db_cursor.fetchone()[0]
                            company_reviews += reviews_count
                            total_reviews += reviews_count
                            
                            # Получаем структуру таблицы
                            db_cursor.execute("PRAGMA table_info(reviews)")
                            columns = [col[1] for col in db_cursor.fetchall()]
                            
                            print(f"   📊 {file}: {reviews_count} записей")
                            print(f"      Структура: {', '.join(columns)}")
                            
                            # Показываем последние 2 записи для примера
                            if reviews_count > 0:
                                db_cursor.execute("SELECT external_id, rating, author_name, review_date FROM reviews ORDER BY id DESC LIMIT 2")
                                sample_records = db_cursor.fetchall()
                                for record in sample_records:
                                    print(f"      Пример: {record}")
                        else:
                            print(f"   ⚠️  {file}: таблица reviews не существует")
                        
                        db_conn.close()
                    except Exception as e:
                        print(f"   ❌ Ошибка проверки {file}: {e}")
            
            print(f"   📈 Итого по компании: {company_dbs} БД, {company_reviews} отзывов")

    # 3. Сводная статистика
    print("\n📈 3. СВОДНАЯ СТАТИСТИКА")
    print("-" * 50)
    print(f"🏢 Всего компаний: {total_companies}")
    print(f"🗃️  Всего баз данных: {total_databases}")
    print(f"💬 Всего отзывов: {total_reviews}")
    
    # 4. Проверка синхронизации
    print("\n🔄 4. ПРОВЕРКА СИНХРОНИЗАЦИИ")
    print("-" * 50)
    
    try:
        conn = sqlite3.connect('data/management.db')
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM companies")
        db_companies = [row[0].lower().replace(' ', '_') for row in cursor.fetchall()]
        fs_companies = os.listdir(companies_dir)
        
        print("Компании в базе данных:", db_companies)
        print("Компании в файловой системе:", fs_companies)
        
        # Проверяем соответствие
        missing_in_fs = set(db_companies) - set(fs_companies)
        missing_in_db = set(fs_companies) - set(db_companies)
        
        if missing_in_fs:
            print("❌ Компании есть в БД, но нет в файловой системе:", missing_in_fs)
        else:
            print("✅ Все компании из БД присутствуют в файловой системе")
            
        if missing_in_db:
            print("⚠️  Компании есть в файловой системе, но нет в БД:", missing_in_db)
        else:
            print("✅ Все компании из файловой системы присутствуют в БД")
        
        conn.close()
    except Exception as e:
        print(f"❌ Ошибка проверки синхронизации: {e}")

if __name__ == "__main__":
    check_all_databases()
