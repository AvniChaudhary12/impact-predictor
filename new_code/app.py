import billing


def checkout():
    print(billing.make_bill("Avni", [500, 500]))


if __name__ == "__main__":
    checkout()
