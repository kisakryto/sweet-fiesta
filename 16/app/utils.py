import random
import string

def generate_short_code(length: int = 6) -> str:
    """Генерирует случайный буквенно-цифровой код заданной длины."""
    chars = string.ascii_letters + string.digits
    return "".join(random.choice(chars) for _ in range(length))