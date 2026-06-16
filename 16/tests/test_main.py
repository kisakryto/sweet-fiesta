import pytest
from httpx import AsyncClient
from app.main import app
from app.database import get_db, get_redis

# Mock-зависимости (в реальной среде pytest использует тестовую БД, здесь упрощенный пример в оперативной памяти)
class MockRedis:
    def __init__(self): self.storage = {}
    async def get(self, key): return self.storage.get(key)
    async def setex(self, key, time, val): self.storage[key] = val

mock_redis = MockRedis()

async def override_redis():
    yield mock_redis

app.dependency_overrides[get_redis] = override_redis

@pytest.mark.asyncio
async def test_shorten_url_success():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.post("/shorten", json={"url": "https://google.com"})
    assert response.status_code == 201
    assert "short_code" in response.json()
    assert response.json()["original_url"] == "https://google.com"

@pytest.mark.asyncio
async def test_shorten_url_invalid():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.post("/shorten", json={"url": "not-a-valid-url"})
    assert response.status_code == 422

@pytest.mark.asyncio
async def test_shorten_custom_code():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.post("/shorten", json={"url": "https://github.com", "custom_code": "my_git"})
    assert response.status_code == 201
    assert response.json()["short_code"] == "my_git"