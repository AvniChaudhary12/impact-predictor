def base_fare(km):
    if km <= 5:
        return 50
    return 50 + (km - 5) * 12


def night_charge(km):
    return base_fare(km) * 0.25


def toll(km):
    if km >= 100:
        return 80
    return 0


def fare(km):
    return base_fare(km) + toll(km)


def night_fare(km):
    return fare(km) + night_charge(km)
