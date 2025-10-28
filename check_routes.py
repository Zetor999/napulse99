from fastapi import FastAPI
import sqlite3
import os

# Создаем временное приложение для проверки
app = FastAPI()

# Добавляем базовые маршруты из нашего приложения
@app.get("/")
async def root():
    return {"message": "Hello World"}

@app.get("/login")
async def login():
    return {"message": "Login page"}

# Проверим зарегистрированные маршруты
print("🚀 ДИАГНОСТИКА МАРШРУТОВ")
print("=" * 50)

# Проверим существование файлов
files_to_check = [
    "web_interface.py",
    "templates/dashboard.html", 
    "templates/login.html",
    "templates/company_detail.html",
    "templates/platform_reviews.html",
    "templates/users_management.html",
    "templates/parsers_management.html"
]

print("📁 Проверка файлов:")
for file in files_to_check:
    exists = os.path.exists(file)
    status = "✅ СУЩЕСТВУЕТ" if exists else "❌ ОТСУТСТВУЕТ"
    print(f"  {status}: {file}")

# Проверим базу данных
print("\n🗄️ Проверка базы данных:")
try:
    conn = sqlite3.connect('data/management.db')
    cursor = conn.cursor()
    
    # Проверим таблицы
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    print("✅ Таблицы в базе:")
    for table in tables:
        print(f"   - {table[0]}")
    
    # Проверим компании
    cursor.execute("SELECT * FROM companies")
    companies = cursor.fetchall()
    print(f"✅ Компании в базе: {len(companies)}")
    for company in companies:
        print(f"   - ID: {company[0]}, Name: {company[1]}")
    
    # Проверим пользователей
    cursor.execute("SELECT id, username, role FROM users")
    users = cursor.fetchall()
    print(f"✅ Пользователи в базе: {len(users)}")
    for user in users:
        print(f"   - ID: {user[0]}, Username: {user[1]}, Role: {user[2]}")
    
    conn.close()
    
except Exception as e:
    print(f"❌ Ошибка базы данных: {e}")

print("\n🔍 Рекомендуемые маршруты для проверки:")
routes_to_test = [
    "GET  /",
    "GET  /login", 
    "POST /login",
    "POST /logout",
    "GET  /company/{name}",
    "POST /companies/add",
    "POST /companies/{id}/edit",
    "POST /companies/{id}/delete",
    "POST /company/{name}/add-platform",
    "POST /company/{name}/delete-platform",
    "GET  /company/{name}/platform/{platform}",
    "GET  /users",
    "POST /users/add", 
    "POST /users/{id}/toggle",
    "GET  /parsers",
    "POST /parsers/api-keys/add",
    "POST /parsers/api-keys/{id}/toggle",
    "POST /parsers/api-keys/{id}/delete"
]

for route in routes_to_test:
    print(f"   {route}")

print("\n💡 Для полной проверки запустите сервер и проверьте эти маршруты в браузере или через curl")
