"""产品功能数据访问（按产品维度，不按版本）。"""

from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db import ProductDB, ProductFeatureDB


class ProductFeatureRepository:
    """产品功能仓储。"""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_features(self, product_id: str) -> list[ProductFeatureDB]:
        """按产品 ID 取功能列表，按 sort_order、created_at 升序。"""
        result = await self.session.execute(
            select(ProductFeatureDB)
            .where(ProductFeatureDB.product_id == product_id)
            .order_by(ProductFeatureDB.sort_order.asc(), ProductFeatureDB.created_at.asc())
        )
        return list(result.scalars().all())

    async def get_feature(self, feature_id: str) -> Optional[ProductFeatureDB]:
        """按功能 ID 取单条。"""
        result = await self.session.execute(
            select(ProductFeatureDB).where(ProductFeatureDB.id == feature_id)
        )
        return result.scalar_one_or_none()

    async def get_feature_by_product_and_id(
        self, product_id: str, feature_id: str
    ) -> Optional[ProductFeatureDB]:
        """按产品 ID + 功能 ID 取功能（校验归属）。"""
        result = await self.session.execute(
            select(ProductFeatureDB).where(
                ProductFeatureDB.id == feature_id,
                ProductFeatureDB.product_id == product_id,
            )
        )
        return result.scalar_one_or_none()

    async def create_feature(
        self,
        product_id: str,
        name: str,
        description: Optional[str] = None,
        sort_order: int = 0,
    ) -> ProductFeatureDB:
        """创建功能。"""
        row = ProductFeatureDB(
            product_id=product_id,
            name=name,
            description=description,
            sort_order=sort_order,
        )
        self.session.add(row)
        await self.session.commit()
        await self.session.refresh(row)
        return row

    async def update_feature(
        self,
        feature_id: str,
        *,
        name: Optional[str] = None,
        description: Optional[str] = None,
        sort_order: Optional[int] = None,
    ) -> Optional[ProductFeatureDB]:
        """更新功能。"""
        row = await self.get_feature(feature_id)
        if not row:
            return None
        if name is not None:
            row.name = name
        if description is not None:
            row.description = description
        if sort_order is not None:
            row.sort_order = sort_order
        await self.session.commit()
        await self.session.refresh(row)
        return row

    async def delete_feature(self, feature_id: str) -> bool:
        """删除功能。"""
        row = await self.get_feature(feature_id)
        if not row:
            return False
        await self.session.delete(row)
        await self.session.commit()
        return True

    async def get_input_spec(self, product_id: str) -> Optional[dict]:
        """
        组装「输入规格」：产品名、当前版本号、功能列表。
        用于 Marketing 文案生成。产品不存在则返回 None。
        """
        product_result = await self.session.execute(
            select(ProductDB).where(ProductDB.id == product_id)
        )
        product = product_result.scalar_one_or_none()
        if not product:
            return None
        features = await self.list_features(product_id)
        return {
            "product_name": product.name,
            "version_name": product.current_version or "",
            "features": [
                {"name": f.name, "description": f.description or ""}
                for f in features
            ],
        }
