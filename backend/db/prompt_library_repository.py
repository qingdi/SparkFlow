"""提示词库数据访问（P0）。"""

from typing import Optional

from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db import PromptLibraryDB


class PromptLibraryRepository:
    """提示词库仓储。"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        name: str,
        content: str,
        version: str = "1.0",
        is_latest: bool = False,
        description: Optional[str] = None,
    ) -> PromptLibraryDB:
        if is_latest:
            await self._set_others_not_latest(name)
        row = PromptLibraryDB(
            name=name,
            version=version,
            content=content,
            is_latest=is_latest,
            description=description,
        )
        self.session.add(row)
        await self.session.commit()
        await self.session.refresh(row)
        return row

    async def _set_others_not_latest(self, name: str) -> None:
        await self.session.execute(
            update(PromptLibraryDB)
            .where(PromptLibraryDB.name == name)
            .values(is_latest=False)
        )
        await self.session.commit()

    async def get(self, prompt_id: str) -> Optional[PromptLibraryDB]:
        result = await self.session.execute(
            select(PromptLibraryDB).where(PromptLibraryDB.id == prompt_id)
        )
        return result.scalar_one_or_none()

    async def list_(
        self,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[PromptLibraryDB], int]:
        cnt = await self.session.execute(select(func.count(PromptLibraryDB.id)))
        total = cnt.scalar() or 0
        q = (
            select(PromptLibraryDB)
            .order_by(PromptLibraryDB.name.asc(), PromptLibraryDB.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(q)
        items = list(result.scalars().all())
        return items, total

    async def update(
        self,
        prompt_id: str,
        *,
        name: Optional[str] = None,
        version: Optional[str] = None,
        content: Optional[str] = None,
        is_latest: Optional[bool] = None,
        description: Optional[str] = None,
    ) -> Optional[PromptLibraryDB]:
        row = await self.get(prompt_id)
        if not row:
            return None
        if name is not None:
            row.name = name
        if version is not None:
            row.version = version
        if content is not None:
            row.content = content
        if is_latest is not None:
            if is_latest:
                await self._set_others_not_latest(row.name)
            row.is_latest = is_latest
        if description is not None:
            row.description = description
        await self.session.commit()
        await self.session.refresh(row)
        return row

    async def delete(self, prompt_id: str) -> bool:
        row = await self.get(prompt_id)
        if not row:
            return False
        await self.session.delete(row)
        await self.session.commit()
        return True

    async def get_by_name(
        self,
        name: str,
        version: Optional[str] = None,
    ) -> Optional[PromptLibraryDB]:
        """按 name 取：未传 version 取 is_latest=True 的一条；传了取指定 version。"""
        if version is not None and version.strip():
            result = await self.session.execute(
                select(PromptLibraryDB).where(
                    PromptLibraryDB.name == name,
                    PromptLibraryDB.version == version.strip(),
                )
            )
            return result.scalar_one_or_none()
        result = await self.session.execute(
            select(PromptLibraryDB).where(
                PromptLibraryDB.name == name,
                PromptLibraryDB.is_latest == True,
            )
        )
        return result.scalar_one_or_none()
