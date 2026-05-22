# task_data.py - 病娇风格（《爱之巢》晴小姐版）
import random
import json
import os
from datetime import datetime

class TaskManager:
    def __init__(self, save_file="task_save.json"):
        self.save_file = save_file
        self.all_tasks = self._get_all_tasks()
        self.load_from_file()
        self.check_daily_reset()
    
    def _get_all_tasks(self):
        """获取所有任务定义 - 病娇风格，共27个任务"""
        return [
            # ========== 日常顺从类任务 ==========
            {"id": "task_001", "name": "晨间顺从", "description": "向晴小姐说早安，证明你还记得晴", "type": "chat", "reward": 5, "condition": {"type": "chat", "keyword": "早上好"}},
            {"id": "task_002", "name": "晚间忠诚", "description": "向晴小姐道晚安，承诺不会逃跑", "type": "chat", "reward": 5, "condition": {"type": "chat", "keyword": "晚安"}},
            {"id": "task_003", "name": "爱的告白", "description": "对晴小姐说'我爱你'，证明你的心属于她", "type": "chat", "reward": 15, "condition": {"type": "chat", "keyword": "我爱你"}},
            {"id": "task_004", "name": "永远的承诺", "description": "对晴小姐说'永远在一起'，给她安全感", "type": "chat", "reward": 12, "condition": {"type": "chat", "keyword": "永远"}},
            {"id": "task_005", "name": "专属告白", "description": "对晴小姐说'我喜欢你'，让她安心", "type": "chat", "reward": 10, "condition": {"type": "chat", "keyword": "我喜欢你"}},
            
            # ========== 顺从行为类任务 ==========
            {"id": "task_006", "name": "乖顺的证明", "description": "摸摸晴小姐的头，证明你不会反抗", "type": "pat", "reward": 8, "condition": {"type": "pat_count", "count": 1}},
            {"id": "task_007", "name": "忠诚的摸头", "description": "一天内摸头5次，证明你的忠诚", "type": "pat", "reward": 10, "condition": {"type": "pat_count", "count": 5}},
            
            # ========== 陪伴时间类任务 ==========
            {"id": "task_008", "name": "共处时光", "description": "和晴小姐聊天3分钟，享受二人世界", "type": "chat", "reward": 10, "condition": {"type": "chat_time", "minutes": 3}},
            {"id": "task_009", "name": "漫长的陪伴", "description": "和晴小姐聊天10分钟，证明你不会厌烦", "type": "chat", "reward": 20, "condition": {"type": "chat_time", "minutes": 10}},
            
            # ========== 情绪安抚类任务 ==========
            {"id": "task_010", "name": "安抚晴心", "description": "当晴小姐难过时安慰她，让她感受到你的爱", "type": "chat", "reward": 12, "condition": {"type": "emotion_comfort", "emotion": "sad"}},
            {"id": "task_011", "name": "平息醋意", "description": "当晴小姐生气时哄她，证明你只爱她一人", "type": "chat", "reward": 12, "condition": {"type": "emotion_comfort", "emotion": "angry"}},
            {"id": "task_012", "name": "消除疑虑", "description": "当晴小姐疑惑时解释清楚，不让她担心", "type": "chat", "reward": 10, "condition": {"type": "emotion_comfort", "emotion": "confused"}},
            
            # ========== 赞美类任务 ==========
            {"id": "task_013", "name": "真心的赞美", "description": "真诚地赞美晴小姐3次，让她开心", "type": "chat", "reward": 8, "condition": {"type": "praise_count", "count": 3}},
            {"id": "task_014", "name": "最美的话", "description": "对晴小姐说'你好可爱'，让她害羞", "type": "chat", "reward": 8, "condition": {"type": "chat", "keyword": "可爱"}},
            
            # ========== 专属行为类任务 ==========
            {"id": "task_015", "name": "专属礼物", "description": "对晴小姐说'我给你买了礼物'，让她感受到被重视", "type": "chat", "reward": 15, "condition": {"type": "chat", "keyword": "礼物"}},
            {"id": "task_016", "name": "温柔照料", "description": "对晴小姐说'我帮你梳头'，展现你的温柔", "type": "chat", "reward": 12, "condition": {"type": "chat", "keyword": "梳头"}},
            {"id": "task_017", "name": "贴心照顾", "description": "询问晴小姐是否需要休息，展现你的体贴", "type": "chat", "reward": 6, "condition": {"type": "chat", "keyword": "休息"}},
            
            # ========== 放弃逃跑类任务 ==========
            {"id": "task_018", "name": "放弃的念头", "description": "承诺不会逃跑，让晴小姐安心", "type": "chat", "reward": 15, "condition": {"type": "chat", "keyword": "不逃"}},
            {"id": "task_019", "name": "接受命运", "description": "承认这里就是你的家，不再想外面", "type": "chat", "reward": 20, "condition": {"type": "chat", "keyword": "这里是家"}},
            {"id": "task_020", "name": "永恒的承诺", "description": "承诺永远不离开晴小姐", "type": "chat", "reward": 25, "condition": {"type": "chat", "keyword": "永远不离开"}},
            
            # ========== 互动次数类任务 ==========
            {"id": "task_021", "name": "耐心的倾听", "description": "认真回应晴小姐10次，证明你在乎她", "type": "chat", "reward": 8, "condition": {"type": "response_count", "count": 10}},
            {"id": "task_022", "name": "全神贯注", "description": "认真回应晴小姐30次，证明你眼里只有她", "type": "chat", "reward": 15, "condition": {"type": "response_count", "count": 30}},
            
            # ========== 特殊节日类任务 ==========
            {"id": "task_023", "name": "纪念日快乐", "description": "在被关进来的那一天，对晴小姐说爱她", "type": "chat", "reward": 50, "condition": {"type": "special_date", "date": "anniversary"}},
            {"id": "task_024", "name": "晴的生日", "description": "在晴小姐生日那天，给她最真诚的祝福", "type": "chat", "reward": 50, "condition": {"type": "special_date", "date": "birthday"}},
        ]
    
    def save_to_file(self):
        """保存任务状态到文件"""
        data = {
            "daily_tasks": self.daily_tasks,
            "completed_task_ids": self.completed_task_ids,
            "task_progress": self.task_progress,
            "today": self.today.strftime("%Y-%m-%d")
        }
        try:
            with open(self.save_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"保存任务状态失败: {e}")
    
    def load_from_file(self):
        """从文件加载任务状态"""
        if os.path.exists(self.save_file):
            try:
                with open(self.save_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.daily_tasks = data.get("daily_tasks", [])
                    self.completed_task_ids = data.get("completed_task_ids", [])
                    self.task_progress = data.get("task_progress", {})
                    saved_date = data.get("today", "")
                    self.today = datetime.strptime(saved_date, "%Y-%m-%d").date() if saved_date else datetime.now().date()
                    return
            except Exception as e:
                print(f"加载任务状态失败: {e}")
        
        # 默认数据
        self.daily_tasks = []
        self.completed_task_ids = []
        self.task_progress = {}
        self.today = datetime.now().date()
    
    def check_daily_reset(self):
        """检查是否需要每日重置"""
        current_date = datetime.now().date()
        if current_date != self.today:
            # 新的一天，重置所有任务
            self.daily_tasks = []
            self.completed_task_ids = []
            self.task_progress = {}
            self.today = current_date
            self.generate_daily_tasks()
            self.save_to_file()
    
    def generate_daily_tasks(self):
        """生成每日随机任务（固定3个）"""
        # 如果今天已经有任务了，直接返回（不重新生成）
        if self.daily_tasks and len(self.daily_tasks) > 0:
            return self.daily_tasks
        
        # 随机选择3个不同的任务
        available_tasks = [t for t in self.all_tasks if t["id"] not in self.completed_task_ids]
        
        if len(available_tasks) >= 3:
            self.daily_tasks = random.sample(available_tasks, 3)
        else:
            # 如果已完成任务太多，重置已完成列表
            self.completed_task_ids = []
            self.daily_tasks = random.sample(self.all_tasks, 3)
        
        # 初始化任务进度
        for task in self.daily_tasks:
            total = self._get_task_total(task)
            if task["id"] not in self.task_progress:
                self.task_progress[task["id"]] = {
                    "current": 0,
                    "total": total,
                    "completed": False
                }
        
        self.save_to_file()
        return self.daily_tasks
    
    def _get_task_total(self, task):
        """获取任务的目标值"""
        condition = task["condition"]
        if "count" in condition:
            return condition["count"]
        elif "minutes" in condition:
            return condition["minutes"]
        return 1
    
    def get_available_tasks(self):
        """获取当前未完成的任务"""
        self.check_daily_reset()
        self.generate_daily_tasks()
        
        available = []
        for task in self.daily_tasks:
            task_id = task["id"]
            if task_id not in self.completed_task_ids:
                progress = self.task_progress.get(task_id, {})
                if not progress.get("completed", False):
                    available.append(task)
        
        return available
    
    def get_completed_tasks(self):
        """获取已完成的任务"""
        completed = []
        for task in self.daily_tasks:
            task_id = task["id"]
            if task_id in self.completed_task_ids:
                completed.append(task)
        return completed
    
    def update_task_progress(self, task_type, data=None):
        """更新任务进度"""
        self.check_daily_reset()
        self.generate_daily_tasks()
        
        rewards = []
        
        for task in self.daily_tasks:
            task_id = task["id"]
            
            if task_id in self.completed_task_ids:
                continue
            
            condition = task["condition"]
            progress = self.task_progress.get(task_id, {"current": 0, "total": 1, "completed": False})
            
            completed = False
            
            # 根据任务类型更新进度
            if condition["type"] == "chat" and task_type == "chat":
                if data and "keyword" in condition and condition["keyword"] in data.lower():
                    progress["current"] = 1
                    completed = True
            
            elif condition["type"] == "pat_count" and task_type == "pat":
                progress["current"] += 1
                completed = progress["current"] >= progress["total"]
            
            elif condition["type"] == "chat_time" and task_type == "chat_time":
                if data:
                    progress["current"] = min(progress["total"], int(data))
                    completed = progress["current"] >= progress["total"]
            
            elif condition["type"] == "praise_count" and task_type == "praise":
                progress["current"] += 1
                completed = progress["current"] >= progress["total"]
            
            elif condition["type"] == "response_count" and task_type == "response":
                progress["current"] += 1
                completed = progress["current"] >= progress["total"]
            
            elif condition["type"] == "emotion_comfort" and task_type == "emotion":
                if data == condition["emotion"]:
                    progress["current"] = 1
                    completed = True
            
            elif condition["type"] == "special_date" and task_type == "date_check":
                progress["current"] = 1 if data else 0
                completed = progress["current"] >= progress["total"]
            
            self.task_progress[task_id] = progress
            
            if completed and task_id not in self.completed_task_ids:
                self.completed_task_ids.append(task_id)
                progress["completed"] = True
                rewards.append(self._complete_task(task))
                self.save_to_file()
        
        return rewards
    
    def _complete_task(self, task):
        """完成任务并返回奖励（病娇风格）"""
        return {
            "task_name": task["name"],
            "reward": task["reward"],
            "message": f"✨ 任务完成：{task['name']}！获得好感度+{task['reward']} ✨\n主人越来越乖了呢...晴好开心~"
        }
    
    def get_task_progress(self, task_id):
        """获取特定任务的进度"""
        return self.task_progress.get(task_id, {"current": 0, "total": 1, "completed": False})
    
    def reset_daily_tasks(self):
        """重置每日任务（跨天时调用）"""
        self.daily_tasks = []
        self.completed_task_ids = []
        self.task_progress = {}
        self.today = datetime.now().date()
        self.generate_daily_tasks()
        self.save_to_file()