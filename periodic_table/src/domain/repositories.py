from typing import Protocol

from domain.models.element import Element


class ElementRepository(Protocol):
    def get_all(self) -> list[Element]: ...

    def get_by_number(self, number: int) -> Element | None: ...

    def search(self, query: str) -> list[Element]: ...
