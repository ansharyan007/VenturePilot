"""Integer minor-unit money helpers."""
from decimal import Decimal, ROUND_HALF_EVEN

def money_product(quantity: int, price_minor: int) -> int:
    """Return a rounded minor-unit position value without float money."""
    return int((Decimal(quantity) * Decimal(price_minor)).quantize(Decimal("1"), rounding=ROUND_HALF_EVEN))

def fee_minor(notional_minor: int, rate: Decimal = Decimal("0.001")) -> int:
    """Compute a rounded transaction fee in minor units."""
    return int((Decimal(notional_minor) * rate).quantize(Decimal("1"), rounding=ROUND_HALF_EVEN))
