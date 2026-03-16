"""Product information scraper service (simplified version)."""

import re
import json
from typing import Optional, Dict, Any
from urllib.parse import urlparse, parse_qs

import requests
from bs4 import BeautifulSoup

from backend.core.logging import get_logger
from backend.models.product import ProductType, PricingModel

logger = get_logger(__name__)


class ProductScraper:
    """产品信息抓取服务（简化版）"""

    def __init__(self, timeout: int = 10):
        """
        初始化抓取服务。

        Args:
            timeout: 请求超时时间（秒）
        """
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',  # 默认优先中文
        })

    def fetch_from_url_sync(self, url: str) -> Optional[Dict[str, Any]]:
        """
        根据 URL 或 App Store ID 抓取产品信息。
        支持：完整 URL（App Store / Google Play / 券链接等）、或纯数字 App Store ID（如 6754356697）。
        默认使用中国区/中文。

        Args:
            url: 产品链接或 App Store 应用 ID（纯数字）

        Returns:
            产品信息字典，如果失败返回 None
        """
        try:
            # 若为纯数字，视为 App Store 中国区 ID，转为标准 URL
            url = self._normalize_input(url)
            logger.info(f"Fetching product info from: {url}")

            # 识别来源
            source = self._identify_source(url)
            logger.info(f"Identified source: {source}")

            if source == "app_store":
                return self._fetch_app_store(url)
            elif source == "google_play":
                logger.warning("暂不支持 Google Play 抓取，仅支持 App Store")
                return None
            elif source == "website":
                return self._fetch_website(url)
            elif source == "wechat":
                return self._fetch_wechat_mini_program(url)
            else:
                logger.warning(f"Unsupported URL source: {source}")
                return None

        except Exception as e:
            logger.error(f"Failed to fetch product info from {url}: {e}", exc_info=True)
            return None

    def _normalize_input(self, url_or_id: str) -> str:
        """
        若输入为纯数字（App Store ID），转为中国区 App Store 链接；
        否则去首尾空格后原样返回（支持券链接等任意 URL）。
        """
        s = (url_or_id or "").strip()
        if not s:
            return s
        # 纯数字视为 App Store 应用 ID，默认中国区中文
        if s.isdigit():
            return f"https://apps.apple.com/cn/app/id{s}"
        return s

    def _identify_source(self, url: str) -> str:
        """识别 URL 来源。"""
        parsed = urlparse(url)
        domain = (parsed.netloc or "").lower()

        if "apps.apple.com" in domain:
            return "app_store"
        elif "play.google.com" in domain:
            return "google_play"
        elif any(x in domain for x in ["mp.weixin.qq.com", "weixin.qq.com"]):
            return "wechat"
        else:
            return "website"

    def _fetch_app_store(self, url: str) -> Optional[Dict[str, Any]]:
        """抓取 iOS App Store 应用信息。"""
        try:
            # 从 URL 提取 App ID
            match = re.search(r'/id(\d+)', url)
            if not match:
                logger.error(f"Cannot extract App ID from URL: {url}")
                return None

            app_id = match.group(1)
            logger.info(f"Extracted App ID: {app_id}")

            # 使用 iTunes Search API
            # 添加 country=CN 参数获取中国区的内容（中文）
            api_url = f"https://itunes.apple.com/lookup?id={app_id}&country=CN"

            response = self.session.get(api_url, timeout=self.timeout)
            response.raise_for_status()

            data = response.json()

            if data.get("resultCount", 0) == 0:
                logger.error(f"App not found in App Store: {app_id}")
                return None

            app_data = data["results"][0]

            # 提取信息
            metadata = {
                "bundle_id": app_data.get("bundleId"),
                "version": app_data.get("version"),
                "size": app_data.get("fileSizeBytes"),
                "rating": app_data.get("averageUserRating"),
                "rating_count": app_data.get("userRatingCount"),
                "seller": app_data.get("sellerName"),
                "release_date": app_data.get("currentVersionReleaseDate"),
                "icon": app_data.get("artworkUrl512") or app_data.get("artworkUrl100"),
                "screenshots": app_data.get("screenshotUrls", []),
            }
            # 尝试从 App Store 网页抓取版本历史记录
            version_history = self._fetch_app_store_version_history(url)
            if version_history:
                metadata["version_history"] = version_history

            description_raw = app_data.get("description", "")
            # 标签：仅用 API 返回的关键词；iTunes Lookup API 不提供 App Store 开发者填写的关键词，故留空。不做描述抽取。
            # 卖点：从描述中的 ●/✓/数字列表 抽取整句，见 _extract_selling_points。
            product_info = {
                "name": app_data.get("trackName"),
                "type": ProductType.APP,
                "description": self._clean_description(description_raw),
                "target_audience": self._extract_target_audience(description_raw),
                "selling_points": self._extract_selling_points(description_raw),
                "website_url": app_data.get("sellerUrl"),
                "cta_text": "立即下载",
                "cta_link": url,
                "app_store_url": url,
                "price": app_data.get("formattedPrice", "免费"),
                "pricing_model": PricingModel.FREE if app_data.get("price", 0) == 0 else PricingModel.ONE_TIME,
                "category": app_data.get("primaryGenreName"),
                "tags": [],  # App Store 无法通过公开 API 获取关键词，不抽取描述
                "metadata": metadata,
            }

            logger.info(f"Successfully fetched App Store app: {product_info['name']}")
            return product_info

        except Exception as e:
            logger.error(f"Error fetching from App Store: {e}", exc_info=True)
            return None

    def _fetch_app_store_version_history(self, url: str) -> Optional[list]:
        """
        从 App Store 网页抓取版本历史记录。
        页面可能通过 script 标签嵌入 JSON（如 shoebox 等），或直接渲染 HTML 列表。
        """
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            html = response.text

            # 1) 尝试从 script 标签中解析嵌入的 JSON（Apple 常用 shoebox / fastboot）
            soup = BeautifulSoup(html, "html.parser")
            for script in soup.find_all("script", id=re.compile(r"shoebox|ember", re.I)):
                text = script.string or ""
                if not text.strip():
                    continue
                try:
                    # 可能是 JSON 或 key: value 形式
                    data = json.loads(text)
                    history = self._extract_version_history_from_json(data)
                    if history:
                        return history
                except (json.JSONDecodeError, TypeError):
                    continue

            # 2) 尝试从整页中匹配包含 versionHistory 的 JSON 片段
            for match in re.finditer(
                r'"(?:versionHistory|version_history)"\s*:\s*(\[[\s\S]*?\])\s*[,}]',
                html,
            ):
                try:
                    raw = match.group(1)
                    # 简单处理可能的转义
                    decoded = json.loads(raw)
                    if isinstance(decoded, list) and len(decoded) > 0:
                        return self._normalize_version_history_list(decoded)
                except (json.JSONDecodeError, TypeError):
                    continue

            # 3) 尝试从 HTML 中解析「版本历史」区块（按常见结构）
            section = soup.find(string=re.compile(r"版本历史|Version History|版本记录", re.I))
            if section:
                parent = section.find_parent(["section", "div", "article"])
                if parent:
                    items = []
                    for block in parent.find_all(["div", "li", "p"], class_=re.compile(r"version|release|history", re.I)):
                        text_block = block.get_text(separator=" ", strip=True)
                        if text_block and len(text_block) > 2:
                            items.append({"version": "", "date": "", "notes": text_block})
                    if items:
                        return items[:20]

            return None
        except Exception as e:
            logger.debug(f"Could not fetch version history from page: {e}")
            return None

    def _extract_version_history_from_json(self, data: Any) -> Optional[list]:
        """从嵌套 JSON 中提取 versionHistory 列表。"""
        if isinstance(data, dict):
            for key in ("versionHistory", "version_history", "versionHistoryList"):
                if key in data and isinstance(data[key], list):
                    return self._normalize_version_history_list(data[key])
            for v in data.values():
                out = self._extract_version_history_from_json(v)
                if out:
                    return out
        elif isinstance(data, list) and data and isinstance(data[0], dict):
            if any(k in (data[0] or {}) for k in ("version", "versionDisplay", "releaseNotes", "releaseDate")):
                return self._normalize_version_history_list(data)
        return None

    def _normalize_version_history_list(self, raw: list) -> list:
        """将多种结构的版本历史统一为 [{"version","date","notes"}, ...]。"""
        result = []
        for item in raw[:30]:
            if not isinstance(item, dict):
                continue
            version = (
                item.get("version")
                or item.get("versionDisplay")
                or item.get("versionString")
                or ""
            )
            date = (
                item.get("releaseDate")
                or item.get("date")
                or item.get("currentVersionReleaseDate")
                or ""
            )
            notes = (
                item.get("releaseNotes")
                or item.get("description")
                or item.get("notes")
                or item.get("whatsNew")
                or ""
            )
            if isinstance(notes, list):
                notes = " ".join(str(x) for x in notes)
            result.append({"version": str(version), "date": str(date), "notes": str(notes)[:500]})
        return result

    def _fetch_website(self, url: str) -> Optional[Dict[str, Any]]:
        """抓取网站信息。"""
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()

            html = response.text
            soup = BeautifulSoup(html, 'html.parser')

            # 提取基本信息
            title = (
                soup.find('meta', property='og:title') or
                soup.find('meta', name='twitter:title') or
                soup.find('title')
            )

            description = (
                soup.find('meta', property='og:description') or
                soup.find('meta', name='twitter:description') or
                soup.find('meta', name='description')
            )

            image = (
                soup.find('meta', property='og:image') or
                soup.find('meta', name='twitter:image')
            )

            product_info = {
                "name": title.get('content') if title else soup.title.string if soup.title else url,
                "type": ProductType.WEBSITE,
                "description": description.get('content', '') if description else '',
                "selling_points": [],
                "website_url": url,
                "cta_text": "了解更多",
                "cta_link": url,
                "pricing_model": PricingModel.FREE,
                "tags": self._extract_meta_keywords(soup),
                "metadata": {
                    "icon": image.get('content') if image else None,
                    "favicon": self._get_favicon(soup, url)
                }
            }

            logger.info(f"Successfully fetched website info: {product_info['name']}")
            return product_info

        except Exception as e:
            logger.error(f"Error fetching website: {e}", exc_info=True)
            return None

    def _fetch_wechat_mini_program(self, url: str) -> Optional[Dict[str, Any]]:
        """抓取微信小程序信息（仅提供模板）。"""
        return {
            "name": "",
            "type": ProductType.MINI_PROGRAM,
            "description": "",
            "selling_points": [],
            "metadata": {
                "note": "请手动填写微信小程序的 AppID 和相关信息"
            }
        }

    # ============== 辅助方法 ==============

    def _clean_description(self, description: str, max_length: int = 500) -> str:
        """清理描述文本。"""
        if not description:
            return ""
        text = re.sub(r'\s+', ' ', description)
        if len(text) > max_length:
            text = text[:max_length] + "..."
        return text.strip()

    def _extract_target_audience(self, description: str) -> str:
        """从描述中提取目标用户（简单实现）。"""
        keywords_audience = {
            "儿童": ["儿童", "孩子", "小学", "幼儿园"],
            "开发者": ["开发者", "程序员", "编程", "API"],
            "学生": ["学生", "学习", "课程", "教育"],
            "家长": ["家长", "父母", "育儿"],
            "企业": ["企业", "公司", "团队", "协作"],
        }

        for audience, keywords in keywords_audience.items():
            if any(keyword in description for keyword in keywords):
                return audience

        return "普通用户"

    def _extract_selling_points(self, description: str) -> list:
        """从描述中提取卖点。"""
        patterns = [
            r'[●\-\*]\s*([^\n]+)',
            r'✓\s*([^\n]+)',
            r'✅\s*([^\n]+)',
            r'\d+\.\s*([^\n]+)',
        ]

        selling_points = []

        for pattern in patterns:
            matches = re.findall(pattern, description)
            selling_points.extend([m.strip() for m in matches if len(m.strip()) > 5])
            if selling_points:
                break

        return selling_points[:5] if selling_points else []

    def _extract_meta_keywords(self, soup: BeautifulSoup) -> list:
        """从 meta 标签提取关键词。"""
        keywords_meta = soup.find('meta', name='keywords')
        if keywords_meta:
            keywords = keywords_meta.get('content', '')
            return [k.strip() for k in keywords.split(',') if k.strip()]
        return []

    def _get_favicon(self, soup: BeautifulSoup, base_url: str) -> Optional[str]:
        """获取网站图标。"""
        icon_link = (
            soup.find('link', rel='icon') or
            soup.find('link', rel='shortcut icon')
        )

        if icon_link:
            href = icon_link.get('href')
            if href:
                if href.startswith('//'):
                    return 'https:' + href
                elif href.startswith('/'):
                    parsed = urlparse(base_url)
                    return f"{parsed.scheme}://{parsed.netloc}{href}"
                elif not href.startswith('http'):
                    return base_url.rstrip('/') + '/' + href
                else:
                    return href
        return None

    def close(self):
        """关闭客户端。"""
        self.session.close()


# ============== 全局服务实例 ==============

_scraper: Optional[ProductScraper] = None


def get_product_scraper() -> ProductScraper:
    """获取产品抓取服务实例（单例）。"""
    global _scraper
    if _scraper is None:
        _scraper = ProductScraper()
    return _scraper
