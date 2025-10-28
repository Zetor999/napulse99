import requests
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
    print("\\n📝 Тестирование добавления отзыва...")
    result = add_single_review()
    
    if result:
        print("✅ УСПЕХ! Отзыв добавлен:")
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("❌ Не удалось добавить отзыв")
