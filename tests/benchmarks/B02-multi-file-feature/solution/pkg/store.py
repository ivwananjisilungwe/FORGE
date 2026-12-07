class Store:
    def __init__(self):
        self.items = {}

    def add_item(self, name, price, qty):
        if qty <= 0:
            raise ValueError("qty must be positive")
        self.items[name] = (price, qty)

    def total(self):
        return sum(price * qty for price, qty in self.items.values())
