# dialogue/intent_classifier.py
import jieba
import re
from collections import Counter


class IntentClassifier:
    """基于jieba的意图分类器（需要用户手动启用）"""
    
    def __init__(self):
        self.use_jieba = False  # 默认关闭，需要用户启用
        
        # 意图关键词权重
        self.intent_keywords = {
            "love": ["喜欢", "爱", "心动", "喜欢死", "爱死", "想", "思念", "宝贝", "亲爱的"],
            "question": ["什么", "怎么", "为什么", "哪里", "谁", "哪个", "如何", "几"],
            "anger": ["生气", "气死", "烦", "讨厌", "恨", "可恶", "火大", "烦死"],
            "sad": ["难过", "伤心", "哭", "难受", "郁闷", "emo", "低落", "绝望"],
            "happy": ["开心", "高兴", "快乐", "兴奋", "棒", "好耶", "耶", "爽"],
            "greeting": ["你好", "早安", "晚安", "嗨", "哈喽", "在吗", "吃了"],
            "goodbye": ["再见", "拜拜", "88", "bye", "下次", "走了"],
            "pat": ["摸头", "摸摸头", "乖", "好乖", "乖宝"],
            "praise": ["可爱", "漂亮", "好看", "美", "萌", "聪明", "厉害", "棒"]
        }
        
        # 停用词
        self.stopwords = {"的", "了", "是", "我", "你", "他", "她", "它", "也", "就", "都", 
                         "这", "那", "有", "在", "和", "与", "或", "但", "而", "且", "如果"}
    
    def enable(self):
        """启用jieba"""
        self.use_jieba = True
    
    def disable(self):
        """禁用jieba"""
        self.use_jieba = False
    
    def classify(self, text):
        """分类意图"""
        if not self.use_jieba:
            return None
        
        # 分词
        words = jieba.lcut(text)
        
        # 过滤停用词
        words = [w for w in words if w not in self.stopwords and len(w) > 1]
        
        # 计算意图分数
        scores = {}
        for intent, keywords in self.intent_keywords.items():
            score = sum(1 for word in words if word in keywords)
            if score > 0:
                scores[intent] = score
        
        if scores:
            max_intent = max(scores, key=scores.get)
            return max_intent
        
        return None
    
    def extract_keywords(self, text):
        """提取关键词"""
        if not self.use_jieba:
            return []
        
        words = jieba.lcut(text)
        keywords = [w for w in words if w not in self.stopwords and len(w) > 1]
        return keywords
    
    def extract_named_entities(self, text):
        """提取命名实体（人名、地名等）"""
        if not self.use_jieba:
            return {}
        
        # 简单实现
        entities = {}
        
        # 提取人名
        name_match = re.search(r"我叫([\u4e00-\u9fa5a-zA-Z]+)|我是([\u4e00-\u9fa5a-zA-Z]+)", text)
        if name_match:
            name = name_match.group(1) or name_match.group(2)
            entities["person"] = name
        
        return entities