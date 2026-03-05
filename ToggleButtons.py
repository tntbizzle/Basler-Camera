from PyQt6.QtWidgets import QPushButton
from PyQt6.QtCore import QEvent , Qt
from PyQt6.QtGui import QFocusEvent , QIcon, QMovie

class ToggleButton(QPushButton):
    def __init__(self,*args,**kwargs):
        QPushButton.__init__(self,*args,**kwargs)
        self.Active = False
        self.ActiveFunction = None
        self.OfflineFunction = None
        self.offIcon = None
        self.onIcon = None
        self.clicked.connect(self.SwitchState)
        return

    def SwitchState(self):
        if self.Active:
            self.Active = False
            if self.offIcon: self.ChangeIcon(self.offIcon)
            if self.OfflineFunction: self.OfflineFunction()
        else:
            self.Active = True
            if self.onIcon: self.ChangeIcon(self.onIcon)
            if self.ActiveFunction: self.ActiveFunction()
        return

    def ChangeIcon(self,icon):
        if isinstance(self.offIcon, QMovie): self.offIcon.stop()
        if isinstance(self.onIcon, QMovie): self.onIcon.stop()

        if isinstance(icon,QIcon): self.setIcon(icon)
        else: self.AnimateIcon(icon)
        return

    def AnimateIcon(self, movie):
        movie.frameChanged.connect(lambda: self.setIcon(QIcon(movie.currentPixmap())))
        movie.start()
        return

    def setActiveIcon(self,icon:QIcon):
        self.onIcon = icon
        return

    def setOffIcon(self,icon:QIcon):
        self.offIcon = icon
        return

    def setActiveFunction(self,func):
        self.ActiveFunction = func
        return

    def setOfflineFunction(self,func):
        self.OfflineFunction = func
        return

