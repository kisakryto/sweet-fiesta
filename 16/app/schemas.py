import re
from typing import Optional
from pydantic import BaseModel, HttpUrl, field_validator

class URLBase(BaseModel):
    # Кастомная валидация строки под URL (чтобы избежать строгих ограничений Pydantic к localhost в тестах)
    url: str
    custom_code: Optional[str] = None

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        regex = re.compile(
            r'^(?:http|ftp)s?://' # http:// или https://
            r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+(?:[A-Z]{2,6}\.?|[A-Z0-9-]{2,}\.?)|' # домен
            r'localhost|' # localhost
            r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})' # ip-адрес
            r'(?::\d+)?' # порт
            r'(?:/?|[/?]\S+)$', re.IGNORECASE)
        if not re.match(regex, v):
            raise ValueError("Неверный формат URL-адреса")
        return v

    @field_validator("custom_code")
    @classmethod
    def validate_custom_code(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            if not re.match(r"^[a-zA-Z0-9_-]{3,12}$", v):
                raise ValueError("Кастомный код должен содержать от 3 до 12 символов (буквы, цифры, _ или -)")
        return v

class URLResponse(BaseModel):
    original_url: str
    short_code: str
    short_url: str

class URLStats(BaseModel):
    original_url: str
    clicks: int