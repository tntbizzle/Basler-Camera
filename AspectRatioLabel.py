from PyQt6.QtWidgets import QWidget, QLabel
from PyQt6.QtCore import QEvent , Qt, QSize
from PyQt6.QtGui import QFocusEvent, QPixmap , QImage
from PyQt6.uic.Compiler.qtproxies import QtWidgets
import numpy as np

class AspectRatioLabel(QLabel):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.pixmap = None
        self.img = None
        return

    def giveImage(self, img):
        self.img = img
        height, width = self.img.shape
        qimg = QImage(self.img.data, width, height, width, QImage.Format.Format_Grayscale8)
        self.pixmap = QPixmap.fromImage(qimg).scaledToWidth(self.width())
        self.setMaximumHeight(self.pixmap.height())
        self.setMinimumHeight(self.pixmap.height())
        super().setPixmap(self.pixmap)
        return


    def resizeEvent(self, event):
        if self.img is not None:
            self.giveImage(self.img)
        super().resizeEvent(event)
        return