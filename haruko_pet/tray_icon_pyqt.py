# tray_icon_pyqt.py
import sys
import os
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu, QWidget
from PyQt6.QtGui import QIcon, QAction, QPixmap, QPainter, QColor, QBrush, QPolygon
from PyQt6.QtCore import pyqtSignal, QObject, QTimer, Qt, QPoint


class TrayIconManager(QObject):
    """系统托盘图标管理器（PyQt6版本）"""
    
    # 信号
    show_window_signal = pyqtSignal()
    hide_window_signal = pyqtSignal()
    toggle_window_signal = pyqtSignal()
    quit_app_signal = pyqtSignal()
    open_settings_signal = pyqtSignal()
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.tray_icon = None
        self.is_window_visible = True
        
        self.create_tray_icon()
    
    def create_tray_icon(self):
        """创建托盘图标"""
        # 创建托盘图标
        self.tray_icon = QSystemTrayIcon(self.parent)
        
        # 设置图标
        icon = self.create_default_icon()
        self.tray_icon.setIcon(icon)
        
        # 设置提示文字
        self.tray_icon.setToolTip("晴小姐 - 桌面宠物")
        
        # 创建右键菜单
        self.create_tray_menu()
        
        # 连接信号
        self.tray_icon.activated.connect(self.on_tray_icon_activated)
        
        # 显示托盘图标
        self.tray_icon.show()
    
    def create_default_icon(self):
        """创建默认图标"""
        # 尝试加载图标文件
        icon_paths = ["icon.png", "icon.ico", "images/icon.png", "images/icon.ico"]
        
        for path in icon_paths:
            if os.path.exists(path):
                try:
                    return QIcon(path)
                except:
                    pass
        
        # 如果没有图标文件，创建一个简单的红色心形图标
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 设置画笔和画刷
        painter.setBrush(QBrush(QColor(255, 105, 180)))  # 粉色
        painter.setPen(Qt.PenStyle.NoPen)
        
        # 绘制两个圆组成心形的上半部分
        painter.drawEllipse(20, 16, 24, 24)  # 左圆
        painter.drawEllipse(36, 16, 24, 24)  # 右圆
        
        # 绘制底部三角形 - 使用 QPolygon 和 QPoint
        triangle = QPolygon([
            QPoint(20, 28),
            QPoint(44, 28),
            QPoint(32, 52)
        ])
        painter.drawPolygon(triangle)
        
        painter.end()
        
        return QIcon(pixmap)
    
    def create_tray_menu(self):
        """创建托盘右键菜单"""
        menu = QMenu()
        
        # 显示/隐藏
        self.toggle_action = QAction("显示/隐藏", self.tray_icon)
        self.toggle_action.triggered.connect(self.toggle_window)
        menu.addAction(self.toggle_action)
        
        # 显示窗口
        self.show_action = QAction("显示窗口", self.tray_icon)
        self.show_action.triggered.connect(self.show_window)
        menu.addAction(self.show_action)
        
        # 隐藏窗口
        self.hide_action = QAction("隐藏窗口", self.tray_icon)
        self.hide_action.triggered.connect(self.hide_window)
        menu.addAction(self.hide_action)
        
        menu.addSeparator()
        
        # 打开任务
        task_action = QAction("📋 每日任务", self.tray_icon)
        task_action.triggered.connect(self.open_tasks)
        menu.addAction(task_action)
        
        # 打开聊天
        chat_action = QAction("💬 聊天", self.tray_icon)
        chat_action.triggered.connect(self.open_chat)
        menu.addAction(chat_action)
        
        # 控制面板
        panel_action = QAction("⚙️ 控制面板", self.tray_icon)
        panel_action.triggered.connect(self.open_control_panel)
        menu.addAction(panel_action)
        
        menu.addSeparator()
        
        # 关于
        about_action = QAction("关于", self.tray_icon)
        about_action.triggered.connect(self.show_about)
        menu.addAction(about_action)
        
        # 退出
        quit_action = QAction("退出", self.tray_icon)
        quit_action.triggered.connect(self.quit_app)
        menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(menu)
    
    def on_tray_icon_activated(self, reason):
        """托盘图标被点击"""
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.toggle_window()
        elif reason == QSystemTrayIcon.ActivationReason.Trigger:
            # 单击显示/隐藏
            self.toggle_window()
    
    def toggle_window(self):
        """切换窗口显示/隐藏"""
        if self.parent.isVisible():
            self.hide_window()
        else:
            self.show_window()
    
    def show_window(self):
        """显示窗口"""
        self.parent.show()
        self.parent.raise_()
        self.parent.activateWindow()
        self.is_window_visible = True
        self.update_tooltip("晴小姐 - 桌面宠物")
        
        # 发送显示通知
        self.show_notification("晴小姐", "主人，我回来啦~❤️")
    
    def hide_window(self):
        """隐藏窗口"""
        self.parent.hide()
        self.is_window_visible = False
        self.update_tooltip("晴小姐 - 已隐藏（双击显示）")
    
    def open_tasks(self):
        """打开任务窗口"""
        self.show_window()
        if hasattr(self.parent, 'show_tasks_window'):
            self.parent.show_tasks_window()
    
    def open_chat(self):
        """打开聊天窗口"""
        self.show_window()
        if hasattr(self.parent, 'show_chat_window'):
            self.parent.show_chat_window()
    
    def open_control_panel(self):
        """打开控制面板"""
        self.show_window()
        if hasattr(self.parent, 'toggle_control_panel'):
            # 如果面板已经显示，先隐藏再显示
            if hasattr(self.parent, 'control_panel') and self.parent.control_panel.isVisible():
                self.parent.hide_control_panel()
            self.parent.show_control_panel()
    
    def show_about(self):
        """显示关于信息"""
        from PyQt6.QtWidgets import QMessageBox
        QMessageBox.about(self.parent, "关于晴小姐", 
                         "晴小姐 - 桌面宠物\n版本 2.0\n\n"
                         "一个可爱的病娇桌宠~\n"
                         "会一直陪在你身边❤️\n\n"
                         "功能：\n"
                         "• 摸摸头互动\n"
                         "• 任务系统\n"
                         "• AI对话\n"
                         "• 好感度系统")
    
    def quit_app(self):
        """退出程序"""
        from PyQt6.QtWidgets import QMessageBox
        
        reply = QMessageBox.question(self.parent, "确认退出", 
                                     "确定要退出吗？晴会想你的...",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            self.quit_app_signal.emit()
    
    def show_notification(self, title, message, duration=3000):
        """显示系统通知"""
        if self.tray_icon:
            self.tray_icon.showMessage(title, message, 
                                      QSystemTrayIcon.MessageIcon.Information, duration)
    
    def update_tooltip(self, text):
        """更新提示文字"""
        if self.tray_icon:
            self.tray_icon.setToolTip(text)
    
    def update_affection_tooltip(self, affection):
        """更新好感度显示在提示中"""
        if self.tray_icon:
            self.tray_icon.setToolTip(f"晴小姐 - 好感度: {affection} ❤️")