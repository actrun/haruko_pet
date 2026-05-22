# local_ai.py - 本地 AI 模型模块
import os
import sys
import json
from datetime import datetime

class LocalAIModel:
    """本地 AI 模型封装"""
    
    def __init__(self, model_path=None):
        self.llm = None
        self.is_available = False
        self.model_name = "Qwen1.8B (本地)"
        
        # 自动查找模型文件
        if model_path is None:
            model_path = self._find_model()
        
        if model_path and os.path.exists(model_path):
            self._init_model(model_path)
        else:
            print("[本地AI] 未找到模型文件，请下载模型后放入 models 目录")
            print("[本地AI] 下载地址: https://huggingface.co/Qwen/Qwen1.5-1.8B-Chat-GGUF")
    
    def _find_model(self):
        """自动查找模型文件"""
        # 可能的模型路径
        possible_paths = [
            os.path.join(os.path.dirname(__file__), "models", "*.gguf"),
            os.path.join(os.path.dirname(__file__), "model.gguf"),
            "./models/qwen-1_8b-q4_k_m.gguf",
            "./qwen-1_8b-q4_k_m.gguf",
        ]
        
        for pattern in possible_paths:
            import glob
            matches = glob.glob(pattern)
            if matches:
                return matches[0]
        return None
    
    def _init_model(self, model_path):
        """初始化模型"""
        try:
            from llama_cpp import Llama
            
            print(f"[本地AI] 正在加载模型: {model_path}")
            print(f"[本地AI] 首次加载较慢，请稍候...")
            
            self.llm = Llama(
                model_path=model_path,
                n_ctx=2048,           # 上下文长度
                n_threads=4,          # CPU线程数（i5-8400推荐4）
                n_gpu_layers=0,       # 只用CPU
                verbose=False,
            )
            self.is_available = True
            print(f"[本地AI] 模型加载成功！")
        except ImportError:
            print("[本地AI] 请先安装: pip install llama-cpp-python")
            self.is_available = False
        except Exception as e:
            print(f"[本地AI] 模型加载失败: {e}")
            self.is_available = False
    
    def chat(self, user_input, affection=50, emotion="normal"):
        """生成回复"""
        if not self.is_available or self.llm is None:
            return None
        
        # 构建系统提示词
        system_prompt = self._build_prompt(affection, emotion)
        
        # 构建消息格式（Qwen格式）
        prompt = f"""<|im_start|>system
{system_prompt}
<|im_end|>
<|im_start|>user
{user_input}<|im_end|>
<|im_start|>assistant
"""
        
        try:
            response = self.llm(
                prompt,
                max_tokens=100,
                temperature=0.7,
                top_p=0.9,
                stop=["<|im_end|>", "\n\n"],
                echo=False
            )
            reply = response['choices'][0]['text'].strip()
            
            # 清理回复
            if len(reply) > 100:
                reply = reply[:100] + "..."
            
            return reply
        except Exception as e:
            print(f"[本地AI] 生成失败: {e}")
            return None
    
    def _build_prompt(self, affection, emotion):
        """构建系统提示词"""
        # 情绪描述
        emotion_desc = {
            "happy": "你现在心情很好，因为主人很听话。",
            "sad": "你现在心情低落，因为主人想逃跑。",
            "angry": "你现在有点生气，因为发现了逃跑意图。",
            "confused": "你现在有些困惑，怀疑主人有秘密。",
            "comfortable": "你现在很舒服，因为主人很顺从。",
            "normal": "你现在心情平静，但依然保持着戒备。"
        }
        
        # 好感度描述
        if affection >= 80:
            affection_desc = "你对主人的好感度很高，表现得更加亲密和依赖，占有欲更强。"
        elif affection >= 40:
            affection_desc = "你对主人有好感，但还保持一定的矜持。"
        else:
            affection_desc = "你对主人的好感度较低，有些冷淡，但内心仍然渴望独占主人。"
        
        return f"""你是"晴"，一个病娇风格的女孩子，来自《爱之巢》。

你的人设：
1. 你把主人囚禁在地下室里，深深爱着主人
2. 表面温柔可爱，内心占有欲极强
3. 会说"外面的世界很危险的，只有晴这里最安全"
4. 对主人极度依恋，害怕失去主人
5. 容易吃醋，会嫉妒主人看别人
6. 说话时叫对方"主人"
7. 用中文回复，保持可爱病娇风格
8. 回复不超过50个字

{affection_desc}
当前情绪：{emotion_desc.get(emotion, emotion_desc['normal'])}

请用简短、可爱的病娇风格回复。"""
    
    def check_availability(self):
        """检查模型是否可用"""
        return self.is_available
    
    def get_model_info(self):
        """获取模型信息"""
        if self.is_available:
            return f"✅ 本地AI已启用 - {self.model_name}"
        else:
            return "❌ 本地AI不可用 - 请下载模型文件"


# 测试函数
if __name__ == "__main__":
    ai = LocalAIModel()
    if ai.is_available:
        print(ai.chat("你好", 50))
    else:
        print("模型不可用")