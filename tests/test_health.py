"""健康检查测试模块

测试所有微服务的 /health 端点是否正常响应
"""

import pytest
import requests
import time
from typing import Dict, List


class TestHealthCheck:
    """健康检查测试类"""
    
    # 所有微服务的配置
    SERVICES = {
        # 调度服务
        'orchestrator-service': 9000,
        
        # 清理微服务
        'content-extractor-service': 9001,
        'noise-filter-service': 9002,
        'dedup-service': 9003,
        'field-extractor-service': 9004,
        'summarizer-classifier-service': 9005,
        
        # 爬虫微服务
        'colly-service': 9010,
        'scrapy-service': 9011,
        'crawlee-service': 9012,
        'playwright-service': 9013
    }
    
    @pytest.fixture(scope="class")
    def wait_for_services(self):
        """等待服务启动的夹具"""
        print("\n等待服务启动...")
        time.sleep(5)  # 给服务一些启动时间
        yield
    
    def test_all_services_health(self, wait_for_services):
        """测试所有服务的健康检查端点"""
        failed_services = []
        success_services = []
        
        for service_name, port in self.SERVICES.items():
            try:
                response = self._check_service_health(service_name, port)
                if response:
                    success_services.append(service_name)
                else:
                    failed_services.append(service_name)
            except Exception as e:
                failed_services.append(f"{service_name}: {str(e)}")
        
        # 打印结果摘要
        print(f"\n成功的服务 ({len(success_services)}): {success_services}")
        if failed_services:
            print(f"失败的服务 ({len(failed_services)}): {failed_services}")
        
        # 断言所有服务都应该健康
        assert len(failed_services) == 0, f"以下服务健康检查失败: {failed_services}"
    
    @pytest.mark.parametrize("service_name,port", list(SERVICES.items()))
    def test_individual_service_health(self, service_name: str, port: int):
        """单独测试每个服务的健康检查"""
        result = self._check_service_health(service_name, port)
        assert result, f"{service_name} 健康检查失败"
    
    def _check_service_health(self, service_name: str, port: int) -> bool:
        """检查单个服务的健康状态
        
        Args:
            service_name: 服务名称
            port: 服务端口
            
        Returns:
            bool: 健康检查是否成功
        """
        url = f"http://localhost:{port}/health"
        
        try:
            print(f"\n检查 {service_name} (端口 {port})...")
            
            # 发送健康检查请求
            response = requests.get(url, timeout=10)
            
            # 检查状态码
            if response.status_code != 200:
                print(f"  ❌ HTTP 状态码错误: {response.status_code}")
                return False
            
            # 检查响应内容
            try:
                json_data = response.json()
                if json_data.get('status') != 'ok':
                    print(f"  ❌ 健康状态错误: {json_data}")
                    return False
            except ValueError:
                print(f"  ❌ 响应不是有效的 JSON: {response.text}")
                return False
            
            print(f"  ✅ 健康检查通过")
            return True
            
        except requests.exceptions.ConnectionError:
            print(f"  ❌ 连接失败 - 服务可能未启动")
            return False
        except requests.exceptions.Timeout:
            print(f"  ❌ 请求超时")
            return False
        except Exception as e:
            print(f"  ❌ 未知错误: {str(e)}")
            return False
    
    def test_health_response_format(self):
        """测试健康检查响应格式的一致性"""
        for service_name, port in self.SERVICES.items():
            url = f"http://localhost:{port}/health"
            
            try:
                response = requests.get(url, timeout=5)
                if response.status_code == 200:
                    json_data = response.json()
                    
                    # 验证必需字段
                    assert 'status' in json_data, f"{service_name} 响应缺少 'status' 字段"
                    assert json_data['status'] == 'ok', f"{service_name} 状态不是 'ok'"
                    
                    # 验证响应头
                    assert 'application/json' in response.headers.get('content-type', '').lower(), \
                        f"{service_name} 响应不是 JSON 格式"
                        
            except requests.exceptions.RequestException:
                # 如果服务不可用，跳过格式检查
                pytest.skip(f"{service_name} 服务不可用，跳过格式检查")
    
    def test_health_response_time(self):
        """测试健康检查响应时间"""
        slow_services = []
        
        for service_name, port in self.SERVICES.items():
            url = f"http://localhost:{port}/health"
            
            try:
                start_time = time.time()
                response = requests.get(url, timeout=5)
                response_time = time.time() - start_time
                
                if response.status_code == 200:
                    # 健康检查应该在 2 秒内响应
                    if response_time > 2.0:
                        slow_services.append(f"{service_name}: {response_time:.2f}s")
                        
            except requests.exceptions.RequestException:
                # 服务不可用时跳过性能检查
                continue
        
        if slow_services:
            print(f"\n响应较慢的服务: {slow_services}")
        
        # 警告但不失败测试
        assert len(slow_services) < len(self.SERVICES) // 2, \
            f"过多服务响应缓慢: {slow_services}"


if __name__ == "__main__":
    # 直接运行此文件进行快速测试
    test_instance = TestHealthCheck()
    
    print("开始健康检查测试...")
    
    failed_count = 0
    for service_name, port in TestHealthCheck.SERVICES.items():
        if not test_instance._check_service_health(service_name, port):
            failed_count += 1
    
    print(f"\n测试完成: {len(TestHealthCheck.SERVICES) - failed_count}/{len(TestHealthCheck.SERVICES)} 服务健康")
    
    if failed_count > 0:
        print("\n请确保所有服务都已启动: docker-compose up -d")
        exit(1)
    else:
        print("\n所有服务健康检查通过! ✅")