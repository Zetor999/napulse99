# [file name]: fix_api_endpoints_final.py
import os
import re

def fix_web_interface():
    """Добавляет все необходимые API эндпоинты в web_interface.py"""
    
    file_path = "web_interface.py"
    
    # Читаем текущее содержимое файла
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 1. Добавляем импорты Pydantic
    imports_to_add = '''from pydantic import BaseModel
from typing import List, Dict, Any, Optional
'''
    
    # Находим место для вставки импортов (после существующих импортов)
    if 'from pydantic import BaseModel' not in content:
        # Вставляем после последнего импорта
        last_import_match = list(re.finditer(r'^(import|from).*$', content, re.MULTILINE))[-1]
        insert_pos = last_import_match.end() + 1
        content = content[:insert_pos] + '\n' + imports_to_add + content[insert_pos:]
    
    # 2. Добавляем Pydantic модели
    pydantic_models = '''

# ==================== PYDANTIC МОДЕЛИ ДЛЯ API ====================

class ReviewData(BaseModel):
    external_id: str
    rating: int
    review_text: str
    author_name: Optional[str] = ""
    review_date: str
    product_name: Optional[str] = ""
    response_text: Optional[str] = ""
    metadata: Optional[Dict[str, Any]] = {}

class AddReviewRequest(BaseModel):
    company_name: str
    platform_name: str
    review: ReviewData

class BulkReviewRequest(BaseModel):
    company_name: str
    platform_name: str
    reviews: List[ReviewData]
'''
    
    # 3. Добавляем функции проверки API ключа и логирования
    api_functions = '''

# ==================== API ДЛЯ ПАРСЕРОВ ====================

def verify_api_key(api_key: str = Header(...)):
    """Проверка API ключа"""
    conn = get_management_db()
    cursor = conn.cursor()
    
    cursor.execute(
        "SELECT id, name, permissions, company_access, platform_access, is_active "
        "FROM parser_api_keys "
        "WHERE api_key = ? AND is_active = TRUE",
        (api_key,)
    )
    
    api_key_data = cursor.fetchone()
    conn.close()
    
    if not api_key_data:
        raise HTTPException(status_code=401, detail="Неверный или неактивный API ключ")
    
    return {
        'id': api_key_data[0],
        'name': api_key_data[1],
        'permissions': json.loads(api_key_data[2]) if api_key_data[2] else {},
        'company_access': json.loads(api_key_data[3]) if api_key_data[3] else [],
        'platform_access': json.loads(api_key_data[4]) if api_key_data[4] else [],
        'is_active': api_key_data[5]
    }

def log_parser_action(api_key_id: int, company_name: str, platform_name: str, action: str, 
                     records_processed: int, success_count: int, error_count: int = 0, 
                     error_details: str = None, status: str = "completed"):
    """Логирование действий парсера"""
    conn = get_management_db()
    cursor = conn.cursor()
    
    cursor.execute(
        "INSERT INTO parser_logs "
        "(api_key_id, company_name, platform_name, action, records_processed, "
        "success_count, error_count, error_details, completed_at, status) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (api_key_id, company_name, platform_name, action, records_processed,
         success_count, error_count, error_details, datetime.now(), status)
    )
    
    # Обновляем счетчик использования API ключа
    cursor.execute(
        "UPDATE parser_api_keys "
        "SET usage_count = usage_count + 1, last_used = ? "
        "WHERE id = ?",
        (datetime.now(), api_key_id)
    )
    
    conn.commit()
    conn.close()
'''
    
    # 4. Добавляем API эндпоинты
    api_endpoints = '''
@app.post("/api/reviews/add")
async def api_add_review(
    request: AddReviewRequest,
    api_key: dict = Depends(verify_api_key)
):
    """API для добавления одного отзыва"""
    try:
        company_name = request.company_name
        platform_name = request.platform_name
        review_data = request.review
        
        # Проверяем доступ к компании
        company_access = api_key['company_access']
        if company_access != ["all"] and company_name not in company_access:
            raise HTTPException(status_code=403, detail="Доступ к компании запрещен")
        
        # Проверяем доступ к платформе
        platform_access = api_key['platform_access']
        if platform_access != ["all"] and platform_name not in platform_access:
            raise HTTPException(status_code=403, detail="Доступ к платформе запрещен")
        
        # Проверяем права
        permissions = api_key['permissions']
        if not permissions.get('can_add_reviews', False):
            raise HTTPException(status_code=403, detail="Нет прав на добавление отзывов")
        
        # Находим папку компании
        company_folder, found_name = find_company_folder(company_name)
        if not company_folder:
            raise HTTPException(status_code=404, detail=f"Компания '{company_name}' не найдена")
        
        # Путь к базе данных платформы
        db_filename = f"{platform_name.lower().replace(' ', '_')}.db"
        db_path = f"{company_folder}/{db_filename}"
        
        # Проверяем существует ли база данных
        if not os.path.exists(db_path):
            raise HTTPException(status_code=404, detail=f"Платформа '{platform_name}' не найдена для компании '{found_name}'")
        
        # Добавляем отзыв в базу
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                "INSERT OR REPLACE INTO reviews "
                "(external_id, rating, review_text, author_name, review_date, product_name, response_text, metadata, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    review_data.external_id,
                    review_data.rating,
                    review_data.review_text,
                    review_data.author_name,
                    review_data.review_date,
                    review_data.product_name,
                    review_data.response_text,
                    json.dumps(review_data.metadata),
                    datetime.now()
                )
            )
            
            conn.commit()
            review_id = cursor.lastrowid
            
        except Exception as e:
            conn.rollback()
            raise HTTPException(status_code=500, detail=f"Ошибка базы данных: {e}")
        finally:
            conn.close()
        
        # Логируем действие
        log_parser_action(
            api_key_id=api_key['id'],
            company_name=found_name,
            platform_name=platform_name,
            action="add_review",
            records_processed=1,
            success_count=1
        )
        
        return {
            "status": "success",
            "message": "Отзыв успешно добавлен",
            "review_id": review_id,
            "company": found_name,
            "platform": platform_name
        }
        
    except HTTPException:
        raise
    except Exception as e:
        # Логируем ошибку
        log_parser_action(
            api_key_id=api_key['id'],
            company_name=company_name,
            platform_name=platform_name,
            action="add_review",
            records_processed=1,
            success_count=0,
            error_count=1,
            error_details=str(e),
            status="failed"
        )
        raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {e}")

@app.post("/api/reviews/bulk")
async def api_add_bulk_reviews(
    request: BulkReviewRequest,
    api_key: dict = Depends(verify_api_key)
):
    """API для массового добавления отзывов"""
    try:
        company_name = request.company_name
        platform_name = request.platform_name
        reviews_data = request.reviews
        
        if not reviews_data:
            raise HTTPException(status_code=400, detail="Список отзывов пуст")
        
        # Проверяем доступ (аналогично single review)
        company_access = api_key['company_access']
        if company_access != ["all"] and company_name not in company_access:
            raise HTTPException(status_code=403, detail="Доступ к компании запрещен")
        
        platform_access = api_key['platform_access']
        if platform_access != ["all"] and platform_name not in platform_access:
            raise HTTPException(status_code=403, detail="Доступ к платформе запрещен")
        
        permissions = api_key['permissions']
        if not permissions.get('can_add_reviews', False):
            raise HTTPException(status_code=403, detail="Нет прав на добавление отзывов")
        
        # Находим папку компании
        company_folder, found_name = find_company_folder(company_name)
        if not company_folder:
            raise HTTPException(status_code=404, detail=f"Компания '{company_name}' не найдена")
        
        db_filename = f"{platform_name.lower().replace(' ', '_')}.db"
        db_path = f"{company_folder}/{db_filename}"
        
        if not os.path.exists(db_path):
            raise HTTPException(status_code=404, detail=f"Платформа '{platform_name}' не найдена")
        
        # Добавляем отзывы пакетно
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        success_count = 0
        error_count = 0
        error_details = []
        
        for review_data in reviews_data:
            try:
                cursor.execute(
                    "INSERT OR REPLACE INTO reviews "
                    "(external_id, rating, review_text, author_name, review_date, product_name, response_text, metadata, updated_at) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        review_data.external_id,
                        review_data.rating,
                        review_data.review_text,
                        review_data.author_name,
                        review_data.review_date,
                        review_data.product_name,
                        review_data.response_text,
                        json.dumps(review_data.metadata),
                        datetime.now()
                    )
                )
                success_count += 1
                
            except Exception as e:
                error_count += 1
                error_details.append(f"Отзыв {review_data.external_id}: {str(e)}")
        
        conn.commit()
        conn.close()
        
        # Логируем действие
        log_parser_action(
            api_key_id=api_key['id'],
            company_name=found_name,
            platform_name=platform_name,
            action="bulk_add_reviews",
            records_processed=len(reviews_data),
            success_count=success_count,
            error_count=error_count,
            error_details="; ".join(error_details) if error_details else None
        )
        
        return {
            "status": "success",
            "message": f"Обработано {success_count} из {len(reviews_data)} отзывов",
            "processed": len(reviews_data),
            "success_count": success_count,
            "error_count": error_count,
            "errors": error_details if error_details else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        log_parser_action(
            api_key_id=api_key['id'],
            company_name=company_name,
            platform_name=platform_name,
            action="bulk_add_reviews",
            records_processed=len(reviews_data),
            success_count=0,
            error_count=len(reviews_data),
            error_details=str(e),
            status="failed"
        )
        raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {e}")

@app.get("/api/companies")
async def api_get_companies(api_key: dict = Depends(verify_api_key)):
    """API для получения списка компаний"""
    conn = get_management_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT name FROM companies ORDER BY name")
    companies = [row[0] for row in cursor.fetchall()]
    
    conn.close()
    
    # Фильтруем по доступу API ключа
    company_access = api_key['company_access']
    if company_access != ["all"]:
        companies = [c for c in companies if c in company_access]
    
    return {
        "status": "success",
        "companies": companies,
        "count": len(companies)
    }

@app.get("/api/health")
async def api_health():
    """Проверка здоровья API"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "service": "Company Reviews API"
    }
'''
    
    # 5. Удаляем старые API эндпоинты если они есть
    if '/api/reviews/add' in content:
        print("🗑️  Удаляем старые API эндпоинты...")
        # Находим начало и конец существующих API эндпоинтов
        api_start = content.find('@app.post("/api/reviews/add")')
        if api_start != -1:
            # Находим конец блока API (перед if __name__ == "__main__":)
            main_start = content.find('if __name__ == "__main__":')
            if main_start != -1:
                # Удаляем старый блок API
                content = content[:api_start] + content[main_start:]
    
    # 6. Вставляем все компоненты в правильном порядке перед запуском приложения
    main_start = content.find('if __name__ == "__main__":')
    if main_start != -1:
        # Вставляем все компоненты в правильном порядке
        all_components = pydantic_models + api_functions + api_endpoints + '\n'
        content = content[:main_start] + all_components + content[main_start:]
    
    # Создаем резервную копию
    backup_path = "web_interface.py.backup"
    with open(backup_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    # Записываем обновленный файл
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Файл web_interface.py успешно обновлен!")
    print("✅ Создана резервная копия: web_interface.py.backup")
    return True

def create_test_script():
    """Создает тестовый скрипт для проверки API"""
    test_script = '''import requests
import json
from datetime import datetime

# Конфигурация
API_KEY = "DXn_NsUnXsNcXvitDopu4_UtLbAiBDxgSevDPhv3gjM"
BASE_URL = "http://91.228.153.139:8000"

def test_api_health():
    """Проверка доступности API"""
    try:
        response = requests.get(f"{BASE_URL}/api/health")
        print("✅ Health check:", response.json())
        return True
    except Exception as e:
        print("❌ API недоступен:", e)
        return False

def test_get_companies():
    """Получение списка компаний"""
    headers = {"X-API-Key": API_KEY}
    
    try:
        response = requests.get(f"{BASE_URL}/api/companies", headers=headers)
        print("📋 Компании:", response.json())
        return response.json().get('companies', [])
    except Exception as e:
        print("❌ Ошибка получения компаний:", e)
        return []

def add_single_review():
    """Добавление одного отзыва"""
    headers = {
        "X-API-Key": API_KEY,
        "Content-Type": "application/json"
    }
    
    # Данные в правильном формате
    data = {
        "company_name": "grass",
        "platform_name": "wildberries", 
        "review": {
            "external_id": f"test_review_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "rating": 5,
            "review_text": "Отличный сервис! Быстрая доставка через API.",
            "author_name": "Иван Иванов",
            "review_date": "2024-01-16",
            "product_name": "Телефон",
            "response_text": "Спасибо за отзыв!",
            "metadata": {"source": "api", "verified": True}
        }
    }
    
    print("📤 Отправка данных:", json.dumps(data, ensure_ascii=False, indent=2))
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/reviews/add",
            headers=headers,
            json=data
        )
        
        print("📥 Ответ сервера:")
        print("Status Code:", response.status_code)
        print("Response:", response.text)
        
        if response.status_code == 200:
            return response.json()
        else:
            print("❌ Ошибка:", response.text)
            return None
            
    except Exception as e:
        print("❌ Ошибка запроса:", e)
        return None

if __name__ == "__main__":
    print("🚀 ТЕСТИРОВАНИЕ API")
    print("=" * 50)
    
    # 1. Проверяем доступность API
    if not test_api_health():
        exit(1)
    
    # 2. Получаем список компаний
    companies = test_get_companies()
    
    # 3. Добавляем тестовый отзыв
    print("\\\\n📝 Тестирование добавления отзыва...")
    result = add_single_review()
    
    if result:
        print("✅ УСПЕХ! Отзыв добавлен:")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("❌ Не удалось добавить отзыв")
'''
    
    with open("test_api_fixed.py", "w", encoding="utf-8") as f:
        f.write(test_script)
    
    print("✅ Создан тестовый скрипт: test_api_fixed.py")

if __name__ == "__main__":
    print("🚀 АВТОМАТИЧЕСКОЕ ДОБАВЛЕНИЕ API ЭНДПОИНТОВ")
    print("=" * 60)
    
    if not os.path.exists("web_interface.py"):
        print("❌ Файл web_interface.py не найден!")
        exit(1)
    
    # Обновляем web_interface.py
    if fix_web_interface():
        # Создаем тестовый скрипт
        create_test_script()
        
        print("\n🎉 ВСЕ ИЗМЕНЕНИЯ УСПЕШНО ВНЕСЕНЫ!")
        print("📋 Дальнейшие действия:")
        print("   1. Перезапустите сервер: python web_interface.py")
        print("   2. Протестируйте API: python test_api_fixed.py")
        print("   3. Проверьте логи в таблице parser_logs")
    else:
        print("❌ Не удалось обновить файл")
