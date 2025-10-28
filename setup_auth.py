import sqlite3
import hashlib
import os
import secrets

def setup_authentication():
    """Создает таблицы для системы аутентификации"""
    conn = sqlite3.connect('data/management.db')
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            email TEXT,
            full_name TEXT,
            role TEXT NOT NULL DEFAULT 'user',
            permissions JSON,
            is_active BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP
        )
    ''')
    
    # Таблица сессий
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            session_token TEXT UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Создаем суперпользователя если его нет
    cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'superadmin'")
    if cursor.fetchone()[0] == 0:
        # Генерируем случайный пароль для суперпользователя
        superadmin_password = "admin123"  # В реальной системе нужно запросить у пользователя
        password_hash = hashlib.sha256(superadmin_password.encode()).hexdigest()
        
        cursor.execute('''
            INSERT INTO users (username, password_hash, email, full_name, role, permissions)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            'superadmin',
            password_hash,
            'admin@companyreviews.com',
            'Супер Администратор',
            'superadmin',
            '{"can_manage_users": true, "can_manage_companies": true, "can_view_all": true, "can_edit_all": true}'
        ))
        
        print("✅ Создан суперпользователь:")
        print(f"   Логин: superadmin")
        print(f"   Пароль: {superadmin_password}")
        print("   ⚠️  Смените пароль после первого входа!")
    
    conn.commit()
    conn.close()
    print("✅ Система аутентификации настроена")

if __name__ == "__main__":
    setup_authentication()
