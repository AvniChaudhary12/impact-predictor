def get_discount(total):
    if total >= 1000:
        return total * 0.10
    return 0


def calculate_total(prices):
    total = sum(prices)
    return total - get_discount(total)
