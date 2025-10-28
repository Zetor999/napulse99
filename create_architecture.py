import sqlite3
import os
import json

def create_management_database():
    """Создает основную базу для управления компаниями"""
    os.makedirs('data/companies', exist_ok=True)
    
    conn = sqlite3.connect('data/management.db')
    cursor = conn.cursor()
    
    # Таблица компаний
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT TRUE
        )
    ''')
    
    # Таблица площадок (маркетплейсов)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS platforms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            base_url TEXT,
            parser_type TEXT,
            config_template TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Добавляем основные площадки
    platforms = [
        ('Яндекс Отзывы', 'https://yandex.ru/maps', 'yandex_maps', '{"company_id_required": true, "rating_system": 5}'),
        ('Google Reviews', 'https://google.com/maps', 'google_maps', '{"company_id_required": true, "rating_system": 5}'),
        ('Wildberries', 'https://wildberries.ru', 'wildberries', '{"product_based": true, "rating_system": 5}'),
        ('OZON', 'https://ozon.ru', 'ozon', '{"product_based": true, "rating_system": 5}'),
        ('Яндекс Маркет', 'https://market.yandex.ru', 'yandex_market', '{"product_based": true, "rating_system": 5}'),
        ('2GIS', 'https://2gis.ru', 'twogis', '{"company_id_required": true, "rating_system": 5}')
    ]
    
    cursor.executemany(
        'INSERT OR IGNORE INTO platforms (name, base_url, parser_type, config_template) VALUES (?, ?, ?, ?)',
        platforms
    )
    
    conn.commit()
    conn.close()
    print("✅ База управления создана: data/management.db")

def create_company_structure(company_name):
    """Создает структуру папок и баз данных для новой компании"""
    company_folder = f"data/companies/{company_name.lower().replace(' ', '_')}"
    os.makedirs(company_folder, exist_ok=True)
    
    # Создаем конфиг компании
    company_config = {
        "name": company_name,
        "folder": company_folder,
        "platforms": {},
        "created_at": "2024-01-16"
    }
    
    with open(f"{company_folder}/config.json", 'w', encoding='utf-8') as f:
        json.dump(company_config, f, ensure_ascii=False, indent=2)
    
    print(f"✅ Создана структура для компании: {company_name}")
    return company_folder

def create_platform_database(company_folder, platform_name):
    """Создает базу данных для конкретной площадки компании"""
    db_name = f"{company_folder}/{platform_name.lower().replace(' ', '_')}.db"
    
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    
    # Уникальная структура для отзывов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            external_id TEXT UNIQUE,
            rating INTEGER,
            review_text TEXT NOT NULL,
            author_name TEXT,
            review_date DATE NOT NULL,
            product_name TEXT,
            response_text TEXT,
            metadata TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Таблица для продуктов (для товарных площадок)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            external_id TEXT UNIQUE,
            name TEXT NOT NULL,
            category TEXT,
            price DECIMAL(10,2),
            url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Индексы
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_review_date ON reviews(review_date)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_rating ON reviews(rating)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_external_id ON reviews(external_id)')
    
    conn.commit()
    conn.close()
    
    print(f"✅ Создана база: {db_name}")
    return db_name

if __name__ == "__main__":
    print("🏗️ СОЗДАНИЕ АРХИТЕКТУРЫ КОМПАНИЙ И ПЛОЩАДОК")
    print("=" * 50)
    
    # Создаем основную базу управления
    create_management_database()
    
    # Создаем тестовые компании
    test_companies = [
        "ТехноМаркет",
        "ГаджетЛенд", 
        "ЭлектроникСтор"
    ]
    
    platforms = ['Яндекс Отзывы', 'Wildberries', 'OZON', 'Google Reviews']
    
    for company in test_companies:
        company_folder = create_company_structure(company)
        
        # Создаем базы для основных площадок
        for platform in platforms:
            create_platform_database(company_folder, platform)
    
    print(f"\n🎉 АРХИТЕКТУРА СОЗДАНА!")
    print("📁 Структура:")
    print("   - data/management.db (управление компаниями)")
    for company in test_companies:
        company_dir = company.lower().replace(' ', '_')
        print(f"   - data/companies/{company_dir}/ (папка компании)")
        for platform in platforms:
            db_name = platform.lower().replace(' ', '_')
            print(f"     └── {db_name}.db (база {platform})")
    
    print(f"\n🌐 Для веб-интерфейса запустите: python web_interface.py")
