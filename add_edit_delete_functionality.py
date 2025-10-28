# [file name]: fix_edit_delete_errors.py
import os
import re

def fix_pydantic_models():
    """Добавляет Pydantic модели для эндпоинтов редактирования и удаления"""
    
    file_path = "web_interface.py"
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Проверяем, есть ли уже модели для редактирования и удаления
    if 'class UpdateReviewRequest' in content:
        print("✅ Pydantic модели для редактирования и удаления уже существуют")
        return True
    
    # Находим место после существующих Pydantic моделей
    models_end = content.find('class BulkReviewRequest')
    if models_end == -1:
        print("❌ Не найдены существующие Pydantic модели")
        return False
    
    # Находим конец класса BulkReviewRequest
    bulk_end = content.find('\n\n', models_end)
    if bulk_end == -1:
        bulk_end = content.find('\nclass', models_end)
    
    # Добавляем новые модели
    new_models = '''

class UpdateReviewRequest(BaseModel):
    company_name: str
    platform_name: str
    external_id: str
    update_data: Dict[str, Any]

class DeleteReviewRequest(BaseModel):
    company_name: str
    platform_name: str
    external_id: str
'''
    
    # Вставляем новые модели
    content = content[:bulk_end] + new_models + content[bulk_end:]
    
    # Создаем резервную копию
    backup_path = "web_interface.py.backup4"
    with open(backup_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    # Записываем обновленный файл
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ Pydantic модели для редактирования и удаления добавлены")
    return True

def fix_api_endpoints():
    """Исправляет API эндпоинты для использования Pydantic моделей"""
    
    file_path = "web_interface.py"
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Исправляем эндпоинт update
    old_update = '''@app.put("/api/reviews/update")
async def api_update_review(
    request: dict,
    api_key: dict = Depends(verify_api_key)
):'''
    
    new_update = '''@app.put("/api/reviews/update")
async def api_update_review(
    request: UpdateReviewRequest,
    api_key: dict = Depends(verify_api_key)
):'''
    
    content = content.replace(old_update, new_update)
    
    # Исправляем эндпоинт delete
    old_delete = '''@app.delete("/api/reviews/delete")
async def api_delete_review(
    request: dict,
    api_key: dict = Depends(verify_api_key)
):'''
    
    new_delete = '''@app.delete("/api/reviews/delete")
async def api_delete_review(
    request: DeleteReviewRequest,
    api_key: dict = Depends(verify_api_key)
):'''
    
    content = content.replace(old_delete, new_delete)
    
    # Обновляем код внутри функций для работы с Pydantic моделями
    # Для update_review
    update_pattern = r'(async def api_update_review\(.*?\):.*?)company_name = request\.get\(\'company_name\'\)'
    update_replacement = r'\1company_name = request.company_name'
    content = re.sub(update_pattern, update_replacement, content, flags=re.DOTALL)
    
    update_pattern2 = r'platform_name = request\.get\(\'platform_name\'\)'
    update_replacement2 = 'platform_name = request.platform_name'
    content = content.replace(update_pattern2, update_replacement2)
    
    update_pattern3 = r'external_id = request\.get\(\'external_id\'\)'
    update_replacement3 = 'external_id = request.external_id'
    content = content.replace(update_pattern3, update_replacement3)
    
    update_pattern4 = r'update_data = request\.get\(\'update_data\', \{\}\)'
    update_replacement4 = 'update_data = request.update_data'
    content = content.replace(update_pattern4, update_replacement4)
    
    # Для delete_review
    delete_pattern = r'company_name = request\.get\(\'company_name\'\)'
    delete_replacement = 'company_name = request.company_name'
    content = content.replace(delete_pattern, delete_replacement)
    
    delete_pattern2 = r'platform_name = request\.get\(\'platform_name\'\)'
    delete_replacement2 = 'platform_name = request.platform_name'
    content = content.replace(delete_pattern2, delete_replacement2)
    
    delete_pattern3 = r'external_id = request\.get\(\'external_id\'\)'
    delete_replacement3 = 'external_id = request.external_id'
    content = content.replace(delete_pattern3, delete_replacement3)
    
    # Создаем резервную копию
    backup_path = "web_interface.py.backup5"
    with open(backup_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    # Записываем обновленный файл
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ API эндпоинты исправлены для работы с Pydantic моделями")
    return True

def fix_javascript_in_template():
    """Исправляет JavaScript в шаблоне для правильной отправки данных"""
    
    template_path = "templates/platform_reviews.html"
    
    if not os.path.exists(template_path):
        print("❌ Шаблон platform_reviews.html не найден")
        return False
    
    with open(template_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Исправляем JavaScript для update
    old_update_js = '''const response = await fetch('/api/reviews/update', {
                    method: 'PUT',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        company_name: '{{ company_name|lower }}',
                        platform_name: '{{ platform_name|lower|replace(" ", "_") }}',
                        external_id: externalId,
                        update_data: updateData
                    })
                });'''
    
    new_update_js = '''const response = await fetch('/api/reviews/update', {
                    method: 'PUT',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        company_name: '{{ company_name }}',
                        platform_name: '{{ platform_name|lower|replace(" ", "_") }}',
                        external_id: externalId,
                        update_data: updateData
                    })
                });'''
    
    content = content.replace(old_update_js, new_update_js)
    
    # Исправляем JavaScript для delete
    old_delete_js = '''const response = await fetch('/api/reviews/delete', {
                    method: 'DELETE',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        company_name: '{{ company_name|lower }}',
                        platform_name: '{{ platform_name|lower|replace(" ", "_") }}',
                        external_id: externalId
                    })
                });'''
    
    new_delete_js = '''const response = await fetch('/api/reviews/delete', {
                    method: 'DELETE',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        company_name: '{{ company_name }}',
                        platform_name: '{{ platform_name|lower|replace(" ", "_") }}',
                        external_id: externalId
                    })
                });'''
    
    content = content.replace(old_delete_js, new_delete_js)
    
    # Записываем исправленный шаблон
    with open(template_path, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print("✅ JavaScript в шаблоне исправлен")
    return True

def create_test_script():
    """Создает тестовый скрипт для проверки функционала"""
    
    test_script = '''# [file name]: test_edit_delete.py
import requests
import json
from datetime import datetime

API_KEY = "DXn_NsUnXsNcXvitDopu4_UtLbAiBDxgSevDPhv3gjM"
BASE_URL = "http://91.228.153.139:8000"

def test_edit_review():
    """Тестирует редактирование отзыва"""
    print("🧪 ТЕСТ РЕДАКТИРОВАНИЯ ОТЗЫВА")
    
    headers = {
        "api-key": API_KEY,
        "Content-Type": "application/json"
    }
    
    # Сначала создаем тестовый отзыв
    create_data = {
        "company_name": "grass",
        "platform_name": "wildberries",
        "review": {
            "external_id": f"test_edit_{datetime.now().strftime('%H%M%S')}",
            "rating": 3,
            "review_text": "Оригинальный текст отзыва для редактирования",
            "author_name": "Тестовый Автор",
            "review_date": "2024-01-16",
            "product_name": "Тестовый товар"
        }
    }
    
    print("1. Создаем тестовый отзыв...")
    response = requests.post(f"{BASE_URL}/api/reviews/add", headers=headers, json=create_data)
    
    if response.status_code != 200:
        print(f"❌ Ошибка создания отзыва: {response.text}")
        return False
    
    created_review = response.json()
    external_id = created_review.get('external_id')
    print(f"✅ Отзыв создан: {external_id}")
    
    # Теперь редактируем его
    update_data = {
        "company_name": "grass",
        "platform_name": "wildberries",
        "external_id": external_id,
        "update_data": {
            "rating": 5,
            "review_text": "ОБНОВЛЕННЫЙ текст отзыва после редактирования!",
            "author_name": "Обновленный Автор",
            "product_name": "Обновленный товар",
            "response_text": "Спасибо за обновленный отзыв!"
        }
    }
    
    print("2. Редактируем отзыв...")
    response = requests.put(f"{BASE_URL}/api/reviews/update", headers=headers, json=update_data)
    
    if response.status_code == 200:
        print("✅ Отзыв успешно отредактирован!")
        print(f"📊 Результат: {response.json()}")
        return True
    else:
        print(f"❌ Ошибка редактирования: {response.status_code}")
        print(f"📄 Ответ: {response.text}")
        return False

def test_delete_review():
    """Тестирует удаление отзыва"""
    print("\\n🧪 ТЕСТ УДАЛЕНИЯ ОТЗЫВА")
    
    headers = {
        "api-key": API_KEY,
        "Content-Type": "application/json"
    }
    
    # Сначала создаем тестовый отзыв
    create_data = {
        "company_name": "grass",
        "platform_name": "wildberries",
        "review": {
            "external_id": f"test_delete_{datetime.now().strftime('%H%M%S')}",
            "rating": 2,
            "review_text": "Этот отзыв будет удален",
            "author_name": "Удаляемый Автор",
            "review_date": "2024-01-16"
        }
    }
    
    print("1. Создаем тестовый отзыв для удаления...")
    response = requests.post(f"{BASE_URL}/api/reviews/add", headers=headers, json=create_data)
    
    if response.status_code != 200:
        print(f"❌ Ошибка создания отзыва: {response.text}")
        return False
    
    created_review = response.json()
    external_id = created_review.get('external_id')
    print(f"✅ Отзыв создан: {external_id}")
    
    # Теперь удаляем его
    delete_data = {
        "company_name": "grass",
        "platform_name": "wildberries",
        "external_id": external_id
    }
    
    print("2. Удаляем отзыв...")
    response = requests.delete(f"{BASE_URL}/api/reviews/delete", headers=headers, json=delete_data)
    
    if response.status_code == 200:
        print("✅ Отзыв успешно удален!")
        print(f"📊 Результат: {response.json()}")
        return True
    else:
        print(f"❌ Ошибка удаления: {response.status_code}")
        print(f"📄 Ответ: {response.text}")
        return False

if __name__ == "__main__":
    print("🚀 ТЕСТИРОВАНИЕ ФУНКЦИОНАЛА РЕДАКТИРОВАНИЯ И УДАЛЕНИЯ")
    print("=" * 60)
    
    # Тестируем редактирование
    edit_success = test_edit_review()
    
    # Тестируем удаление
    delete_success = test_delete_review()
    
    print(f"\\n📊 ИТОГИ:")
    print(f"   Редактирование: {'✅ УСПЕХ' if edit_success else '❌ ОШИБКА'}")
    print(f"   Удаление: {'✅ УСПЕХ' if delete_success else '❌ ОШИБКА'}")
'''
    
    with open("test_edit_delete.py", "w", encoding="utf-8") as f:
        f.write(test_script)
    
    print("✅ Тестовый скрипт создан: test_edit_delete.py")
    return True

def main():
    """Основная функция исправления ошибок"""
    print("🚀 ИСПРАВЛЕНИЕ ОШИБОК 422 UNPROCESSABLE ENTITY")
    print("=" * 60)
    
    steps = [
        ("Добавление Pydantic моделей", fix_pydantic_models),
        ("Исправление API эндпоинтов", fix_api_endpoints),
        ("Исправление JavaScript в шаблоне", fix_javascript_in_template),
        ("Создание тестового скрипта", create_test_script)
    ]
    
    success_count = 0
    for step_name, step_function in steps:
        print(f"\n📋 {step_name}...")
        if step_function():
            success_count += 1
            print(f"✅ {step_name} - ВЫПОЛНЕНО")
        else:
            print(f"❌ {step_name} - ОШИБКА")
    
    print(f"\n{'='*60}")
    if success_count == len(steps):
        print("🎉 ВСЕ ИСПРАВЛЕНИЯ УСПЕШНО ВНЕСЕНЫ!")
        print("\n🚀 ПЕРЕЗАПУСТИТЕ СЕРВЕР ДЛЯ ПРИМЕНЕНИЯ ИЗМЕНЕНИЙ:")
        print("   python web_interface.py")
        print("\n🧪 ДЛЯ ТЕСТИРОВАНИЯ ЗАПУСТИТЕ:")
        print("   python test_edit_delete.py")
    else:
        print(f"⚠️  Выполнено {success_count} из {len(steps)} шагов")

if __name__ == "__main__":
    main()
