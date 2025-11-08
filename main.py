from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import json
import requests
from datetime import datetime, date

app = FastAPI()

# === ВАШИ ДАННЫЕ ===
YOUR_USER_ID = vsi15
YANDEX_DISK_TOKEN = y0__xCW4KKfARjblgMgrYikiRUw2oSA3gcmD8RBKSJuaZoIJLZKX0NTTBMPLw

PROFILE_URL = https://disk.yandex.ru/d/u7ga-qS1mivsaw
FOODS_URL = https://disk.yandex.ru/d/GIqgCIH4iilptA
DIARY_URL = https://disk.yandex.ru/d/MwpOhaOOXDyYmw
# ===================

DISK_UPLOAD_URL = "https://cloud-api.yandex.net/v1/disk/resources/upload"

class MealRequest(BaseModel):
    user_id: int
    food_name: str
    weight_g: float

class ProductRequest(BaseModel):
    user_id: int
    name: str
    category: str
    kcal: float
    protein: float
    fat: float
    carbs: float

def fetch_json(url):
    try:
        resp = requests.get(url, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"Ошибка загрузки {url}: {e}")
        return {}

def upload_json(data, filename):
    content = json.dumps(data, ensure_ascii=False, indent=2)
    # Получаем ссылку для загрузки
    upload_resp = requests.get(
        DISK_UPLOAD_URL,
        headers={"Authorization": f"OAuth {YANDEX_DISK_TOKEN}"},
        params={"path": f"AppData/{filename}", "overwrite": "true"}
    )
    upload_resp.raise_for_status()
    link = upload_resp.json()["href"]
    # Загружаем файл
    put_resp = requests.put(link, data=content.encode("utf-8"))
    put_resp.raise_for_status()

@app.post("/add_meal")
def add_meal(meal: MealRequest):
    if meal.user_id != YOUR_USER_ID:
        raise HTTPException(403, "Доступ запрещён")
    
    foods = fetch_json(FOODS_URL)
    if meal.food_name not in foods:
        raise HTTPException(404, f"Продукт '{meal.food_name}' не найден")
    
    food = foods[meal.food_name]
    factor = meal.weight_g / 100.0
    entry = {
        "time": datetime.now().strftime("%H:%M"),
        "food": meal.food_name,
        "weight_g": meal.weight_g,
        "kcal": round(food.get("Ккал", 0) * factor, 1),
        "protein": round(food.get("Белки (г)", 0) * factor, 1),
        "fat": round(food.get("Жиры (г)", 0) * factor, 1),
        "carbs": round(food.get("Углеводы (г)", 0) * factor, 1)
    }
    
    diary = fetch_json(DIARY_URL)
    if "days" not in diary:
        diary["days"] = {}
    today = str(date.today())
    if today not in diary["days"]:
        diary["days"][today] = []
    diary["days"][today].append(entry)
    
    upload_json(diary, "diary.json")
    return {"status": "ok", "saved": entry}

@app.post("/add_product")
def add_product(product: ProductRequest):
    if product.user_id != YOUR_USER_ID:
        raise HTTPException(403, "Доступ запрещён")
    
    foods = fetch_json(FOODS_URL)
    foods[product.name] = {
        "category": product.category,
        "Ккал": product.kcal,
        "Белки (г)": product.protein,
        "Жиры (г)": product.fat,
        "Углеводы (г)": product.carbs
    }
    upload_json(foods, "foods.json")
    return {"status": "ok", "product": product.name}

@app.get("/today")
def get_today(user_id: int):
    if user_id != YOUR_USER_ID:
        raise HTTPException(403, "Доступ запрещён")
    profile = fetch_json(PROFILE_URL)
    diary = fetch_json(DIARY_URL)
    today = str(date.today())
    meals = diary.get("days", {}).get(today, [])
    total = {
        "kcal": sum(m["kcal"] for m in meals),
        "protein": sum(m["protein"] for m in meals),
        "fat": sum(m["fat"] for m in meals),
        "carbs": sum(m["carbs"] for m in meals)
    }
    return {
        "profile": profile,
        "meals": meals,
        "total": total,
        "remaining_kcal": profile.get("daily_kcal_target", 0) - total["kcal"]
    }

@app.get("/foods")
def get_foods(user_id: int):
    if user_id != YOUR_USER_ID:
        raise HTTPException(403, "Доступ запрещён")
    return fetch_json(FOODS_URL)
