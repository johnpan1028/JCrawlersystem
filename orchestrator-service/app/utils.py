import os
import re
from urllib.parse import urlparse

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
    
    # JS渲染复杂页面 - 使用playwright
    js_heavy_patterns = [
        r'app\.',  # app.example.com
        r'admin\.',  # admin.example.com
        r'dashboard\.',  # dashboard.example.com
        r'console\.',  # console.example.com
    ]
    
    js_heavy_domains = [
        'github.com',
        'gitlab.com',
        'bitbucket.org',
        'stackoverflow.com',
        'medium.com',
        'dev.to'
    ]
    
    for pattern in js_heavy_patterns:
        if re.search(pattern, domain):
            return "playwright"
    
    if any(js_domain in domain for js_domain in js_heavy_domains):
        return "playwright"
    
    # SPA/React/Vue应用 - 使用crawlee
    spa_indicators = [
        '#/',  # Hash routing
        '/app/',  # App路径
        '/dashboard/',  # Dashboard路径
    ]
    
    spa_domains = [
        'react',
        'vue',
        'angular',
        'spa',
        'app'
    ]
    
    if any(indicator in url_lower for indicator in spa_indicators):
        return "crawlee"
    
    if any(spa_domain in domain for spa_domain in spa_domains):
        return "crawlee"
    
    # 简单HTML页面 - 使用scrapy
    html_indicators = [
        'blog',
        'news',
        'article',
        'post',
        'wiki',
        'docs',
        'documentation'
    ]
    
    if any(indicator in domain for indicator in html_indicators):
        return "scrapy"
    
    # 检查文件扩展名
    path = parsed_url.path.lower()
    if path.endswith(('.html', '.htm', '.php', '.asp', '.jsp')):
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