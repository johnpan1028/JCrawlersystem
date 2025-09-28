import os
import re
import time
import random
from urllib.parse import urlparse
from typing import Dict, List, Any
import httpx
import asyncio

# 新增：安全字符串与JSON处理工具函数
def safe_str(value: Any, default: str = "") -> str:
    """
    将任意值安全地转换为UTF-8字符串，避免出现类似
    "utf-8 codec can't decode byte 0xb2" 的编码错误。
    - None → default
    - bytes → utf-8 (replace) 或 latin-1 (replace)
    - 其他类型 → str，再做utf-8清洗
    """
    try:
        if value is None:
            return default
        if isinstance(value, bytes):
            try:
                return value.decode("utf-8", errors="replace")
            except Exception:
                return value.decode("latin-1", errors="replace")
        s = value if isinstance(value, str) else str(value)
        try:
            # 强制按UTF-8替换非法字节
            return s.encode("utf-8", errors="replace").decode("utf-8", errors="replace")
        except Exception:
            return s
    except Exception:
        return default

def safe_json(obj: Any) -> Any:
    """
    递归清洗JSON可序列化对象中的字符串，保证UTF-8安全。
    - 对dict的键和值做处理
    - 对list的元素做处理
    - 对str/bytes做safe_str处理
    - 其他类型原样返回
    """
    try:
        if isinstance(obj, dict):
            return {safe_str(k): safe_json(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [safe_json(v) for v in obj]
        if isinstance(obj, (str, bytes)):
            return safe_str(obj)
        return obj
    except Exception:
        return obj

def safe_tags(tags: List[str]) -> List[str]:
    """对标签列表进行清洗与裁剪，保证每个标签UTF-8安全且长度合理。"""
    try:
        return [safe_str(tag)[:50] for tag in (tags or []) if tag is not None]
    except Exception:
        return []

# 服务健康状态缓存
service_health_cache = {}
health_cache_ttl = 60  # 缓存60秒

# 服务负载统计
service_load_stats = {
    "colly": {"requests": 0, "errors": 0, "avg_response_time": 0},
    "scrapy": {"requests": 0, "errors": 0, "avg_response_time": 0},
    "crawlee": {"requests": 0, "errors": 0, "avg_response_time": 0},
    "playwright": {"requests": 0, "errors": 0, "avg_response_time": 0}
}

def select_service(url: str) -> str:
    """
    根据URL特征选择合适的爬虫服务
    
    选择规则：
    - 静态页面 (默认) → colly-service
    - 简单 HTML → scrapy-service  
    - SPA/React/Vue → crawlee-service
    - JS 渲染复杂 → playwright-service
    """
    url_lower = url.lower()
    parsed_url = urlparse(url)
    domain = parsed_url.netloc.lower()
    path = parsed_url.path.lower()
    
    # JS渲染复杂页面 - 使用playwright
    js_heavy_patterns = [
        r'app\.',  # app.example.com
        r'admin\.',  # admin.example.com
        r'dashboard\.',  # dashboard.example.com
        r'console\.',  # console.example.com
        r'portal\.',  # portal.example.com
        r'manage\.',  # manage.example.com
    ]
    
    js_heavy_domains = [
        'github.com',
        'gitlab.com',
        'bitbucket.org',
        'stackoverflow.com',
        'medium.com',
        'dev.to',
        'codepen.io',
        'codesandbox.io',
        'jsfiddle.net',
        'notion.so',
        'figma.com',
        'canva.com',
        'trello.com',
        'asana.com'
    ]
    
    # 检查需要JavaScript渲染的路径
    js_heavy_paths = [
        '/admin',
        '/dashboard',
        '/console',
        '/manage',
        '/portal',
        '/app',
        '/workspace'
    ]
    
    for pattern in js_heavy_patterns:
        if re.search(pattern, domain):
            return "playwright"
    
    if any(js_domain in domain for js_domain in js_heavy_domains):
        return "playwright"
        
    if any(js_path in path for js_path in js_heavy_paths):
        return "playwright"
    
    # SPA/React/Vue应用 - 使用crawlee
    spa_indicators = [
        '#/',  # Hash routing
        '/app/',  # App路径
        '/dashboard/',  # Dashboard路径
        '/spa/',  # SPA路径
        '/client/',  # Client-side路径
        '/ui/',  # UI路径
    ]
    
    spa_domains = [
        'react',
        'vue',
        'angular',
        'spa',
        'app',
        'client',
        'frontend',
        'ui'
    ]
    
    # 检查URL参数中的SPA特征
    spa_params = [
        'spa=',
        'client=',
        'app=',
        'ui='
    ]
    
    if any(indicator in url_lower for indicator in spa_indicators):
        return "crawlee"
    
    if any(spa_domain in domain for spa_domain in spa_domains):
        return "crawlee"
        
    if any(param in url_lower for param in spa_params):
        return "crawlee"
    
    # 简单HTML页面 - 使用scrapy
    html_indicators = [
        'blog',
        'news',
        'article',
        'post',
        'wiki',
        'docs',
        'documentation',
        'forum',
        'community',
        'help',
        'support',
        'faq',
        'tutorial',
        'guide'
    ]
    
    # 内容类型域名
    content_domains = [
        'wordpress.com',
        'blogspot.com',
        'tumblr.com',
        'wix.com',
        'squarespace.com',
        'ghost.org',
        'medium.com',
        'substack.com'
    ]
    
    # 新闻和媒体网站
    news_domains = [
        'cnn.com',
        'bbc.com',
        'reuters.com',
        'ap.org',
        'nytimes.com',
        'washingtonpost.com',
        'theguardian.com'
    ]
    
    if any(indicator in domain for indicator in html_indicators):
        return "scrapy"
        
    if any(content_domain in domain for content_domain in content_domains):
        return "scrapy"
        
    if any(news_domain in domain for news_domain in news_domains):
        return "scrapy"
    
    # 检查文件扩展名
    if path.endswith(('.html', '.htm', '.php', '.asp', '.jsp', '.xml', '.rss')):
        return "scrapy"
        
    # 检查路径中的内容指示符
    content_paths = [
        '/blog/',
        '/news/',
        '/article/',
        '/post/',
        '/wiki/',
        '/docs/',
        '/help/',
        '/support/',
        '/tutorial/',
        '/guide/'
    ]
    
    if any(content_path in path for content_path in content_paths):
        return "scrapy"
    
    # 默认使用colly处理静态页面
    return "colly"

def get_service_url(service_name: str) -> str:
    """
    根据服务名称获取对应的服务URL
    """
    service_urls = {
        "colly": os.getenv("COLLY_SERVICE_URL", "http://localhost:9010"),
        "scrapy": os.getenv("SCRAPY_SERVICE_URL", "http://localhost:9011"),
        "crawlee": os.getenv("CRAWLEE_SERVICE_URL", "http://localhost:9012"),
        "playwright": os.getenv("PLAYWRIGHT_SERVICE_URL", "http://localhost:9013")
    }
    
    return service_urls.get(service_name, service_urls["colly"])

async def check_service_health(service_name: str) -> bool:
    """
    检查服务健康状态
    """
    current_time = time.time()
    
    # 检查缓存
    if service_name in service_health_cache:
        cache_entry = service_health_cache[service_name]
        if current_time - cache_entry["timestamp"] < health_cache_ttl:
            return cache_entry["healthy"]
    
    # 执行健康检查
    try:
        service_url = get_service_url(service_name)
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{service_url}/health")
            healthy = response.status_code == 200
    except:
        healthy = False
    
    # 更新缓存
    service_health_cache[service_name] = {
        "healthy": healthy,
        "timestamp": current_time
    }
    
    return healthy

def update_service_stats(service_name: str, response_time: float, success: bool):
    """
    更新服务统计信息
    """
    stats = service_load_stats[service_name]
    stats["requests"] += 1
    
    if not success:
        stats["errors"] += 1
    
    # 计算平均响应时间（简单移动平均）
    if stats["avg_response_time"] == 0:
        stats["avg_response_time"] = response_time
    else:
        stats["avg_response_time"] = (stats["avg_response_time"] * 0.8) + (response_time * 0.2)

def get_service_score(service_name: str) -> float:
    """
    计算服务评分（用于负载均衡）
    评分越高表示服务状态越好
    """
    stats = service_load_stats[service_name]
    
    if stats["requests"] == 0:
        return 1.0  # 新服务默认评分
    
    # 错误率
    error_rate = stats["errors"] / stats["requests"]
    
    # 响应时间评分（响应时间越短评分越高）
    response_score = max(0.1, 1.0 - (stats["avg_response_time"] / 30.0))  # 30秒为基准
    
    # 综合评分
    score = (1.0 - error_rate) * response_score
    
    return max(0.1, score)

async def select_service_with_fallback(url: str) -> str:
    """
    智能服务选择，包含健康检查和负载均衡
    """
    # 基于URL特征的初始选择
    primary_service = select_service(url)
    
    # 检查主要服务健康状态
    if await check_service_health(primary_service):
        return primary_service
    
    # 主要服务不可用，选择备用服务
    all_services = ["colly", "scrapy", "crawlee", "playwright"]
    available_services = []
    
    # 检查所有服务健康状态
    for service in all_services:
        if service != primary_service and await check_service_health(service):
            available_services.append(service)
    
    if not available_services:
        # 所有服务都不可用，返回原始选择（让上层处理错误）
        return primary_service
    
    # 基于负载和性能选择最佳服务
    service_scores = [(service, get_service_score(service)) for service in available_services]
    service_scores.sort(key=lambda x: x[1], reverse=True)
    
    # 加入随机性，避免所有请求都打到同一个服务
    if len(service_scores) > 1 and random.random() < 0.3:
        return service_scores[1][0]  # 30%概率选择第二好的服务
    
    return service_scores[0][0]