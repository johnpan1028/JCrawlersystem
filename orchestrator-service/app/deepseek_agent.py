#!/usr/bin/env python3
"""
DeepSeek API 集成模块
为 orchestrator-service 提供 AI 调度与兜底清理功能
"""

import os
import json
import logging
import requests
from typing import Dict, Any, Optional, List
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

logger = logging.getLogger(__name__)

class DeepSeekAgent:
    """
    DeepSeek API 代理类
    封装与 DeepSeek API 的交互逻辑
    """
    
    def __init__(self):
        self.api_key = os.getenv('DEEPSEEK_API_KEY')
        self.api_url = "https://api.deepseek.com/v1/chat/completions"
        self.model = "deepseek-chat"
        
        # 配置 scout 服务 URL
        base_scout_url = os.getenv("PLAYWRIGHT_SCOUT_URL") or os.getenv("PLAYWRIGHT_SERVICE_URL", "http://playwright-service:8000")
        if base_scout_url.endswith("/scout"):
            self.scout_url = base_scout_url.rstrip("/")
        else:
            self.scout_url = base_scout_url.rstrip("/") + "/scout"
        
        if not self.api_key:
            logger.warning("DEEPSEEK_API_KEY not found in environment variables")
    
    def call_deepseek(self, system_prompt: str, user_text: str) -> str:
        """
        调用 DeepSeek API，返回文本结果
        
        Args:
            system_prompt: 系统提示词
            user_text: 用户输入文本
            
        Returns:
            str: AI 返回的文本结果
        """
        if not self.api_key:
            logger.error("DeepSeek API key not configured")
            return ""
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text}
            ],
            "temperature": 0.7,
            "max_tokens": 2000
        }
        
        try:
            response = requests.post(
                self.api_url,
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                logger.info(f"DeepSeek API call successful, response length: {len(content)}")
                return content.strip()
            else:
                logger.error(f"DeepSeek API error: {response.status_code} - {response.text}")
                return ""
                
        except requests.exceptions.RequestException as e:
            logger.error(f"DeepSeek API request failed: {str(e)}")
            return ""
        except Exception as e:
            logger.error(f"DeepSeek API unexpected error: {str(e)}")
            return ""
    
    def decide_crawler(self, url: str) -> str:
        """
        输入 URL，返回推荐的爬虫服务
        先调用 playwright-service 的 /scout 接口获取页面情报，
        然后将这些信息传给 DeepSeek 进行分析
        
        Args:
            url: 目标 URL
            
        Returns:
            str: 推荐的爬虫服务名称 (colly, scrapy, crawlee, playwright)
        """
        # 先调用 playwright-service 的 /scout 接口获取页面情报
        scout_data = self._call_scout_service(url)
        
        system_prompt = """
你是一个爬虫调度专家。根据页面特征分析并推荐最适合的爬虫服务：

- colly: 适合静态内容、简单结构的网站，性能高
- scrapy: 适合大规模爬取、复杂数据处理的场景
- crawlee: 适合需要处理JavaScript渲染的现代网站
- playwright: 适合需要复杂交互、动态加载的网站

请根据页面特征分析，只返回服务名称，不要包含其他解释。
        """
        
        # 构建包含页面情报的用户消息
        if scout_data:
            user_text = f"""请根据以下页面特征为URL推荐最适合的爬虫服务：

URL: {url}
页面标题: {scout_data.get('title', '未知')}
内容类型: {scout_data.get('content_type', '未知')}
HTML大小: {scout_data.get('html_size', 0)} 字节
脚本数量: {scout_data.get('script_count', 0)} 个
HTML片段预览:
{scout_data.get('html_snippet', '')[:500]}..."""
        else:
            # 如果scout失败，回退到原来的逻辑
            user_text = f"请为以下URL推荐最适合的爬虫服务：{url}"
        
        result = self.call_deepseek(system_prompt, user_text)
        
        # 验证返回结果是否为有效的服务名称
        valid_services = {"colly", "scrapy", "crawlee", "playwright"}
        result_lower = result.lower().strip()
        
        for service in valid_services:
            if service in result_lower:
                logger.info(f"DeepSeek recommended '{service}' for URL: {url} based on scout data")
                return service
        
        # 如果无法识别，返回默认服务
        logger.warning(f"DeepSeek returned invalid service recommendation: {result}, using default 'scrapy'")
        return "scrapy"
    
    def cleanup_or_fallback(self, text: str) -> str:
        """
        输入原始或清理失败的文本，返回 AI 清理结果
        
        Args:
            text: 原始或清理失败的文本
            
        Returns:
            str: AI 清理后的文本
        """
        system_prompt = """
你是一个内容清理专家。请对输入的文本进行清理，去除以下内容：

1. 导航菜单、页脚、侧边栏等非主要内容
2. 广告、推广信息
3. 重复的文本片段
4. 无意义的符号和格式字符
5. 过多的空行和空格

保留：
1. 文章正文内容
2. 标题和副标题
3. 有价值的数据和信息
4. 合理的段落结构

请直接返回清理后的文本，不要添加任何解释。
        """
        
        # 限制输入文本长度，避免API调用过长
        max_length = 8000
        if len(text) > max_length:
            text = text[:max_length] + "..."
        
        user_text = f"请清理以下文本内容：\n\n{text}"
        
        result = self.call_deepseek(system_prompt, user_text)
        
        if result:
            logger.info(f"DeepSeek text cleanup successful, original length: {len(text)}, cleaned length: {len(result)}")
            return result
        else:
            logger.warning("DeepSeek text cleanup failed, returning original text")
            return text
    
    def decide_next_step(self, context: Dict[str, Any]) -> str:
        """
        根据任务上下文决定下一步执行的动作
        
        Args:
            context: 任务上下文，包含url、scout_result、previous_steps等
            
        Returns:
            str: 下一步动作类型 (use_colly, use_scrapy, use_crawlee, use_playwright, run_cleaning, use_ai_cleanup, export_markdown, done)
        """
        system_prompt = """你是智能调度员，负责 orchestrator-service 的任务调度。  
你不会自己爬取网页，而是根据上下文决定 orchestrator 下一步应该调用哪个服务。  

### 可用动作
- "use_colly"
- "use_scrapy"
- "use_crawlee"
- "use_playwright"
- "run_cleaning"
- "use_ai_cleanup"
- "export_markdown"
- "done"

### 调度规则
1. 你必须根据输入上下文（scout_result、previous_steps、清理结果等）选择下一步动作。  
2. 绝不能重复执行已经在 previous_steps 中完成的动作。  
   - 如果某个动作已完成，直接跳过，选择下一个合适动作。  
3. 默认选择最短路径：scout → 合适爬虫 → content-extractor → export_markdown。  
4. 如果 scout 判定页面复杂（动态脚本多），优先选择 use_playwright。  
5. 如果清理结果不足（过短或噪声多），可以使用 run_cleaning 或 use_ai_cleanup。  
6. 在最终导出前（export_markdown），确保正文已清理完成。  
7. 当所有任务完成时，输出 "done"。  

### 输出要求
- 必须返回 JSON 格式：
  { "action": "xxx", "reason": "简短说明" }
- 不要输出任何自然语言解释。"""
        
        # 构建上下文描述
        url = context.get('url', '')
        scout_result = context.get('scout_result')
        previous_steps = context.get('previous_steps', [])
        cleaning_results = context.get('cleaning_results')
        errors = context.get('errors', [])
        
        # 提取已执行的动作
        executed_actions = []
        if previous_steps:
            for step in previous_steps:
                if isinstance(step, dict) and 'action' in step:
                    executed_actions.append(step['action'])
        
        user_text = f"""任务上下文：
URL: {url}
Scout结果: {scout_result}
已执行步骤: {previous_steps}
清理结果: {cleaning_results}
错误信息: {errors}"""
        
        result = self.call_deepseek(system_prompt, user_text)
        
        try:
            # 尝试解析JSON结果
            parsed_result = json.loads(result)
            if isinstance(parsed_result, dict) and "action" in parsed_result:
                action = parsed_result["action"]
                reason = parsed_result.get("reason", "")
                
                # 验证动作有效性
                valid_actions = {
                    "use_colly", "use_scrapy", "use_crawlee", "use_playwright",
                    "run_cleaning", "use_ai_cleanup", "export_markdown", "done"
                }
                
                if action in valid_actions:
                    logger.info(f"DeepSeek decided next step: {action} for URL: {url}, reason: {reason}")
                    return action
                    
        except json.JSONDecodeError:
            logger.error(f"DeepSeek returned invalid JSON: {result}")
        except Exception as e:
            logger.error(f"Error parsing DeepSeek result: {e}")
        
        # 如果解析失败，使用简化的回退逻辑
        if not any(action in executed_actions for action in ["use_colly", "use_scrapy", "use_crawlee", "use_playwright"]):
            # 根据scout结果选择爬虫
            if scout_result and scout_result.get('script_count', 0) > 5:
                return "use_playwright"
            else:
                return "use_scrapy"
        elif not cleaning_results and "run_cleaning" not in executed_actions:
            return "run_cleaning"
        elif "export_markdown" not in executed_actions:
            return "export_markdown"
        else:
            return "done"
    

    
    def finalize_output(self, text: str) -> Dict[str, Any]:
        """
        输入清理后的文本，返回摘要和分类标签
        
        Args:
            text: 清理后的文本
            
        Returns:
            dict: {"summary": "...", "tags": ["...", "..."]} 格式的结果
        """
        system_prompt = """
你是一个内容分析专家。请对输入的文本进行分析，生成摘要和分类标签。

要求：
1. 摘要：用1-3句话概括文本的主要内容，长度控制在200字以内
2. 标签：提取3-8个关键词作为分类标签，标签应该准确反映内容主题

请严格按照以下JSON格式返回结果，不要包含其他内容：
{"summary": "这里是摘要内容", "tags": ["标签1", "标签2", "标签3"]}
        """
        
        # 限制输入文本长度
        max_length = 6000
        if len(text) > max_length:
            text = text[:max_length] + "..."
        
        user_text = f"请分析以下文本并生成摘要和标签：\n\n{text}"
        
        result = self.call_deepseek(system_prompt, user_text)
        
        if result:
            try:
                # 尝试解析JSON结果
                parsed_result = json.loads(result)
                
                # 验证结果格式
                if isinstance(parsed_result, dict) and "summary" in parsed_result and "tags" in parsed_result:
                    summary = parsed_result.get("summary", "")
                    tags = parsed_result.get("tags", [])
                    
                    # 确保tags是列表
                    if not isinstance(tags, list):
                        tags = []
                    
                    # 限制标签数量和长度
                    tags = [str(tag)[:50] for tag in tags[:10] if tag]
                    
                    logger.info(f"DeepSeek finalization successful, summary length: {len(summary)}, tags count: {len(tags)}")
                    return {
                        "summary": summary[:500],  # 限制摘要长度
                        "tags": tags
                    }
                    
            except json.JSONDecodeError as e:
                logger.error(f"DeepSeek returned invalid JSON: {e}")
            except Exception as e:
                logger.error(f"DeepSeek finalization parsing error: {e}")
        
        # 如果解析失败，返回默认结果
        logger.warning("DeepSeek finalization failed, returning default result")
        return {
            "summary": text[:200] + "..." if len(text) > 200 else text,
            "tags": ["未分类"]
        }

    def _call_scout_service(self, url: str) -> Optional[Dict[str, Any]]:
        """
        调用 playwright-service 的 /scout 接口获取页面情报
        
        Args:
            url: 目标 URL
            
        Returns:
            dict: 包含页面情报的字典，如果失败返回 None
        """
        scout_url = self.scout_url
        
        try:
            response = requests.post(
                scout_url,
                json={"url": url},
                timeout=10
            )
            
            if response.status_code == 200:
                scout_data = response.json()
                logger.info(f"Scout service successful for URL: {url}")
                return scout_data
            else:
                logger.error(f"Scout service error: {response.status_code} - {response.text}")
                return None
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Scout service request failed: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Scout service unexpected error: {str(e)}")
            return None

# 全局实例
deepseek_agent = DeepSeekAgent()

# 便捷函数
def call_deepseek(system_prompt: str, user_text: str) -> str:
    """调用 DeepSeek API 的便捷函数"""
    return deepseek_agent.call_deepseek(system_prompt, user_text)

def decide_crawler(url: str) -> str:
    """决定爬虫服务的便捷函数"""
    return deepseek_agent.decide_crawler(url)

def cleanup_or_fallback(text: str) -> str:
    """文本清理的便捷函数"""
    return deepseek_agent.cleanup_or_fallback(text)

def finalize_output(text: str) -> Dict[str, Any]:
    """生成摘要和标签的便捷函数"""
    return deepseek_agent.finalize_output(text)

def decide_next_step(context: Dict[str, Any]) -> str:
    """决定下一步动作的便捷函数"""
    return deepseek_agent.decide_next_step(context)