import sys
import os
import random
import json
import datetime
import threading
from PyQt6.QtWidgets import (QApplication, QWidget, QLabel, QVBoxLayout, 
                            QHBoxLayout, QSlider, QPushButton, QMenu, 
                            QTextEdit, QLineEdit, QMessageBox, QScrollArea, QFrame,
                            QCheckBox, QDialog, QTabWidget, QGroupBox, QFileDialog)
from PyQt6.QtGui import QPixmap, QAction, QKeySequence, QShortcut, QIcon, QPainter, QColor, QBrush, QMovie, QPen
from PyQt6.QtCore import Qt, QPoint, QTimer, QEvent, QRect, pyqtSignal, QObject, QSize

# 导入模块
from dialogue_data import dialogues, user_emotions, special_responses, head_pat_responses
from task_data import TaskManager
from settings_manager import SettingsManager
from tray_icon_pyqt import TrayIconManager

# 导入增强对话模块
from dialogue import EnhancedDialogueEngine, IntentClassifier

# 从 api 文件夹导入
from api.api_config import APIConfig
from api.api_client import APIClient
from api.api_settings_ui import APISettingsUI

# 导入天气模块
from weather import WeatherWidget

# 常量定义
ONE_HOUR_MS = 3600000
DAILY_CHECK_MS = 60000
PAT_DETECTION_MS = 100
BASE_DIALOG_TIME = 1.5
TIME_PER_CHAR = 0.2
EMOTION_RESET_TIME = 60000

# 摸摸头系统常量
PAT_COOLDOWN_SECONDS = 10           # 冷却时间（秒）
PAT_MAX_PER_DAY = 15                # 每天最大摸头次数
PAT_AFFECTION_GAIN = 2              # 每次摸头增加的好感度
PAT_AFFECTION_GAIN_HIGH = 3         # 高好感度时的额外加成
PAT_AFFECTION_BONUS_THRESHOLD = 300  # 高好感度阈值
PAT_ACHIEVEMENTS = {                # 成就系统
    "first_pat": {"name": "初次见面", "desc": "第一次摸摸头", "required": 1, "unlocked": False},
    "daily_master": {"name": "日常关怀", "desc": "单日摸头10次", "required": 10, "unlocked": False},
    "pat_lover": {"name": "摸头狂魔", "desc": "累计摸头50次", "required": 50, "unlocked": False},
    "pat_addict": {"name": "摸头成瘾", "desc": "累计摸头100次", "required": 100, "unlocked": False},
    "pat_legend": {"name": "摸头传说", "desc": "累计摸头500次", "required": 500, "unlocked": False},
    "perfect_day": {"name": "完美一天", "desc": "单日摸头20次", "required": 20, "unlocked": False},
}

# 情绪枚举
class Emotion:
    NORMAL = "normal"
    HAPPY = "happy"
    SAD = "sad"
    CONFUSED = "confused"
    ANGRY = "angry"
    COMFORTABLE = "comfortable"


# 摸摸头特效类
class PatEffect(QWidget):
    def __init__(self, parent, pos):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setGeometry(pos.x() - 30, pos.y() - 50, 60, 60)
        
        self.label = QLabel(self)
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label.setStyleSheet("font-size: 24px; background: transparent;")
        
        effects = ["✨", "💕", "🌸", "⭐", "💖", "🌺", "🫧", "❤️"]
        self.label.setText(random.choice(effects))
        
        layout = QVBoxLayout()
        layout.addWidget(self.label)
        self.setLayout(layout)
        
        self.show()
        
        self.opacity = 1.0
        self.animation_timer = QTimer()
        self.animation_timer.timeout.connect(self.fade_out)
        self.animation_timer.start(50)
    
    def fade_out(self):
        self.opacity -= 0.1
        if self.opacity <= 0:
            self.animation_timer.stop()
            self.close()
        else:
            self.setWindowOpacity(self.opacity)


# 任务窗口类
class TaskWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowCloseButtonHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.setStyleSheet("background-color: rgba(255, 240, 245, 0.95); border-radius: 10px; border: 2px solid #FFB6C1;")
        self.setWindowTitle("每日任务")
        self.setFixedSize(400, 520)
        
        # 创建内容容器
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setSpacing(10)
        self.content_layout.setContentsMargins(15, 15, 15, 15)
        
        # 创建滚动区域
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("background-color: transparent; border: none;")
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setWidget(self.content_widget)
        
        # 主布局
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.addWidget(self.scroll_area)
        
        # 关闭按钮
        self.close_btn = QPushButton("关 闭")
        self.close_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF69B4;
                color: white;
                border-radius: 8px;
                padding: 10px;
                font-size: 14px;
                font-weight: bold;
                margin: 10px;
            }
            QPushButton:hover {
                background-color: #FF1493;
            }
        """)
        self.close_btn.clicked.connect(self.hide)
        self.main_layout.addWidget(self.close_btn)
    
    def closeEvent(self, event):
        event.ignore()
        self.hide()
    
    def update_content(self, tasks, completed_tasks, affection, pat_stats=None):
        """更新任务内容（清除旧内容，添加新内容）"""
        # 清除原有内容
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        
        # 标题
        title = QLabel("📋 今日任务")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #FF1493; font-size: 18px; font-weight: bold; padding: 5px;")
        self.content_layout.addWidget(title)
        
        # 任务列表容器
        tasks_container = QWidget()
        tasks_layout = QVBoxLayout(tasks_container)
        tasks_layout.setSpacing(12)
        tasks_layout.setContentsMargins(5, 5, 5, 5)
        
        if tasks:
            for task in tasks:
                task_card = QFrame()
                task_card.setFrameShape(QFrame.Shape.Box)
                task_card.setStyleSheet("""
                    QFrame {
                        background-color: white;
                        border-radius: 8px;
                        border: 1px solid #FFB6C1;
                    }
                """)
                card_layout = QVBoxLayout(task_card)
                card_layout.setSpacing(8)
                card_layout.setContentsMargins(12, 10, 12, 10)
                
                task_name = QLabel(f"🎯 {task['name']}")
                task_name.setStyleSheet("color: #333; font-size: 14px; font-weight: bold;")
                card_layout.addWidget(task_name)
                
                task_desc = QLabel(f"📝 {task['description']}")
                task_desc.setStyleSheet("color: #666; font-size: 12px;")
                task_desc.setWordWrap(True)
                card_layout.addWidget(task_desc)
                
                if self.parent:
                    progress = self.parent.task_manager.get_task_progress(task['id'])
                    current = progress.get('current', 0)
                    total = progress.get('total', 1)
                    
                    progress_text = QLabel(f"📊 进度: {current}/{total}")
                    progress_text.setStyleSheet("color: #FF69B4; font-size: 12px; font-weight: bold;")
                    card_layout.addWidget(progress_text)
                
                reward_text = QLabel(f"💝 奖励: +{task['reward']} 好感度")
                reward_text.setStyleSheet("color: #FFA500; font-size: 11px;")
                card_layout.addWidget(reward_text)
                
                tasks_layout.addWidget(task_card)
        else:
            no_tasks = QLabel("🎉 恭喜！今日任务已全部完成！ 🎉")
            no_tasks.setAlignment(Qt.AlignmentFlag.AlignCenter)
            no_tasks.setStyleSheet("color: #9370DB; font-size: 14px; padding: 30px;")
            tasks_layout.addWidget(no_tasks)
        
        tasks_layout.addStretch()
        self.content_layout.addWidget(tasks_container)
        
        # 统计信息栏
        stats_widget = QWidget()
        stats_widget.setStyleSheet("background-color: rgba(255, 182, 193, 0.3); border-radius: 8px;")
        stats_layout = QHBoxLayout(stats_widget)
        stats_layout.setContentsMargins(10, 8, 10, 8)
        
        completed_label = QLabel(f"✅ 已完成: {len(completed_tasks)} / 3")
        completed_label.setStyleSheet("color: #FF69B4; font-size: 13px; font-weight: bold;")
        stats_layout.addWidget(completed_label)
        
        affection_label = QLabel(f"💕 好感度: {affection}")
        affection_label.setStyleSheet("color: #FF69B4; font-size: 13px; font-weight: bold;")
        stats_layout.addWidget(affection_label)
        
        self.content_layout.addWidget(stats_widget)
        
        # 摸摸头统计显示
        if pat_stats:
            pat_widget = QWidget()
            pat_widget.setStyleSheet("background-color: rgba(152, 251, 152, 0.3); border-radius: 8px;")
            pat_layout = QHBoxLayout(pat_widget)
            pat_layout.setContentsMargins(10, 8, 10, 8)
            
            pat_today_label = QLabel(f"🫳 今日摸摸: {pat_stats.get('today_count', 0)}/{PAT_MAX_PER_DAY}")
            pat_today_label.setStyleSheet("color: #FF69B4; font-size: 12px; font-weight: bold;")
            pat_layout.addWidget(pat_today_label)
            
            pat_total_label = QLabel(f"🏆 累计摸摸: {pat_stats.get('total_count', 0)}")
            pat_total_label.setStyleSheet("color: #FF69B4; font-size: 12px; font-weight: bold;")
            pat_layout.addWidget(pat_total_label)
            
            self.content_layout.addWidget(pat_widget)
        
        # 添加弹性空间
        self.content_layout.addStretch()


# 聊天窗口类
class ChatWindow(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowCloseButtonHint)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        self.setStyleSheet("background-color: rgba(255, 240, 245, 0.95); border-radius: 10px; border: 2px solid #FFB6C1;")
        self.setWindowTitle("与晴小姐聊天")
        self.setFixedSize(420, 550)
        
        self.chat_history = None
        self.chat_input = None
        self.mode_indicator = None
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        self.mode_indicator = QLabel()
        self.mode_indicator.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.mode_indicator.setStyleSheet("color: #FF69B4; font-size: 12px; padding: 5px;")
        layout.addWidget(self.mode_indicator)
        
        self.chat_history = QTextEdit()
        self.chat_history.setReadOnly(True)
        self.chat_history.setStyleSheet("background-color: white; border-radius: 5px;")
        layout.addWidget(self.chat_history)
        
        input_layout = QHBoxLayout()
        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("输入消息...")
        self.chat_input.returnPressed.connect(self.parent.send_message if self.parent else None)
        input_layout.addWidget(self.chat_input)
        
        send_btn = QPushButton("发送")
        send_btn.setStyleSheet("background-color: #FF69B4; color: white;")
        send_btn.clicked.connect(self.parent.send_message if self.parent else None)
        input_layout.addWidget(send_btn)
        
        layout.addLayout(input_layout)
        
        self.setLayout(layout)
        self.update_mode("offline")
    
    def add_message(self, sender, message, mode=""):
        time_str = datetime.datetime.now().strftime("%H:%M:%S")
        mode_tag = "🌐" if mode == "online" else "💾"
        self.chat_history.append(f"<b>{sender} ({time_str}){mode_tag}:</b> {message}")
        self.chat_history.verticalScrollBar().setValue(self.chat_history.verticalScrollBar().maximum())
    
    def update_mode(self, mode):
        self.mode_indicator.setText(f"💬 当前模式: {'🌐 在线模式' if mode == 'online' else '💾 离线模式'}")
        self.setWindowTitle(f"与晴小姐聊天 - {'在线模式' if mode == 'online' else '离线模式'}")
    
    def closeEvent(self, event):
        event.ignore()
        self.hide()


# 晴小姐桌面宠物主程序
class HarukoPet(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("晴小姐")
        
        # 加载配置（使用新的设置管理器）
        self.settings_manager = SettingsManager()
        self.config = self.settings_manager.settings
        
        # 初始化API相关
        self.api_config = APIConfig()
        self.api_client = APIClient(self.api_config, {
            "special_responses": special_responses,
            "user_emotions": user_emotions,
            "affection": dialogues.get("affection", {}),
            "normal": dialogues.get("normal", []),
            "happy": dialogues.get("happy", []),
            "sad": dialogues.get("sad", []),
            "angry": dialogues.get("angry", []),
            "confused": dialogues.get("confused", [])
        })
        
        # 初始化增强对话引擎
        self.enhanced_dialogue = EnhancedDialogueEngine(
        dialogues,
        config={
            "enhanced_dialogue": self.config.get("enhanced_dialogue", True),
            "use_jieba": self.config.get("use_jieba_intent", False)  # 添加这一行
        }
    )
        
        # 初始化意图分类器（备用）
        self.intent_classifier = IntentClassifier()
        if self.config.get("use_jieba_intent", False):
            try:
                self.intent_classifier.enable()
            except Exception as e:
                print(f"启用jieba失败: {e}")
        
        # 基本状态
        self.emotion = Emotion.NORMAL
        self.affection = self.config.get("affection", 50)
        self.affection_max = 520  # 好感度上限
        self.last_interaction_time = datetime.datetime.now()
        self.today_date = datetime.date.today()
        self.chat_start_time = None
        self.chat_mode = self.config.get("chat_mode", "offline")
        
        # 恢复首次互动状态（修复重复触发问题）
        saved_date_str = self.config.get("last_interaction_date", "")
        saved_first_done = self.config.get("first_interaction_done", False)

        self.settings_manager.record_first_launch()
        self.settings_manager.check_consecutive_days()

        
        if saved_date_str:
            try:
                saved_date = datetime.datetime.strptime(saved_date_str, "%Y-%m-%d").date()
                if saved_date == self.today_date:
                    # 同一天，恢复标志
                    self.today_first_interaction = saved_first_done
                else:
                    # 不同天，重置标志
                    self.today_first_interaction = False
            except:
                self.today_first_interaction = False
        else:
            self.today_first_interaction = False
        
        print(f"[初始化] 今日日期: {self.today_date}, 首次互动已触发: {self.today_first_interaction}")
        
        # 摸摸头系统变量
        self.last_pat_time = datetime.datetime.now() - datetime.timedelta(seconds=PAT_COOLDOWN_SECONDS)
        self.pat_today_count = self.config.get("pat_today_count", 0)
        self.pat_total_count = self.config.get("pat_total_count", 0)
        self.pat_achievements = self.config.get("pat_achievements", {key: False for key in PAT_ACHIEVEMENTS})
        self.last_pat_date = self.config.get("last_pat_date", str(datetime.date.today()))
        self.pat_reset_timer = None
        
        # 窗口引用
        self.chat_window = None
        self.tasks_window = None
        
        # 图片缓存
        self.image_cache = {}
        # 动画缓存（GIF）
        self.movie_cache = {}
        self.current_movie = None  # 当前播放的动画
        # 气泡定时器
        self.dialog_timer = None
        
        # 摸头检测变量
        self.head_area = None  # 初始为None，稍后动态计算
        self.mouse_movements = []
        self.pat_detection_timer = QTimer()
        self.pat_detection_timer.timeout.connect(self.check_head_pat)
        
        # 情绪重置计时器
        self.emotion_reset_timer = QTimer()
        self.emotion_reset_timer.setSingleShot(True)
        self.emotion_reset_timer.timeout.connect(self.reset_to_normal)
        
        # 好感度减少计时器
        self.affection_timer = QTimer()
        self.affection_timer.timeout.connect(self.decrease_affection)
        self.affection_timer.start(ONE_HOUR_MS)
        
        # 每日检查计时器
        self.daily_check_timer = QTimer()
        self.daily_check_timer.timeout.connect(self.check_daily_reset)
        self.daily_check_timer.start(DAILY_CHECK_MS)
        
        # 日常问候定时器
        self.greeting_timer = QTimer()
        self.greeting_timer.timeout.connect(self.show_random_greeting)
        self.greeting_timer.start(120000)
        
        self.init_ui()
        
        self.task_manager = TaskManager()
        
        self.show_welcome_message()
        self.pat_detection_timer.start(PAT_DETECTION_MS)
        self.check_pat_daily_reset()
        
        position = self.config.get("position", [100, 100])
        self.move(position[0], position[1])
        
        size = self.config.get("size", 200)
        self.resize(size, size)
        
        self.setWindowOpacity(self.config.get("opacity", 0.9))
        
        # 初始化托盘图标
        self.tray_manager = TrayIconManager(self)
        self.tray_manager.quit_app_signal.connect(self.exit_app)
        
        # 初始化天气小部件
        self.weather_widget = WeatherWidget(self)
        
        # 设置天气定时检查（每小时检查一次是否需要播报）
        self.weather_timer = QTimer()
        self.weather_timer.timeout.connect(self.weather_widget.check_weather_periodically)
        self.weather_timer.start(3600000)  # 每小时检查一次
        # 初始化本地AI（如果启用）
        self.local_ai = None
        if self.settings_manager.is_local_ai_enabled():
            self._init_local_ai()
        # 应用启动设置
        if self.config.get("start_minimized", False):
            self.hide()
            if self.config.get("show_notifications", True):
                self.tray_manager.show_notification("晴小姐", "我藏在托盘啦~想我了就点我哦❤️")

    def _init_local_ai(self):
        """初始化本地AI"""
        try:
            from local_ai import LocalAIModel
            
            model_path = self.settings_manager.get_local_ai_model_path()
            if not model_path:
                model_path = None
            
            self.local_ai = LocalAIModel(model_path)
            
            if not self.local_ai.is_available:
                print("[本地AI] 模型不可用，将使用规则引擎")
                self.settings_manager.set_local_ai_enabled(False)
        except ImportError:
            print("[本地AI] llama-cpp-python 未安装")
            self.settings_manager.set_local_ai_enabled(False)
        except Exception as e:
            print(f"[本地AI] 初始化失败: {e}")
            self.settings_manager.set_local_ai_enabled(False)
    
    def load_config(self):
        """加载配置文件（已废弃，使用settings_manager）"""
        return self.config
    
    def save_config(self):
        """保存配置"""
        self.config["position"] = [self.x(), self.y()]
        self.config["size"] = self.width()
        self.config["opacity"] = self.windowOpacity()
        self.config["affection"] = self.affection
        self.config["chat_mode"] = self.chat_mode
        self.config["pat_today_count"] = self.pat_today_count
        self.config["pat_total_count"] = self.pat_total_count
        self.config["pat_achievements"] = self.pat_achievements
        self.config["last_pat_date"] = str(self.last_pat_date)
        # 保存首次互动相关
        self.config["last_interaction_date"] = str(self.today_date)
        self.config["first_interaction_done"] = self.today_first_interaction
        
        self.settings_manager.save_settings()
    
    # ==================== 摸摸头系统 ====================
    
    def check_pat_daily_reset(self):
        """检查摸摸头每日重置"""
        current_date = datetime.date.today()
        if str(current_date) != self.last_pat_date:
            self.pat_today_count = 0
            self.last_pat_date = current_date
            for key in PAT_ACHIEVEMENTS:
                if "daily" in PAT_ACHIEVEMENTS[key]["name"] or PAT_ACHIEVEMENTS[key]["name"] in ["日常关怀", "完美一天"]:
                    self.pat_achievements[key] = False
            self.save_config()
    
    def check_achievements(self):
        """检查成就"""
        unlocked_achievements = []
        
        for key, achievement in PAT_ACHIEVEMENTS.items():
            if not self.pat_achievements.get(key, False):
                if self.pat_total_count >= achievement["required"]:
                    self.pat_achievements[key] = True
                    unlocked_achievements.append(achievement["name"])
                elif key == "daily_master" and self.pat_today_count >= achievement["required"]:
                    self.pat_achievements[key] = True
                    unlocked_achievements.append(achievement["name"])
                elif key == "perfect_day" and self.pat_today_count >= achievement["required"]:
                    self.pat_achievements[key] = True
                    unlocked_achievements.append(achievement["name"])
        
        for achievement_name in unlocked_achievements:
            self.show_dialog(f"🏆 解锁成就：{achievement_name}！🏆", 5000)
            self.increase_affection(5, f"解锁成就:{achievement_name}")
        
        if unlocked_achievements:
            self.save_config()
    
    def get_pat_stats(self):
        """获取摸摸头统计信息"""
        return {
            "today_count": self.pat_today_count,
            "total_count": self.pat_total_count,
            "max_per_day": PAT_MAX_PER_DAY,
            "remaining_today": max(0, PAT_MAX_PER_DAY - self.pat_today_count),
            "cooldown_remaining": max(0, PAT_COOLDOWN_SECONDS - (datetime.datetime.now() - self.last_pat_time).total_seconds())
        }
    
    def get_special_pat_response(self):
        """根据好感度和摸头次数返回特殊对话"""
        if self.pat_total_count >= 500:
            return random.choice(["主人...你已经摸了晴500次了...晴好幸福...", "500次...晴感觉要融化在主人的温柔里了..."])
        elif self.pat_total_count >= 100:
            return random.choice(["主人摸了晴100次了！晴是最幸福的！", "100次摸摸头...晴永远都不会忘记的~"])
        elif self.pat_total_count >= 50:
            return random.choice(["50次了！主人对晴真好~", "主人已经摸了晴50次了，晴好开心！"])
        
        if self.affection >= PAT_AFFECTION_BONUS_THRESHOLD:
            return random.choice(["主人对晴真好...晴越来越喜欢主人了...", "主人的抚摸让晴心跳加速...", "晴感觉和主人更亲密了~"])
        
        if self.pat_today_count == 1:
            return random.choice(["主人今天第一次摸晴的头呢...好开心~", "今天的第一次摸摸头...晴会珍惜的~"])
        
        return None
    def resizeEvent(self, event):
        """窗口大小改变事件"""
        super().resizeEvent(event)
        # 更新摸摸头检测区域
        self.update_head_area()
        # 更新当前 GIF 的缩放（如果正在播放动画）
        if self.current_movie:
            self.current_movie.setScaledSize(QSize(self.width(), self.height()))
    def trigger_head_pat(self):
        """触发摸头效果"""
        current_time = datetime.datetime.now()
        
        # 冷却时间检查
        time_since_last = (current_time - self.last_pat_time).total_seconds()
        if time_since_last < PAT_COOLDOWN_SECONDS:
            remaining = int(PAT_COOLDOWN_SECONDS - time_since_last)
            self.show_dialog(f"主人...摸得太频繁了...等{remaining}秒再摸晴吧...", 2000)
            return False
        
        # 每日上限检查
        if self.pat_today_count >= PAT_MAX_PER_DAY:
            self.show_dialog("主人今天已经摸了很多次了...晴的头有点晕...明天再摸吧~", 3000)
            return False
        
        # 更新统计
        self.last_pat_time = current_time
        self.pat_today_count += 1
        self.pat_total_count += 1
        
        # 计算好感度增加
        affection_gain = PAT_AFFECTION_GAIN_HIGH if self.affection >= PAT_AFFECTION_BONUS_THRESHOLD else PAT_AFFECTION_GAIN
        
        # 设置表情和对话
        self.set_emotion(Emotion.COMFORTABLE)
        
        # 3秒后恢复平静表情（修复版）
        if hasattr(self, 'pat_reset_timer') and self.pat_reset_timer is not None:
            self.pat_reset_timer.stop()
        
        from PyQt6.QtCore import QTimer
        self.pat_reset_timer = QTimer()
        self.pat_reset_timer.setSingleShot(True)
        self.pat_reset_timer.timeout.connect(self.reset_to_normal)
        self.pat_reset_timer.start(3000)  # 3秒后恢复
        
        special_response = self.get_special_pat_response()
        if special_response:
            response_text = special_response
        else:
            response_text = random.choice(head_pat_responses)
        
        if self.pat_today_count % 5 == 0:
            response_text += f" (今天第{self.pat_today_count}次了哦~)"
        
        self.show_dialog(response_text)
        
        # 特效
        effect = PatEffect(self, self.mapToGlobal(self.rect().center()))
        
        # 增加好感度（带原因）
        self.increase_affection(affection_gain, "摸摸头")
        
        # 添加互动记录
        self.settings_manager.add_interaction_record("pat")
        
        # 更新任务
        rewards = self.task_manager.update_task_progress("pat")
        for reward in rewards:
            self.show_dialog(reward["message"])
            self.settings_manager.record_task_completed(reward["reward"])
        
        # 检查成就
        self.check_achievements()
        
        # 保存数据
        self.save_config()
        
        # 高好感度额外奖励
        if self.affection >= PAT_AFFECTION_BONUS_THRESHOLD and random.random() < 0.3:
            extra_gain = random.randint(1, 3)
            self.increase_affection(extra_gain, "高好感度额外奖励")
            self.show_dialog(f"因为主人很温柔，晴额外给了+{extra_gain}好感度！", 2000)
        
        # 更新每日日记
        self.settings_manager.update_daily_journal("pats", 1)
        return True
    def check_head_pat(self):
        """检查摸头 - 简化版"""
        if len(self.mouse_movements) < 5:
            return
        
        # 检查是否在头部区域
        head_area = QRect(40, 20, 120, 80)  # 调整区域
        points_in_head = [pos for pos in self.mouse_movements if head_area.contains(pos)]
        
        # 如果超过60%的点在头部区域，且移动范围够大
        if len(points_in_head) >= 3:
            # 计算移动范围
            xs = [p.x() for p in self.mouse_movements]
            ys = [p.y() for p in self.mouse_movements]
            x_range = max(xs) - min(xs)
            y_range = max(ys) - min(ys)
            
            # 来回移动（X轴方向变化明显，Y轴变化不大）
            if x_range > 30 and y_range < 40:
                self.trigger_head_pat()
                self.mouse_movements.clear()
                return
        
        # 每0.1秒清空一次，避免累积
        if len(self.mouse_movements) > 15:
            self.mouse_movements.clear()
    def paintEvent(self, event):
        super().paintEvent(event)
        if self.head_area:  # 添加判断
            painter = QPainter(self)
            painter.setBrush(QBrush(QColor(255, 192, 203, 50)))
            painter.setPen(QPen(QColor(255, 105, 180), 2))
            painter.drawRect(self.head_area)
            painter.end()
    def get_direction(self, pos1, pos2):
        """获取移动方向"""
        dx = abs(pos2.x() - pos1.x())
        dy = abs(pos2.y() - pos1.y())
        if dx < 5 and dy < 5:
            return "none"
        return "horizontal" if dx > dy else "vertical"
    
    # ==================== 图片加载 ====================
    
    def get_image_path(self, emotion):
        """获取表情图片路径（静态图片）"""
        image_files = {
            Emotion.NORMAL: "normal.png",
            Emotion.HAPPY: "happy.png",
            Emotion.SAD: "sad.png",
            Emotion.CONFUSED: "confused.png",
            Emotion.ANGRY: "angry.png",
            Emotion.COMFORTABLE: "comfortable.png"
        }
        images_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
        return os.path.join(images_dir, image_files.get(emotion, "normal.png"))
    
    def get_gif_path(self, emotion):
        """获取 GIF 动画路径"""
        gif_files = {
            Emotion.NORMAL: "normal.gif",
            Emotion.HAPPY: "happy.gif",
            Emotion.SAD: "sad.gif",
            Emotion.CONFUSED: "confused.gif",
            Emotion.ANGRY: "angry.gif",
            Emotion.COMFORTABLE: "comfortable.gif"
        }
        images_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")
        return os.path.join(images_dir, gif_files.get(emotion, "normal.gif"))

    def load_emotion_image(self, emotion):
        """加载情绪图片（优先使用 GIF，回退到 PNG）"""
        # 先尝试加载 GIF
        gif_path = self.get_gif_path(emotion)
        if os.path.exists(gif_path):
            if emotion in self.movie_cache:
                movie = self.movie_cache[emotion]
            else:
                movie = QMovie(gif_path)
                self.movie_cache[emotion] = movie
            
            # 每次都重新设置缩放（确保尺寸正确）
            movie.setScaledSize(QSize(self.width(), self.height()))
            return movie
        
        # 回退到静态图片
        if emotion in self.image_cache:
            return self.image_cache[emotion]
        
        image_path = self.get_image_path(emotion)
        if os.path.exists(image_path):
            pixmap = QPixmap(image_path)
            if not pixmap.isNull():
                self.image_cache[emotion] = pixmap
                return pixmap
        
        return None
    def update_emotion_image(self):
        """更新晴小姐的表情（支持 GIF 动画）"""
        # 停止当前动画
        if self.current_movie:
            self.current_movie.stop()
        
        # 加载表情
        content = self.load_emotion_image(self.emotion)
        
        if content is None:
            self.haruko_label.setText("晴小姐")
            self.haruko_label.setStyleSheet("font-size: 16px; color: pink; background-color: rgba(255,255,255,0.8); border-radius: 10px; padding: 10px;")
            return
        
        # 判断是 GIF 还是静态图片
        if isinstance(content, QMovie):
            # 是 GIF 动画
            self.haruko_label.setMovie(content)
            self.current_movie = content
            content.start()
            # 设置 label 的内容对齐方式
            self.haruko_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.haruko_label.setScaledContents(True)
            self.haruko_label.setStyleSheet("background-color: transparent;")
        else:
            # 是静态图片
            scaled_pixmap = content.scaled(self.width(), self.height(), 
                                        Qt.AspectRatioMode.KeepAspectRatio, 
                                        Qt.TransformationMode.SmoothTransformation)
            self.haruko_label.setPixmap(scaled_pixmap)
            self.current_movie = None
            self.haruko_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.haruko_label.setStyleSheet("background-color: transparent;")
    def update_head_area(self):
        """更新摸摸头检测区域（根据当前窗口大小）"""
        width = self.width()
        height = self.height()
        
        # 头部区域：上半部分，宽度占70%，高度占40%
        # 可根据实际GIF角色位置微调这些百分比
        x = int(width * 0.15)      # X: 左边距15%
        y = int(height * 0.05)     # Y: 顶部5%
        w = int(width * 0.7)       # 宽度: 70%
        h = int(height * 0.35)     # 高度: 35%
        
        self.head_area = QRect(x, y, w, h)
        
        # 调试输出（可选，确认区域是否正确）
        print(f"[摸摸头] 窗口大小: {width}x{height}")
        print(f"[摸摸头] 头部区域: x={x}, y={y}, w={w}, h={h}")
    # ==================== UI初始化 ====================
    
    def init_ui(self):
        """初始化UI"""
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        
        self.haruko_label = QLabel()
        self.haruko_label.setFixedSize(200, 200)
        self.haruko_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.haruko_label.setStyleSheet("background-color: transparent;")
        main_layout.addWidget(self.haruko_label)
        
        # 对话气泡
        self.dialog_bubble = QWidget()
        self.dialog_bubble.setStyleSheet("""
            background-color: rgba(255, 255, 255, 0.95);
            border-radius: 15px;
            padding: 12px;
            border: 2px solid #FFB6C1;
        """)
        bubble_layout = QVBoxLayout()
        bubble_layout.setContentsMargins(10, 8, 10, 8)
        
        self.dialog_text = QLabel()
        self.dialog_text.setWordWrap(True)
        self.dialog_text.setStyleSheet("color: #333; font-size: 14px;")
        self.dialog_text.setMaximumWidth(250)
        bubble_layout.addWidget(self.dialog_text)
        
        self.dialog_bubble.setLayout(bubble_layout)
        self.dialog_bubble.hide()
        main_layout.addWidget(self.dialog_bubble)
        
        self.setLayout(main_layout)
        
        self.update_emotion_image()
        
        self.create_control_panel()
        self.create_context_menu()
        self.show()
    def on_weather_clicked(self):
        """天气按钮点击处理"""
        print("天气按钮被点击")
        # 直接调用异步方法，不会阻塞界面
        self.weather_widget.show_weather_command()

    def on_topmost_changed(self, state):
        """置顶开关改变"""
        enabled = state == Qt.CheckState.Checked.value
        
        if enabled:
            self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        else:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowStaysOnTopHint)
        
        # 需要重新显示窗口才能生效
        self.show()
        
        # 同步右键菜单的状态
        if hasattr(self, 'menu'):
            for action in self.menu.actions():
                if action.text() == "窗口置顶":
                    action.setChecked(enabled)
                    break
    def create_control_panel(self):
        """创建控制面板（可滚动）"""
        self.control_panel = QWidget()
        self.control_panel.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.control_panel.setStyleSheet("""
            background-color: rgba(255, 240, 245, 0.95);
            border-radius: 10px;
            border: 2px solid #FFB6C1;
        """)
        self.control_panel.setFixedSize(550, 650)
        
        # 添加拖动功能
        self.control_panel.drag_position = None
        
        # 主布局
        main_layout = QVBoxLayout(self.control_panel)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # ========== 标题栏（可拖动） ==========
        title_bar = QWidget()
        title_bar.setStyleSheet("background-color: rgba(255, 182, 193, 0.5); border-radius: 8px; margin: 5px;")
        title_bar_layout = QHBoxLayout(title_bar)
        title_bar_layout.setContentsMargins(10, 8, 10, 8)
        
        title = QLabel("晴小姐控制面板")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #FF1493; font-size: 16px; font-weight: bold; background: transparent;")
        title_bar_layout.addWidget(title)
        
        close_panel_btn = QPushButton("✕")
        close_panel_btn.setFixedSize(25, 25)
        close_panel_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF69B4;
                color: white;
                border-radius: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #FF1493;
            }
        """)
        close_panel_btn.clicked.connect(self.hide_control_panel)
        title_bar_layout.addWidget(close_panel_btn)
        
        main_layout.addWidget(title_bar)
        
        # 让标题栏可拖动
        title_bar.mousePressEvent = self.control_panel_mouse_press
        title_bar.mouseMoveEvent = self.control_panel_mouse_move
        title_bar.mouseReleaseEvent = self.control_panel_mouse_release
        
        # ========== 滚动区域 ==========
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                background-color: #FFB6C1;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background-color: #FF69B4;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #FF1493;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)
        
        # 滚动内容
        scroll_content = QWidget()
        scroll_content.setStyleSheet("background: transparent;")
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(12)
        scroll_layout.setContentsMargins(15, 10, 15, 15)
        
        # ========== 1. 外观设置 ==========
        size_group = QWidget()
        size_group.setStyleSheet("background-color: rgba(255, 255, 255, 0.5); border-radius: 8px; padding: 8px;")
        size_layout = QVBoxLayout(size_group)
        
        size_label = QLabel("🎨 外观设置")
        size_label.setStyleSheet("color: #FF69B4; font-weight: bold; font-size: 13px;")
        size_layout.addWidget(size_label)
        
        # 大小调节
        size_slider_layout = QHBoxLayout()
        size_slider_label = QLabel(" 大小")
        size_slider_label.setFixedWidth(60)
        self.size_slider = QSlider(Qt.Orientation.Horizontal)
        self.size_slider.setRange(120, 500)
        self.size_slider.setValue(self.width())
        self.size_slider.valueChanged.connect(self.resize_pet)
        self.size_value_label = QLabel(f"{self.width()}px")
        self.size_value_label.setFixedWidth(45)
        size_slider_layout.addWidget(size_slider_label)
        size_slider_layout.addWidget(self.size_slider)
        size_slider_layout.addWidget(self.size_value_label)
        size_layout.addLayout(size_slider_layout)
        
        # 透明度调节
        opacity_slider_layout = QHBoxLayout()
        opacity_label = QLabel("透明度")
        opacity_label.setFixedWidth(60)
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(20, 100)
        self.opacity_slider.setValue(int(self.windowOpacity() * 100))
        self.opacity_slider.valueChanged.connect(self.set_opacity)
        self.opacity_value_label = QLabel(f"{int(self.windowOpacity() * 100)}%")
        self.opacity_value_label.setFixedWidth(45)
        opacity_slider_layout.addWidget(opacity_label)
        opacity_slider_layout.addWidget(self.opacity_slider)
        opacity_slider_layout.addWidget(self.opacity_value_label)
        size_layout.addLayout(opacity_slider_layout)
        
        scroll_layout.addWidget(size_group)
        
        # ========== 2. 好感度显示 ==========
        affection_group = QWidget()
        affection_group.setStyleSheet("background-color: rgba(255, 200, 220, 0.3); border-radius: 8px; padding: 8px;")
        affection_layout = QVBoxLayout(affection_group)
        
        affection_title = QLabel("💕 好感度")
        affection_title.setStyleSheet("color: #FF69B4; font-weight: bold; font-size: 13px;")
        affection_layout.addWidget(affection_title)
        
        self.affection_display = QLabel(f"{self.affection}")
        self.affection_display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.affection_display.setStyleSheet("color: #FF1493; font-size: 28px; font-weight: bold;")
        affection_layout.addWidget(self.affection_display)
        
        # 好感度进度条
        self.affection_progress = QSlider(Qt.Orientation.Horizontal)
        self.affection_progress.setRange(0, 520)
        self.affection_progress.setValue(self.affection)
        self.affection_progress.setEnabled(False)
        self.affection_progress.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 8px;
                background: #FFB6C1;
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #FF69B4;
                width: 14px;
                height: 14px;
                margin: -3px 0;
                border-radius: 7px;
            }
            QSlider::sub-page:horizontal {
                background: #FF1493;
                border-radius: 4px;
            }
        """)
        affection_layout.addWidget(self.affection_progress)
        
        scroll_layout.addWidget(affection_group)
        
        # ========== 3. 摸摸头统计 ==========
        pat_group = QWidget()
        pat_group.setStyleSheet("background-color: rgba(152, 251, 152, 0.3); border-radius: 8px; padding: 8px;")
        pat_layout = QVBoxLayout(pat_group)
        
        pat_title = QLabel("🫳 摸摸头统计")
        pat_title.setStyleSheet("color: #FF69B4; font-weight: bold; font-size: 13px;")
        pat_layout.addWidget(pat_title)
        
        pat_stats = self.get_pat_stats()
        self.pat_today_label = QLabel(f"今日摸摸: {pat_stats['today_count']}/{PAT_MAX_PER_DAY}")
        self.pat_today_label.setStyleSheet("color: #FF69B4; font-size: 12px;")
        pat_layout.addWidget(self.pat_today_label)
        
        self.pat_total_label = QLabel(f"累计摸摸: {pat_stats['total_count']}")
        self.pat_total_label.setStyleSheet("color: #FF69B4; font-size: 12px;")
        pat_layout.addWidget(self.pat_total_label)
        
        self.pat_cooldown_label = QLabel("")
        self.pat_cooldown_label.setStyleSheet("color: #999; font-size: 10px;")
        pat_layout.addWidget(self.pat_cooldown_label)
        
        scroll_layout.addWidget(pat_group)
        
        # ========== 4. 托盘设置 ==========
        tray_group = QWidget()
        tray_group.setStyleSheet("background-color: rgba(200, 200, 255, 0.2); border-radius: 8px; padding: 8px;")
        tray_layout = QVBoxLayout(tray_group)
        
        tray_title = QLabel("🔧 托盘设置")
        tray_title.setStyleSheet("color: #9370DB; font-weight: bold; font-size: 13px;")
        tray_layout.addWidget(tray_title)
        
        self.auto_start_checkbox = QCheckBox("开机自启动")
        self.auto_start_checkbox.setChecked(self.config.get("auto_start", False))
        self.auto_start_checkbox.stateChanged.connect(self.on_auto_start_changed)
        tray_layout.addWidget(self.auto_start_checkbox)
        
        self.start_minimized_checkbox = QCheckBox("启动时最小化到托盘")
        self.start_minimized_checkbox.setChecked(self.config.get("start_minimized", False))
        self.start_minimized_checkbox.stateChanged.connect(self.on_start_minimized_changed)
        tray_layout.addWidget(self.start_minimized_checkbox)
        
        self.close_to_tray_checkbox = QCheckBox("关闭窗口时最小化到托盘")
        self.close_to_tray_checkbox.setChecked(self.config.get("close_to_tray", True))
        self.close_to_tray_checkbox.stateChanged.connect(self.on_close_to_tray_changed)
        tray_layout.addWidget(self.close_to_tray_checkbox)
        
        self.show_notifications_checkbox = QCheckBox("显示系统通知")
        self.show_notifications_checkbox.setChecked(self.config.get("show_notifications", True))
        self.show_notifications_checkbox.stateChanged.connect(self.on_notifications_changed)
        tray_layout.addWidget(self.show_notifications_checkbox)
        
        scroll_layout.addWidget(tray_group)

        # 窗口设置分组
        window_group = QWidget()
        window_group.setStyleSheet("background-color: rgba(200, 180, 220, 0.2); border-radius: 8px; padding: 8px;")
        window_layout = QVBoxLayout(window_group)

        window_title = QLabel("🪟 窗口设置")
        window_title.setStyleSheet("color: #9370DB; font-weight: bold; font-size: 13px;")
        window_layout.addWidget(window_title)

        # 置顶开关
        self.topmost_checkbox = QCheckBox("窗口置顶")
        self.topmost_checkbox.setChecked(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
        self.topmost_checkbox.stateChanged.connect(self.on_topmost_changed)
        window_layout.addWidget(self.topmost_checkbox)

        scroll_layout.addWidget(window_group)
        
        # ========== 5. 对话设置 ==========
        dialogue_group = QWidget()
        dialogue_group.setStyleSheet("background-color: rgba(255, 200, 220, 0.2); border-radius: 8px; padding: 8px;")
        dialogue_layout = QVBoxLayout(dialogue_group)
        
        dialogue_title = QLabel("💬 对话设置")
        dialogue_title.setStyleSheet("color: #FF69B4; font-weight: bold; font-size: 13px;")
        dialogue_layout.addWidget(dialogue_title)
        
        self.enhanced_dialogue_checkbox = QCheckBox("规则引擎增强（推荐开启）")
        self.enhanced_dialogue_checkbox.setChecked(self.config.get("enhanced_dialogue", True))
        self.enhanced_dialogue_checkbox.stateChanged.connect(self.on_enhanced_dialogue_changed)
        dialogue_layout.addWidget(self.enhanced_dialogue_checkbox)
        
        self.jieba_checkbox = QCheckBox("高级意图识别（需要安装jieba）")
        self.jieba_checkbox.setChecked(self.config.get("use_jieba_intent", False))
        self.jieba_checkbox.stateChanged.connect(self.on_jieba_changed)
        dialogue_layout.addWidget(self.jieba_checkbox)
        
        # 创意度滑块
        creativity_layout = QHBoxLayout()
        creativity_label = QLabel("创意度")
        creativity_label.setFixedWidth(60)
        self.creativity_slider = QSlider(Qt.Orientation.Horizontal)
        self.creativity_slider.setRange(0, 100)
        self.creativity_slider.setValue(int(self.config.get("dialogue_creativity", 0.7) * 100))
        self.creativity_slider.valueChanged.connect(self.on_creativity_changed)
        self.creativity_value = QLabel(f"{self.config.get('dialogue_creativity', 0.7):.1f}")
        self.creativity_value.setFixedWidth(35)
        creativity_layout.addWidget(creativity_label)
        creativity_layout.addWidget(self.creativity_slider)
        creativity_layout.addWidget(self.creativity_value)
        dialogue_layout.addLayout(creativity_layout)
        
        scroll_layout.addWidget(dialogue_group)
        # ========== AI 设置 ==========
        ai_group = QWidget()
        ai_group.setStyleSheet("background-color: rgba(100, 100, 200, 0.2); border-radius: 8px; padding: 8px;")
        ai_layout = QVBoxLayout(ai_group)

        ai_title = QLabel("🤖 本地AI设置")
        ai_title.setStyleSheet("color: #9370DB; font-weight: bold; font-size: 13px;")
        ai_layout.addWidget(ai_title)

        # AI开关
        self.ai_switch = QCheckBox("启用本地AI（离线智能对话）")
        self.ai_switch.setChecked(self.settings_manager.is_local_ai_enabled())
        self.ai_switch.stateChanged.connect(self.on_ai_switch_changed)
        ai_layout.addWidget(self.ai_switch)

        # AI状态显示
        self.ai_status_label = QLabel("")
        self.ai_status_label.setStyleSheet("color: #666; font-size: 11px;")
        self.update_ai_status_display()
        ai_layout.addWidget(self.ai_status_label)

        # 模型路径显示
        model_path = self.settings_manager.get_local_ai_model_path() or "未设置"
        self.ai_path_label = QLabel(f"📁 模型路径: {model_path}")
        self.ai_path_label.setStyleSheet("color: #888; font-size: 10px;")
        self.ai_path_label.setWordWrap(True)
        ai_layout.addWidget(self.ai_path_label)

        # 设置模型路径按钮
        path_btn = QPushButton("📁 设置模型路径")
        path_btn.setStyleSheet("""
            QPushButton {
                background-color: #9370DB;
                color: white;
                border-radius: 5px;
                padding: 4px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #7B68EE;
            }
        """)
        path_btn.clicked.connect(self.set_ai_model_path)
        ai_layout.addWidget(path_btn)

        scroll_layout.addWidget(ai_group)
        # ========== 6. 聊天模式切换 ==========
        mode_group = QWidget()
        mode_group.setStyleSheet("background-color: rgba(255, 182, 193, 0.2); border-radius: 8px; padding: 8px;")
        mode_layout = QVBoxLayout(mode_group)
        
        mode_title = QLabel("🌐 聊天模式")
        mode_title.setStyleSheet("color: #FF69B4; font-weight: bold; font-size: 13px;")
        mode_layout.addWidget(mode_title)
        
        mode_buttons_layout = QHBoxLayout()
        self.offline_btn = QPushButton("离线模式")
        self.offline_btn.setCheckable(True)
        self.offline_btn.setChecked(self.chat_mode == "offline")
        self.offline_btn.setStyleSheet("""
            QPushButton {
                background-color: #9370DB;
                color: white;
                border-radius: 5px;
                padding: 6px;
                font-size: 12px;
            }
            QPushButton:checked {
                background-color: #FF69B4;
            }
        """)
        self.offline_btn.clicked.connect(lambda: self.set_chat_mode("offline"))
        
        self.online_btn = QPushButton("在线模式")
        self.online_btn.setCheckable(True)
        self.online_btn.setChecked(self.chat_mode == "online")
        self.online_btn.setStyleSheet("""
            QPushButton {
                background-color: #6495ED;
                color: white;
                border-radius: 5px;
                padding: 6px;
                font-size: 12px;
            }
            QPushButton:checked {
                background-color: #FF69B4;
            }
        """)
        self.online_btn.clicked.connect(lambda: self.set_chat_mode("online"))
        
        mode_buttons_layout.addWidget(self.offline_btn)
        mode_buttons_layout.addWidget(self.online_btn)
        mode_layout.addLayout(mode_buttons_layout)
        
        scroll_layout.addWidget(mode_group)
        
        # ========== 7. 按钮行 ==========
        button_row = QHBoxLayout()
        
        api_btn = QPushButton("⚙️ API设置")
        api_btn.setStyleSheet("""
            QPushButton {
                background-color: #9370DB;
                color: white;
                border-radius: 5px;
                padding: 6px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #7B68EE;
            }
        """)
        api_btn.clicked.connect(self.open_api_settings)
        button_row.addWidget(api_btn)
        
        history_btn = QPushButton("📊 历史记录")
        history_btn.setStyleSheet("""
            QPushButton {
                background-color: #FFA500;
                color: white;
                border-radius: 5px;
                padding: 6px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #FF8C00;
            }
        """)
        history_btn.clicked.connect(self.show_history_dialog)
        button_row.addWidget(history_btn)
        
        weather_btn = QPushButton("🌤️ 天气")
        weather_btn.setStyleSheet("""
            QPushButton {
                background-color: #87CEEB;
                color: white;
                border-radius: 5px;
                padding: 6px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #5F9EA0;
            }
        """)
        weather_btn.clicked.connect(self.on_weather_clicked)
        button_row.addWidget(weather_btn)
        
        scroll_layout.addLayout(button_row)
        
        # 添加弹性空间
        scroll_layout.addStretch()
        
        # 设置滚动区域
        scroll_area.setWidget(scroll_content)
        main_layout.addWidget(scroll_area)
        
        # ========== 冷却时间更新定时器 ==========
        self.pat_cooldown_timer = QTimer()
        self.pat_cooldown_timer.timeout.connect(self.update_pat_cooldown_display)
        self.pat_cooldown_timer.start(1000)
    
    def update_pat_cooldown_display(self):
        """更新冷却时间显示"""
        if hasattr(self, 'pat_cooldown_label') and self.control_panel and self.control_panel.isVisible():
            stats = self.get_pat_stats()
            if stats['cooldown_remaining'] > 0:
                self.pat_cooldown_label.setText(f"⏰ 冷却: {int(stats['cooldown_remaining'])}秒")
                self.pat_cooldown_label.setStyleSheet("color: #FFA500; font-size: 10px;")
            else:
                self.pat_cooldown_label.setText("✅ 可以摸头啦~")
                self.pat_cooldown_label.setStyleSheet("color: #00AA00; font-size: 10px;")
    
    def control_panel_mouse_press(self, event):
        """控制面板鼠标按下"""
        self.control_panel.drag_position = event.globalPosition().toPoint()
    
    def control_panel_mouse_move(self, event):
        """控制面板鼠标移动"""
        if hasattr(self.control_panel, 'drag_position') and self.control_panel.drag_position:
            delta = event.globalPosition().toPoint() - self.control_panel.drag_position
            self.control_panel.move(self.control_panel.pos() + delta)
            self.control_panel.drag_position = event.globalPosition().toPoint()
    
    def control_panel_mouse_release(self, event):
        """控制面板鼠标释放"""
        self.control_panel.drag_position = None
    def toggle_topmost(self):
        """切换窗口置顶状态"""
        if self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint:
            # 当前是置顶状态，取消置顶
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowStaysOnTopHint)
        else:
            # 当前不是置顶状态，设置置顶
            self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        
        # 需要重新显示窗口才能生效
        self.show()
        
        # 更新菜单的选中状态
        if hasattr(self, 'menu'):
            for action in self.menu.actions():
                if action.text() == "窗口置顶":
                    action.setChecked(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
                    break
        
    def show_history_dialog(self):
        """显示历史记录对话框"""
        dialog = QDialog(self)
        dialog.setWindowTitle("📊 晴小姐 - 历史记录")
        dialog.setFixedSize(550, 500)
        dialog.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.WindowStaysOnTopHint)
        dialog.setStyleSheet("""
            QDialog {
                background-color: rgba(255, 240, 245, 0.95);
                border-radius: 10px;
            }
        """)
        
        layout = QVBoxLayout(dialog)
        layout.setSpacing(10)
        layout.setContentsMargins(15, 15, 15, 15)
        
        # 标题
        title = QLabel("📊 晴小姐 - 历史记录")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #FF1493; font-size: 18px; font-weight: bold;")
        layout.addWidget(title)
        
        # 创建选项卡
        tab_widget = QTabWidget()
        tab_widget.setStyleSheet("""
            QTabWidget::pane {
                background-color: rgba(255, 255, 255, 0.8);
                border-radius: 8px;
                border: 1px solid #FFB6C1;
            }
            QTabBar::tab {
                background-color: #FFB6C1;
                padding: 8px 15px;
                margin-right: 2px;
                border-top-left-radius: 5px;
                border-top-right-radius: 5px;
            }
            QTabBar::tab:selected {
                background-color: #FF69B4;
                color: white;
            }
        """)
        
        # 选项卡1：统计摘要
        summary_tab = QWidget()
        summary_layout = QVBoxLayout(summary_tab)
        
        summary = self.settings_manager.get_history_summary()
        
        stats_frame = QFrame()
        stats_frame.setStyleSheet("background-color: rgba(255, 182, 193, 0.3); border-radius: 8px; padding: 10px;")
        stats_layout = QVBoxLayout(stats_frame)
        
        stats_layout.addWidget(QLabel(f"📝 总互动次数: {summary['total_interactions']}"))
        stats_layout.addWidget(QLabel(f"🫳 总摸头次数: {summary['total_pats']}"))
        stats_layout.addWidget(QLabel(f"💬 总聊天次数: {summary['total_chats']}"))
        stats_layout.addWidget(QLabel(f"🏆 历史最高好感度: {summary['peak_affection']}"))
        if summary['peak_affection_date']:
            stats_layout.addWidget(QLabel(f"📅 最高好感度日期: {summary['peak_affection_date']}"))
        if summary['first_interaction']:
            first_date = summary['first_interaction'][:10] if len(summary['first_interaction']) >= 10 else summary['first_interaction']
            stats_layout.addWidget(QLabel(f"🎂 第一次互动: {first_date}"))
        if summary['last_interaction']:
            last_date = summary['last_interaction'][:16] if len(summary['last_interaction']) >= 16 else summary['last_interaction']
            stats_layout.addWidget(QLabel(f"🕐 最后互动: {last_date}"))
        stats_layout.addWidget(QLabel(f"📊 总记录数: {summary['total_records']}"))
        
        summary_layout.addWidget(stats_frame)
        summary_layout.addStretch()
        
        # 选项卡2：好感度变化记录
        history_tab = QWidget()
        history_layout = QVBoxLayout(history_tab)
        
        history_text = QTextEdit()
        history_text.setReadOnly(True)
        history_text.setStyleSheet("background-color: white; border-radius: 5px; font-size: 12px;")
        
        # 显示最近50条记录
        records = self.settings_manager.history["affection_history"][-50:]
        if records:
            for record in reversed(records):
                change = record['change']
                if change > 0:
                    change_str = f"+{change}"
                    color = "#00AA00"
                elif change < 0:
                    change_str = f"{change}"
                    color = "#FF4444"
                else:
                    change_str = "0"
                    color = "#666666"
                
                reason_str = f" ({record['reason']})" if record.get('reason') else ""
                history_text.append(
                    f'<span style="color: {color};">{record["date"]} {record["time"]}</span> '
                    f'好感度: {record["old_value"]} → {record["new_value"]} '
                    f'<span style="color: {color};">({change_str})</span>{reason_str}'
                )
        else:
            history_text.append("暂无记录")
        
        history_layout.addWidget(history_text)
        
        # 添加选项卡
        tab_widget.addTab(summary_tab, "📊 统计摘要")
        tab_widget.addTab(history_tab, "📜 变化记录")
        
        layout.addWidget(tab_widget)
        
        # 关闭按钮
        close_btn = QPushButton("关 闭")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF69B4;
                color: white;
                border-radius: 8px;
                padding: 8px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #FF1493;
            }
        """)
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)
        
        dialog.exec()
    
    def open_api_settings(self):
        """打开API设置窗口"""
        try:
            from api.api_settings_ui import APISettingsUI
            dialog = APISettingsUI(self, self.api_config, self.api_client)
            dialog.exec()
        except ImportError as e:
            print(f"导入错误: {e}")
            QMessageBox.information(self, "提示", f"无法打开API设置界面：{e}")
        except Exception as e:
            print(f"其他错误: {e}")
            QMessageBox.information(self, "提示", f"打开设置界面时出错：{e}")
    
    def create_context_menu(self):
        """创建右键菜单"""
        self.menu = QMenu(self)

        chat_action = QAction("对话", self)
        chat_action.triggered.connect(self.show_chat_window)
        self.menu.addAction(chat_action)

        task_action = QAction("每日任务", self)
        task_action.triggered.connect(self.show_tasks_window)
        self.menu.addAction(task_action)

        control_action = QAction("控制面板", self)
        control_action.triggered.connect(self.toggle_control_panel)
        self.menu.addAction(control_action)
        
        topmost_action = QAction("窗口置顶", self)
        topmost_action.setCheckable(True)
        topmost_action.setChecked(self.windowFlags() & Qt.WindowType.WindowStaysOnTopHint)
        topmost_action.triggered.connect(self.toggle_topmost)
        self.menu.addAction(topmost_action)

        # 托盘子菜单
        tray_menu = QMenu("托盘设置", self)
        
        auto_start_action = QAction("开机自启动", self)
        auto_start_action.setCheckable(True)
        auto_start_action.setChecked(self.config.get("auto_start", False))
        auto_start_action.triggered.connect(lambda: self.set_auto_start(auto_start_action.isChecked()))
        tray_menu.addAction(auto_start_action)
        
        start_minimized_action = QAction("启动时最小化", self)
        start_minimized_action.setCheckable(True)
        start_minimized_action.setChecked(self.config.get("start_minimized", False))
        start_minimized_action.triggered.connect(lambda: self.set_start_minimized(start_minimized_action.isChecked()))
        tray_menu.addAction(start_minimized_action)
        
        close_to_tray_action = QAction("关闭时最小化到托盘", self)
        close_to_tray_action.setCheckable(True)
        close_to_tray_action.setChecked(self.config.get("close_to_tray", True))
        close_to_tray_action.triggered.connect(lambda: self.set_close_to_tray(close_to_tray_action.isChecked()))
        tray_menu.addAction(close_to_tray_action)
        
        self.menu.addMenu(tray_menu)
        
        # 模式切换菜单
        mode_menu = QMenu("聊天模式", self)
        offline_action = QAction("离线模式", self)
        offline_action.triggered.connect(lambda: self.set_chat_mode("offline"))
        online_action = QAction("在线模式", self)
        online_action.triggered.connect(lambda: self.set_chat_mode("online"))
        mode_menu.addAction(offline_action)
        mode_menu.addAction(online_action)
        self.menu.addMenu(mode_menu)
        
        self.menu.addSeparator()
        
        hide_action = QAction("隐藏", self)
        hide_action.triggered.connect(self.hide_to_tray)
        self.menu.addAction(hide_action)
        
        exit_action = QAction("退出", self)
        exit_action.triggered.connect(self.exit_app)
        self.menu.addAction(exit_action)
    
    # ==================== 托盘设置回调 ====================
    
    def on_auto_start_changed(self, state):
        """开机自启动选项改变"""
        enabled = state == Qt.CheckState.Checked.value
        self.settings_manager.set_auto_start(enabled)
        self.config["auto_start"] = enabled
        
        if enabled:
            self.show_dialog("晴会每天陪主人一起起床的~", 2000)
        else:
            self.show_dialog("主人不要晴了吗...", 2000)
    
    def on_start_minimized_changed(self, state):
        """启动最小化选项改变"""
        enabled = state == Qt.CheckState.Checked.value
        self.config["start_minimized"] = enabled
        self.settings_manager.save_settings()
    
    def on_close_to_tray_changed(self, state):
        """关闭到托盘选项改变"""
        enabled = state == Qt.CheckState.Checked.value
        self.config["close_to_tray"] = enabled
        self.settings_manager.save_settings()
    
    def on_notifications_changed(self, state):
        """通知选项改变"""
        enabled = state == Qt.CheckState.Checked.value
        self.config["show_notifications"] = enabled
        self.settings_manager.save_settings()
    
    def set_auto_start(self, enabled):
        """设置开机自启动"""
        self.settings_manager.set_auto_start(enabled)
        self.config["auto_start"] = enabled
        if hasattr(self, 'auto_start_checkbox'):
            self.auto_start_checkbox.setChecked(enabled)
    
    def set_start_minimized(self, enabled):
        """设置启动最小化"""
        self.config["start_minimized"] = enabled
        self.settings_manager.save_settings()
        if hasattr(self, 'start_minimized_checkbox'):
            self.start_minimized_checkbox.setChecked(enabled)
    
    def set_close_to_tray(self, enabled):
        """设置关闭到托盘"""
        self.config["close_to_tray"] = enabled
        self.settings_manager.save_settings()
        if hasattr(self, 'close_to_tray_checkbox'):
            self.close_to_tray_checkbox.setChecked(enabled)
    
    def hide_to_tray(self):
        """隐藏到托盘"""
        self.hide()
        if self.config.get("show_notifications", True):
            self.tray_manager.show_notification("晴小姐", "我藏到托盘啦~双击图标可以叫我出来哦❤️")
    
    # ==================== 对话设置回调 ====================
    
    def on_enhanced_dialogue_changed(self, state):
        """增强对话开关改变"""
        enabled = state == Qt.CheckState.Checked.value
        self.config["enhanced_dialogue"] = enabled
        self.enhanced_dialogue.set_enabled(enabled)
        self.settings_manager.save_settings()
        
        if enabled:
            self.show_dialog("晴变得更会聊天啦~主人多陪晴说说话吧！", 2000)
        else:
            self.show_dialog("主人不喜欢晴这样吗...", 2000)
    
    def on_jieba_changed(self, state):
        """jieba意图分类开关改变"""
        enabled = state == Qt.CheckState.Checked.value
        self.config["use_jieba_intent"] = enabled
        self.settings_manager.save_settings()
    
        if enabled:
            try:
            # 启用 jieba 意图分类器
                self.intent_classifier.enable()
            # 同时更新增强对话引擎的 jieba 设置
                self.enhanced_dialogue.use_jieba = True
            # 重新初始化 jieba
                try:
                    import jieba
                    self.enhanced_dialogue.jieba = jieba
                except:
                    pass
                self.show_dialog("晴学会更聪明地理解主人啦！", 2000)
            except Exception as e:
                self.show_dialog("需要安装jieba库才能使用此功能哦~", 2000)
                self.jieba_checkbox.setChecked(False)
                self.config["use_jieba_intent"] = False
                self.settings_manager.save_settings()
        else:
            self.intent_classifier.disable()
        # 同时更新增强对话引擎的 jieba 设置
            self.enhanced_dialogue.use_jieba = False
            self.enhanced_dialogue.jieba = None
            self.show_dialog("已切换到普通模式~", 2000)
    
    def on_creativity_changed(self, value):
        """创意度改变"""
        creativity = value / 100.0
        self.config["dialogue_creativity"] = creativity
        self.creativity_value.setText(f"{creativity:.1f}")
        self.settings_manager.save_settings()
    
    # ==================== 对话系统 ====================
    
    def calculate_dialog_duration(self, text):
        """根据文字长度计算显示时间"""
        char_count = len(text)
        duration = BASE_DIALOG_TIME + (char_count * TIME_PER_CHAR)
        return min(max(duration, 1.5), 15.0) * 1000
    
    def show_dialog(self, text, duration=None):
        """显示对话气泡"""
        if self.dialog_timer:
            self.dialog_timer.stop()
            self.dialog_timer = None
        
        self.dialog_text.setText(text)
        self.dialog_bubble.adjustSize()
        
        bubble_x = (self.width() - self.dialog_bubble.width()) // 2
        bubble_y = -self.dialog_bubble.height() - 5
        self.dialog_bubble.move(max(0, bubble_x), bubble_y)
        
        self.dialog_bubble.show()
        
        if duration is None:
            duration = int(self.calculate_dialog_duration(text))
        
        self.dialog_timer = QTimer()
        self.dialog_timer.setSingleShot(True)
        self.dialog_timer.timeout.connect(self.hide_dialog)
        self.dialog_timer.start(duration)
    
    def hide_dialog(self):
        """隐藏对话气泡"""
        if self.dialog_bubble:
            self.dialog_bubble.hide()
        if self.dialog_timer:
            self.dialog_timer.stop()
            self.dialog_timer = None
    
    def show_random_greeting(self):
        """随机显示日常问候"""
        if (self.emotion == Emotion.NORMAL and 
            self.dialog_bubble and 
            not self.dialog_bubble.isVisible() and
            self.isVisible()):
            greeting = random.choice(dialogues["greetings"])
            self.show_dialog(greeting)
    
    def show_welcome_message(self):
        """显示欢迎消息"""
        self.check_daily_reset()
        
        print(f"show_welcome_message - 首次互动标志: {self.today_first_interaction}")
        
        if not self.today_first_interaction:
            self.today_first_interaction = True
            self.increase_affection(5, "每日首次互动")
            self.set_emotion(Emotion.HAPPY)
            self.show_dialog("主人，你终于来了！晴好想你！")
            self.save_config()
            print("每日首次互动已触发并保存")
        else:
            time_diff = datetime.datetime.now() - self.last_interaction_time
            if time_diff.total_seconds() > 300:
                text = random.choice(dialogues["long_time_no_see"])
                self.set_emotion(Emotion.HAPPY)
                self.show_dialog(text)
            else:
                text = random.choice(dialogues[Emotion.NORMAL])
                self.show_dialog(text)
        
        self.last_interaction_time = datetime.datetime.now()
    
    def set_emotion(self, emotion):
        """设置情绪"""
        old_emotion = self.emotion
        
        if self.emotion != emotion:
            self.emotion = emotion
            self.update_emotion_image()
            
            # 记录情绪变化
            self.settings_manager.update_mood(emotion)
            
            # 情绪波动系统：连续伤心会触发特殊对话
            if emotion == Emotion.SAD:
                sad_streak = sum(1 for e in self.settings_manager.history["mood_history"][-5:] if e["to"] == "sad")
                if sad_streak >= 3:
                    self.show_dialog("主人最近总让晴伤心...晴好难过...", 3000)
            elif emotion == Emotion.HAPPY:
                happy_streak = sum(1 for e in self.settings_manager.history["mood_history"][-5:] if e["to"] == "happy")
                if happy_streak >= 3:
                    self.show_dialog("和主人在一起的每一天晴都好开心！要继续保持哦~", 3000)
        
        self.emotion_reset_timer.stop()
        if emotion != Emotion.NORMAL:
            self.emotion_reset_timer.start(EMOTION_RESET_TIME)
    
    def reset_to_normal(self):
        """重置为平静状态"""
        if self.emotion != Emotion.NORMAL:
            self.emotion = Emotion.NORMAL
            self.update_emotion_image()
    
    def increase_affection(self, value, reason=""):
        """增加好感度"""
        old_value = self.affection
        new_value = min(520, self.affection + value)
        actual_change = new_value - old_value
        
        if actual_change <= 0:
            return
        
        self.affection = new_value
        self.update_affection_display()
        
        if hasattr(self, 'affection_progress'):
            self.affection_progress.setValue(self.affection)
        
        if hasattr(self, 'tray_manager'):
            self.tray_manager.update_affection_tooltip(self.affection)
        self.save_config()
        
        self.settings_manager.add_affection_record(old_value, self.affection, actual_change, reason)
    
    def decrease_affection(self, reason=""):
        """减少好感度"""
        time_since_last = datetime.datetime.now() - self.last_interaction_time
        if time_since_last.total_seconds() > 3600:
            old_value = self.affection
            decrease = 5
            self.affection = max(0, self.affection - decrease)
            self.update_affection_display()
            
            if hasattr(self, 'affection_progress'):
                self.affection_progress.setValue(self.affection)
            
            if hasattr(self, 'tray_manager'):
                self.tray_manager.update_affection_tooltip(self.affection)
            self.save_config()
            
            self.settings_manager.add_affection_record(old_value, self.affection, -decrease, reason or "长时间未互动")
    
    def update_affection_display(self):
        """更新好感度显示"""
        if hasattr(self, 'affection_display'):
            self.affection_display.setText(f"{self.affection}")
    
    def check_daily_reset(self):
        """检查每日重置"""
        import datetime
        current_date = datetime.date.today()
        if current_date != self.today_date:
            print(f"跨天重置: {self.today_date} -> {current_date}")
            self.today_date = current_date
            self.today_first_interaction = False
            if hasattr(self, 'task_manager'):
                self.task_manager.check_daily_reset()
            self.check_pat_daily_reset()
            self.save_config()
    
    def set_chat_mode(self, mode):
        """设置聊天模式"""
        self.chat_mode = mode
        if hasattr(self, 'offline_btn'):
            self.offline_btn.setChecked(mode == "offline")
            self.online_btn.setChecked(mode == "online")
        self.save_config()
        
        mode_name = "离线模式" if mode == "offline" else "在线模式"
        self.show_dialog(f"已切换到{mode_name}~")
        
        if self.chat_window:
            self.chat_window.update_mode(mode)
    
    def analyze_user_emotion(self, text):
        """分析用户输入的情绪"""
        text_lower = text.lower()
        
        for key, response in special_responses.items():
            if key.lower() in text_lower:
                return "special", response
        
        for emotion, keywords in user_emotions.items():
            for keyword in keywords:
                if keyword in text_lower:
                    if emotion == "love":
                        return Emotion.HAPPY, None
                    elif emotion in [Emotion.HAPPY, Emotion.SAD, Emotion.ANGRY, Emotion.CONFUSED]:
                        return emotion, None
                    elif emotion == "neutral":
                        return Emotion.NORMAL, None
        
        return None, None
    
    def send_message(self):
        """发送消息"""
        if not self.chat_window or not self.chat_window.chat_input:
            return
        
        message = self.chat_window.chat_input.text().strip()
        if not message:
            return
        
        # 检查天气指令
        if "天气" in message or "气温" in message or "温度" in message:
            # 提取城市名
            city = None
            for city_name in ["北京", "上海", "广州", "深圳", "杭州", "成都", "重庆", "武汉", "南京", "天津", "苏州", "西安", "长沙", "青岛", "郑州", "厦门"]:
                if city_name in message:
                    city = city_name
                    break
            
            weather_msg = self.weather_widget.show_weather_command(city)
            self.chat_window.add_message("你", message, self.chat_mode)
            self.chat_window.add_message("晴小姐", weather_msg, self.chat_mode)
            self.show_dialog(weather_msg)
            self.chat_window.chat_input.clear()
            self.last_interaction_time = datetime.datetime.now()
            
            # 记录消息（移到这里）
            self.settings_manager.add_message_record(is_user=True)
            self.settings_manager.add_message_record(is_user=False)
            return
        
        self.chat_window.add_message("你", message, self.chat_mode)
        self.chat_window.chat_input.clear()
        
        # 记录用户消息（移到前面）
        self.settings_manager.add_message_record(is_user=True)
        
        # 检查是否说了"我爱你"
        if "我爱你" in message or "我喜欢你" in message:
            self.settings_manager.record_love_expression()
        
        # 更新任务进度
        self.task_manager.update_task_progress("chat", message)
        self.task_manager.update_task_progress("response")
        
        if any(word in message.lower() for word in ["可爱", "漂亮", "好看", "喜欢", "爱", "萌"]):
            self.task_manager.update_task_progress("praise")
            self.settings_manager.record_praise()
            self.settings_manager.update_daily_journal("praises", 1)
        
        if self.chat_start_time:
            chat_minutes = (datetime.datetime.now() - self.chat_start_time).total_seconds() / 60
            self.task_manager.update_task_progress("chat_time", chat_minutes)
        
        # 添加互动记录
        self.settings_manager.add_interaction_record("chat")
        
        # 根据模式生成回复
        if self.chat_mode == "offline":
            # 先尝试增强对话
            enhanced_response, detected_emotion = self.enhanced_dialogue.generate_response(
                message, self.affection, self.emotion
            )
            
            if enhanced_response:
                response = enhanced_response
            else:
                # 回退到原有系统
                response = self.api_client._offline_response(message, self.affection, self.emotion)
            
            # 分析回复中的情绪
            emotion, _ = self.analyze_user_emotion(response)
            if emotion:
                self.set_emotion(emotion)
            elif detected_emotion:
                self.set_emotion(detected_emotion)
            
            self.chat_window.add_message("晴小姐", response, self.chat_mode)
            self.show_dialog(response)
        else:
            # 在线模式
            self.show_dialog("晴正在思考...", 1000)
            response = self.api_client.generate_response(message, self.affection, self.emotion)
            emotion, _ = self.analyze_user_emotion(response)
            if emotion:
                self.set_emotion(emotion)
            self.chat_window.add_message("晴小姐", response, self.chat_mode)
            self.show_dialog(response)
        
        # 记录晴的回复
        self.settings_manager.add_message_record(is_user=False)
    
    def show_chat_window(self):
        """显示聊天窗口"""
        if self.chat_window and not self.chat_window.isHidden():
            self.chat_window.raise_()
            self.chat_window.activateWindow()
            return
        
        if self.chat_window:
            self.chat_window.show()
            self.chat_window.raise_()
            return
        
        self.chat_window = ChatWindow(self)
        self.chat_window.show()
        
        self.chat_start_time = datetime.datetime.now()
        
        # 根据好感度选择不同的开场白
        if self.affection >= 150:
            # 高好感度 
            welcome_messages = [
                "主人！晴好想你呀~快来抱抱！",
                "主人主人！晴今天超级想你！想聊什么？",
                "主人终于来了！晴等你好久了~",
                "看到主人，晴的心跳都加快了~",
                "主人今天也好帅/好美！晴好幸福~"
            ]
        elif self.affection >= 80:
            # 中等好感度
            welcome_messages = [
                "主人有什么想和晴说的吗？晴会认真听的~",
                "主人来找晴聊天啦！好开心~",
                "主人想聊什么呢？晴什么都可以聊哦！",
                "主人~晴好想你！今天想聊什么呀？",
                "欢迎主人！晴已经准备好听主人说话啦~"
            ]
        else:
            # 低好感度
            welcome_messages = [
                "主人...有什么事吗？",
                "主人来找晴了...",
                "主人想聊什么？",
                "嗯...主人请说..."
            ]
        
        welcome_text = random.choice(welcome_messages)
        self.chat_window.add_message("晴小姐", welcome_text, self.chat_mode)
    def show_tasks_window(self):
        """显示任务窗口"""
        # 先刷新任务数据
        tasks = self.task_manager.get_available_tasks()
        completed_tasks = self.task_manager.get_completed_tasks()
        
        if self.tasks_window and not self.tasks_window.isHidden():
            self.tasks_window.raise_()
            self.tasks_window.activateWindow()
            self.tasks_window.update_content(tasks, completed_tasks, self.affection, self.get_pat_stats())
            return
        
        if self.tasks_window:
            self.tasks_window.show()
            self.tasks_window.raise_()
            self.tasks_window.update_content(tasks, completed_tasks, self.affection, self.get_pat_stats())
            return
        
        self.tasks_window = TaskWindow(self)
        self.tasks_window.update_content(tasks, completed_tasks, self.affection, self.get_pat_stats())
        self.tasks_window.show()
    
    # ==================== 窗口控制 ====================
    
    def toggle_control_panel(self):
        """显示/隐藏控制面板"""
        if hasattr(self, 'control_panel'):
            if self.control_panel.isVisible():
                self.hide_control_panel()
            else:
                self.show_control_panel()
    
    def show_control_panel(self):
        """显示控制面板"""
        if hasattr(self, 'control_panel'):
            panel_x = self.x() + self.width() + 10
            panel_y = self.y()
            
            screen = QApplication.primaryScreen().geometry()
            if panel_x + self.control_panel.width() > screen.width():
                panel_x = self.x() - self.control_panel.width() - 10
            if panel_y + self.control_panel.height() > screen.height():
                panel_y = screen.height() - self.control_panel.height()
            if panel_y < 0:
                panel_y = 0
            
            self.control_panel.move(panel_x, panel_y)
            
            self.size_slider.setValue(self.width())
            self.size_value_label.setText(f"{self.width()}px")
            self.opacity_slider.setValue(int(self.windowOpacity() * 100))
            self.opacity_value_label.setText(f"{int(self.windowOpacity() * 100)}%")
            
            pat_stats = self.get_pat_stats()
            self.pat_today_label.setText(f"今日摸摸: {pat_stats['today_count']}/{PAT_MAX_PER_DAY}")
            self.pat_total_label.setText(f"累计摸摸: {pat_stats['total_count']}")
            
            if hasattr(self, 'affection_progress'):
                self.affection_progress.setValue(self.affection)
            
            self.control_panel.show()
    
    def hide_control_panel(self):
        """隐藏控制面板"""
        if hasattr(self, 'control_panel'):
            self.control_panel.hide()
    
    def resize_pet(self, size):
        """调整宠物大小"""
        self.resize(size, size)
        self.haruko_label.setFixedSize(size, size)
        
        # 更新 GIF 缩放
        for movie in self.movie_cache.values():
            movie.setScaledSize(QSize(size, size))
        
        # 重新加载当前表情
        self.update_emotion_image()
        
        self.save_config()
        if hasattr(self, 'size_value_label'):
            self.size_value_label.setText(f"{size}px")
    
    def set_opacity(self, value):
        """设置透明度"""
        opacity = value / 100.0
        self.setWindowOpacity(opacity)
        self.save_config()
        if hasattr(self, 'opacity_value_label'):
            self.opacity_value_label.setText(f"{value}%")
    
    def mousePressEvent(self, event):
        """鼠标按下事件"""
        if event.button() == Qt.MouseButton.LeftButton:
            # 检查是否点击在头部区域（可选：点击也可以触发）
            if self.head_area and self.head_area.contains(event.pos()):
                # 点击头部也触发摸头（可选）
                pass
            # 记录拖拽位置（无论哪里按下都可以拖拽）
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            self.menu.exec(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        """鼠标移动事件"""
        # 摸头检测：只在主窗口区域内移动时记录
        if self.isVisible() and not self.control_panel.isVisible():
            if self.head_area and self.head_area.contains(event.pos()):
                self.mouse_movements.append(event.pos())
                if len(self.mouse_movements) > 20:
                    self.mouse_movements.pop(0)
        
        # 窗口拖动
        if event.buttons() == Qt.MouseButton.LeftButton and hasattr(self, 'drag_position'):
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()
        
    def mouseReleaseEvent(self, event):
        """鼠标释放事件"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.save_config()
    
    def keyPressEvent(self, event):
        """键盘按下事件"""
        if event.key() == Qt.Key.Key_F12:
            self.toggle_control_panel()
        elif event.key() == Qt.Key.Key_Escape:
            self.hide_control_panel()
            if self.chat_window:
                self.chat_window.hide()
            if self.tasks_window:
                self.tasks_window.hide()
    def on_ai_switch_changed(self, state):
        """AI开关改变时的处理（带二次确认）"""
        enabled = state == Qt.CheckState.Checked.value
        
        if enabled:
            # 开启时的二次确认
            reply = QMessageBox.question(
                self, 
                "确认启用本地AI", 
                "启用本地AI会占用约1-2GB内存和部分CPU资源。\n"
                "首次加载模型可能需要30秒左右。\n\n"
                "确认要启用吗？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self._enable_local_ai()
            else:
                # 用户取消，恢复开关状态
                self.ai_switch.setChecked(False)
        else:
            # 关闭时的二次确认
            reply = QMessageBox.question(
                self,
                "确认关闭本地AI",
                "关闭本地AI后，将使用规则引擎进行对话。\n"
                "确定要关闭吗？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self._disable_local_ai()
            else:
                # 用户取消，恢复开关状态
                self.ai_switch.setChecked(True)

    def _enable_local_ai(self):
        """启用本地AI"""
        try:
            from local_ai import LocalAIModel
            
            # 获取模型路径
            model_path = self.settings_manager.get_local_ai_model_path()
            if not model_path:
                model_path = None
            
            # 初始化AI模型
            self.local_ai = LocalAIModel(model_path)
            
            if self.local_ai.is_available:
                self.settings_manager.set_local_ai_enabled(True)
                self.update_ai_status_display()
                self.show_dialog("本地AI已启用！晴变得更聪明啦~", 3000)
            else:
                QMessageBox.warning(
                    self,
                    "启用失败",
                    "未找到本地AI模型文件！\n\n"
                    "请先下载模型文件（如 qwen-1_8b-q4_k_m.gguf）\n"
                    "放到 models 文件夹，或点击「设置模型路径」指定位置。\n\n"
                    "下载地址：https://huggingface.co/Qwen/Qwen1.5-1.8B-Chat-GGUF"
                )
                self.ai_switch.setChecked(False)
                
        except ImportError:
            QMessageBox.warning(
                self,
                "缺少依赖",
                "请先安装依赖：\npip install llama-cpp-python"
            )
            self.ai_switch.setChecked(False)
        except Exception as e:
            QMessageBox.warning(self, "启用失败", f"错误：{str(e)}")
            self.ai_switch.setChecked(False)

    def _disable_local_ai(self):
        """禁用本地AI"""
        self.settings_manager.set_local_ai_enabled(False)
        if hasattr(self, 'local_ai'):
            self.local_ai = None
        self.update_ai_status_display()
        self.show_dialog("已切换到规则引擎模式~", 2000)
    def update_ai_status_display(self):
        """更新AI状态显示"""
        enabled = self.settings_manager.is_local_ai_enabled()
        
        if enabled and hasattr(self, 'local_ai') and self.local_ai and self.local_ai.is_available:
            self.ai_status_label.setText("✅ 本地AI已启用 - 智能对话模式")
            self.ai_status_label.setStyleSheet("color: #00AA00; font-size: 11px;")
        elif enabled:
            self.ai_status_label.setText("⚠️ 本地AI启用失败 - 请检查模型文件")
            self.ai_status_label.setStyleSheet("color: #FF6600; font-size: 11px;")
        else:
            self.ai_status_label.setText("💾 本地AI未启用 - 使用规则引擎")
            self.ai_status_label.setStyleSheet("color: #666; font-size: 11px;")

    def on_ai_switch_changed(self, state):
        """AI开关改变时的处理（带二次确认）"""
        enabled = state == Qt.CheckState.Checked.value
        
        if enabled:
            reply = QMessageBox.question(
                self, 
                "确认启用本地AI", 
                "启用本地AI会占用约1-2GB内存和部分CPU资源。\n"
                "首次加载模型可能需要30秒左右。\n\n"
                "确认要启用吗？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self._enable_local_ai()
            else:
                self.ai_switch.setChecked(False)
        else:
            reply = QMessageBox.question(
                self,
                "确认关闭本地AI",
                "关闭本地AI后，将使用规则引擎进行对话。\n"
                "确定要关闭吗？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                self._disable_local_ai()
            else:
                self.ai_switch.setChecked(True)

    def _enable_local_ai(self):
        """启用本地AI"""
        try:
            from local_ai import LocalAIModel
            
            model_path = self.settings_manager.get_local_ai_model_path()
            if not model_path:
                model_path = None
            
            self.local_ai = LocalAIModel(model_path)
            
            if self.local_ai.is_available:
                self.settings_manager.set_local_ai_enabled(True)
                self.update_ai_status_display()
                self.show_dialog("本地AI已启用！晴变得更聪明啦~", 3000)
            else:
                QMessageBox.warning(
                    self,
                    "启用失败",
                    "未找到本地AI模型文件！\n\n"
                    "请先下载模型文件（如 qwen-1_8b-q4_k_m.gguf）\n"
                    "放到 models 文件夹，或点击「设置模型路径」指定位置。\n\n"
                    "下载地址：https://huggingface.co/Qwen/Qwen1.5-1.8B-Chat-GGUF"
                )
                self.ai_switch.setChecked(False)
                
        except ImportError:
            QMessageBox.warning(
                self,
                "缺少依赖",
                "请先安装依赖：\npip install llama-cpp-python"
            )
            self.ai_switch.setChecked(False)
        except Exception as e:
            QMessageBox.warning(self, "启用失败", f"错误：{str(e)}")
            self.ai_switch.setChecked(False)

    def _disable_local_ai(self):
        """禁用本地AI"""
        self.settings_manager.set_local_ai_enabled(False)
        if hasattr(self, 'local_ai'):
            self.local_ai = None
        self.update_ai_status_display()
        self.show_dialog("已切换到规则引擎模式~", 2000)

    def _init_local_ai(self):
        """初始化本地AI"""
        try:
            from local_ai import LocalAIModel
            
            model_path = self.settings_manager.get_local_ai_model_path()
            if not model_path:
                model_path = None
            
            self.local_ai = LocalAIModel(model_path)
            
            if not self.local_ai.is_available:
                print("[本地AI] 模型不可用，将使用规则引擎")
                self.settings_manager.set_local_ai_enabled(False)
        except ImportError:
            print("[本地AI] llama-cpp-python 未安装")
            self.settings_manager.set_local_ai_enabled(False)
        except Exception as e:
            print(f"[本地AI] 初始化失败: {e}")
            self.settings_manager.set_local_ai_enabled(False)

    def set_ai_model_path(self):
        """设置AI模型路径"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择GGUF模型文件",
            "",
            "模型文件 (*.gguf);;所有文件 (*)"
        )
        
        if file_path:
            self.settings_manager.set_local_ai_model_path(file_path)
            self.ai_path_label.setText(f"📁 模型路径: {file_path}")
            
            if self.settings_manager.is_local_ai_enabled():
                reply = QMessageBox.question(
                    self,
                    "模型已更新",
                    "模型路径已更改，需要重新加载才能生效。\n是否立即重新加载？",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply == QMessageBox.StandardButton.Yes:
                    self._enable_local_ai()


    def closeEvent(self, event):
        """关闭窗口事件"""
        if self.config.get("close_to_tray", True):
            event.ignore()
            self.hide()
            if self.config.get("show_notifications", True):
                self.tray_manager.show_notification("晴小姐", "我藏到托盘啦~双击图标可以叫我出来哦❤️")
        else:
            reply = QMessageBox.question(self, "确认退出", 
                                         "确定要退出吗？晴会想你的...",
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                self.save_config()
                event.accept()
            else:
                event.ignore()
    
    def exit_app(self):
        """退出应用"""
        self.save_config()
        QApplication.quit()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    if os.path.exists("icon.png"):
        app.setWindowIcon(QIcon("icon.png"))
    elif os.path.exists("icon.ico"):
        app.setWindowIcon(QIcon("icon.ico"))
    
    haruko = HarukoPet()
    
    shortcut = QShortcut(QKeySequence("Ctrl+H"), app)
    shortcut.activated.connect(lambda: haruko.show() if haruko.isHidden() else haruko.hide())
    
    shortcut_tray = QShortcut(QKeySequence("Ctrl+Shift+H"), app)
    shortcut_tray.activated.connect(lambda: haruko.tray_manager.toggle_window())
    
    sys.exit(app.exec())