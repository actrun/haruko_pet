# test_gif.py
import sys
import os
from PyQt6.QtWidgets import QApplication, QLabel
from PyQt6.QtGui import QMovie
from PyQt6.QtCore import QSize

app = QApplication(sys.argv)

# 检查文件是否存在
gif_path = "images/normal.gif"
print(f"检查路径: {os.path.abspath(gif_path)}")
print(f"文件存在: {os.path.exists(gif_path)}")

if os.path.exists(gif_path):
    label = QLabel()
    label.setFixedSize(200, 200)
    
    movie = QMovie(gif_path)
    print(f"GIF 有效: {movie.isValid()}")
    print(f"GIF 帧数: {movie.frameCount()}")
    
    if movie.isValid():
        movie.setScaledSize(QSize(200, 200))
        label.setMovie(movie)
        movie.start()
        label.show()
        sys.exit(app.exec())
    else:
        print("GIF 文件无效，可能已损坏")
else:
    print("GIF 文件不存在")