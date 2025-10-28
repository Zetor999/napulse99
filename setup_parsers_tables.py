import sqlite3
import secrets

def setup_parsers_tables():
    """Создает таблицы для системы управления парсерами"""
    conn = sqlite3.connect('data/management.db')
    cursor = conn.cursor()
    
    # Таблица API ключей для парсеров
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS parser_api_keys (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        api_key TEXT UNIQUE NOT NULL,
        description TEXT,
        permissions TEXT,
        company_access TEXT,
        platform_access TEXT,
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_used TIMESTAMP,
        usage_count INTEGER DEFAULT 0
    )
    ''')
    
    # Таблица логов парсеров
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS parser_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        api_key_id INTEGER,
        company_name TEXT,
        platform_name TEXT,
        action TEXT,
        records_processed INTEGER,
        success_count INTEGER,
        error_count INTEGER,
        error_details TEXT,
        started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        completed_at TIMESTAMP,
        status TEXT,
        FOREIGN KEY (api_key_id) REFERENCES parser_api_keys (id)
    )
    ''')
    
    # Создаем тестовый API ключ если нет ключей
    cursor.execute("SELECT COUNT(*) FROM parser_api_keys")
    if cursor.fetchone()[0] == 0:
        test_api_key = secrets.token_urlsafe(32)
        permissions = '{"can_add_reviews": true, "can_update_reviews": true, "can_read_reviews": true}'
        company_access = '["all"]'
        platform_access = '["all"]'
        
        cursor.execute('''
        INSERT INTO parser_api_keys (name, api_key, description, permissions, company_access, platform_access)
        VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            'Тестовый парсер',
            test_api_key,
            'Демонстрационный API ключ для тестирования',
            permissions,
            company_access,
            platform_access
        ))
        
        print("✅ Создан тестовый API ключ для парсера:")
        print(f"   API Key: {test_api_key}")
        print("   ⚠️ Сохраните этот ключ для использования в парсерах!")
    
    conn.commit()
    conn.close()
    print("✅ Таблицы для парсеров созданы успешно!")

if __name__ == "__main__":
    setup_parsers_tables()
