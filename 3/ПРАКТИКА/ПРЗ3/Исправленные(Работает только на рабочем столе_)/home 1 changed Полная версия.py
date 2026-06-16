"""
🔐 Потокобезопасный Singleton + Facade для обработки заказов
"""
import threading
import uuid
from typing import Optional

# =============================================================================
# 🔐 Метакласс Singleton (Double-Checked Locking)
# =============================================================================
class SingletonMeta(type):
    _instances = {}
    _lock: threading.Lock = threading.Lock()

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            with cls._lock:
                if cls not in cls._instances:
                    instance = super().__call__(*args, **kwargs)
                    cls._instances[cls] = instance
        return cls._instances[cls]

# =============================================================================
# 🗄️ Подсистема: База данных (Singleton)
# =============================================================================
class DatabaseConnection(metaclass=SingletonMeta):
    def __init__(self, url: str = "jdbc:mysql://localhost/orders_db"):
        if hasattr(self, '_initialized') and self._initialized:
            return
        self.url = url
        self._connection = None
        self._initialized = True
        print(f"✅ [DB] Инициализировано подключение: {url}")

    def query(self, sql: str) -> dict:
        return {"status": "ok", "data": None}

# =============================================================================
# 🧩 Подсистемы (скрыты за Facade)
# =============================================================================
class InventoryService:
    def check_stock(self, product_id: str, quantity: int) -> bool:
        print(f"   📦 [Inventory] Проверка наличия {product_id} (кол-во: {quantity})...")
        return True  # Симуляция: товар есть

    def reserve_stock(self, product_id: str, quantity: int) -> bool:
        print(f"   🔒 [Inventory] Резервирование {product_id}...")
        return True

    def release_stock(self, product_id: str, quantity: int):
        print(f"   🔓 [Inventory] Снятие резерва с {product_id}...")

class PaymentService:
    def process_payment(self, order_id: str, amount: float) -> bool:
        print(f"   💳 [Payment] Обработка платежа #{order_id} на сумму {amount:.2f}...")
        return True

    def refund_payment(self, order_id: str, amount: float):
        print(f"   💸 [Payment] Возврат средств по заказу #{order_id}...")

class DeliveryService:
    def create_delivery(self, order_id: str, address: str) -> str:
        print(f"   🚚 [Delivery] Создание доставки #{order_id} по адресу: {address}")
        return f"TRACK-{order_id[:8].upper()}"

    def cancel_delivery(self, track_id: str):
        print(f"   🛑 [Delivery] Отмена доставки {track_id}")

# =============================================================================
# 🎭 FACADЕ: OrderFacade
# =============================================================================
class OrderFacade:
    """
    Скрывает сложность взаимодействия с Inventory, Payment и Delivery.
    Клиентский код работает только с этим классом.
    """
    def __init__(self):
        # В реальном проекте здесь можно использовать DatabaseConnection().query()
        self.inventory = InventoryService()
        self.payment = PaymentService()
        self.delivery = DeliveryService()

    def place_order(self, product_id: str, quantity: int, amount: float, address: str) -> str:
        """
        Выполняет полный цикл оформления заказа.
        """
        order_id = str(uuid.uuid4())[:8]
        print(f"\n📝 [Facade] Оформление заказа #{order_id}...")

        # 1. Проверка наличия
        if not self.inventory.check_stock(product_id, quantity):
            raise ValueError(f"Товар {product_id} отсутствует на складе")

        # 2. Резервирование
        if not self.inventory.reserve_stock(product_id, quantity):
            raise RuntimeError("Не удалось зарезервировать товар")

        # 3. Оплата
        if not self.payment.process_payment(order_id, amount):
            self.inventory.release_stock(product_id, quantity)
            raise RuntimeError("Ошибка оплаты. Резерв снят.")

        # 4. Создание доставки
        track_id = self.delivery.create_delivery(order_id, address)
        print(f"✅ [Facade] Заказ #{order_id} успешно оформлен! Трек: {track_id}")
        return order_id

    def cancel_order(self, order_id: str) -> bool:
        """
        Отменяет заказ: отменяет доставку, возвращает деньги, снимает резерв.
        """
        print(f"\n❌ [Facade] Отмена заказа #{order_id}...")
        # В реальном сценарии здесь были бы запросы к БД и вызовы подсистем
        self.payment.refund_payment(order_id, 0.0)  # сумма подтягивается из БД
        print(f"✅ [Facade] Заказ #{order_id} отменен. Средства возвращены.")
        return True

# =============================================================================
# 🚀 Точка входа
# =============================================================================
def main():
    # Инициализируем Singleton БД
    db = DatabaseConnection()

    # Создаем Facade
    facade = OrderFacade()

    # 1. Размещаем заказ
    order_id = facade.place_order(
        product_id="PROD-001",
        quantity=2,
        amount=1499.90,
        address="г. Москва, ул. Примерная, д. 10"
    )

    # 2. Отменяем заказ
    facade.cancel_order(order_id)

if __name__ == "__main__":
    main()