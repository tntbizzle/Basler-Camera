from PyQt6.QtWidgets import QPushButton, QSlider,QVBoxLayout, QHBoxLayout, QWidget, QGraphicsOpacityEffect
from PyQt6.QtCore import QEvent , Qt
from PyQt6.QtGui import QFocusEvent
from PyQt6.uic.Compiler.qtproxies import QtWidgets


class HoverSlider(QWidget):
    def __init__(self,*args,**kwargs):
        QWidget.__init__(self,*args,**kwargs)

        # Initialize Button #Typically 100 x 30 (W x H)
        height = 30
        self.Button = HoverButton(parent=self)
        self.Button.setMaximumHeight(height)
        self.Button.setMinimumHeight(height)
        # self.Button.setEnabled(False)

        #Initiallize Slider 640 x 480 (W x H)
        self.Slider = QSlider(Qt.Orientation.Horizontal)
        self.Slider.setEnabled(False)
        height = 30
        self.Slider.setMinimumHeight(height)
        self.Slider.setMaximumHeight(height)
        self.Slider.hide()
        self.Slider.setStyleSheet("""QSlider {
        background: rgb(255, 255, 255);
        border: 2px solid rgb(10,10,10);
        border-radius: 5px;
        }""")

        #Layout
        self.VLayout = QHBoxLayout()
        self.VLayout.setSpacing(3)
        self.VLayout.addWidget(self.Slider, alignment=Qt.AlignmentFlag.AlignCenter)
        self.VLayout.addStretch()
        self.VLayout.addWidget(self.Button, alignment=Qt.AlignmentFlag.AlignCenter)
        self.setLayout(self.VLayout)

        return

    def ChangeText(self, text: str) -> None:
        self.Button.setText(text)
        return

    def ButtonClicked(self) -> None:
        self.Slider.setGraphicsEffect(self.invisible)
        return

    def leaveEvent(self, a0) -> None:
        self.Slider.setEnabled(False)
        self.Slider.hide()
        QWidget.leaveEvent(self, a0)
        return

    def value(self) -> int:
        return self.Slider.value()


class HoverButton(QPushButton):
    def __init__(self,*args,**kwargs):
        QPushButton.__init__(self,*args,**kwargs)

        return

    def enterEvent(self, event):
        self.parent().Slider.setEnabled(True)
        self.parent().Slider.show()
        QPushButton.enterEvent(self,event)
        return

    def leaveEvent(self, event):
        QPushButton.leaveEvent(self,event)
        return