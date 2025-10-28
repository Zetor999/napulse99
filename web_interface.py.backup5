from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, Request, Form, HTTPException, Response, Depends, Header
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import sqlite3
import os
import json
import shutil
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import urllib.parse

app = FastAPI(title="Company Reviews Platform - Complete")

os.makedirs("templates", exist_ok=True)
os.makedirs("static", exist_ok=True)
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

# Конфигурация
SESSION_DURATION_DAYS = 7

def get_management_db():
    return sqlite3.connect('data/management.db')

# ==================== СИСТЕМА АУТЕНТИФИКАЦИИ ====================

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(password: str, password_hash: str) -> bool:
    return hash_password(password) == password_hash

def create_session(user_id: int) -> str:
    session_token = secrets.token_urlsafe(32)
    conn = get_management_db()
    cursor = conn.cursor()
    expires_at = datetime.now() + timedelta(days=SESSION_DURATION_DAYS)
    cursor.execute('''
    INSERT INTO user_sessions (user_id, session_token, expires_at)
    VALUES (?, ?, ?)
    ''', (user_id, session_token, expires_at))
    conn.commit()
    conn.close()
    return session_token

def get_user_from_session(session_token: str):
    if not session_token:
        return None
    conn = get_management_db()
    cursor = conn.cursor()
    cursor.execute('''
    SELECT u.* FROM users u
    JOIN user_sessions s ON u.id = s.user_id
    WHERE s.session_token = ? AND s.expires_at > ? AND u.is_active = TRUE
    ''', (session_token, datetime.now()))
    user = cursor.fetchone()
    conn.close()
    if user:
        return {
            'id': user[0],
            'username': user[1],
            'email': user[3],
            'full_name': user[4],
            'role': user[5],
            'permissions': json.loads(user[6]) if user[6] else {},
            'is_active': user[7]
        }
    return None

async def get_current_user(request: Request):
    session_token = request.cookies.get("session_token")
    user = get_user_from_session(session_token) if session_token else None
    request.state.user = user
    return user

def require_auth(user = Depends(get_current_user)):
    if not user:
        raise HTTPException(status_code=303, headers={"Location": "/login"})
    return user

def require_permission(permission: str):
    def permission_checker(user = Depends(get_current_user)):
        if not user:
            raise HTTPException(status_code=303, headers={"Location": "/login"})
        if user['role'] == 'superadmin':
            return user
        user_permissions = user.get('permissions', {})
        if not user_permissions.get(permission, False):
            raise HTTPException(status_code=403, detail=f"Недостаточно прав: {permission}")
        return user
    return permission_checker

# ==================== АУТЕНТИФИКАЦИЯ ====================

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    user = await get_current_user(request)
    if user:
        return RedirectResponse("/", status_code=303)
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
async def login_user(
    response: Response,
    username: str = Form(...),
    password: str = Form(...)
):
    conn = get_management_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM users WHERE username = ? AND is_active = TRUE', (username,))
    user = cursor.fetchone()
    if not user or not verify_password(password, user[2]):
        conn.close()
        return RedirectResponse("/login?error=Неверный логин или пароль", status_code=303)
    cursor.execute('UPDATE users SET last_login = ? WHERE id = ?', (datetime.now(), user[0]))
    conn.commit()
    conn.close()
    session_token = create_session(user[0])
    response = RedirectResponse("/", status_code=303)
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        max_age=SESSION_DURATION_DAYS * 24 * 60 * 60,
        secure=False
    )
    return response

@app.post("/logout")
async def logout_user(response: Response, user: dict = Depends(get_current_user)):
    session_token = None
    if user:
        conn = get_management_db()
        cursor = conn.cursor()
        cursor.execute('SELECT session_token FROM user_sessions WHERE user_id = ?', (user['id'],))
        session = cursor.fetchone()
        if session:
            session_token = session[0]
            cursor.execute('DELETE FROM user_sessions WHERE session_token = ?', (session_token,))
            conn.commit()
        conn.close()
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie("session_token")
    return response

# ==================== ГЛАВНАЯ СТРАНИЦА ====================

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, user: dict = Depends(require_auth)):
    conn = get_management_db()
    cursor = conn.cursor()
    try:
        if user['role'] == 'superadmin':
            cursor.execute('SELECT * FROM companies ORDER BY created_at DESC')
        else:
            cursor.execute('SELECT * FROM companies ORDER BY created_at DESC')
        companies = cursor.fetchall()
        cursor.execute('SELECT * FROM platforms ORDER BY name')
        platforms = cursor.fetchall()
        companies_with_stats = []
        for company in companies:
            company_id, name, description, created_at, is_active = company
            company_folder = f"data/companies/{name.lower().replace(' ', '_')}"
            db_count = 0
            total_reviews = 0
            if os.path.exists(company_folder):
                for file in os.listdir(company_folder):
                    if file.endswith('.db'):
                        db_count += 1
                        try:
                            db_conn = sqlite3.connect(f"{company_folder}/{file}")
                            db_cursor = db_conn.cursor()
                            db_cursor.execute("SELECT COUNT(*) FROM reviews")
                            total_reviews += db_cursor.fetchone()[0]
                            db_conn.close()
                        except:
                            pass
            companies_with_stats.append({
                'id': company_id,
                'name': name,
                'description': description,
                'created_at': created_at,
                'is_active': is_active,
                'db_count': db_count,
                'total_reviews': total_reviews,
                'total_platforms': len(platforms),
                'folder_name': name.lower().replace(' ', '_')
            })
    except Exception as e:
        print(f"Database error: {e}")
        companies_with_stats = []
        platforms = []
    finally:
        conn.close()
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "companies": companies_with_stats,
        "platforms": platforms,
        "user": user
    })

# ==================== УПРАВЛЕНИЕ КОМПАНИЯМИ ====================

@app.post("/companies/add")
async def add_company(
    request: Request,
    name: str = Form(...),
    description: str = Form(""),
    user: dict = Depends(require_auth)
):
    if user['role'] not in ['superadmin', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    conn = get_management_db()
    cursor = conn.cursor()
    try:
        cursor.execute('INSERT INTO companies (name, description) VALUES (?, ?)', (name, description))
        conn.commit()

        company_folder = f"data/companies/{name.lower().replace(' ', '_')}"
        os.makedirs(company_folder, exist_ok=True)

        company_config = {
            "name": name,
            "description": description,
            "folder": company_folder,
            "platforms": {},
            "created_at": "2024-01-16"
        }

        with open(f"{company_folder}/config.json", 'w', encoding='utf-8') as f:
            json.dump(company_config, f, ensure_ascii=False, indent=2)

    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Компания с таким названием уже существует")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при создании компании: {e}")
    finally:
        conn.close()

    return RedirectResponse("/", status_code=303)

@app.post("/companies/{company_id}/edit")
async def edit_company(
    request: Request,
    company_id: int,
    name: str = Form(...),
    description: str = Form(""),
    user: dict = Depends(require_auth)
):
    if user['role'] not in ['superadmin', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    conn = get_management_db()
    cursor = conn.cursor()
    try:
        # Получаем старое название для переименования папки
        cursor.execute('SELECT name FROM companies WHERE id = ?', (company_id,))
        old_company = cursor.fetchone()
        old_name = old_company[0] if old_company else None

        # Обновляем в базе
        cursor.execute('UPDATE companies SET name = ?, description = ? WHERE id = ?',
                      (name, description, company_id))
        conn.commit()

        # Переименовываем папку если изменилось название
        if old_name and old_name != name:
            old_folder = f"data/companies/{old_name.lower().replace(' ', '_')}"
            new_folder = f"data/companies/{name.lower().replace(' ', '_')}"
            if os.path.exists(old_folder):
                os.rename(old_folder, new_folder)

            # Обновляем конфиг
            config_path = f"{new_folder}/config.json"
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                config['name'] = name
                config['description'] = description
                with open(config_path, 'w', encoding='utf-8') as f:
                    json.dump(config, f, ensure_ascii=False, indent=2)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при обновлении компании: {e}")
    finally:
        conn.close()

    return RedirectResponse("/", status_code=303)

@app.post("/companies/{company_id}/delete")
async def delete_company(
    request: Request,
    company_id: int,
    user: dict = Depends(require_auth)
):
    if user['role'] not in ['superadmin', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    conn = get_management_db()
    cursor = conn.cursor()
    try:
        # Получаем информацию о компании
        cursor.execute('SELECT name FROM companies WHERE id = ?', (company_id,))
        company = cursor.fetchone()
        if company:
            company_name = company[0]
            company_folder = f"data/companies/{company_name.lower().replace(' ', '_')}"

            # Удаляем из базы
            cursor.execute('DELETE FROM companies WHERE id = ?', (company_id,))
            conn.commit()

            # Удаляем папку с данными
            if os.path.exists(company_folder):
                shutil.rmtree(company_folder)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при удалении компании: {e}")
    finally:
        conn.close()

    return RedirectResponse("/", status_code=303)

# ==================== СТРАНИЦА КОМПАНИИ ====================

def find_company_folder(company_name: str):
    """Находит папку компании по разным возможным именам"""
    decoded_name = urllib.parse.unquote(company_name)
    
    possible_names = [
        decoded_name,
        decoded_name.replace('_', ' '),
        decoded_name.lower(),
        decoded_name.upper(),
        decoded_name.title()
    ]
    
    for name in possible_names:
        folder_name = name.lower().replace(' ', '_')
        company_folder = f"data/companies/{folder_name}"
        if os.path.exists(company_folder):
            return company_folder, name
    
    return None, decoded_name

@app.get("/company/{company_name}", response_class=HTMLResponse)
async def company_detail(request: Request, company_name: str, user: dict = Depends(require_auth)):
    company_folder, found_name = find_company_folder(company_name)
    
    if not company_folder:
        conn = get_management_db()
        cursor = conn.cursor()
        cursor.execute('SELECT name FROM companies ORDER BY name')
        available_companies = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        return templates.TemplateResponse("company_not_found.html", {
            "request": request,
            "requested_name": found_name,
            "available_companies": available_companies,
            "user": user
        })
    
    try:
        with open(f"{company_folder}/config.json", 'r', encoding='utf-8') as f:
            company_config = json.load(f)
    except:
        company_config = {"name": found_name, "folder": company_folder}

    conn = get_management_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id FROM companies WHERE name = ?', (found_name,))
    company_db = cursor.fetchone()
    company_id = company_db[0] if company_db else None

    cursor.execute('SELECT * FROM platforms ORDER BY name')
    available_platforms = cursor.fetchall()
    conn.close()

    platforms = []
    if os.path.exists(company_folder):
        for file in os.listdir(company_folder):
            if file.endswith('.db'):
                platform_name = file[:-3].replace('_', ' ').title()
                db_path = f"{company_folder}/{file}"
                try:
                    conn = sqlite3.connect(db_path)
                    cursor = conn.cursor()
                    cursor.execute("SELECT COUNT(*) FROM reviews")
                    review_count = cursor.fetchone()[0]
                    conn.close()
                except Exception as e:
                    review_count = 0
                platforms.append({
                    "name": platform_name,
                    "db_file": file,
                    "review_count": review_count
                })

    return templates.TemplateResponse("company_detail.html", {
        "request": request,
        "company": company_config,
        "company_id": company_id,
        "platforms": platforms,
        "available_platforms": available_platforms,
        "user": user
    })

# ==================== УПРАВЛЕНИЕ ПЛОЩАДКАМИ ====================

@app.post("/company/{company_name}/add-platform")
async def add_platform_to_company(
    request: Request,
    company_name: str,
    platform_name: str = Form(...),
    user: dict = Depends(require_auth)
):
    if user['role'] not in ['superadmin', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    company_folder, found_name = find_company_folder(company_name)
    
    if not company_folder:
        raise HTTPException(status_code=404, detail="Компания не найдена")

    try:
        db_name = f"{company_folder}/{platform_name.lower().replace(' ', '_')}.db"
        conn = sqlite3.connect(db_name)
        cursor = conn.cursor()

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

        cursor.execute('CREATE INDEX IF NOT EXISTS idx_review_date ON reviews(review_date)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_rating ON reviews(rating)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_external_id ON reviews(external_id)')

        conn.commit()
        conn.close()

        config_path = f"{company_folder}/config.json"
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                company_config = json.load(f)
        else:
            company_config = {"name": found_name, "folder": company_folder, "platforms": {}}

        if "platforms" not in company_config:
            company_config["platforms"] = {}

        company_config["platforms"][platform_name] = {
            "db_file": f"{platform_name.lower().replace(' ', '_')}.db",
            "created_at": datetime.now().strftime('%Y-%m-%d')
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(company_config, f, ensure_ascii=False, indent=2)

        print(f"✅ Создана площадка: {platform_name} для компании: {found_name}")

    except Exception as e:
        print(f"❌ Ошибка при создании площадки: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка при создании площадки: {e}")

    return RedirectResponse(f"/company/{company_name}", status_code=303)

@app.post("/company/{company_name}/delete-platform")
async def delete_platform(
    request: Request,
    company_name: str,
    platform_db_file: str = Form(...),
    user: dict = Depends(require_auth)
):
    if user['role'] not in ['superadmin', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    company_folder, found_name = find_company_folder(company_name)
    db_path = f"{company_folder}/{platform_db_file}"

    if not os.path.exists(db_path):
        raise HTTPException(status_code=404, detail="База данных не найдена")

    try:
        os.remove(db_path)

        config_path = f"{company_folder}/config.json"
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                company_config = json.load(f)

            platform_name = platform_db_file[:-3].replace('_', ' ').title()
            if "platforms" in company_config and platform_name in company_config["platforms"]:
                del company_config["platforms"][platform_name]

            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(company_config, f, ensure_ascii=False, indent=2)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при удалении площадки: {e}")

    return RedirectResponse(f"/company/{company_name}", status_code=303)

@app.get("/company/{company_name}/platform/{platform_name}", response_class=HTMLResponse)
async def platform_reviews(
    request: Request,
    company_name: str,
    platform_name: str,
    user: dict = Depends(require_auth)
):
    company_folder, found_name = find_company_folder(company_name)
    db_path = f"{company_folder}/{platform_name}.db"

    if not os.path.exists(db_path):
        raise HTTPException(status_code=404, detail="База данных не найдена")

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT id, external_id, rating, review_text, author_name, 
                   review_date, product_name, response_text, metadata, 
                   created_at, updated_at 
            FROM reviews 
            ORDER BY review_date DESC 
            LIMIT 200
        ''')
        reviews = cursor.fetchall()

        cursor.execute("PRAGMA table_info(reviews)")
        columns_info = cursor.fetchall()
        columns = [col[1] for col in columns_info]

        conn.close()

    except Exception as e:
        reviews = []
        columns = []

    return templates.TemplateResponse("platform_reviews.html", {
        "request": request,
        "company_name": found_name,
        "platform_name": platform_name.replace('_', ' ').title(),
        "reviews": reviews,
        "columns": columns,
        "user": user
    })

# ==================== УПРАВЛЕНИЕ ПОЛЬЗОВАТЕЛЯМИ ====================

@app.get("/users", response_class=HTMLResponse)
async def users_management(
    request: Request,
    user: dict = Depends(require_auth)
):
    if user['role'] not in ['superadmin', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    conn = get_management_db()
    cursor = conn.cursor()
    cursor.execute('SELECT id, username, email, full_name, role, is_active, created_at FROM users ORDER BY created_at DESC')
    users = cursor.fetchall()
    conn.close()

    return templates.TemplateResponse("users_management.html", {
        "request": request,
        "users": users,
        "user": user
    })

@app.post("/users/add")
async def add_user(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    email: str = Form(""),
    full_name: str = Form(""),
    role: str = Form("user"),
    user: dict = Depends(require_auth)
):
    if user['role'] not in ['superadmin', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    conn = get_management_db()
    cursor = conn.cursor()
    try:
        password_hash = hash_password(password)
        permissions = '{"can_view_all": true}'
        
        cursor.execute('''
        INSERT INTO users (username, password_hash, email, full_name, role, permissions)
        VALUES (?, ?, ?, ?, ?, ?)
        ''', (username, password_hash, email, full_name, role, permissions))
        conn.commit()

    except sqlite3.IntegrityError:
        raise HTTPException(status_code=400, detail="Пользователь с таким логином уже существует")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при создании пользователя: {e}")
    finally:
        conn.close()

    return RedirectResponse("/users", status_code=303)

@app.post("/users/{user_id}/toggle")
async def toggle_user(
    request: Request,
    user_id: int,
    user: dict = Depends(require_auth)
):
    if user['role'] not in ['superadmin', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    conn = get_management_db()
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT is_active FROM users WHERE id = ?', (user_id,))
        user_data = cursor.fetchone()
        if user_data:
            new_status = not user_data[0]
            cursor.execute('UPDATE users SET is_active = ? WHERE id = ?', (new_status, user_id))
            conn.commit()

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при изменении статуса пользователя: {e}")
    finally:
        conn.close()

    return RedirectResponse("/users", status_code=303)

# ==================== УПРАВЛЕНИЕ ПАРСЕРАМИ ====================

@app.get("/parsers", response_class=HTMLResponse)
async def parsers_management(
    request: Request,
    user: dict = Depends(require_auth)
):
    if user['role'] not in ['superadmin', 'admin']:
        return templates.TemplateResponse("parsers_info.html", {
            "request": request,
            "user": user
        })
    
    conn = get_management_db()
    cursor = conn.cursor()
    
    try:
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='parser_api_keys'")
        table_exists = cursor.fetchone()
        
        if not table_exists:
            conn.close()
            return templates.TemplateResponse("parsers_setup.html", {
                "request": request,
                "user": user,
                "message": "Таблицы для парсеров не созданы."
            })
        
        cursor.execute('SELECT * FROM parser_api_keys ORDER BY created_at DESC')
        api_keys = cursor.fetchall()
        
        cursor.execute('''
        SELECT pl.*, pak.name as parser_name
        FROM parser_logs pl
        LEFT JOIN parser_api_keys pak ON pl.api_key_id = pak.id
        ORDER BY pl.started_at DESC
        LIMIT 50
        ''')
        logs = cursor.fetchall()
        
        cursor.execute('SELECT name FROM companies ORDER BY name')
        companies = [row[0] for row in cursor.fetchall()]
        cursor.execute('SELECT name FROM platforms ORDER BY name')
        platforms = [row[0] for row in cursor.fetchall()]
        
    except Exception as e:
        print(f"Error in parsers management: {e}")
        api_keys = []
        logs = []
        companies = []
        platforms = []
    finally:
        conn.close()
    
    return templates.TemplateResponse("parsers_management.html", {
        "request": request,
        "api_keys": api_keys,
        "logs": logs,
        "companies": companies,
        "platforms": platforms,
        "user": user
    })

@app.post("/parsers/api-keys/add")
async def add_api_key(
    request: Request,
    name: str = Form(...),
    description: str = Form(""),
    user: dict = Depends(require_auth)
):
    if user['role'] not in ['superadmin', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    conn = get_management_db()
    cursor = conn.cursor()
    try:
        api_key = secrets.token_urlsafe(32)
        permissions = '{"can_add_reviews": true, "can_update_reviews": true, "can_read_reviews": true}'
        company_access = '["all"]'
        platform_access = '["all"]'
        
        cursor.execute('''
        INSERT INTO parser_api_keys (name, api_key, description, permissions, company_access, platform_access)
        VALUES (?, ?, ?, ?, ?, ?)
        ''', (name, api_key, description, permissions, company_access, platform_access))
        conn.commit()
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при создании API ключа: {e}")
    finally:
        conn.close()
    
    return RedirectResponse("/parsers", status_code=303)

@app.post("/parsers/api-keys/{api_key_id}/toggle")
async def toggle_api_key(
    request: Request,
    api_key_id: int,
    user: dict = Depends(require_auth)
):
    if user['role'] not in ['superadmin', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    conn = get_management_db()
    cursor = conn.cursor()
    try:
        cursor.execute('SELECT is_active FROM parser_api_keys WHERE id = ?', (api_key_id,))
        api_key = cursor.fetchone()
        if api_key:
            new_status = not api_key[0]
            cursor.execute('UPDATE parser_api_keys SET is_active = ? WHERE id = ?', (new_status, api_key_id))
            conn.commit()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при изменении статуса API ключа: {e}")
    finally:
        conn.close()
    
    return RedirectResponse("/parsers", status_code=303)

@app.post("/parsers/api-keys/{api_key_id}/delete")
async def delete_api_key(
    request: Request,
    api_key_id: int,
    user: dict = Depends(require_auth)
):
    if user['role'] not in ['superadmin', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    
    conn = get_management_db()
    cursor = conn.cursor()
    try:
        cursor.execute('DELETE FROM parser_api_keys WHERE id = ?', (api_key_id,))
        conn.commit()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при удалении API ключа: {e}")
    finally:
        conn.close()
    
    return RedirectResponse("/parsers", status_code=303)

# ==================== ДОПОЛНИТЕЛЬНЫЕ МАРШРУТЫ ====================

@app.post("/company/{company_name}/add-sample-data")
async def add_sample_data(
    request: Request,
    company_name: str,
    platform_db_file: str = Form(...),
    user: dict = Depends(require_auth)
):
    if user['role'] not in ['superadmin', 'admin']:
        raise HTTPException(status_code=403, detail="Недостаточно прав")

    company_folder, found_name = find_company_folder(company_name)
    db_path = f"{company_folder}/{platform_db_file}"

    if not os.path.exists(db_path):
        raise HTTPException(status_code=404, detail="База данных не найдена")

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        sample_reviews = [
            (None, 'rev_001', 5, 'Отличный сервис! Быстрая доставка.', 'Иван Иванов', '2024-01-15', 'Телефон', 'Спасибо за отзыв!', '{}'),
            (None, 'rev_002', 4, 'Хорошее качество, но дороговато.', 'Петр Петров', '2024-01-14', 'Ноутбук', 'Будем работать над ценами', '{}'),
            (None, 'rev_003', 3, 'Средний сервис, можно лучше.', 'Мария Сидорова', '2024-01-13', 'Планшет', 'Примем к сведению', '{}')
        ]

        cursor.executemany('''
        INSERT OR IGNORE INTO reviews
        (id, external_id, rating, review_text, author_name, review_date, product_name, response_text, metadata)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_reviews)

        conn.commit()
        conn.close()

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ошибка при добавлении тестовых данных: {e}")

    return RedirectResponse(f"/company/{company_name}", status_code=303)

# ==================== API ДЛЯ ПАРСЕРОВ ====================

def verify_api_key(api_key: str = Header(...)):
    """Проверка API ключа"""
    conn = get_management_db()
    cursor = conn.cursor()
    
    cursor.execute('''
    SELECT id, name, permissions, company_access, platform_access, is_active 
    FROM parser_api_keys 
    WHERE api_key = ? AND is_active = TRUE
    ''', (api_key,))
    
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
    
    cursor.execute('''
    INSERT INTO parser_logs 
    (api_key_id, company_name, platform_name, action, records_processed, 
     success_count, error_count, error_details, completed_at, status)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (api_key_id, company_name, platform_name, action, records_processed,
          success_count, error_count, error_details, datetime.now(), status))
    
    # Обновляем счетчик использования API ключа
    cursor.execute('''
    UPDATE parser_api_keys 
    SET usage_count = usage_count + 1, last_used = ?
    WHERE id = ?
    ''', (datetime.now(), api_key_id))
    
    conn.commit()
    conn.close()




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

class UpdateReviewRequest(BaseModel):
    company_name: str
    platform_name: str
    external_id: str
    update_data: Dict[str, Any]

class DeleteReviewRequest(BaseModel):
    company_name: str
    platform_name: str
    external_id: str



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

# ==================== API ДЛЯ РЕДАКТИРОВАНИЯ И УДАЛЕНИЯ ОТЗЫВОВ ====================

@app.put("/api/reviews/update")
async def api_update_review(
    request: UpdateReviewRequest,
    api_key: dict = Depends(verify_api_key)
):
    """API для обновления отзыва"""
    try:
        company_name = request.company_name
        platform_name = request.get('platform_name')
        external_id = request.get('external_id')
        update_data = request.get('update_data', {})
        
        # Проверяем доступ и права (аналогично добавлению)
        company_access = api_key['company_access']
        if company_access != ["all"] and company_name not in company_access:
            raise HTTPException(status_code=403, detail="Доступ к компании запрещен")
        
        platform_access = api_key['platform_access']
        if platform_access != ["all"] and platform_name not in platform_access:
            raise HTTPException(status_code=403, detail="Доступ к платформе запрещен")
        
        permissions = api_key['permissions']
        if not permissions.get('can_update_reviews', False):
            raise HTTPException(status_code=403, detail="Нет прав на обновление отзывов")
        
        # Находим папку компании
        company_folder, found_name = find_company_folder(company_name)
        if not company_folder:
            raise HTTPException(status_code=404, detail=f"Компания '{company_name}' не найдена")
        
        db_filename = f"{platform_name.lower().replace(' ', '_')}.db"
        db_path = f"{company_folder}/{db_filename}"
        
        if not os.path.exists(db_path):
            raise HTTPException(status_code=404, detail=f"Платформа '{platform_name}' не найдена")
        
        # Обновляем отзыв в базе
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Проверяем существование отзыва
        cursor.execute("SELECT id FROM reviews WHERE external_id = ?", (external_id,))
        review_exists = cursor.fetchone()
        
        if not review_exists:
            conn.close()
            raise HTTPException(status_code=404, detail="Отзыв не найден")
        
        # Формируем SQL запрос для обновления
        set_parts = []
        params = []
        
        for field, value in update_data.items():
            if field in ['rating', 'review_text', 'author_name', 'review_date', 'product_name', 'response_text', 'metadata']:
                set_parts.append(f"{field} = ?")
                if field == 'metadata' and isinstance(value, dict):
                    params.append(json.dumps(value, ensure_ascii=False))
                else:
                    params.append(value)
        
        if not set_parts:
            conn.close()
            raise HTTPException(status_code=400, detail="Нет данных для обновления")
        
        set_parts.append("updated_at = ?")
        params.append(datetime.now())
        params.append(external_id)
        
        sql = f"UPDATE reviews SET {', '.join(set_parts)} WHERE external_id = ?"
        
        cursor.execute(sql, params)
        conn.commit()
        conn.close()
        
        # Логируем действие
        log_parser_action(
            api_key_id=api_key['id'],
            company_name=found_name,
            platform_name=platform_name,
            action="update_review",
            records_processed=1,
            success_count=1
        )
        
        return {
            "status": "success",
            "message": "Отзыв успешно обновлен",
            "external_id": external_id,
            "company": found_name,
            "platform": platform_name
        }
        
    except HTTPException:
        raise
    except Exception as e:
        log_parser_action(
            api_key_id=api_key['id'],
            company_name=request.get('company_name', 'unknown'),
            platform_name=request.get('platform_name', 'unknown'),
            action="update_review",
            records_processed=1,
            success_count=0,
            error_count=1,
            error_details=str(e),
            status="failed"
        )
        raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {e}")

@app.delete("/api/reviews/delete")
async def api_delete_review(
    request: DeleteReviewRequest,
    api_key: dict = Depends(verify_api_key)
):
    """API для удаления отзыва"""
    try:
        company_name = request.get('company_name')
        platform_name = request.get('platform_name')
        external_id = request.get('external_id')
        
        # Проверяем доступ и права
        company_access = api_key['company_access']
        if company_access != ["all"] and company_name not in company_access:
            raise HTTPException(status_code=403, detail="Доступ к компании запрещен")
        
        platform_access = api_key['platform_access']
        if platform_access != ["all"] and platform_name not in platform_access:
            raise HTTPException(status_code=403, detail="Доступ к платформе запрещен")
        
        permissions = api_key['permissions']
        if not permissions.get('can_delete_reviews', False):
            raise HTTPException(status_code=403, detail="Нет прав на удаление отзывов")
        
        # Находим папку компании
        company_folder, found_name = find_company_folder(company_name)
        if not company_folder:
            raise HTTPException(status_code=404, detail=f"Компания '{company_name}' не найдена")
        
        db_filename = f"{platform_name.lower().replace(' ', '_')}.db"
        db_path = f"{company_folder}/{db_filename}"
        
        if not os.path.exists(db_path):
            raise HTTPException(status_code=404, detail=f"Платформа '{platform_name}' не найдена")
        
        # Удаляем отзыв из базы
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM reviews WHERE external_id = ?", (external_id,))
        deleted_count = cursor.rowcount
        
        conn.commit()
        conn.close()
        
        if deleted_count == 0:
            raise HTTPException(status_code=404, detail="Отзыв не найден")
        
        # Логируем действие
        log_parser_action(
            api_key_id=api_key['id'],
            company_name=found_name,
            platform_name=platform_name,
            action="delete_review",
            records_processed=1,
            success_count=1
        )
        
        return {
            "status": "success",
            "message": "Отзыв успешно удален",
            "external_id": external_id,
            "company": found_name,
            "platform": platform_name
        }
        
    except HTTPException:
        raise
    except Exception as e:
        log_parser_action(
            api_key_id=api_key['id'],
            company_name=request.get('company_name', 'unknown'),
            platform_name=request.get('platform_name', 'unknown'),
            action="delete_review",
            records_processed=1,
            success_count=0,
            error_count=1,
            error_details=str(e),
            status="failed"
        )
        raise HTTPException(status_code=500, detail=f"Внутренняя ошибка сервера: {e}")

if __name__ == "__main__":
    import uvicorn
    print("🚀 ЗАПУСК ПОЛНОЙ СИСТЕМЫ СО ВСЕМИ МАРШРУТАМИ")
    print("📍 Адрес: http://91.228.153.139:8000")
    print("📍 Логин: superadmin")
    print("📍 Пароль: admin123")
    print("📊 Доступные маршруты:")
    print("   ✅ /              - Главная страница")
    print("   ✅ /login         - Страница входа")
    print("   ✅ /users         - Управление пользователями") 
    print("   ✅ /parsers       - Управление парсерами")
    print("   ✅ /company/*     - Страницы компаний")
    print("   ✅ /companies/*   - Управление компаниями")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
