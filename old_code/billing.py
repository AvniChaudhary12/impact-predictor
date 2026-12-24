from pricing import calculate_total


def make_bill(name, prices):
    amount = calculate_total(prices)
    return f"{name}: Rs {amount}"


def greet(name):
    return f"Hello {name}"
