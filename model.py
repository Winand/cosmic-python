from dataclasses import dataclass
from datetime import date, datetime

today = datetime.now().astimezone().date()


class OutOfStockError(Exception):
    pass


class Batch:
    def __init__(self, ref: str, sku: str, quantity: int, eta: date | None = None):
        self.ref = ref
        self.sku = sku
        self.available_quantity = quantity
        self.eta = eta
        self._allocated: set[OrderLine] = set()

    def allocate(self, order_line: "OrderLine") -> bool:
        if order_line in self._allocated:
            return False
        if not self.can_allocate(order_line):
            return False
        self.available_quantity -= order_line.quantity
        self._allocated.add(order_line)
        return True

    def deallocate(self, order_line: "OrderLine") -> bool:
        if order_line in self._allocated:
            self._allocated.remove(order_line)
            self.available_quantity += order_line.quantity
            return True
        return False

    def can_allocate(self, order_line: "OrderLine") -> bool:
        if order_line.sku != self.sku:
            return False
        return self.available_quantity >= order_line.quantity

    def __gt__(self, other: "Batch") -> bool:
        return (self.eta or today) > (other.eta or today)


@dataclass(frozen=True)  # immutable
class OrderLine:
    ref: str
    sku: str
    quantity: int


def allocate(order_line: OrderLine, batches: list[Batch]) -> Batch:
    if sorted_by_eta := sorted(b for b in batches if b.can_allocate(order_line)):
        batch = sorted_by_eta[0]
        if batch.allocate(order_line):
            return batch
    raise OutOfStockError
