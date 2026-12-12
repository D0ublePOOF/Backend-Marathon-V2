class ExcerptError(ValueError):
    def __init__(self, status, detail):
        super().__init__(detail)
        self.status = status
