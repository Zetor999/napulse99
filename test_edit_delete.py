# [file name]: test_edit_delete.py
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
    print("\n🧪 ТЕСТ УДАЛЕНИЯ ОТЗЫВА")
    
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
    
    print(f"\n📊 ИТОГИ:")
    print(f"   Редактирование: {'✅ УСПЕХ' if edit_success else '❌ ОШИБКА'}")
    print(f"   Удаление: {'✅ УСПЕХ' if delete_success else '❌ ОШИБКА'}")
