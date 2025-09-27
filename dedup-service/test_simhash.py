#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 SimHash 算法功能
"""

from simhash import Simhash
import re

def get_features(text):
    """提取文本特征"""
    return re.findall(r'\w+', text.lower())

def test_simhash():
    """测试 SimHash 算法"""
    print("=== SimHash 算法测试 ===")
    
    # 测试相同文本
    text1 = "这是一段测试文本，用于验证SimHash算法的功能"
    text2 = "这是一段测试文本，用于验证SimHash算法的功能"
    
    hash1 = Simhash(get_features(text1))
    hash2 = Simhash(get_features(text2))
    
    print(f"文本1: {text1}")
    print(f"文本2: {text2}")
    print(f"SimHash1: {hash1.value}")
    print(f"SimHash2: {hash2.value}")
    print(f"相同文本SimHash相等: {hash1.value == hash2.value}")
    print(f"汉明距离: {hash1.distance(hash2)}")
    print()
    
    # 测试相似文本
    text3 = "这是一段测试文本，用于验证SimHash算法的强大功能"
    hash3 = Simhash(get_features(text3))
    
    print(f"文本3: {text3}")
    print(f"SimHash3: {hash3.value}")
    print(f"文本1与文本3汉明距离: {hash1.distance(hash3)}")
    print(f"相似度分数: {1 - hash1.distance(hash3) / 64:.3f}")
    print()
    
    # 测试完全不同的文本
    text4 = "人工智能是未来科技发展的重要方向"
    hash4 = Simhash(get_features(text4))
    
    print(f"文本4: {text4}")
    print(f"SimHash4: {hash4.value}")
    print(f"文本1与文本4汉明距离: {hash1.distance(hash4)}")
    print(f"相似度分数: {1 - hash1.distance(hash4) / 64:.3f}")
    print()
    
    print("✅ SimHash 算法测试完成!")

if __name__ == "__main__":
    test_simhash()