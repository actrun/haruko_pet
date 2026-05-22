# api_config.py
import json
import os

class APIConfig:
    """API配置管理"""
    
    # 支持的API提供商
    PROVIDERS = {
        "deepseek": {
            "name": "DeepSeek",
            "api_url": "https://api.deepseek.com/v1/chat/completions",
            "model": "deepseek-chat",
            "requires_api_key": True
        },
        "openai": {
            "name": "OpenAI",
            "api_url": "https://api.openai.com/v1/chat/completions",
            "model": "gpt-3.5-turbo",
            "requires_api_key": True
        },
        "local": {
            "name": "本地模式",
            "api_url": None,
            "model": None,
            "requires_api_key": False
        }
    }
    
    def __init__(self, config_file="api_settings.json"):
        self.config_file = config_file
        self.settings = self.load_settings()
    
    def load_settings(self):
        """加载API设置"""
        default_settings = {
            "provider": "local",
            "api_key": "",
            "api_url": None,
            "model": None,
            "temperature": 0.8,
            "max_tokens": 150,
            "enable_context": True,
            "max_context_length": 10
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                    for key, value in default_settings.items():
                        if key not in settings:
                            settings[key] = value
                    return settings
            except:
                return default_settings
        else:
            return default_settings
    
    def save_settings(self):
        """保存API设置"""
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump(self.settings, f, ensure_ascii=False, indent=2)
    
    def get_current_provider(self):
        """获取当前提供商信息"""
        provider = self.settings.get("provider", "local")
        return self.PROVIDERS.get(provider, self.PROVIDERS["local"])
    
    def is_online_mode(self):
        """是否为在线模式"""
        return self.settings.get("provider") != "local"
    
    def get_api_headers(self):
        """获取API请求头"""
        provider = self.get_current_provider()
        api_key = self.settings.get("api_key", "")
        
        if not api_key and provider.get("requires_api_key"):
            return None
        
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
    
    def get_api_payload(self, messages):
        """获取API请求体"""
        provider = self.get_current_provider()
        
        return {
            "model": self.settings.get("model") or provider.get("model"),
            "messages": messages,
            "temperature": self.settings.get("temperature", 0.8),
            "max_tokens": self.settings.get("max_tokens", 150),
            "stream": False
        }