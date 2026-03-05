# -*- coding: utf-8 -*-
"""
Created on Sun Sep 21 13:22:51 2025

@author: tarka
"""

from PyQt6.QtWidgets import QLineEdit
from PyQt6.QtCore import QEvent , Qt
from PyQt6.QtGui import QFocusEvent

class DoubleClickable(QLineEdit):
    def __init__(self,*args,**kwargs):
        QLineEdit.__init__(self,*args,**kwargs)
        self.setStyleSheet("background-color:red")
        self.setReadOnly(True)
        self.setStyleSheet("""
    QLineEdit {
        border: none;
        background: transparent;
    }
    QLineEdit:focus {
        border: none;
        background: transparent;
    }
    QLineEdit:hover {
        border: none;
        background: transparent;
    }
""")
        
        return
    
    def event(self,event):
        if event.type() == QEvent.Type.MouseButtonDblClick:
            self.setReadOnly(False)
            self.setFocus()
            self.selectAll()
        return super().event(event)
    
    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.setReadOnly(True)  # Make field uneditable on enter
            self.clearFocus()
            window = self.window()
            window.NameEditRequest()
        super().keyPressEvent(event)  # Pass other keys to base QLineEdit
        return 
    
    
