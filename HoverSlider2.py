from PyQt6.QtWidgets import QPushButton, QSlider, QVBoxLayout, QHBoxLayout, QWidget, QGraphicsOpacityEffect, QMainWindow
from PyQt6.QtCore import QEvent , Qt, QPoint
from PyQt6.QtGui import QFocusEvent
from PyQt6.uic.Compiler.qtproxies import QtWidgets


class HoverButton(QPushButton):
    def __init__(self, *args, **kwargs):
        QPushButton.__init__(self, *args, **kwargs)
        self.Slider = None
        self.TrueParent = self.parent()
        self.TruePosition = self.pos()
        self.FindMainWindow()
        return

    def enterEvent(self, event):
        self.SpawnSlider()
        QPushButton.enterEvent(self,event)
        return

    def leaveEvent(self, event):
        QPushButton.leaveEvent(self,event)
        return

    def SpawnSlider(self):
        self.Slider = QSlider(self.TrueParent)
        global_pos = self.mapToGlobal(self.geometry().bottomLeft())
        main_window_pos = self.TrueParent.mapFromGlobal(global_pos)
        self.Slider.move(main_window_pos)
        self.Slider.show()
        return

    def FindMainWindow(self):
        while not (str(type(self.TrueParent)) == "<class '__main__.SingleCameraWindow'>"):
            self.TrueParent = self.TrueParent.parent()
            # self.TruePosition = self.TruePosition + self.TrueParent.pos()
        # print(f'{type(self.TrueParent)}')
        return