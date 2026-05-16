"""
Pagination helpers.

Keeping pagination math in one place avoids duplication and makes
it easy to change the default strategy (e.g. cursor-based) later.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class PaginationParams:
    page: int
    page_size: int

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    def total_pages(self, total_items: int) -> int:
        if total_items == 0:
            return 0
        return math.ceil(total_items / self.page_size)
