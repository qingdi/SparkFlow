"""营销案例数据访问（P0）。"""

from typing import Optional

from sqlalchemy import select, func, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db import MarketingCaseDB


class MarketingCaseRepository:
    """营销案例仓储。"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        title: str,
        content: str,
        category: Optional[str] = None,
        source: Optional[str] = None,
        tags: Optional[list] = None,
    ) -> MarketingCaseDB:
        row = MarketingCaseDB(
            title=title,
            content=content,
            category=category,
            source=source,
            tags=tags or [],
        )
        self.session.add(row)
        await self.session.commit()
        await self.session.refresh(row)
        return row

    async def get(self, case_id: str) -> Optional[MarketingCaseDB]:
        result = await self.session.execute(
            select(MarketingCaseDB).where(MarketingCaseDB.id == case_id)
        )
        return result.scalar_one_or_none()

    async def list_(
        self,
        category: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[MarketingCaseDB], int]:
        """列表加分页；可选按 category 筛选。"""
        conditions = []
        if category:
            conditions.append(MarketingCaseDB.category == category)
        count_q = select(func.count(MarketingCaseDB.id))
        if conditions:
            count_q = count_q.where(and_(*conditions))
        total = (await self.session.execute(count_q)).scalar() or 0

        q = select(MarketingCaseDB).order_by(MarketingCaseDB.created_at.desc()).limit(limit).offset(offset)
        if conditions:
            q = q.where(and_(*conditions))
        result = await self.session.execute(q)
        items = list(result.scalars().all())
        return items, total

    async def update(
        self,
        case_id: str,
        *,
        title: Optional[str] = None,
        content: Optional[str] = None,
        category: Optional[str] = None,
        source: Optional[str] = None,
        tags: Optional[list] = None,
    ) -> Optional[MarketingCaseDB]:
        row = await self.get(case_id)
        if not row:
            return None
        if title is not None:
            row.title = title
        if content is not None:
            row.content = content
        if category is not None:
            row.category = category
        if source is not None:
            row.source = source
        if tags is not None:
            row.tags = tags
        await self.session.commit()
        await self.session.refresh(row)
        return row

    async def delete(self, case_id: str) -> bool:
        row = await self.get(case_id)
        if not row:
            return False
        await self.session.delete(row)
        await self.session.commit()
        return True

    def _search_conditions(self, query: Optional[str], tags: Optional[list]):
        """构建检索条件：query 对 title/content 做 LIKE，tags 做 JSON 包含。"""
        conditions = []
        if query and query.strip():
            term = f"%{query.strip()}%"
            conditions.append(
                or_(
                    MarketingCaseDB.title.ilike(term),
                    MarketingCaseDB.content.ilike(term),
                )
            )
        if tags:
            for tag in tags:
                if tag:
                    conditions.append(MarketingCaseDB.tags.contains([tag]))
        return conditions

    async def search(
        self,
        query: Optional[str] = None,
        tags: Optional[list] = None,
        limit: int = 10,
    ) -> list[MarketingCaseDB]:
        """按关键词与标签检索，返回 Top-N，供 Agent 或前端。"""
        conditions = self._search_conditions(query, tags)
        q = select(MarketingCaseDB).order_by(MarketingCaseDB.created_at.desc()).limit(limit)
        if conditions:
            q = q.where(and_(*conditions))
        result = await self.session.execute(q)
        return list(result.scalars().all())
