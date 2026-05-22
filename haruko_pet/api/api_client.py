# api/api_client.py
import requests
import json
import time
import random
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from persona_config import get_system_prompt, get_persona


class APIClient:
    """API调用客户端"""
    
    def __init__(self, config, dialogue_data):
        self.config = config
        self.dialogue_data = dialogue_data
        self.conversation_history = []
        self.last_api_call_time = 0
        self.api_call_count = 0
        self.max_retries = 3
        
    def generate_response(self, user_input: str, affection: int, emotion: str = "normal") -> str:
        """生成回复"""
        if self.config.is_online_mode() and self.config.settings.get("api_key"):
            return self._online_response(user_input, affection, emotion)
        else:
            return self._offline_response(user_input, affection, emotion)
    
    def generate_offline_response(self, user_input: str, affection: int = 50, emotion: str = "normal") -> str:
        """生成离线回复（供外部调用）"""
        return self._offline_response(user_input, affection, emotion)
    
    def _online_response(self, user_input: str, affection: int, emotion: str) -> str:
        """在线API回复"""
        try:
            system_prompt = self._build_system_prompt(affection, emotion)
            messages = [{"role": "system", "content": system_prompt}]
            
            if self.config.settings.get("enable_context"):
                max_len = self.config.settings.get("max_context_length", 10)
                messages.extend(self.conversation_history[-max_len:])
            
            messages.append({"role": "user", "content": user_input})
            
            api_url = self.config.settings.get("api_url")
            if not api_url:
                provider = self.config.get_current_provider()
                api_url = provider.get("api_url")
            
            headers = self.config.get_api_headers()
            if not headers:
                return self._offline_response(user_input, affection, emotion)
            
            payload = self.config.get_api_payload(messages)
            
            for attempt in range(self.max_retries):
                try:
                    response = requests.post(api_url, json=payload, headers=headers, timeout=30)
                    
                    if response.status_code == 200:
                        result = response.json()
                        reply = result['choices'][0]['message']['content']
                        
                        self.conversation_history.append({"role": "user", "content": user_input})
                        self.conversation_history.append({"role": "assistant", "content": reply})
                        
                        max_len = self.config.settings.get("max_context_length", 10) * 2
                        if len(self.conversation_history) > max_len:
                            self.conversation_history = self.conversation_history[-max_len:]
                        
                        self.api_call_count += 1
                        return reply
                    
                    elif response.status_code == 401:
                        return "主人...API密钥好像有问题呢...要检查一下设置哦..."
                    else:
                        if attempt < self.max_retries - 1:
                            time.sleep(1)
                            continue
                        return self._offline_response(user_input, affection, emotion)
                        
                except requests.exceptions.Timeout:
                    if attempt < self.max_retries - 1:
                        time.sleep(1)
                        continue
                    return "主人...网络好像有点慢...晴用离线模式回答你好吗？"
                    
                except Exception as e:
                    if attempt < self.max_retries - 1:
                        time.sleep(1)
                        continue
                    return self._offline_response(user_input, affection, emotion)
            
            return self._offline_response(user_input, affection, emotion)
            
        except Exception as e:
            print(f"API调用错误: {e}")
            return self._offline_response(user_input, affection, emotion)
    
    def _offline_response(self, user_input: str, affection: int, emotion: str) -> str:
        """离线模式回复（纯规则引擎）"""
        special_responses = self.dialogue_data.get("special_responses", {})
        for key, response in special_responses.items():
            if key in user_input:
                return response
        
        emotions = self.dialogue_data.get("user_emotions", {})
        detected_emotion = "normal"
        for emo, keywords in emotions.items():
            for keyword in keywords:
                if keyword in user_input:
                    detected_emotion = emo
                    break
        
        # 根据好感度和检测到的情绪选择回复
        if detected_emotion == "love":
            if affection >= 80:
                return random.choice(self.dialogue_data["affection"]["high"])
            elif affection >= 40:
                return random.choice(self.dialogue_data["affection"]["medium"])
            else:
                return random.choice(self.dialogue_data["affection"]["low"])
        
        if detected_emotion in self.dialogue_data and isinstance(self.dialogue_data[detected_emotion], list):
            return random.choice(self.dialogue_data[detected_emotion])
        
        # 默认返回正常对话
        return random.choice(self.dialogue_data.get("normal", ["主人...今天过得怎么样呢？"]))
    
    def _build_system_prompt(self, affection: int, emotion: str) -> str:
        """构建系统提示词（从配置文件读取）"""
        persona = get_persona()
        base_prompt = persona["system_prompt"]
        negation_logic = """
    【重要规则】
    1. 如果用户的话中包含"不"、"没"、"别"、"不要"等否定词，一定要反转你的理解！
    2. 例如：用户说"我不爱你" → 意思是用户不爱你，你应该表现出伤心、委屈
    3. 用户说"不喜欢" → 意思是讨厌，你应该难过
    4. 只有当用户明确说"爱"、"喜欢"且没有否定词时，才能回复爱意
    5. 请仔细识别否定词，不要忽略！"""
        
        base_prompt = negation_logic + "\n" + base_prompt
        
        if affection >= 300:
            base_prompt += "\n你对主人的好感度很高，表现得更加亲密和依赖，占有欲更强。"
        elif affection >= 250:
            base_prompt += "\n你对主人有好感，但还保持一定的矜持，不过已经开始表现出占有欲。"
        else:
            base_prompt += "\n你对主人的好感度较低，有些冷淡，但内心仍然渴望独占主人。"
        
        emotion_map = {
            "happy": "你现在心情很好，因为主人很听话。",
            "sad": "你现在心情低落，因为主人想逃跑。",
            "angry": "你现在有点生气，因为发现了逃跑意图。",
            "confused": "你现在有些困惑，怀疑主人有秘密。",
            "comfortable": "你现在很舒服，因为主人很顺从。",
            "normal": "你现在心情平静，但依然保持着戒备。"
        }
        base_prompt += f"\n当前情绪：{emotion_map.get(emotion, emotion_map['normal'])}"
        base_prompt += "\n请用简短、可爱的病娇风格回复，回复不超过50个字。"
        
        return base_prompt
    
    def clear_history(self):
        """清空对话历史"""
        self.conversation_history = []
    
    def get_conversation_summary(self):
        """获取对话统计"""
        return {
            "total_calls": self.api_call_count,
            "history_length": len(self.conversation_history),
            "mode": "在线" if self.config.is_online_mode() else "离线"
        }