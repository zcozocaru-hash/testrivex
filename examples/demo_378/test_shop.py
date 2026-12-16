import os
from pathlib import Path
import pytest
from shop import subtotal, discount, refund

def cases():
    count = int(os.environ.get("CASE_LIMIT", "126"))
    skip = int(os.environ.get("SKIP_TAIL", "0"))
    return [pytest.param(i, id=f"case{i:03d}", marks=pytest.mark.skip(reason="deliberately skipped for demo") if i > count-skip else ()) for i in range(1,count+1)]

def executed(name, i):
    with Path(os.environ["EXECUTION_LOG"]).open("a") as f:
        f.write(f"test_{name}[case{i:03d}]\n")

@pytest.mark.parametrize("i", cases())
def test_subtotal(i):
    assert subtotal(17+i, 3+i%7) == sum([17+i]*(3+i%7))
    executed("subtotal", i)

@pytest.mark.parametrize("i", cases())
def test_discount(i):
    # Multiples of 100 permit an independent exact expected formula.
    assert discount(100*i, i%101) == i*(100-i%101)
    executed("discount", i)

@pytest.mark.parametrize("i", cases())
def test_refund(i):
    request = 2*i+7
    remaining = 5*i-3*i
    assert refund(5*i, 3*i, request) == remaining
    executed("refund", i)
