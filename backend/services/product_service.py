"""Product management service (Database Version)."""

from typing import List, Optional
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.product import (
    Product,
    ProductCreate,
    ProductUpdate,
    ProductFilters,
    ProductType,
    ProductStatus,
    ProductExamples,
)
from backend.db.product_repository import ProductRepository
from backend.db import ProductDB
from backend.core.logging import get_logger

logger = get_logger(__name__)


class ProductService:
    """产品管理服务（数据库版本）"""

    def __init__(self, session: AsyncSession):
        """
        初始化产品服务

        Args:
            session: 数据库会话
        """
        self.session = session
        self.repository = ProductRepository(session)

    # ============== CRUD Operations ==============

    async def create_product(self, data: ProductCreate) -> Product:
        """
        创建产品

        Args:
            data: 产品创建数据

        Returns:
            创建的产品
        """
        product_data = data.model_dump(exclude={"scraped_version"})
        product_data["status"] = ProductStatus.INACTIVE
        product_data["is_active"] = False
        product_data["current_version"] = getattr(data, "scraped_version", None) or None

        db_product = await self.repository.create_product(product_data)
        return self._db_to_model(db_product)

    async def list_products(
        self,
        filters: Optional[ProductFilters] = None,
        limit: int = 100,
        offset: int = 0
    ) -> tuple[List[Product], int]:
        """
        获取产品列表与总数

        Returns:
            (产品列表, 符合筛选条件的总数)
        """
        db_products = await self.repository.list_products(filters, limit, offset)
        total = await self.repository.count_products(filters)
        return [self._db_to_model(p) for p in db_products], total

    async def get_product(self, product_id: str) -> Optional[Product]:
        """
        获取产品详情

        Args:
            product_id: 产品 ID

        Returns:
            产品对象，如果不存在返回 None
        """
        db_product = await self.repository.get_product(product_id)
        if not db_product:
            return None
        return self._db_to_model(db_product)

    async def update_product(self, product_id: str, data: ProductUpdate) -> Optional[Product]:
        """
        更新产品

        Args:
            product_id: 产品 ID
            data: 更新数据

        Returns:
            更新后的产品，如果不存在返回 None
        """
        update_data = data.model_dump(exclude_unset=True)
        if "scraped_version" in update_data:
            update_data["current_version"] = update_data.pop("scraped_version")
        if update_data.get("status") == ProductStatus.ARCHIVED:
            update_data["is_active"] = False

        db_product = await self.repository.update_product(product_id, update_data)
        if not db_product:
            return None

        logger.info(f"Updated product: {db_product.name} ({product_id})")
        return self._db_to_model(db_product)

    async def delete_product(self, product_id: str) -> bool:
        """
        删除产品

        Args:
            product_id: 产品 ID

        Returns:
            是否删除成功
        """
        success = await self.repository.delete_product(product_id)
        if success:
            logger.info(f"Deleted product: {product_id}")
        return success

    # ============== Automation（多产品加入自动化） ==============

    async def add_to_automation(self, product_id: str) -> Optional[Product]:
        """将产品加入自动化（支持多个产品同时加入）"""
        db_product = await self.repository.set_automation_on(product_id)
        if not db_product:
            return None
        return self._db_to_model(db_product)

    async def remove_from_automation(self, product_id: str) -> Optional[Product]:
        """将产品移出自动化"""
        db_product = await self.repository.set_automation_off(product_id)
        if not db_product:
            return None
        return self._db_to_model(db_product)

    async def get_automation_products(self) -> List[Product]:
        """获取已加入自动化的产品列表"""
        db_products = await self.repository.get_active_products()
        return [self._db_to_model(p) for p in db_products]

    async def get_active_product(self) -> Optional[Product]:
        """获取任一已加入自动化的产品（兼容旧接口）"""
        db_product = await self.repository.get_active_product()
        if not db_product:
            return None
        return self._db_to_model(db_product)

    async def clear_active_product(self) -> None:
        """清除所有产品的自动化状态"""
        count = await self.repository.clear_active_products()
        logger.info(f"Cleared {count} products from automation")

    # ============== Statistics ==============

    async def get_product_count(self) -> int:
        """获取产品总数"""
        return await self.repository.get_product_count()

    async def get_active_product_count(self) -> int:
        """获取激活产品数量"""
        return await self.repository.get_active_product_count()

    async def get_products_by_type(self, product_type: ProductType) -> List[Product]:
        """
        按类型获取产品

        Args:
            product_type: 产品类型

        Returns:
            产品列表
        """
        db_products = await self.repository.get_products_by_type(product_type)
        return [self._db_to_model(p) for p in db_products]

    # ============== Content Management ==============

    async def increment_content_count(self, product_id: str) -> None:
        """增加产品的内容计数"""
        await self.repository.increment_content_count(product_id)

    async def increment_publish_count(self, product_id: str) -> None:
        """增加产品的发布计数"""
        await self.repository.increment_publish_count(product_id)

    # ============== Private Methods ==============

    def _db_to_model(self, db_product: ProductDB) -> Product:
        """将数据库模型转换为业务模型"""
        return Product(
            id=str(db_product.id),
            name=db_product.name,
            type=db_product.type,
            description=db_product.description,
            target_audience=db_product.target_audience,
            selling_points=db_product.selling_points,
            website_url=db_product.website_url,
            cta_text=db_product.cta_text,
            cta_link=db_product.cta_link,
            wechat_appid=db_product.wechat_appid,
            wechat_path=db_product.wechat_path,
            app_store_url=db_product.app_store_url,
            google_play_url=db_product.google_play_url,
            yingyongbao_url=db_product.yingyongbao_url,
            download_links=db_product.download_links,
            price=db_product.price,
            pricing_model=db_product.pricing_model,
            category=db_product.category,
            tags=db_product.tags,
            current_version=getattr(db_product, "current_version", None),
            status=db_product.status,
            is_active=db_product.is_active,
            content_count=db_product.content_count,
            publish_count=db_product.publish_count,
            created_at=db_product.created_at,
            updated_at=db_product.updated_at,
        )


