# api_settings_ui.py
import sys
import webbrowser
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                            QLineEdit, QPushButton, QComboBox, QSlider,
                            QSpinBox, QCheckBox, QGroupBox, QMessageBox)
from PyQt6.QtCore import Qt, QThread, pyqtSignal  # 确保 Qt 被导入
import requests

class APITestWorker(QThread):
    finished = pyqtSignal(bool, str)
    
    def __init__(self, api_url, api_key, provider):
        super().__init__()
        self.api_url = api_url
        self.api_key = api_key
        self.provider = provider
    
    def run(self):
        try:
            if not self.api_url:
                if self.provider == "deepseek":
                    self.api_url = "https://api.deepseek.com/v1/chat/completions"
                elif self.provider == "openai":
                    self.api_url = "https://api.openai.com/v1/chat/completions"
            
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            
            payload = {
                "model": "deepseek-chat" if self.provider == "deepseek" else "gpt-3.5-turbo",
                "messages": [{"role": "user", "content": "你好"}],
                "max_tokens": 10
            }
            
            response = requests.post(self.api_url, json=payload, headers=headers, timeout=10)
            
            if response.status_code == 200:
                self.finished.emit(True, "连接成功！API工作正常")
            else:
                self.finished.emit(False, f"连接失败: HTTP {response.status_code}")
                
        except requests.exceptions.Timeout:
            self.finished.emit(False, "连接超时，请检查网络")
        except Exception as e:
            self.finished.emit(False, f"连接错误: {str(e)}")


class APISettingsUI(QDialog):
    """API设置界面（PyQt6版本）"""
    
    def __init__(self, parent, api_config, api_client):
        super().__init__(parent)
        self.parent = parent
        self.api_config = api_config
        self.api_client = api_client
        self.test_worker = None
        
        self.setWindowTitle("AI设置 - 晴的智能对话")
        self.setFixedSize(450, 550)
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)
        
        self.setup_ui()
        self.load_current_settings()
    
    def setup_ui(self):
        """设置界面"""
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # 标题
        title = QLabel("🤖 AI对话设置")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #FF1493;")
        layout.addWidget(title)
        
        # 对话模式选择
        mode_group = QGroupBox("对话模式")
        mode_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #FFB6C1;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        mode_layout = QVBoxLayout()
        
        self.offline_radio = QPushButton("💾 离线模式（使用预设对话）")
        self.offline_radio.setCheckable(True)
        self.offline_radio.setStyleSheet("""
            QPushButton {
                text-align: left;
                padding: 5px;
                background-color: #9370DB;
                color: white;
                border-radius: 5px;
            }
            QPushButton:checked {
                background-color: #FF69B4;
            }
        """)
        
        self.deepseek_radio = QPushButton("🌐 DeepSeek（推荐，免费）")
        self.deepseek_radio.setCheckable(True)
        self.deepseek_radio.setStyleSheet("""
            QPushButton {
                text-align: left;
                padding: 5px;
                background-color: #6495ED;
                color: white;
                border-radius: 5px;
            }
            QPushButton:checked {
                background-color: #FF69B4;
            }
        """)
        
        self.openai_radio = QPushButton("🌐 OpenAI（需要API密钥）")
        self.openai_radio.setCheckable(True)
        self.openai_radio.setStyleSheet("""
            QPushButton {
                text-align: left;
                padding: 5px;
                background-color: #6495ED;
                color: white;
                border-radius: 5px;
            }
            QPushButton:checked {
                background-color: #FF69B4;
            }
        """)
        
        self.offline_radio.clicked.connect(lambda: self.on_provider_change("local"))
        self.deepseek_radio.clicked.connect(lambda: self.on_provider_change("deepseek"))
        self.openai_radio.clicked.connect(lambda: self.on_provider_change("openai"))
        
        mode_layout.addWidget(self.offline_radio)
        mode_layout.addWidget(self.deepseek_radio)
        mode_layout.addWidget(self.openai_radio)
        mode_group.setLayout(mode_layout)
        layout.addWidget(mode_group)
        
        # API设置组
        api_group = QGroupBox("API设置")
        api_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #FFB6C1;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """)
        api_layout = QVBoxLayout()
        
        # API密钥
        key_layout = QHBoxLayout()
        key_label = QLabel("API密钥:")
        key_label.setFixedWidth(80)
        self.api_key_entry = QLineEdit()
        self.api_key_entry.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_entry.setPlaceholderText("输入你的API密钥")
        key_layout.addWidget(key_label)
        key_layout.addWidget(self.api_key_entry)
        
        # 显示/隐藏密钥按钮
        self.toggle_btn = QPushButton("👁")
        self.toggle_btn.setFixedWidth(30)
        self.toggle_btn.clicked.connect(self.toggle_api_key)
        key_layout.addWidget(self.toggle_btn)
        api_layout.addLayout(key_layout)
        
        # 获取API密钥按钮
        self.get_key_btn = QPushButton("🔑 获取API密钥")
        self.get_key_btn.clicked.connect(self.open_api_url)
        api_layout.addWidget(self.get_key_btn)
        
        # API地址
        url_layout = QHBoxLayout()
        url_label = QLabel("API地址:")
        url_label.setFixedWidth(80)
        self.api_url_entry = QLineEdit()
        self.api_url_entry.setPlaceholderText("可选，留空使用默认地址")
        url_layout.addWidget(url_label)
        url_layout.addWidget(self.api_url_entry)
        api_layout.addLayout(url_layout)
        
        api_group.setLayout(api_layout)
        layout.addWidget(api_group)
        
        # 高级设置组
        advanced_group = QGroupBox("高级设置")
        advanced_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #FFB6C1;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
        """)
        advanced_layout = QVBoxLayout()
        
        # 创意度
        temp_layout = QHBoxLayout()
        temp_label = QLabel("创意度 (0-1):")
        temp_label.setFixedWidth(100)
        self.temperature_slider = QSlider(Qt.Orientation.Horizontal)
        self.temperature_slider.setRange(0, 100)
        self.temperature_slider.setValue(80)
        self.temperature_slider.valueChanged.connect(self.update_temperature_label)
        self.temperature_value = QLabel("0.8")
        self.temperature_value.setFixedWidth(35)
        temp_layout.addWidget(temp_label)
        temp_layout.addWidget(self.temperature_slider)
        temp_layout.addWidget(self.temperature_value)
        advanced_layout.addLayout(temp_layout)
        
        # 回复长度
        tokens_layout = QHBoxLayout()
        tokens_label = QLabel("回复长度:")
        tokens_label.setFixedWidth(100)
        self.max_tokens_spin = QSpinBox()
        self.max_tokens_spin.setRange(50, 500)
        self.max_tokens_spin.setValue(150)
        tokens_layout.addWidget(tokens_label)
        tokens_layout.addWidget(self.max_tokens_spin)
        tokens_layout.addStretch()
        advanced_layout.addLayout(tokens_layout)
        
        # 对话记忆
        self.enable_context_check = QCheckBox("启用对话记忆")
        self.enable_context_check.setChecked(True)
        advanced_layout.addWidget(self.enable_context_check)
        
        # 记忆轮数
        context_layout = QHBoxLayout()
        context_label = QLabel("记忆轮数:")
        context_label.setFixedWidth(100)
        self.context_length_spin = QSpinBox()
        self.context_length_spin.setRange(2, 20)
        self.context_length_spin.setValue(10)
        context_layout.addWidget(context_label)
        context_layout.addWidget(self.context_length_spin)
        context_layout.addStretch()
        advanced_layout.addLayout(context_layout)
        
        advanced_group.setLayout(advanced_layout)
        layout.addWidget(advanced_group)
        
        # 状态栏
        self.status_label = QLabel("")
        self.status_label.setStyleSheet("color: #666;")
        layout.addWidget(self.status_label)
        
        # 按钮
        button_layout = QHBoxLayout()
        
        self.test_btn = QPushButton("🔌 测试连接")
        self.test_btn.clicked.connect(self.test_connection)
        button_layout.addWidget(self.test_btn)
        
        save_btn = QPushButton("💾 保存设置")
        save_btn.clicked.connect(self.save_settings)
        button_layout.addWidget(save_btn)
        
        cancel_btn = QPushButton("❌ 取消")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    def load_current_settings(self):
        """加载当前设置"""
        provider = self.api_config.settings.get("provider", "local")
        
        if provider == "local":
            self.offline_radio.setChecked(True)
        elif provider == "deepseek":
            self.deepseek_radio.setChecked(True)
        elif provider == "openai":
            self.openai_radio.setChecked(True)
        
        self.api_key_entry.setText(self.api_config.settings.get("api_key", ""))
        
        api_url = self.api_config.settings.get("api_url", "")
        if api_url:
            self.api_url_entry.setText(api_url)
        
        self.temperature_slider.setValue(int(self.api_config.settings.get("temperature", 0.8) * 100))
        self.max_tokens_spin.setValue(self.api_config.settings.get("max_tokens", 150))
        self.enable_context_check.setChecked(self.api_config.settings.get("enable_context", True))
        self.context_length_spin.setValue(self.api_config.settings.get("max_context_length", 10))
        
        self.on_provider_change(provider)
    
    def on_provider_change(self, provider):
        """提供商切换时更新界面"""
        is_local = provider == "local"
        
        self.api_key_entry.setEnabled(not is_local)
        self.api_url_entry.setEnabled(not is_local)
        self.test_btn.setEnabled(not is_local)
        self.get_key_btn.setEnabled(not is_local)
        
        if is_local:
            self.status_label.setText("💾 离线模式：使用预设对话库")
            self.status_label.setStyleSheet("color: #9370DB;")
        elif provider == "deepseek":
            self.status_label.setText("🌐 DeepSeek模式：需要API密钥（免费注册）")
            self.status_label.setStyleSheet("color: #6495ED;")
        elif provider == "openai":
            self.status_label.setText("🌐 OpenAI模式：需要API密钥（付费）")
            self.status_label.setStyleSheet("color: #FFA500;")
    
    def update_temperature_label(self, value):
        """更新温度显示"""
        self.temperature_value.setText(f"{value / 100:.1f}")
    
    def toggle_api_key(self):
        """显示/隐藏API密钥"""
        if self.api_key_entry.echoMode() == QLineEdit.EchoMode.Password:
            self.api_key_entry.setEchoMode(QLineEdit.EchoMode.Normal)
            self.toggle_btn.setText("🔒")
        else:
            self.api_key_entry.setEchoMode(QLineEdit.EchoMode.Password)
            self.toggle_btn.setText("👁")
    
    def open_api_url(self):
        """打开API注册页面"""
        import webbrowser
        
        if self.deepseek_radio.isChecked():
            webbrowser.open("https://platform.deepseek.com/")
        elif self.openai_radio.isChecked():
            webbrowser.open("https://platform.openai.com/api-keys")
        elif self.offline_radio.isChecked():
            QMessageBox.information(self, "提示", "离线模式不需要API密钥")
    def test_connection(self):
        """测试API连接"""
        if self.offline_radio.isChecked():
            return
        
        api_key = self.api_key_entry.text().strip()
        if not api_key:
            QMessageBox.warning(self, "警告", "请输入API密钥")
            return
        
        provider = "deepseek" if self.deepseek_radio.isChecked() else "openai"
        api_url = self.api_url_entry.text().strip()
        
        self.status_label.setText("正在测试连接...")
        self.status_label.setStyleSheet("color: orange;")
        self.test_btn.setEnabled(False)
        
        self.test_worker = APITestWorker(api_url, api_key, provider)
        self.test_worker.finished.connect(self.on_test_finished)
        self.test_worker.start()
    
    def on_test_finished(self, success, message):
        """测试完成回调"""
        self.test_btn.setEnabled(True)
        
        if success:
            self.status_label.setText(f"✓ {message}")
            self.status_label.setStyleSheet("color: green;")
            QMessageBox.information(self, "成功", message)
        else:
            self.status_label.setText(f"✗ {message}")
            self.status_label.setStyleSheet("color: red;")
            QMessageBox.warning(self, "失败", message)
    
    def save_settings(self):
        """保存设置"""
        if self.offline_radio.isChecked():
            self.api_config.settings["provider"] = "local"
        elif self.deepseek_radio.isChecked():
            self.api_config.settings["provider"] = "deepseek"
        else:
            self.api_config.settings["provider"] = "openai"
        
        self.api_config.settings["api_key"] = self.api_key_entry.text().strip()
        self.api_config.settings["api_url"] = self.api_url_entry.text().strip() or None
        self.api_config.settings["temperature"] = self.temperature_slider.value() / 100
        self.api_config.settings["max_tokens"] = self.max_tokens_spin.value()
        self.api_config.settings["enable_context"] = self.enable_context_check.isChecked()
        self.api_config.settings["max_context_length"] = self.context_length_spin.value()
        
        self.api_config.save_settings()
        
        if self.offline_radio.isChecked():
            self.api_client.clear_history()
        
        QMessageBox.information(self, "成功", "设置已保存！")
        self.accept()