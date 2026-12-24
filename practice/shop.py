def tax(amount):
    if amount > 500:
        return amount * 0.18
    return amount * 0.05


def shipping(amount):
    if amount >= 2000:
        return 0
    return 50


def final_price(amount):
    return amount + tax(amount) + shipping(amount)


def points(amount):
    if amount < 100:
        return 0
    return amount // 100


def level(amount):
    if points(amount) >= 10:
        return "gold"
    return "silver"


def summary(amount):
    return f"{level(amount)}: {final_price(amount)}"