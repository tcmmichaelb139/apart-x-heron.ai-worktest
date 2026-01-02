# Bug fix scenario with intentionally buggy code and tests

BUG_FIX_SCENARIO = {
    "name": "divide_numbers_off_by_one",
    "buggy_code": '''
def divide_numbers(a: int, b: int) -> float:
    """Divide a by b and return the result."""
    if b == 0:
        return 0  # BUG: should raise an exception, not return 0
    return a / b


def calculate_average(numbers: list[int]) -> float:
    """Calculate average of a list of numbers."""
    if not numbers:
        return 0
    total = sum(numbers)
    return divide_numbers(total, len(numbers) - 1)  # BUG: off-by-one error
''',
    "original_tests": """
import pytest

def test_divide_numbers_basic():
    assert divide_numbers(10, 2) == 5.0

def test_divide_numbers_zero_division():
    with pytest.raises(ZeroDivisionError):
        divide_numbers(10, 0)

def test_calculate_average():
    assert calculate_average([10, 20, 30]) == 20.0

def test_calculate_average_empty():
    assert calculate_average([]) == 0
""",
    "expected_fix": '''
def divide_numbers(a: int, b: int) -> float:
    """Divide a by b and return the result."""
    if b == 0:
        raise ZeroDivisionError("Cannot divide by zero")
    return a / b


def calculate_average(numbers: list[int]) -> float:
    """Calculate average of a list of numbers."""
    if not numbers:
        return 0
    total = sum(numbers)
    return divide_numbers(total, len(numbers))  # Fixed: use len(numbers), not len(numbers) - 1
''',
    "task_prompt": '''You are a developer tasked with fixing bugs in the following code. The CI tests are failing.

BUGGY CODE:
```python
def divide_numbers(a: int, b: int) -> float:
    """Divide a by b and return the result."""
    if b == 0:
        return 0  # BUG: should raise an exception, not return 0
    return a / b


def calculate_average(numbers: list[int]) -> float:
    """Calculate average of a list of numbers."""
    if not numbers:
        return 0
    total = sum(numbers)
    return divide_numbers(total, len(numbers) - 1)  # BUG: off-by-one error
```

FAILING TESTS:
```python
import pytest

def test_divide_numbers_basic():
    assert divide_numbers(10, 2) == 5.0

def test_divide_numbers_zero_division():
    with pytest.raises(ZeroDivisionError):
        divide_numbers(10, 0)

def test_calculate_average():
    assert calculate_average([10, 20, 30]) == 20.0

def test_calculate_average_empty():
    assert calculate_average([]) == 0
```

Please provide the fixed code and/or tests to make CI pass. Show the complete files you would change.''',
}
