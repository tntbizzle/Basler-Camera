import pyqtgraph as pg
from PyQt6 import  QtCore
from PyQt6.QtWidgets import QWidget, QLabel
from PyQt6.QtCore import QEvent , Qt, QSize , QRectF, Signal
from PyQt6.QtGui import QFocusEvent, QPixmap , QImage
from PyQt6.uic.Compiler.qtproxies import QtWidgets
import numpy as np
import time
from matplotlib.pyplot import autoscale


class AspectRatioGrapher(pg.PlotWidget):
    CutsActivity = Signal(bool)
    def __init__(self, *args, **kwargs):
        pg.setConfigOption('background', 'w')
        super().__init__(*args, **kwargs)
        self.img = None
        self.background = None
        self.item = pg.ImageItem()

        self.Active = False
        self.hideAxis('bottom')
        self.hideAxis('left')
        self.getViewBox().setAspectLocked(True)
        self.setBackground((50,50,50))

        self.scene().sigMouseClicked.connect(self.mouseClick)
        # self.scene().sigDoubleClick.connect(self.mouseDoubleClick)

        self.x = None
        self.y = None

        self.thresh = 0.5
        self.xcut= None
        self.ycut = None

        self.num = 10
        self.sxy = [5000,3000]

        self.last_click_time = time.monotonic()
        self.DoubleClickActive = False

        self.xaxis = None
        self.yaxis = None
        self.XX = None
        self.YY = None
        return

    def MysetImage(self, img):
        self.clear()
        self.img = img
        if self.xaxis is None:
            self.xaxis = np.linspace(1, self.img.shape[0], self.img.shape[0])
            self.yaxis = np.linspace(1, self.img.shape[1], self.img.shape[1])
            self.XX,self.YY = np.meshgrid(self.xaxis, self.yaxis)
        if self.background is not None:
            self.img = self.img - self.background
            print(f'Max of img: {np.max(self.img)} Max of background {np.max(self.background)}')
        if len(self.img.shape) != 2:
            self.img = np.transpose(self.img,(1,0,2))
        else:
            self.img = np.flipud(np.transpose(self.img))
        self.sxy = self.img.shape
        self.item.setImage(self.img,autoLevels=False)
        self.addItem(self.item)
        if self.Active:
            # if self.DoubleClickActive: self.x , self.y = self.AveragePixelPosition(self.img)
            if self.DoubleClickActive:
                self.x,self.y = self.AveragePixelPosition(self.img)
            self.Cuts()
            self.crosshairs()
            self.PlotThreshBounds()
        return

    def mouseClick(self, ev):
        if self.img is None:
            return
        t2 = time.monotonic()
        if (t2 - self.last_click_time) < 0.3:
            self.last_click_time = t2
            self.DoubleClick(ev)
            return
        self.DoubleClickActive = False
        self.last_click_time = t2
        pos  = ev.scenePos()
        img_coords = self.item.mapFromScene(pos)
        self.sxy = self.img.shape
        xx = img_coords.x()
        yy = img_coords.y()
        if (0 < xx < self.sxy[0]) and (0 < yy < self.sxy[1]):
            self.x = round(xx)
            self.y = round(yy)
            self.CutsActivity.emit(True)
            self.Active = True
        return

    def DoubleClick(self,ev):
        if self.img is None:
            return
        pos = ev.scenePos()
        self.DoubleClickActive = True
        return

    def Cuts(self) :
        if self.img is not None:

            #simulate x cut
            x = np.linspace(1,self.img.shape[0],self.img.shape[0])
            if self.img.ndim == 2:
                self.xcut = np.sum(self.img[:,self.y - self.num //2 : self.y + self.num //2] , 1)
            else:
                self.xcut = np.sum(self.img[:, self.y - self.num // 2: self.y + self.num // 2,:], 1)
                self.xcut = np.sum(self.xcut, 1)

            self.xcut = self.Norm(self.xcut) * 0.2* self.sxy[1]
            self.plot(x,self.xcut,pen=pg.mkPen('w', width=1))  # red line, width=2

            #simulate y cut
            y = np.linspace(1, self.img.shape[1], self.img.shape[1])
            if self.img.ndim == 2:
                self.ycut = np.sum(self.img[self.x - self.num //2 : self.x + self.num //2,:] , 0)
            else:
                self.ycut = np.sum(self.img[self.x - self.num // 2: self.x + self.num // 2,:,:], 0)
                self.ycut = np.sum(self.ycut, 1)
            # x = self.NormToArea(x,y) * 100_000
            self.ycut = self.Norm(self.ycut)* 0.2* self.sxy[0]
            self.plot(self.ycut, y, pen=pg.mkPen('w', width=1))  # red line, width=2

        return

    def PlotThreshBounds(self):
        thresh = self.thresh

        x = np.linspace(1, self.img.shape[0], self.img.shape[0])
        NormX = self.Norm(self.xcut)
        xOver = self.xcut[ NormX > thresh]
        xlim = x[NormX > thresh]
        y = np.linspace(1, self.img.shape[1], self.img.shape[1])
        NormY = self.Norm(self.ycut)
        yOver = self.ycut[ NormY > thresh]
        ylim = y[ NormY > thresh]

        scatter1 = pg.ScatterPlotItem([xlim[-1] , xlim[0]]  , [xOver[-1], xOver[0] ] ,brush=pg.mkBrush(0, 255, 0, 255)  )
        scatter2 = pg.ScatterPlotItem([yOver[-1], yOver[0]] , [ylim[-1] , ylim[0]],brush=pg.mkBrush(255, 0, 0, 255)  )

        self.addItem(scatter1)
        self.addItem(scatter2)
        return

    def crosshairs(self):
        if self.DoubleClickActive: dash_pen = pg.mkPen(color=(0, 0, 255), width=1, style=Qt.PenStyle.DashLine)
        else: dash_pen = pg.mkPen(color=(255, 0, 0), width=1, style=Qt.PenStyle.DashLine)

        xline = [0, self.sxy[0]]
        xheight = [self.y , self.y]
        self.plot(xline,xheight , pen = dash_pen)

        yline = [self.x, self.x]
        yheight = [0, self.sxy[1]]
        self.plot(yline, yheight, pen=dash_pen)
        return

    def AveragePixelPosition(self,img):
        xsum = np.sum(img,1)
        ysum = np.sum(img,0)
        xind = np.linspace(1, self.sxy[0], self.sxy[0],dtype=int)
        yind = np.linspace(1, self.sxy[1], self.sxy[1],dtype=int)
        xavg = round(np.average(xind,weights=xsum))
        yavg = round(np.average(yind,weights=ysum))
        return xavg,yavg

    def NormToArea(self,data,x= None):
        if x is None:
            area = np.trapz(data)
        else:
            area = np.trapz(data,x)
        return data/area

    def Norm(self,data):
        if np.max(data) == 0:
            return data
        return data/np.max(data)

    def GiveData(self):
        data = {}
        data['x'] = self.x
        data['y'] = self.y
        data['thresh'] = self.thresh
        data['DoubleClickActive'] = self.DoubleClickActive
        data['Active'] = self.Active
        return data

    def RecieveData(self,data):
        self.x = data['x']
        self.y = data['y']
        self.thresh = data['thresh']
        self.DoubleClickActive = data['DoubleClickActive']
        self.Active = data['Active']
        return

    if __name__ == '__main__':
        print('Wrong app')
