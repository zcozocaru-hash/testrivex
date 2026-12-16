def subtotal(unit_cents, quantity):
    if unit_cents < 0 or quantity < 0:
        raise ValueError("negative input")
    return unit_cents * quantity

def discount(total_cents, percent):
    if total_cents < 0 or not 0 <= percent <= 100:
        raise ValueError("invalid discount")
    return total_cents - total_cents * percent // 100

def refund(paid_cents, refunded_cents, request_cents):
    if min(paid_cents, refunded_cents, request_cents) < 0 or refunded_cents > paid_cents:
        raise ValueError("invalid refund")
    return min(request_cents, paid_cents - refunded_cents)
