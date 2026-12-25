def bonus(score):
    if score > 90:
        return 5
    return 0


def total(score):
    return min(score + bonus(score), 100)


def grade(score):
    if total(score) >= 75:
        return "A"
    if total(score) >= 40:
        return "B"
    return "F"


def passed(score):
    return grade(score) != "F"


def message(score):
    return f"{grade(score)} {passed(score)}"
