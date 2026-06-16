from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
import redis.asyncio as aioredis

from app.database import engine, Base, get_db, get_redis
from app.models import URLModel
from app.schemas import URLBase, URLResponse, URLStats
from app.utils import generate_short_code

app = FastAPI(title="URL Shortener API", version="1.0.0")

@app.on_event("startup")
async def startup():
    # Автоматическое создание таблиц при старте (для хакатона/демо)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.post("/shorten", response_model=URLResponse, status_code=status.HTTP_201_CREATED)
async def shorten_url(payload: URLBase, db: AsyncSession = Depends(get_db), redis: aioredis.Redis = Depends(get_redis)):
    # 1. Проверка кастомного кода или генерация нового
    if payload.custom_code:
        query = await db.execute(select(URLModel).where(URLModel.short_code == payload.custom_code))
        if query.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Этот кастомный код уже занят")
        code = payload.custom_code
    else:
        # Цикл для исключения коллизий
        for _ in range(5):
            code = generate_short_code()
            query = await db.execute(select(URLModel).where(URLModel.short_code == code))
            if not query.scalar_one_or_none():
                break
        else:
            raise HTTPException(status_code=500, detail="Не удалось сгенерировать уникальный код")

    # 2. Сохранение в БД
    new_url = URLModel(original_url=payload.url, short_code=code)
    db.add(new_url)
    await db.commit()
    await db.refresh(new_url)

    # 3. Кэширование в Redis (на 24 часа)
    await redis.setex(f"code:{code}", 86400, payload.url)

    return URLResponse(
        original_url=new_url.original_url,
        short_code=new_url.short_code,
        short_url=f"http://localhost:8000/{code}"
    )

@app.get("/{code}")
async def redirect_to_url(code: str, db: AsyncSession = Depends(get_db), redis: aioredis.Redis = Depends(get_redis)):
    # 1. Поиск в кэше Redis
    cached_url = await redis.get(f"code:{code}")
    
    if cached_url:
        # Асинхронное обновление статистики в БД, если нашли в кэше
        await db.execute(update(URLModel).where(URLModel.short_code == code).values(clicks=URLModel.clicks + 1))
        await db.commit()
        return RedirectResponse(url=cached_url)

    # 2. Поиск в Postgres, если в кэше пусто
    query = await db.execute(select(URLModel).where(URLModel.short_code == code))
    url_record = query.scalar_one_or_none()

    if not url_record:
        raise HTTPException(status_code=404, detail="Короткая ссылка не найдена")

    # Обновление просмотров
    url_record.clicks += 1
    await db.commit()

    # Возврат в кэш
    await redis.setex(f"code:{code}", 86400, url_record.original_url)

    return RedirectResponse(url=url_record.original_url)

@app.get("/stats/{code}", response_model=URLStats)
async def get_stats(code: str, db: AsyncSession = Depends(get_db)):
    query = await db.execute(select(URLModel).where(URLModel.short_code == code))
    url_record = query.scalar_one_or_none()

    if not url_record:
        raise HTTPException(status_code=404, detail="Короткая ссылка не найдена")

    return URLStats(original_url=url_record.original_url, clicks=url_record.clicks)