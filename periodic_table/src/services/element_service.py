from domain.models.element import Element
from domain.repositories import ElementRepository


class ElementService:
    def __init__(self, repository: ElementRepository):
        self.repository = repository

    def all(self) -> list[Element]:
        return self.repository.get_all()

    def get(self, number: int) -> Element | None:
        return self.repository.get_by_number(number)

    def search(self, query: str) -> list[Element]:
        return self.repository.search(query)