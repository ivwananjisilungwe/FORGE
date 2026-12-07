class Store:
    def __init__(self):
        self.items = {}

    def add_item(self, name, price, qty):
        raise NotImplementedError

    def total(self):
        raise NotImplementedError
