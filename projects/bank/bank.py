def fee(amount):
    if amount < 1000:
        return 25
    return 0


def interest(amount):
    if amount >= 50000:
        return amount * 0.07
    return amount * 0.04


def balance(amount):
    return amount + interest(amount) - fee(amount)


def status(amount):
    if balance(amount) > 10000:
        return "premium"
    return "basic"


def report(amount):
    return f"{status(amount)}: {balance(amount)}"
