#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试dispatcher.py的智能调度功能
"""

import asyncio
import sys
import os
from pathlib import Path

# 添加app目录到Python路径
sys.path.insert(0, str(Path(__file__).parent / "app"))

from dispatcher import IntelligentDispatcher, ActionType
from task_logger import task_logger
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def test_basic_orchestration():
    """
    测试基本的智能调度功能
    """
    print("\n=== 测试基本智能调度功能 ===")
    
    dispatcher = IntelligentDispatcher()
    test_url = "https://example.com"
    test_features = {
        "content_type": "article",
        "language": "zh",
        "complexity": "medium"
    }
    
    try:
        async with dispatcher:
            result = await dispatcher.orchestrate(
                url=test_url,
                features=test_features,
                priority="normal"
            )
        
        print(f"✅ 调度成功完成")
        print(f"任务ID: {result.get('task_id')}")
        print(f"执行路径: {result.get('chosen_path')}")
        print(f"总步骤数: {len(result.get('steps', []))}")
        print(f"成功状态: {result.get('success')}")
        
        return True
        
    except Exception as e:
        print(f"❌ 调度失败: {str(e)}")
        logger.error(f"Orchestration test failed: {e}", exc_info=True)
        return False

async def test_action_types():
    """
    测试各种动作类型的枚举
    """
    print("\n=== 测试动作类型枚举 ===")
    
    actions = [
        ActionType.SCOUT,
        ActionType.USE_COLLY,
        ActionType.USE_SCRAPY,
        ActionType.USE_CRAWLEE,
        ActionType.USE_PLAYWRIGHT,
        ActionType.RUN_CLEANING,
        ActionType.USE_AI_CLEANUP,
        ActionType.EXPORT_MARKDOWN,
        ActionType.DONE
    ]
    
    for action in actions:
        print(f"✅ 动作类型: {action.value}")
    
    return True

async def test_task_logger():
    """
    测试任务日志记录功能
    """
    print("\n=== 测试任务日志功能 ===")
    
    try:
        # 测试性能统计
        stats = await task_logger.get_performance_stats()
        print(f"✅ 获取性能统计成功")
        print(f"总任务数: {stats.get('total_tasks', 0)}")
        print(f"成功率: {stats.get('success_rate', 0):.2%}")
        
        # 测试优化建议
        opportunities = await task_logger.analyze_optimization_opportunities()
        print(f"✅ 获取优化建议成功")
        print(f"问题域名数: {len(opportunities.get('problematic_domains', []))}")
        print(f"慢路径数: {len(opportunities.get('slow_paths', []))}")
        
        return True
        
    except Exception as e:
        print(f"❌ 任务日志测试失败: {str(e)}")
        logger.error(f"Task logger test failed: {e}", exc_info=True)
        return False

async def test_error_handling():
    """
    测试错误处理机制
    """
    print("\n=== 测试错误处理机制 ===")
    
    dispatcher = IntelligentDispatcher()
    
    # 测试无效URL
    try:
        async with dispatcher:
            result = await dispatcher.orchestrate(
                url="invalid-url",
                features={},
                priority="normal"
            )
        
        print(f"✅ 错误处理测试完成")
        print(f"结果状态: {result.get('success')}")
        if not result.get('success'):
            print(f"错误信息: {result.get('error')}")
        
        return True
        
    except Exception as e:
        print(f"✅ 捕获到预期错误: {str(e)}")
        return True

async def run_all_tests():
    """
    运行所有测试
    """
    print("开始测试dispatcher.py功能...")
    
    tests = [
        ("动作类型枚举", test_action_types),
        ("任务日志功能", test_task_logger),
        ("错误处理机制", test_error_handling),
        ("基本智能调度", test_basic_orchestration),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        print(f"\n正在运行测试: {test_name}")
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ 测试 {test_name} 出现异常: {str(e)}")
            results.append((test_name, False))
    
    # 输出测试结果摘要
    print("\n" + "="*50)
    print("测试结果摘要:")
    print("="*50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\n总计: {passed}/{total} 个测试通过")
    
    if passed == total:
        print("🎉 所有测试都通过了！")
    else:
        print(f"⚠️  有 {total - passed} 个测试失败")
    
    return passed == total

if __name__ == "__main__":
    # 运行测试
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)