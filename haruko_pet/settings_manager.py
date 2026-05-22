# settings_manager.py
import json
import os
import sys
import datetime
from collections import deque

class SettingsManager:
    """设置管理器（包括开机自启动和对话设置）"""
    
    def __init__(self, config_file="config.json", history_file="history.json"):
        self.config_file = config_file
        self.history_file = history_file
        self.settings = self.load_settings()
        self.history = self.load_history()
    
    def load_settings(self):
        """加载设置"""
        default_settings = {
            # 窗口设置
            "position": [100, 100],
            "size": 200,
            "opacity": 0.9,
            "affection": 50,
            "chat_mode": "offline",
            
            # 托盘设置
            "auto_start": False,
            "start_minimized": False,
            "close_to_tray": True,
            "show_notifications": True,
            
            # 摸摸头系统
            "pat_today_count": 0,
            "pat_total_count": 0,
            "pat_achievements": {},
            "last_pat_date": str(datetime.date.today()),
            
            # 对话设置
            "enhanced_dialogue": True,
            "use_jieba_intent": False,
            "dialogue_creativity": 0.7,
            "context_memory": True,
            "max_context_length": 10,
            
            # 记忆化设置
            "enable_history": True,
            "max_history_days": 30,
            "auto_save_interval": 300,
            
            # 本地AI设置
            "local_ai_enabled": False,
            "local_ai_model_path": "",
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                    for key, value in default_settings.items():
                        if key not in settings:
                            settings[key] = value
                    return settings
            except Exception as e:
                print(f"加载配置文件失败: {e}")
                return default_settings
        else:
            return default_settings
    
    def load_history(self):
        """加载好感度历史记录"""
        default_history = {
            "affection_history": [],
            "daily_affection": {},
            "total_interactions": 0,
            "total_pats": 0,
            "total_chats": 0,
            "first_interaction": None,
            "last_interaction": None,
            "affection_timeline": [],
            "peak_affection": 0,
            "peak_affection_date": None,
            "daily_stats": {},
            
            # 新增记忆化字段
            "total_messages": 0,
            "user_messages": 0,
            "haruko_messages": 0,
            "first_launch": None,
            "total_play_time": 0,
            "last_launch_date": None,
            "consecutive_days": 0,
            "longest_streak": 0,
            "achievements_unlocked": [],
            "first_achievement": None,
            "first_achievement_date": None,
            "total_tasks_completed": 0,
            "total_rewards_earned": 0,
            "total_praises": 0,
            "total_pats_received": 0,
            "total_love_expressions": 0,
            "daily_journal": {},
            "mood_history": [],
            "current_mood": "normal",
            "mood_streak": 0,
            "last_mood_change": None,
        }
        
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    history = json.load(f)
                    for key, value in default_history.items():
                        if key not in history:
                            history[key] = value
                    return history
            except Exception as e:
                print(f"加载历史文件失败: {e}")
                return default_history
        else:
            return default_history
    
    def save_history(self):
        """保存好感度历史记录"""
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.history, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存历史文件失败: {e}")
            return False
    
    def save_settings(self):
        """保存设置"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存配置文件失败: {e}")
            return False
    
    # ==================== 好感度历史记录方法 ====================
    
    def add_affection_record(self, old_value, new_value, change, reason=""):
        """添加好感度变化记录"""
        if not self.settings.get("enable_history", True):
            return
        
        now = datetime.datetime.now()
        record = {
            "timestamp": now.isoformat(),
            "date": now.strftime("%Y-%m-%d"),
            "time": now.strftime("%H:%M:%S"),
            "old_value": old_value,
            "new_value": new_value,
            "change": change,
            "reason": reason,
            "affection": new_value
        }
        
        self.history["affection_history"].append(record)
        
        if len(self.history["affection_history"]) > 1000:
            self.history["affection_history"] = self.history["affection_history"][-1000:]
        
        today = now.strftime("%Y-%m-%d")
        if today not in self.history["daily_affection"]:
            self.history["daily_affection"][today] = {
                "start": old_value,
                "end": new_value,
                "max": new_value,
                "min": new_value,
                "changes": []
            }
        else:
            daily = self.history["daily_affection"][today]
            daily["end"] = new_value
            daily["max"] = max(daily["max"], new_value)
            daily["min"] = min(daily["min"], new_value)
            daily["changes"].append({"time": now.strftime("%H:%M:%S"), "change": change, "value": new_value})
        
        self.history["total_interactions"] += 1
        
        timeline_record = {
            "timestamp": now.isoformat(),
            "affection": new_value,
            "change": change
        }
        self.history["affection_timeline"].append(timeline_record)
        
        if len(self.history["affection_timeline"]) > 500:
            self.history["affection_timeline"] = self.history["affection_timeline"][-500:]
        
        if new_value > self.history["peak_affection"]:
            self.history["peak_affection"] = new_value
            self.history["peak_affection_date"] = now.strftime("%Y-%m-%d")
        
        self.history["last_interaction"] = now.isoformat()
        if self.history["first_interaction"] is None:
            self.history["first_interaction"] = now.isoformat()
        
        # 更新每日日记的好感度变化
        self.update_daily_journal("affection_change", change)
        
        self.save_history()
    
    def add_interaction_record(self, interaction_type):
        """添加互动记录（摸头、聊天等）"""
        if not self.settings.get("enable_history", True):
            return
        
        if interaction_type == "pat":
            self.history["total_pats"] += 1
        elif interaction_type == "chat":
            self.history["total_chats"] += 1
        
        today = datetime.datetime.now().strftime("%Y-%m-%d")
        if today not in self.history["daily_stats"]:
            self.history["daily_stats"][today] = {
                "pats": 0,
                "chats": 0,
                "affection_gain": 0,
                "affection_loss": 0
            }
        
        if interaction_type == "pat":
            self.history["daily_stats"][today]["pats"] += 1
            self.update_daily_journal("pats", 1)
        elif interaction_type == "chat":
            self.history["daily_stats"][today]["chats"] += 1
            self.update_daily_journal("messages", 1)
        
        self.save_history()
    
    # ==================== 新增记忆化方法 ====================
    
    def add_message_record(self, is_user=True):
        """记录一条消息"""
        self.history["total_messages"] += 1
        if is_user:
            self.history["user_messages"] += 1
        else:
            self.history["haruko_messages"] += 1
        self.update_daily_journal("messages", 1)
        self.save_history()
    
    def record_first_launch(self):
        """记录第一次打开程序"""
        if self.history["first_launch"] is None:
            self.history["first_launch"] = datetime.datetime.now().isoformat()
            self.save_history()
    
    def check_consecutive_days(self):
        """检查连续登录天数"""
        today = datetime.date.today()
        last = self.history.get("last_launch_date")
        
        if last:
            last_date = datetime.datetime.fromisoformat(last).date()
            yesterday = datetime.date.today() - datetime.timedelta(days=1)
            
            if last_date == yesterday:
                self.history["consecutive_days"] += 1
            elif last_date == today:
                pass
            else:
                if self.history["consecutive_days"] > self.history["longest_streak"]:
                    self.history["longest_streak"] = self.history["consecutive_days"]
                self.history["consecutive_days"] = 1
        else:
            self.history["consecutive_days"] = 1
        
        self.history["last_launch_date"] = datetime.datetime.now().isoformat()
        self.save_history()
        return self.history["consecutive_days"]
    
    def record_achievement(self, achievement_name):
        """记录解锁的成就"""
        if achievement_name not in self.history["achievements_unlocked"]:
            self.history["achievements_unlocked"].append(achievement_name)
            
            if self.history["first_achievement"] is None:
                self.history["first_achievement"] = achievement_name
                self.history["first_achievement_date"] = datetime.datetime.now().isoformat()
            
            self.save_history()
            return True
        return False
    
    def record_task_completed(self, reward):
        """记录完成任务"""
        self.history["total_tasks_completed"] += 1
        self.history["total_rewards_earned"] += reward
        self.update_daily_journal("tasks", 1)
        self.save_history()
    
    def record_praise(self):
        """记录赞美"""
        self.history["total_praises"] += 1
        self.update_daily_journal("praises", 1)
        self.save_history()
    
    def record_love_expression(self):
        """记录说爱你"""
        self.history["total_love_expressions"] += 1
        self.update_daily_journal("love", 1)
        self.save_history()
    
    def update_daily_journal(self, interaction_type, value=1):
        """更新每日互动日记"""
        today = datetime.date.today().isoformat()
        
        if today not in self.history["daily_journal"]:
            self.history["daily_journal"][today] = {
                "messages": 0, "pats": 0, "praises": 0, 
                "tasks": 0, "love": 0, "affection_change": 0
            }
        
        if interaction_type in self.history["daily_journal"][today]:
            self.history["daily_journal"][today][interaction_type] += value
        
        self.save_history()
    
    def update_mood(self, new_mood):
        """更新情绪状态（情绪波动系统）"""
        old_mood = self.history.get("current_mood", "normal")
        
        if new_mood != old_mood:
            self.history["mood_history"].append({
                "date": datetime.datetime.now().isoformat(),
                "from": old_mood,
                "to": new_mood
            })
            self.history["current_mood"] = new_mood
            self.history["last_mood_change"] = datetime.datetime.now().isoformat()
            
            if len(self.history["mood_history"]) > 100:
                self.history["mood_history"] = self.history["mood_history"][-100:]
            
            self.save_history()
            return True
        return False
    
    def get_mood_streak(self):
        """获取连续情绪天数"""
        if not self.history["mood_history"]:
            return 0
        
        current_mood = self.history["current_mood"]
        streak = 1
        
        for record in reversed(self.history["mood_history"][:-1]):
            if record["to"] == current_mood:
                streak += 1
            else:
                break
        
        return streak
    
    def get_statistics_summary(self):
        """获取统计摘要（用于显示）"""
        return {
            "total_messages": self.history["total_messages"],
            "user_messages": self.history["user_messages"],
            "haruko_messages": self.history["haruko_messages"],
            "first_launch": self.history["first_launch"],
            "consecutive_days": self.history["consecutive_days"],
            "longest_streak": self.history["longest_streak"],
            "total_tasks": self.history["total_tasks_completed"],
            "total_praises": self.history["total_praises"],
            "total_love": self.history["total_love_expressions"],
            "achievements_count": len(self.history["achievements_unlocked"]),
            "first_achievement": self.history["first_achievement"],
            "current_mood": self.history["current_mood"]
        }
    
    def get_affection_trend(self, days=7):
        """获取好感度趋势（最近N天）"""
        result = []
        now = datetime.datetime.now()
        
        for i in range(days):
            date = (now - datetime.timedelta(days=i)).strftime("%Y-%m-%d")
            if date in self.history["daily_affection"]:
                result.append({
                    "date": date,
                    "affection": self.history["daily_affection"][date]["end"],
                    "max": self.history["daily_affection"][date]["max"],
                    "min": self.history["daily_affection"][date]["min"]
                })
            else:
                last_value = self.get_last_affection_before(date)
                result.append({
                    "date": date,
                    "affection": last_value,
                    "max": last_value,
                    "min": last_value
                })
        
        return list(reversed(result))
    
    def get_last_affection_before(self, date):
        """获取指定日期之前的最新好感度"""
        for record in reversed(self.history["affection_history"]):
            if record["date"] < date:
                return record["affection"]
        return self.settings.get("affection", 50)
    
    def get_weekly_summary(self):
        """获取每周总结"""
        today = datetime.datetime.now()
        week_start = today - datetime.timedelta(days=7)
        
        weekly_records = []
        for record in self.history["affection_history"]:
            record_date = datetime.datetime.fromisoformat(record["timestamp"])
            if record_date >= week_start:
                weekly_records.append(record)
        
        if not weekly_records:
            return None
        
        total_gain = sum(r["change"] for r in weekly_records if r["change"] > 0)
        total_loss = sum(abs(r["change"]) for r in weekly_records if r["change"] < 0)
        
        return {
            "total_gain": total_gain,
            "total_loss": total_loss,
            "net_change": total_gain - total_loss,
            "interaction_count": len(weekly_records),
            "start_affection": weekly_records[0]["old_value"] if weekly_records else 50,
            "end_affection": weekly_records[-1]["new_value"] if weekly_records else 50
        }
    
    def clear_old_history(self):
        """清理旧的历史记录"""
        max_days = self.settings.get("max_history_days", 30)
        cutoff_date = datetime.datetime.now() - datetime.timedelta(days=max_days)
        
        self.history["affection_history"] = [
            r for r in self.history["affection_history"]
            if datetime.datetime.fromisoformat(r["timestamp"]) >= cutoff_date
        ]
        
        self.history["daily_affection"] = {
            date: data for date, data in self.history["daily_affection"].items()
            if datetime.datetime.strptime(date, "%Y-%m-%d") >= cutoff_date
        }
        
        self.history["affection_timeline"] = [
            t for t in self.history["affection_timeline"]
            if datetime.datetime.fromisoformat(t["timestamp"]) >= cutoff_date
        ]
        
        self.save_history()
    
    # ==================== 其他设置方法 ====================
    
    def set_auto_start(self, enabled):
        """设置开机自启动"""
        self.settings["auto_start"] = enabled
        self.save_settings()
        
        if sys.platform == "win32":
            return self._set_auto_start_windows(enabled)
        return False
    
    def _set_auto_start_windows(self, enabled):
        """Windows开机自启动"""
        try:
            import winreg
            
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            
            if getattr(sys, 'frozen', False):
                exe_path = sys.executable
            else:
                exe_path = f'"{sys.executable}" "{os.path.abspath(sys.argv[0])}"'
            
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_ALL_ACCESS)
            
            if enabled:
                winreg.SetValueEx(key, "HarukoPet", 0, winreg.REG_SZ, exe_path)
            else:
                try:
                    winreg.DeleteValue(key, "HarukoPet")
                except:
                    pass
            
            winreg.CloseKey(key)
            return True
        except Exception as e:
            print(f"设置开机自启动失败: {e}")
            return False
    
    def is_auto_start_enabled(self):
        """检查是否已启用开机自启动"""
        if sys.platform == "win32":
            try:
                import winreg
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, 
                                    r"Software\Microsoft\Windows\CurrentVersion\Run", 
                                    0, winreg.KEY_READ)
                try:
                    winreg.QueryValueEx(key, "HarukoPet")
                    winreg.CloseKey(key)
                    return True
                except:
                    winreg.CloseKey(key)
                    return False
            except:
                return False
        return self.settings.get("auto_start", False)
    
    # ==================== 对话设置相关方法 ====================
    
    def is_enhanced_dialogue_enabled(self):
        return self.settings.get("enhanced_dialogue", True)
    
    def set_enhanced_dialogue(self, enabled):
        self.settings["enhanced_dialogue"] = enabled
        self.save_settings()
    
    def is_jieba_intent_enabled(self):
        return self.settings.get("use_jieba_intent", False)
    
    def set_jieba_intent(self, enabled):
        self.settings["use_jieba_intent"] = enabled
        self.save_settings()
    
    def get_dialogue_creativity(self):
        return self.settings.get("dialogue_creativity", 0.7)
    
    def set_dialogue_creativity(self, value):
        self.settings["dialogue_creativity"] = max(0.0, min(1.0, value))
        self.save_settings()
    
    def is_context_memory_enabled(self):
        return self.settings.get("context_memory", True)
    
    def set_context_memory(self, enabled):
        self.settings["context_memory"] = enabled
        self.save_settings()
    
    def get_max_context_length(self):
        return self.settings.get("max_context_length", 10)
    
    def set_max_context_length(self, length):
        self.settings["max_context_length"] = max(2, min(20, length))
        self.save_settings()
    
    # ==================== 通用设置方法 ====================
    
    def get_setting(self, key, default=None):
        return self.settings.get(key, default)
    
    def set_setting(self, key, value):
        self.settings[key] = value
        self.save_settings()
    
    def get_all_settings(self):
        return self.settings.copy()
    
    def get_history_summary(self):
        """获取历史摘要"""
        return {
            "total_interactions": self.history["total_interactions"],
            "total_pats": self.history["total_pats"],
            "total_chats": self.history["total_chats"],
            "first_interaction": self.history["first_interaction"],
            "last_interaction": self.history["last_interaction"],
            "peak_affection": self.history["peak_affection"],
            "peak_affection_date": self.history["peak_affection_date"],
            "total_records": len(self.history["affection_history"])
        }
    
    def reset_to_default(self):
        """重置所有设置到默认值"""
        default_settings = {
            "position": [100, 100],
            "size": 200,
            "opacity": 0.9,
            "affection": 50,
            "chat_mode": "offline",
            "auto_start": False,
            "start_minimized": False,
            "close_to_tray": True,
            "show_notifications": True,
            "pat_today_count": 0,
            "pat_total_count": 0,
            "pat_achievements": {},
            "last_pat_date": str(datetime.date.today()),
            "enhanced_dialogue": True,
            "use_jieba_intent": False,
            "dialogue_creativity": 0.7,
            "context_memory": True,
            "max_context_length": 10,
            "enable_history": True,
            "max_history_days": 30,
            "auto_save_interval": 300,
            "local_ai_enabled": False,
            "local_ai_model_path": "",
        }
        self.settings = default_settings
        self.save_settings()
    
    # ==================== 摸摸头统计相关 ====================
    
    def get_pat_stats(self):
        return {
            "today_count": self.settings.get("pat_today_count", 0),
            "total_count": self.settings.get("pat_total_count", 0),
            "achievements": self.settings.get("pat_achievements", {})
        }
    
    def update_pat_stats(self, today_count, total_count, achievements):
        self.settings["pat_today_count"] = today_count
        self.settings["pat_total_count"] = total_count
        self.settings["pat_achievements"] = achievements
        self.settings["last_pat_date"] = str(datetime.date.today())
        self.save_settings()
    
    # ==================== 窗口设置相关 ====================
    
    def get_window_position(self):
        return self.settings.get("position", [100, 100])
    
    def set_window_position(self, x, y):
        self.settings["position"] = [x, y]
        self.save_settings()
    
    def get_window_size(self):
        return self.settings.get("size", 200)
    
    def set_window_size(self, size):
        self.settings["size"] = max(100, min(400, size))
        self.save_settings()
    
    def get_window_opacity(self):
        return self.settings.get("opacity", 0.9)
    
    def set_window_opacity(self, opacity):
        self.settings["opacity"] = max(0.3, min(1.0, opacity))
        self.save_settings()
    
    def get_affection(self):
        return self.settings.get("affection", 50)
    
    def set_affection(self, value):
        old_value = self.settings.get("affection", 50)
        change = value - old_value
        self.settings["affection"] = max(0, min(520, value))
        self.save_settings()
        
        if change != 0:
            self.add_affection_record(old_value, value, change, "直接设置")
    
    def get_chat_mode(self):
        return self.settings.get("chat_mode", "offline")
    
    def set_chat_mode(self, mode):
        if mode in ["offline", "online"]:
            self.settings["chat_mode"] = mode
            self.save_settings()
    
    def is_local_ai_enabled(self):
        """检查本地AI是否启用"""
        return self.settings.get("local_ai_enabled", False)
    
    def set_local_ai_enabled(self, enabled):
        """设置本地AI启用状态"""
        self.settings["local_ai_enabled"] = enabled
        self.save_settings()
    
    def get_local_ai_model_path(self):
        """获取本地AI模型路径"""
        return self.settings.get("local_ai_model_path", "")
    
    def set_local_ai_model_path(self, path):
        """设置本地AI模型路径"""
        self.settings["local_ai_model_path"] = path
        self.save_settings()