import sqlite3
import os
import json

def fix_companies():
    """Синхронизирует базу данных компаний с файловой системой"""
    
    conn = sqlite3.connect('data/management.db')
    cursor = conn.cursor()
    
    # Получаем все компании из базы
    cursor.execute('SELECT id, name, description FROM companies')
    companies = cursor.fetchall()
    
    print("📋 Компании в базе данных:")
    for company in companies:
        company_id, name, description = company
        print(f"  - ID: {company_id}, Название: '{name}'")
        
        # Создаем правильное имя папки
        folder_name = name.lower().replace(' ', '_')
        company_folder = f"data/companies/{folder_name}"
        
        # Проверяем существует ли папка
        if not os.path.exists(company_folder):
            print(f"  ⚠️  Папка не существует: {company_folder}")
            print(f"  🛠️  Создаем папку...")
            
            # Создаем папку
            os.makedirs(company_folder, exist_ok=True)
            
            # Создаем конфиг компании
            company_config = {
                "name": name,
                "description": description,
                "folder": company_folder,
                "platforms": {},
                "created_at": "2024-01-16"
            }
            
            with open(f"{company_folder}/config.json", 'w', encoding='utf-8') as f:
                json.dump(company_config, f, ensure_ascii=False, indent=2)
            
            print(f"  ✅ Папка создана: {company_folder}")
        else:
            print(f"  ✅ Папка существует: {company_folder}")
    
    conn.close()
    
    print("\n📁 Существующие папки компаний:")
    if os.path.exists('data/companies'):
        for folder in os.listdir('data/companies'):
            if os.path.isdir(f'data/companies/{folder}'):
                print(f"  - {folder}")

if __name__ == "__main__":
    fix_companies()
