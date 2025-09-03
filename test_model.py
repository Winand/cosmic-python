from datetime import date, timedelta

from pytest import raises

from model import Batch, OrderLine, OutOfStockError, allocate

today = date.today()
tomorrow = today + timedelta(days=1)
later = tomorrow + timedelta(days=10)


def test_allocating_to_a_batch_reduces_the_available_quantity():
    batch = Batch(ref="batch-00001", sku="small-table-001", quantity=20)
    order_line = OrderLine(ref="order-000001", sku="small-table-001", quantity=2)
    batch.allocate(order_line)
    assert batch.available_quantity == 18


def test_can_allocate_if_available_greater_than_required():
    batch = Batch(ref="batch-00001", sku="small-table-001", quantity=3)
    order_line = OrderLine(ref="order-000001", sku="small-table-001", quantity=2)
    assert batch.allocate(order_line)


def test_cannot_allocate_if_available_smaller_than_required():
    batch = Batch(ref="batch-00001", sku="small-table-001", quantity=2)
    order_line = OrderLine(ref="order-000001", sku="small-table-001", quantity=3)
    assert not batch.allocate(order_line)


def test_can_allocate_if_available_equal_to_required():
    batch = Batch(ref="batch-00001", sku="small-table-001", quantity=3)
    order_line = OrderLine(ref="order-000001", sku="small-table-001", quantity=3)
    assert batch.allocate(order_line)


def test_prefers_warehouse_batches_to_shipments():
    order_line = OrderLine(ref="order-000001", sku="small-table-001", quantity=3)

    b1 = Batch(ref="batch-00001", sku="small-table-001", quantity=3, eta=tomorrow)
    b2 = Batch(ref="batch-00002", sku="small-table-001", quantity=3)
    assert allocate(order_line, [b1, b2]) == b2
    assert b1.available_quantity == 3
    assert b2.available_quantity == 0


def test_prefers_earlier_batches():
    order_line = OrderLine(ref="order-000001", sku="small-table-001", quantity=3)

    b1 = Batch(ref="batch-00001", sku="small-table-001", quantity=3, eta=today)
    b2 = Batch(ref="batch-00002", sku="small-table-001", quantity=3, eta=tomorrow)
    assert allocate(order_line, [b1, b2]) == b1
    assert b1.available_quantity == 0
    assert b2.available_quantity == 3


def test_cannot_allocate_if_skus_do_not_match():
    order_line = OrderLine(ref="order-000001", sku="small-table-003", quantity=3)
    batch = Batch(ref="batch-00001", sku="small-table-001", quantity=3, eta=today)
    assert not batch.allocate(order_line)


def test_can_only_deallocate_allocated_lines():
    batch = Batch(ref="batch-00001", sku="small-table-001", quantity=20)
    order_line1 = OrderLine(ref="order-000001", sku="small-table-001", quantity=2)
    order_line2 = OrderLine(ref="order-000002", sku="small-table-001", quantity=2)
    assert not batch.deallocate(order_line2)
    assert batch.available_quantity == 20
    batch.allocate(order_line1)
    assert batch.deallocate(order_line1)
    assert batch.available_quantity == 20


def test_cannot_allocate_twice():
    batch = Batch(ref="batch-00001", sku="small-table-001", quantity=20)
    order_line1 = OrderLine(ref="order-000001", sku="small-table-001", quantity=2)
    batch.allocate(order_line1)
    batch.allocate(order_line1)
    assert batch.available_quantity == 18


def test_raises_out_of_stock_exception_if_cannot_allocate():
    batch = Batch(ref="batch-00001", sku="small-table-001", quantity=20)
    order_line1 = OrderLine(ref="order-000001", sku="small-table-001", quantity=21)
    with raises(OutOfStockError):
        allocate(order_line1, [batch])
