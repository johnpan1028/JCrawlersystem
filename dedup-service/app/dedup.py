from simhash import Simhash
from typing import Tuple, Optional, Dict, Any
import logging
from .database import get_database

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DedupService:
    def __init__(self, similarity_threshold: int = 3):
        """
        初始化去重服务
        
        Args:
            similarity_threshold: 汉明距离阈值，默认为3
                                 距离越小表示越相似，0表示完全相同
        """
        self.similarity_threshold = similarity_threshold
        self.db = get_database()
    
    def calculate_simhash(self, text: str) -> int:
        """
        计算文本的 SimHash 值
        
        Args:
            text: 输入文本
            
        Returns:
            SimHash 值（整数）
        """
        if not text or not text.strip():
            return 0
        
        # 使用 SimHash 计算指纹
        simhash = Simhash(text)
        return simhash.value
    
    def calculate_hamming_distance(self, hash1, hash2) -> int:
        """
        计算两个 SimHash 值的汉明距离
        
        Args:
            hash1: 第一个 SimHash 值
            hash2: 第二个 SimHash 值
            
        Returns:
            汉明距离
        """
        # 转换为整数（处理decimal.Decimal类型）
        hash1_int = int(hash1)
        hash2_int = int(hash2)
        return bin(hash1_int ^ hash2_int).count('1')
    
    def calculate_similarity_score(self, distance: int, max_bits: int = 64) -> float:
        """
        根据汉明距离计算相似度分数
        
        Args:
            distance: 汉明距离
            max_bits: 最大位数，默认64位
            
        Returns:
            相似度分数 (0.0 - 1.0)
        """
        return 1.0 - (distance / max_bits)
    
    def check_duplicate(self, url: str, clean_text: str) -> Dict[str, Any]:
        """
        检查内容是否重复
        
        Args:
            url: 内容URL
            clean_text: 清理后的正文内容
            
        Returns:
            包含去重结果的字典
        """
        try:
            # 计算当前内容的 SimHash
            current_simhash = self.calculate_simhash(clean_text)
            logger.info(f"Calculated SimHash for URL {url}: {current_simhash}")
            
            # 在数据库中查找相似内容（排除当前URL）
            similar_content = self.db.find_similar_content(
                current_simhash, 
                self.similarity_threshold,
                exclude_url=url
            )
            
            if similar_content:
                # 找到相似内容，计算精确的相似度分数
                existing_simhash = similar_content['simhash_value']
                hamming_distance = self.calculate_hamming_distance(
                    current_simhash, 
                    existing_simhash
                )
                similarity_score = self.calculate_similarity_score(hamming_distance)
                
                logger.info(
                    f"Found similar content: ID {similar_content['id']}, "
                    f"distance: {hamming_distance}, similarity: {similarity_score:.4f}"
                )
                
                return {
                    "is_duplicate": True,
                    "similarity_score": round(similarity_score, 4),
                    "existing_id": similar_content['id'],
                    "existing_url": similar_content['url'],
                    "hamming_distance": hamming_distance
                }
            else:
                # 没有找到相似内容，保存新内容
                new_id = self.db.insert_content(url, current_simhash, clean_text)
                logger.info(f"Saved new content with ID: {new_id}")
                
                return {
                    "is_duplicate": False,
                    "similarity_score": 0.0,
                    "existing_id": None,
                    "new_id": new_id,
                    "hamming_distance": None
                }
                
        except Exception as e:
            logger.error(f"Error in duplicate check: {e}")
            raise
    
    def get_content_info(self, content_id: int) -> Optional[Dict[str, Any]]:
        """
        获取内容信息
        
        Args:
            content_id: 内容ID
            
        Returns:
            内容信息字典或None
        """
        try:
            return self.db.get_content_by_id(content_id)
        except Exception as e:
            logger.error(f"Error getting content info: {e}")
            raise
    
    def update_similarity_threshold(self, threshold: int):
        """
        更新相似度阈值
        
        Args:
            threshold: 新的汉明距离阈值
        """
        if threshold < 0 or threshold > 64:
            raise ValueError("Threshold must be between 0 and 64")
        
        self.similarity_threshold = threshold
        logger.info(f"Updated similarity threshold to: {threshold}")

# 全局去重服务实例
dedup_service = None

def get_dedup_service(similarity_threshold: int = 3) -> DedupService:
    """
    获取去重服务实例
    
    Args:
        similarity_threshold: 相似度阈值
        
    Returns:
        DedupService 实例
    """
    global dedup_service
    if dedup_service is None:
        dedup_service = DedupService(similarity_threshold)
    return dedup_service