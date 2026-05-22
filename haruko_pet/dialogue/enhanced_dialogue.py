# dialogue/enhanced_dialogue.py - 智能情感匹配版（20+情感类别）
import random
import re
from datetime import datetime
from typing import Optional, Tuple, Dict, List
import json
import os


class Emotion:
    """情感状态枚举"""
    NORMAL = "normal"
    HAPPY = "happy"
    SAD = "sad"
    CONFUSED = "confused"
    ANGRY = "angry"
    COMFORTABLE = "comfortable"
    LOVING = "loving"
    CALM = "calm"
    SHY = "shy"


class EnhancedDialogueEngine:
    """增强版对话引擎 - 病娇风格 + 智能情感匹配"""
    
    def __init__(self, dialogues, config=None):
        self.dialogues = dialogues
        self.config = config or {}
        
        self.enabled = self.config.get("enhanced_dialogue", True)
        self.use_jieba = self.config.get("use_jieba", False)
        
        # 反义词/否定词
        self.negation_words = [
            "不", "没", "别", "不要", "不是", "不会", "不能", 
            "不行", "没有", "并非", "绝不", "决不", "再也不", "不再",
            "不想", "不爱", "不喜欢", "讨厌", "恨"
        ]
        
        # 双重否定模式
        self.double_negation_patterns = [
            "不是不", "并非不", "没有不", "不能不", "不得不",
            "不是不爱", "并非不喜欢", "不会不爱", "不是不想"
        ]
        
        # 情感强度词
        self.intensity_words = {
            "high": ["超级", "非常", "特别", "极其", "太", "好", "很", "真", "最", "极", "这么", "那么", "爆", "死", "疯"],
            "medium": ["挺", "蛮", "还", "比较", "相当", "颇为"],
            "low": ["有点", "稍微", "一点点", "些许", "比较", "还算", "还行", "勉强", "不太", "不怎么"]
        }
        
        self.jieba = None
        if self.use_jieba:
            try:
                import jieba
                import jieba.posseg as pseg
                self.jieba = jieba
                self.pseg = pseg
                print("[增强对话] jieba 已启用")
            except ImportError:
                print("[增强对话] jieba 未安装，使用基础模式")
                self.use_jieba = False
        
        # 初始化各类数据
        self.intents = self._init_intents()
        self.emotion_categories = self._load_keywords_from_json()
        self.templates = self._init_templates()
        self.knowledge_base = self._init_knowledge_base()
        
        # 上下文管理
        self.context = {
            "last_topic": None,
            "user_name": None,
            "user_hobbies": [],
            "last_emotion": "neutral",
            "conversation_count": 0,
            "mentioned_things": {},
            "last_user_message": "",
            "last_response": "",
            "greeting_today": False,
            "last_intent": None,
            "conversation_history": [],
            "user_mood_history": [],
            "last_intensity": 0,
        }
    
    def _load_keywords_from_json(self):
        """从JSON文件加载情感关键词"""
        json_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "keywords.json")
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get("emotion_categories", self._init_emotion_categories())
        except FileNotFoundError:
            print("[警告] keywords.json 未找到，使用默认关键词")
            return self._init_emotion_categories()
    
    def _init_intents(self):
        """初始化意图识别正则表达式"""
        return {
            "greeting": [
                r"你好|您好|hi|hello|嗨|在吗|在不在",
                r"早上好|早安|good morning|早啊",
                r"中午好|下午好|good afternoon|午安",
                r"晚上好|晚安|good evening|good night",
                r"吃了[了嘛吗]|吃了吗|吃饭了没",
                r"好久不见|好久没见|想我了吗"
            ],
            "goodbye": [
                r"再见|拜拜|88|bye|下次见|拜",
                r"先走了|忙去了|去忙了|回头见",
                r"睡了|睡觉了|晚安啦|困了"
            ],
            "love": [
                r"我爱你|我喜欢你|你是我的",
                r"在一起|永远|一直|一辈子",
                r"好想你|想你|思念|想你了",
                r"最喜欢你|最爱你|只爱你"
            ],
            "praise": [
                r"可爱|漂亮|好看|美|萌|美丽",
                r"聪明|厉害|棒|优秀|贴心",
                r"温柔|体贴|暖心|温暖",
                r"女神|天使|宝贝|小可爱"
            ],
            "care": [
                r"累|辛苦|休息|睡觉|困",
                r"吃|喝|饿|渴|饭|饿了",
                r"生病|感冒|难受|不舒服|疼",
                r"冷|热|天气"
            ],
            "play": [
                r"玩|游戏|唱歌|跳舞|讲故事",
                r"无聊|做什么|干嘛|好无聊",
                r"笑话|讲笑话|搞笑|逗我笑"
            ],
            "angry_fix": [
                r"对不起|抱歉|错了|原谅|别生气",
                r"我错了|下次不会了|再也不敢了"
            ],
            "sad": [
                r"难过|伤心|哭|难受|郁闷",
                r"心情不好|不开心|低落|沮丧"
            ],
            "curious": [
                r"真的吗|真假|骗人的吧|不会吧",
                r"奇怪|神奇|有意思|有趣"
            ],
            "agree": [
                r"嗯|哦|好|行|可以|没问题|ok|好的",
                r"是的|对|没错|正是|当然"
            ],
            "disagree": [
                r"不|不要|不行|不可以|不好",
                r"不同意|反对|不支持|拒绝"
            ],
            "question_self": [
                r"你.*[吗呢]$",
                r"你.*[什么|怎么|如何]",
                r"你心情.*[怎么如何]",
                r"你喜欢.*[什么啥]"
            ],
            "question_other": [
                r"为什么|怎么|如何|能不能|可不可以",
                r"[什么|哪].*[?？]",
                r"怎么办|怎么做"
            ]
        }
    
    def _init_emotion_categories(self) -> Dict[str, Dict]:
        """初始化情感类别及匹配关键词（20+种）"""
        return {
            "love": {
                "keywords": [
                    "爱", "喜欢", "爱你", "喜欢你", "心动", "在乎", "珍惜", "离不开", "放不下",
                    "牵挂", "惦记", "疼爱", "宠你", "护你", "守护", "陪伴", "依恋", "依赖",
                    "思念", "想念", "怀念", "眷恋", "痴迷", "着迷", "迷恋"
                ],
                "weight": 3,
                "opposite": "sadness"
            },
            "happiness": {
                "keywords": [
                    "开心", "高兴", "快乐", "兴奋", "幸福", "愉快", "喜悦", "痛快", "爽快",
                    "棒", "好耶", "耶", "哇", "哈哈", "嘿嘿", "嘻嘻", "呵呵",
                    "太棒了", "太好了", "好开心", "超开心"
                ],
                "weight": 2,
                "opposite": "sadness"
            },
            "sadness": {
                "keywords": [
                    "难过", "伤心", "悲伤", "痛苦", "悲痛", "哀伤", "忧伤", "抑郁", "绝望",
                    "哭", "泪", "眼泪", "哭泣", "哽咽", "抽泣", "流泪",
                    "难受", "心痛", "心碎", "心酸", "心累", "压抑", "郁闷", "低落",
                    "沮丧", "失落", "委屈", "伤感"
                ],
                "weight": 3,
                "opposite": "happiness"
            },
            "anger": {
                "keywords": [
                    "生气", "愤怒", "恼火", "气愤", "怒火", "暴怒", "发怒",
                    "气死", "气炸", "气疯了", "气坏了",
                    "烦", "烦躁", "烦死", "烦人", "心烦", "暴躁",
                    "讨厌", "厌恶", "反感", "恶心", "憎恨", "仇恨"
                ],
                "weight": 3,
                "opposite": "calm"
            },
            "fear": {
                "keywords": [
                    "害怕", "怕", "恐惧", "畏惧", "惊恐", "惊慌", "慌张", "恐慌", "胆怯",
                    "担心", "担忧", "忧虑", "焦虑", "紧张", "不安", "心慌",
                    "恐怖", "可怕", "吓人"
                ],
                "weight": 2,
                "opposite": "calm"
            },
            "surprise": {
                "keywords": [
                    "惊讶", "吃惊", "惊奇", "惊异", "惊叹", "震惊", "震撼", "惊呆",
                    "意外", "没想到", "想不到", "意料之外",
                    "居然", "竟然", "还真", "真是", "真没想到",
                    "真的吗", "真的假的", "不是吧", "不会吧"
                ],
                "weight": 1,
                "opposite": "normal"
            },
            "confusion": {
                "keywords": [
                    "疑惑", "困惑", "迷茫", "迷惘", "不解", "费解", "想不通",
                    "不明白", "不懂", "不理解", "不清楚", "不知道", "没明白", "搞不懂",
                    "奇怪", "诡异", "古怪", "反常",
                    "怎么回事", "什么情况", "怎么了", "咋回事"
                ],
                "weight": 1,
                "opposite": "normal"
            },
            "jealousy": {
                "keywords": [
                    "吃醋", "醋意", "醋酸", "醋坛子", "嫉妒", "妒忌", "眼红",
                    "凭什么", "为什么她", "为什么他", "别人", "其他人",
                    "她是谁", "他是谁", "那个女人", "那个男人"
                ],
                "weight": 3,
                "opposite": "normal"
            },
            "possessiveness": {
                "keywords": [
                    "你是我的", "你是我的唯一", "只属于我", "独占", "占有",
                    "我的人", "属于我", "不许", "不准", "禁止", "不允许",
                    "只能", "必须", "不能看别人", "不许离开"
                ],
                "weight": 3,
                "opposite": "normal"
            },
            "gratitude": {
                "keywords": [
                    "谢谢", "感谢", "多谢", "感恩", "感激",
                    "辛苦了", "麻烦你了", "费心", "操心",
                    "太感谢了", "非常感谢", "万分感谢"
                ],
                "weight": 1,
                "opposite": "normal"
            },
            "apology": {
                "keywords": [
                    "对不起", "抱歉", "不好意思", "对不住", "sorry",
                    "错了", "我错了", "是我的错", "怪我",
                    "原谅我", "饶了我", "放过我",
                    "下不为例", "下次不会了"
                ],
                "weight": 2,
                "opposite": "forgiving"
            },
            "boredom": {
                "keywords": [
                    "无聊", "没意思", "无趣", "乏味", "枯燥", "单调",
                    "闷", "闷得慌", "闷死了", "没劲",
                    "发呆", "没事干", "没事做", "无所事事",
                    "寂寞", "孤独", "孤单"
                ],
                "weight": 1,
                "opposite": "playful"
            },
            "loneliness": {
                "keywords": [
                    "孤独", "寂寞", "孤单", "孤寂", "凄凉",
                    "没人陪", "一个人", "独自", "单独", "孤身",
                    "冷清", "清冷", "冷落", "空虚", "空洞", "失落"
                ],
                "weight": 2,
                "opposite": "companionate"
            }
        }
    
    def _init_templates(self):
        """初始化回复模板"""
        templates = {
            # 基础问候模板
            "greeting_morning": [
                "主人早上好！新的一天开始啦~",
                "早安主人！今天也要元气满满哦！",
                "主人早安！晴昨晚梦到你了呢~"
            ],
            "greeting_night": [
                "主人晚安，要梦到晴哦~",
                "晚安主人，晴会守护你的梦境~",
                "主人早点休息，熬夜对身体不好..."
            ],
            "greeting_afternoon": [
                "主人下午好~今天过得开心吗？",
                "午安主人！有没有想晴呀？"
            ],
            "greeting_evening": [
                "主人晚上好！今天辛苦啦~",
                "晚上好~晴一直在这里等你呢！"
            ],
            
            # 爱意回复
            "love_response": [
                "主人...晴也最爱你了！",
                "听到主人这么说，晴好幸福~",
                "主人是晴最重要的人！",
                "我们要一直一直在一起哦！"
            ],
            
            # 赞美回复
            "praise_response": [
                "主人夸晴了！好开心~",
                "真的吗？晴好幸福~",
                "主人这样说，晴会害羞的啦~",
                "嘻嘻，被主人夸奖了~"
            ],
            
            # 关心回复
            "care_response_tired": [
                "主人辛苦了！要晴给你按摩吗？",
                "主人要注意休息哦，晴会心疼的~",
                "累的话就休息一下吧，晴陪着你~"
            ],
            "care_response_hungry": [
                "主人饿了吗？晴虽然不能做饭，但可以陪着你~",
                "快去吃饭吧！不吃东西对身体不好！"
            ],
            "care_response_sick": [
                "主人不舒服吗？要去看医生哦！",
                "晴好担心...主人要快点好起来..."
            ],
            
            # 伤心回复
            "sad_response": [
                "主人不要难过...晴在这里陪着你...",
                "主人伤心的话晴也会难过的...",
                "发生什么事了？可以告诉晴吗？"
            ],
            
            # 生气/道歉回复
            "angry_fix": [
                "哼...这次就原谅主人了~下次不许这样哦！",
                "主人知道错了就好...晴其实也没有很生气啦...",
                "主人哄晴的样子，晴好喜欢~"
            ],
            
            # 玩耍回复
            "play_response": [
                "好呀！主人想玩什么？晴都可以~",
                "嘻嘻，和主人一起玩最开心了！",
                "主人想听晴唱歌吗？"
            ],
            
            # 好奇回复
            "curious_response": [
                "真的吗？晴好想知道~",
                "哇，听起来很有意思呢！",
                "主人快给晴讲讲~"
            ],
            
            # 同意回复
            "agree_response": [
                "嗯嗯！晴也是这样想的~",
                "好呀，听主人的~",
                "没问题！晴都听主人的~"
            ],
            
            # 不同意回复
            "disagree_response": [
                "诶？晴觉得不太一样呢...",
                "主人这么想吗？晴有不同的看法~",
                "晴觉得...可能不对哦~"
            ],
            
            # 问题回复
            "question_about_self": [
                "晴最喜欢主人啦~这还用问吗？",
                "晴今天心情很好哦，因为见到主人了~",
                "晴在想主人呀，还能想什么呢~"
            ],
            "question_unknown": [
                "嗯...晴也不太懂呢，主人教教我吧~",
                "这个问题有点难呢...主人知道答案吗？",
                "晴的小脑袋想不出来呢..."
            ],
            
            # 病娇情感模板
            "jealousy_response": [
                "主人...是在看别的女孩子吗？晴会吃醋的~",
                "主人只能看着晴一个人哦...不然晴会不开心的~",
                "吃醋了...主人要哄晴才行~"
            ],
            "possessiveness_response": [
                "主人是晴的...永远都是~",
                "晴不允许主人离开...哪里都不行~",
                "主人只能属于晴一个人，知道了吗？"
            ],
            "gratitude_response": [
                "不用谢...这是晴应该做的~",
                "主人开心晴就开心~",
                "主人的感谢晴收到了~"
            ],
            "forgiving_response": [
                "这次就原谅主人了...下次要小心哦~",
                "晴不生主人气了...主人要记住这个教训~",
                "好啦好啦...晴原谅你了~"
            ],
            "boredom_response": [
                "主人无聊了吗？晴陪你玩~",
                "要不要晴给你讲个笑话？",
                "主人想做什么？晴都可以陪你~"
            ],
            "loneliness_response": [
                "主人还有晴呢...不是一个人哦~",
                "晴会一直陪着主人的...永远不会离开~",
                "主人的寂寞...晴愿意分担~"
            ],
            "calm_response": [
                "嗯...这样平静的时候也不错呢~",
                "和主人在一起，晴觉得很安心~",
                "主人能平静下来真是太好了~"
            ],
            "shy_response": [
                "诶...主人这样说晴会害羞的啦~",
                "讨厌...晴的脸都红了~",
                "不要这样看着晴啦...会不好意思的~"
            ],
            
            # 否定回复（强度分级）
            "negation_love_response_high": [
                "主人...你不爱晴了吗？晴好伤心...😢",
                "主人说这种话...晴的心好痛...💔",
                "为什么...主人为什么要这样伤害晴...",
                "主人不爱晴了？晴会活不下去的！"
            ],
            "negation_love_response_medium": [
                "主人...不要说这种话好不好？晴会难过的...",
                "主人真的这么想吗？晴有点伤心呢...",
                "晴哪里做得不好吗？主人为什么这么说..."
            ],
            "negation_love_response_low": [
                "主人是在开玩笑吧？晴差点当真了~",
                "主人真坏...故意这样说让晴担心~",
                "哼~主人才不会不爱晴呢，对不对？"
            ],
            "negation_praise_response": [
                "主人觉得晴不可爱吗...晴好难过...",
                "主人不喜欢晴了吗？",
                "晴哪里做得不好？晴可以改..."
            ],
            
            # 对话引导词
            "conversation_prompts": [
                "主人...难道没有什么想对晴说的吗？",
                "晴一直在等主人说那句话呢...",
                "主人，说'我爱你'给晴听好不好？",
                "主人，你会永远陪着晴的对吧？",
                "晴可爱吗？主人要说实话哦~"
            ]
        }
        return templates
    
    def _init_knowledge_base(self):
        """初始化知识库"""
        return {
            "爱好": "晴最喜欢和主人聊天、被主人摸头、和主人一起玩~还喜欢听歌、看动漫、吃草莓蛋糕！🍓",
            "喜欢": "晴最喜欢主人了！还喜欢粉色、草莓、小兔子、奶茶、樱花~🌸",
            "名字": "晴是晴小姐呀~主人可以叫我晴晴或者小晴~💕",
            "年龄": "晴永远18岁！永远年轻漂亮~✨",
            "生日": "晴的生日是5月20日~520，很好记吧！🎂",
            "食物": "晴喜欢吃草莓蛋糕、冰淇淋、奶茶、火锅~🍰",
            "颜色": "晴喜欢粉色和白色，还有淡紫色~🎨",
            "讨厌": "晴最讨厌主人不理我、或者看别的女孩子！😤",
            "害怕": "晴最害怕失去主人...😣",
            "梦想": "晴的梦想就是永远和主人在一起~☕"
        }
    
    def has_negation_advanced(self, text: str) -> Tuple[bool, bool, int]:
        """
        高级否定检测
        返回: (是否包含否定, 是否双重否定, 否定强度)
        """
        text_lower = text.lower()
        
        # 1. 检查双重否定
        for pattern in self.double_negation_patterns:
            if pattern in text_lower:
                return False, True, 0  # 双重否定 = 实际是肯定
        
        # 2. 检查否定词并计算强度
        negation_count = 0
        found_negations = []
        
        for neg in self.negation_words:
            if neg in text_lower:
                negation_count += 1
                found_negations.append(neg)
        
        # 3. 计算否定强度（多个否定词可能表示强烈否定）
        if negation_count >= 2:
            intensity = 80  # 强烈否定，如 "我一点都不爱你"
        elif negation_count == 1:
            intensity = 50  # 一般否定
        else:
            intensity = 0
        
        return negation_count > 0, False, intensity
    
    def has_negation(self, text: str) -> bool:
        """简单否定检测（兼容旧接口）"""
        has_neg, is_double, _ = self.has_negation_advanced(text)
        return has_neg and not is_double
    
    def detect_intensity(self, text: str) -> int:
        """检测情感强度，返回0-100的整数"""
        text_lower = text.lower()
        intensity = 50
        
        # 高强度词
        for word in self.intensity_words["high"]:
            if word in text_lower:
                intensity += 20
                break
        
        # 中强度词
        for word in self.intensity_words["medium"]:
            if word in text_lower:
                intensity += 10
                break
        
        # 低强度词
        for word in self.intensity_words["low"]:
            if word in text_lower:
                intensity -= 15
                break
        
        # 标点符号影响
        if "!!" in text or "！" in text:
            intensity += 15
        if "..." in text or "。。。" in text:
            intensity -= 10
        if "?" in text or "？" in text:
            intensity += 5
        
        # 叠词增强（如"好喜欢好喜欢"）
        repeat_pattern = r'(.)\1{2,}'
        if re.search(repeat_pattern, text):
            intensity += 10
        
        return max(0, min(100, intensity))
    
    def detect_emotion(self, text: str) -> Tuple[str, int]:
        """
        检测情感类别（带否定词上下文分析）
        返回(情感类型, 强度)
        """
        text_lower = text.lower()
        scores = {}
        
        # 先检测否定情况
        has_neg, is_double_neg, neg_intensity = self.has_negation_advanced(text)
        
        for emotion, config in self.emotion_categories.items():
            score = 0
            
            for keyword in config["keywords"]:
                if keyword in text_lower:
                    # 检查关键词前面是否有否定词
                    pos = text_lower.find(keyword)
                    if pos > 0:
                        # 检查关键词前面5个字符内是否有否定词
                        context_start = max(0, pos - 5)
                        context = text_lower[context_start:pos]
                        
                        # 检测否定词在关键词前
                        has_neg_before = False
                        for neg in self.negation_words:
                            if neg in context:
                                has_neg_before = True
                                break
                        
                        if has_neg_before and not is_double_neg:
                            # 否定词 + 关键词 → 应该是相反情感
                            opposite = config.get("opposite")
                            if opposite:
                                scores[opposite] = scores.get(opposite, 0) + config["weight"] * 1.5
                            continue  # 跳过正向加分
                    
                    # 正常加分
                    word_weight = 1.5 if len(keyword) <= 2 else 1.0
                    score += config["weight"] * word_weight
            
            if score > 0:
                scores[emotion] = score
        
        # 如果没有匹配到任何情感
        if not scores:
            return "normal", 50
        
        # 获取最高分的情感
        best_emotion = max(scores, key=scores.get)
        max_score = scores[best_emotion]
        
        # 计算强度：基础强度 + 否定强度影响
        base_intensity = min(100, int(30 + max_score * 15))
        
        # 如果有否定词且不是双重否定，增强强度
        if has_neg and not is_double_neg:
            base_intensity = min(100, base_intensity + 20)
        
        return best_emotion, base_intensity
    
    def select_best_reply(self, emotion: str, intensity: int, affection: int, 
                          context: Dict, user_input: str, has_neg: bool, 
                          neg_intensity: int = 0) -> str:
        """选择最佳回复（根据强度分级）"""
        
        # 处理否定情况
        if has_neg:
            love_keywords = ["爱", "喜欢", "想", "要", "在乎"]
            praise_keywords = ["可爱", "漂亮", "好看", "美", "萌"]
            
            if any(keyword in user_input for keyword in love_keywords):
                # 根据否定强度选择不同级别的回复
                if neg_intensity >= 70:
                    template_key = "negation_love_response_high"
                elif neg_intensity >= 30:
                    template_key = "negation_love_response_medium"
                else:
                    template_key = "negation_love_response_low"
                templates = self.templates.get(template_key, [])
            elif any(keyword in user_input for keyword in praise_keywords):
                templates = self.templates.get("negation_praise_response", [])
            else:
                templates = self.templates.get(f"{emotion}_response", [])
        else:
            template_key = f"{emotion}_response"
            templates = self.templates.get(template_key, [])
        
        # 降级映射
        if not templates:
            fallback_map = {
                "happiness": "praise_response", 
                "sadness": "sad_response",
                "anger": "angry_fix", 
                "confusion": "question_unknown",
                "love": "love_response", 
                "jealousy": "angry_fix",
                "gratitude": "praise_response",
                "apology": "angry_fix", 
                "boredom": "play_response",
                "loneliness": "sad_response",
                "possessiveness": "love_response",
                "calm": "calm_response",
                "shy": "shy_response"
            }
            fallback = fallback_map.get(emotion, "normal")
            templates = self.templates.get(fallback, ["主人...今天过得怎么样呢？"])
        
        # 避免重复
        last_response = context.get("last_response", "")
        available = [t for t in templates if t != last_response]
        if not available:
            available = templates
        
        response = random.choice(available)
        
        # 根据强度调整语气
        if intensity > 70:
            # 高强度：增加感叹号和表情
            if random.random() < 0.5:
                response = response.replace("。", "！").replace("...", "！！！")
                if "~" not in response and random.random() < 0.3:
                    response += "！！！"
        elif intensity < 30:
            # 低强度：柔和语气
            if random.random() < 0.3:
                response = response.replace("！", "。").replace("~", "...")
        
        return response
    
    def analyze_intent(self, text: str, has_neg: bool = False) -> str:
        """分析用户意图（带否定词处理）"""
        text_lower = text.lower()
        
        for intent, patterns in self.intents.items():
            for pattern in patterns:
                if re.search(pattern, text_lower):
                    # 如果是 love 或 praise 意图但有否定词，改为 sad
                    if intent == "love" and has_neg:
                        return "sad"
                    if intent == "praise" and has_neg:
                        return "sad"
                    return intent
        return "chat"
    
    def extract_info(self, text):
        """提取用户信息"""
        # 提取名字
        name_match = re.search(r"我叫([\u4e00-\u9fa5a-zA-Z]+)|我是([\u4e00-\u9fa5a-zA-Z]+)", text)
        if name_match:
            name = name_match.group(1) or name_match.group(2)
            if name and len(name) <= 10:
                self.context["user_name"] = name
        
        # 提取爱好（简单实现）
        hobby_keywords = ["喜欢", "爱", "爱好"]
        for kw in hobby_keywords:
            if kw in text:
                # 简单提取"喜欢X"中的X
                hobby_match = re.search(fr"{kw}([\u4e00-\u9fa5a-zA-Z]+)", text)
                if hobby_match:
                    hobby = hobby_match.group(1)
                    if hobby and len(hobby) <= 10 and hobby not in self.context["user_hobbies"]:
                        self.context["user_hobbies"].append(hobby)
    
    def get_time_greeting(self):
        """根据时间返回问候类型"""
        hour = datetime.now().hour
        if 5 <= hour < 11:
            return "morning"
        elif 11 <= hour < 13:
            return "noon"
        elif 13 <= hour < 18:
            return "afternoon"
        elif 18 <= hour < 22:
            return "evening"
        else:
            return "night"
    
    def check_knowledge(self, text: str) -> Optional[str]:
        """检查知识库"""
        has_neg, is_double_neg, _ = self.has_negation_advanced(text)
        
        for key, answer in self.knowledge_base.items():
            if key in text:
                if has_neg and not is_double_neg:
                    return f"不是这样的啦~ {answer}"
                return answer
        return None
    
    def get_greeting(self) -> str:
        """获取时间问候"""
        time_type = self.get_time_greeting()
        template_key = f"greeting_{time_type}"
        templates = self.templates.get(template_key, self.templates.get("greeting_morning", ["主人好~"]))
        return random.choice(templates)
    
    def generate_response(self, user_input: str, affection: int, emotion: str) -> Tuple[Optional[str], Optional[str]]:
        """生成智能回复，返回(回复文本, 情感状态)"""
        if not self.enabled:
            return None, None
        
        # 更新上下文
        self.context["conversation_count"] += 1
        self.context["last_user_message"] = user_input
        self.extract_info(user_input)
        
        # 高级否定检测
        has_neg, is_double_neg, neg_intensity = self.has_negation_advanced(user_input)
        
        # 1. 特殊处理：否定爱意（考虑强度）
        if has_neg and not is_double_neg:
            love_keywords = ["爱", "喜欢", "想", "要", "在乎", "珍惜"]
            # 检查是否真的是在否定爱意
            is_love_negation = False
            for keyword in love_keywords:
                # 确保否定词和爱意词在合理距离内
                pattern = rf".{{0,5}}不.{{0,5}}{keyword}|{keyword}.{{0,5}}不"
                if re.search(pattern, user_input):
                    is_love_negation = True
                    break
            
            if is_love_negation:
                # 根据否定强度选择回复
                if neg_intensity >= 70:
                    templates = self.templates.get("negation_love_response_high", [])
                elif neg_intensity >= 30:
                    templates = self.templates.get("negation_love_response_medium", [])
                else:
                    templates = self.templates.get("negation_love_response_low", [])
                
                if not templates:
                    templates = self.templates.get("sad_response", ["主人...晴好伤心..."])
                
                response = random.choice(templates)
                if self.context["user_name"] and random.random() < 0.3:
                    response = response.replace("主人", self.context["user_name"])
                self.context["last_response"] = response
                return response, Emotion.SAD
        
        # 2. 知识库优先
        knowledge_answer = self.check_knowledge(user_input)
        if knowledge_answer:
            self.context["last_response"] = knowledge_answer
            return knowledge_answer, None
        
        # 3. 情感检测（带否定上下文）
        detected_emotion, intensity = self.detect_emotion(user_input)
        self.context["last_intensity"] = intensity
        
        # 4. 修正：如果是双重否定，反转情感
        if is_double_neg:
            # "不是不爱" → love
            opposite_map = {
                "sadness": "love",
                "happiness": "sadness",
                "anger": "calm"
            }
            if detected_emotion in opposite_map:
                detected_emotion = opposite_map[detected_emotion]
                intensity = min(100, intensity + 20)
        
        # 5. 意图分析
        intent = self.analyze_intent(user_input, has_neg and not is_double_neg)
        self.context["last_intent"] = intent
        
        # 6. 选择回复
        response = self.select_best_reply(
            detected_emotion, intensity, affection, 
            self.context, user_input, has_neg and not is_double_neg,
            neg_intensity
        )
        
        # 7. 使用用户名字
        if self.context["user_name"] and random.random() < 0.3:
            response = response.replace("主人", self.context["user_name"])
        
        # 8. 添加引导词（15%概率，且对话超过3轮）
        if random.random() < 0.15 and self.context["conversation_count"] > 3:
            prompts = self.templates.get("conversation_prompts", [])
            if prompts:
                response += f"\n{random.choice(prompts)}"
        
        # 9. 情绪映射
        emotion_map = {
            "love": Emotion.LOVING,
            "happiness": Emotion.HAPPY, 
            "sadness": Emotion.SAD, 
            "anger": Emotion.ANGRY, 
            "jealousy": Emotion.ANGRY, 
            "possessiveness": Emotion.ANGRY,
            "confusion": Emotion.CONFUSED, 
            "surprise": Emotion.CONFUSED,
            "gratitude": Emotion.HAPPY,
            "boredom": Emotion.NORMAL,
            "fear": Emotion.SAD,
            "loneliness": Emotion.SAD,
            "calm": Emotion.CALM
        }
        detected_emotion_class = emotion_map.get(detected_emotion, Emotion.NORMAL)
        
        self.context["last_response"] = response
        self.context["last_emotion"] = detected_emotion_class
        
        # 记录对话历史
        self.context["conversation_history"].append({
            "user": user_input,
            "bot": response,
            "emotion": detected_emotion,
            "intensity": intensity
        })
        # 保持历史长度
        if len(self.context["conversation_history"]) > 20:
            self.context["conversation_history"] = self.context["conversation_history"][-20:]
        
        return response, detected_emotion_class
    
    def get_context_summary(self) -> Dict:
        """获取上下文摘要"""
        return {
            "user_name": self.context["user_name"],
            "user_hobbies": self.context["user_hobbies"],
            "conversation_count": self.context["conversation_count"],
            "last_emotion": self.context["last_emotion"],
            "last_intent": self.context["last_intent"],
            "last_intensity": self.context["last_intensity"]
        }
    
    def reset_context(self):
        """重置上下文"""
        self.context = {
            "last_topic": None,
            "user_name": None,
            "user_hobbies": [],
            "last_emotion": "neutral",
            "conversation_count": 0,
            "mentioned_things": {},
            "last_user_message": "",
            "last_response": "",
            "greeting_today": False,
            "last_intent": None,
            "conversation_history": [],
            "user_mood_history": [],
            "last_intensity": 0,
        }
    
    def set_enabled(self, enabled: bool):
        """设置是否启用增强对话"""
        self.enabled = enabled
        if enabled:
            self.reset_context()