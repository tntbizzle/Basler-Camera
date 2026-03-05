# -*- coding: utf-8 -*-
"""
Created on Fri Sep 19 10:07:14 2025

@author: tarka
"""

from PyQt6 import QtWidgets,uic
import pyqtgraph as pg
import sys
import os
from pathlib import Path
from tkinter import filedialog
from BaslerLoggerAll import BaslerCam
from PyQt6.QtWidgets import QApplication, QLabel, QWidget, QLineEdit, QVBoxLayout, QDialog , QFileDialog
from PyQt6.QtCore import QTimer, Qt, QSize , pyqtSignal
from PyQt6.QtGui import QImage, QPixmap, QIcon, QIntValidator, QDoubleValidator, QMovie,QShortcut, QKeySequence, QColor
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
# from matplotlib import Figure
import numpy as np
from PIL import Image
import time
import datetime
from DoubleClickable import DoubleClickable
from HoverSlider import  HoverSlider
from HoverSlider2 import HoverButton
from AspectRatioGrapher import AspectRatioGrapher
from ToggleButtons import ToggleButton
# from pyqtgraph import ImageItem
import json


class SingleCameraWindow(QtWidgets.QMainWindow):
    def __init__(self,cameraName,mainWindow):
        super().__init__()
        self.now = None
        self.GainHoverSlider: HoverSlider = HoverSlider()
        self.MainV : QVBoxLayout = QVBoxLayout()
        self.CameraNameEditor : DoubleClickable = DoubleClickable()
        self.centralWidget :QVBoxLayout = QVBoxLayout()
        self.ImageLabel : pg.PlotWidget = pg.PlotWidget()
        # self.ImageLabel : QLabel = QLabel()
        self.LoggingButton : ToggleButton = ToggleButton()
        uic.loadUi('BaslerWindowGrapher.ui',self)
        
        self.cameraName = cameraName
        self.CameraNameEditor.setText(cameraName)
        self.CameraNameEditor.setFrame(False)


        self.mainWindow = mainWindow

        
        self.SerialNumber = BaslerCam.GetSerialNumberFromName(self.cameraName)
        self.Camera = BaslerCam(self.SerialNumber)
        self.ExposureTime = 100_000
        self.Camera.setExposureTime(self.ExposureTime)
        self.Camera.SetImageFormat('Mono8')
        self.AvailableFormats = self.Camera.AvailableFormats()

        #Hover Sliders
        self.GainHoverSlider.ChangeText('Gain')
        self.GainHoverSlider.Slider.valueChanged.connect(self.update_Gain)
        self.TempGainSlider.valueChanged.connect(self.update_GainTemp)

        #Assign button commands
        self.StreamButton.clicked.connect(self.StreamButtonClicked)
        self.SingleCaptureButton.clicked.connect(self.SinglePhoto_button)
        self.SaveButton.clicked.connect(self.SaveButton_clicked)
        self.RecordButton.clicked.connect(self.RecordButton_clicked)
        self.HideCutsMenuButton.clicked.connect(self.HideCutsMenuButton_clicked)
        self.SettingsButton.clicked.connect(self.SettingsButton_clicked)
        self.backgroundButton.clicked.connect(self.BackgroundButton_clicked)





        #Load Icons
        self.StopIcon = QIcon(QPixmap("StopIcon.png"))
        self.StreamingIcon = QIcon(QPixmap("VideoIcon.jpg"))
        self.StartRecordingIcon = QIcon(QPixmap("StartRecordingIcon.jpg"))
        self.StopRecordingIcon = QIcon(QPixmap("StopRecordingIcon.png"))
        self.LoggingIcon = QIcon(QPixmap("LoggingIcon.png"))

        # Editing toggle buttons
        self.LoggingButton.setActiveIcon(self.StopIcon)
        self.LoggingButton.setOffIcon(self.LoggingIcon)
        self.LoggingButton.setActiveFunction(self.RequestLoggingInfo)
        self.LoggingButton.setOfflineFunction(self.StopLogging)

        self.FullScreenButton.setActiveFunction(self.EnterFullScreen)
        self.FullScreenButton.setOfflineFunction(self.EnterFullScreen)
        # self.FullScreenButton.hide()
        
        #Status variables
        self.isStreaming = False
        self.isRecording = False
        self.isFullScreen = False
        self.folder = Path.cwd() #This is the default working folder. It'll be changed when we import json
        self.LogFolder = Path.cwd()
        self.img = None
        self.RecordInt = 0

        #Timer for streaming
        self.timer = QTimer()
        self.Rectimer = QTimer()
        self.LogTimer = QTimer()
        self.LogSeconds:int = 600
        self.timer.timeout.connect(self.update_frame)
        self.Rectimer.timeout.connect(self.RecordCycle)
        self.LogTimer.timeout.connect(self.LogSave)

        #Validator
        self.mmperPxInput.setValidator(QDoubleValidator())

        #Live Diameters Sub-menu
        self.nDiameters = 10
        self.thresh = 0.5
        self.DiameterModeBox.currentIndexChanged.connect(self.DiameterModeChanged)
        self.xdiameters = np.array(range(self.nDiameters),dtype=float)
        self.ydiameters = np.array(range(self.nDiameters),dtype=float)
        self.CutsMenu.hide()

        self.ImageLabel.CutsActivity.connect(self.ShowCutsMenu)

        #JSON
        self.iconfig = None
        self.InitializeConfig()
        self.JSONTimer = QTimer()
        self.JSONTimer.timeout.connect(self.JSONSaveTimer)
        self.JSONTimer.start(2*1_000)
        return

    def ShowCutsMenu(self):
        self.CutsMenu.show()
        return

    def EnterFullScreen(self):
        self.mainWindow.FullScreenMode(self.SerialNumber)
        return

    def ExitFullScreen(self):
        self.showNormal()
        return

    def BackgroundButton_clicked(self):
        if self.img is None: self.SinglePhoto_button()
        self.ImageLabel.background = self.img
        return

    def SettingsButton_clicked(self):
        settings_window = SettingsWindowClass(self)
        settings_window.show()
        return

    def InitializeConfig(self):
        data = self.mainWindow.configs
        if self.SerialNumber in data:
            self.iconfigs = data[self.SerialNumber]
            self.ApplySettings()
        else:
            self.WriteDefaults()
            self.mainWindow.configs[self.SerialNumber] = self.iconfigs
            with open("config.json", "w", encoding="utf-8") as f:
                json.dump(self.mainWindow.configs, f, indent=2)
        return

    def JSONSaveTimer(self):
        if (self.mmperPxInput.text() is None) | (not self.mmperPxInput.text() == '')  : self.iconfigs["mmPerPx"]= float(self.mmperPxInput.text())
        self.iconfigs["Gain"] = self.TempGainSlider.value()
        self.iconfigs["diameterMode"] = self.DiameterModeBox.currentText()
        self.updateJSON()
        return

    def WriteDefaults(self):
        self.iconfigs = {}
        self.iconfigs["Gain"] =0
        self.iconfigs["ExposureTime"] = self.ExposureTime
        self.iconfigs["nDiameters"] = self.nDiameters
        self.iconfigs["diameterMode"] = "FWHM"
        self.iconfigs["mmPerPx"] = 0.005
        self.iconfigs["LogSeconds"] = self.LogSeconds

    def HideCutsMenuButton_clicked(self):
        self.CutsMenu.hide()
        self.ImageLabel.Active = False
        return

    def RecordButton_clicked(self,folder = None):
        if self.isStreaming: self.StreamButtonClicked()
        if self.isRecording:
            self.isRecording = False
            self.RecordButton.setIcon(self.StartRecordingIcon)
            self.StopRecording()
            return
        self.isRecording = True
        self.RecordButton.setIcon(self.StopRecordingIcon)
        self.StartRecording(folder)
        return

    def datetimeToString(self,now:datetime.datetime):
        return now.strftime('%Y%m%d-%H%M%S')

    def StartRecording(self,folder):
        if not folder:
            self.folder = QFileDialog.getExistingDirectory(self, "Select folder to record to")
        else: self.folder = folder
        if self.folder == "":
            print("Cancelled")
            if self.ImageLabel.Active: self.RecordButton_clicked() #Turn off recording if state was active, and we meant to cancel.
            return
        self.now = datetime.datetime.now()

        self.Camera.StartStreaming()
        self.Rectimer.start(100)  # ms 10Hz default

        return

    def StopRecording(self):
        self.isRecording = False
        self.Camera.StopStreaming()
        self.Rectimer.stop()
        self.RecordInt = 0
        return

    def RecordCycle(self):
        self.update_frame()
        filename = self.cameraName.replace(" ","")+"_" + self.datetimeToString(self.now) + "_" + str(self.RecordInt)
        self.RecordInt += 1
        image = Image.fromarray(self.img)
        image.save(self.folder + "/" + filename +".tiff")
        return

    def NameEditRequest(self):
        newName = self.CameraNameEditor.text()
        self.cameraName = newName
        
        #Change the camera name
        self.Camera.ChangeName(newName)
        print('Camera name changed to ' + str(self.Camera.GetUserFriendlyName()))
        if self.Camera.Type == "BaslerUsb":
            

            self.mainWindow.Refresh()
        
        return

    def SaveButton_clicked(self):
        if self.img is None: return
        self.timer.stop()
        file = filedialog.asksaveasfilename( defaultextension= ".tiff",
                                         filetypes=[("TIFF","*.tiff"),("png","*.png"),("jpg","*.jpg")],
                                         title="Save Image")
        if file == "":
            self.timer.start()
            return
        path = Path(file)
        folder = path.parent
        name = path.stem
        extension = path.suffix
        # print(f'File is {folder} / {name}{extension}')

        image = Image.fromarray(self.img)
        image.save(folder / f"{name}{extension}")


        self.timer.start()
        return

    def update_Gain(self):
        self.Camera.SetGain(self.GainHoverSlider.Slider.value())
        return

    def update_GainTemp(self):
        self.Camera.SetGain(self.TempGainSlider.value())
        return

    def SinglePhoto_button(self):
        if self.isStreaming:
            self.StreamButtonClicked()
        self.SinglePhoto()
        return

    def SinglePhoto(self):
        self.img = self.Camera.SinglePhoto()
        self.ImageLabel.MysetImage(self.img)
        return
    
    def StreamButtonClicked(self):
        if self.isStreaming == True:
            self.isStreaming = False
            self.StreamButton.setIcon(self.StreamingIcon)
            self.StopStreaming()
            
            return
        self.isStreaming = True
        self.StreamButton.setIcon(self.StopIcon)
        self.StreamButton.setIconSize(QSize(30,30))
        self.StartStreaming()
        return

    def RequestLoggingInfo(self):
        self.LogFolder = filedialog.askdirectory()
        InputWindow: TimeInputWindow = TimeInputWindow(self)

        if InputWindow.exec() == 1:  # Wait for user
            # self.LogSeconds = InputWindow.getValue()
            self.LogSeconds = InputWindow.getValue()
            self.StartLogging()
            self.writeToSetting('LogSeconds',self.LogSeconds)
        else:
            print('Rejected')
        return

    def StartLogging(self):
        if self.isRecording:
            self.RecordButton_clicked()
        if not self.isStreaming:
            self.StreamButtonClicked()

        self.LogTimer.start(self.LogSeconds*1000)

        self.writeToSetting("LogSeconds",self.LogSeconds)

        return

    def LogSave(self):
        now = datetime.datetime.now()
        filename = self.cameraName.replace(" ","")+"_" + self.datetimeToString(now) + ".tiff"
        print(filename)
        image = Image.fromarray(self.img)
        image.save(self.LogFolder + "/" + filename)
        return

    def StopLogging(self):
        self.LogTimer.stop()
        print('Stopping Logging')
        return

    def isLogging(self):
        return self.LoggingButton.Active
    
    def StopStreaming(self):
        self.Camera.StopStreaming()
        self.timer.stop()
        return
    
    def StartStreaming(self):
        self.Camera.StartStreaming()
        self.timer.start(int(self.ExposureTime/1000)) #ms 10Hz default
        return
    
    def update_frame(self):
        if self.isStreaming | self.isRecording:
            self.img = self.Camera.GetImage()
            if self.img is None: return
            if not self.isFullScreen: #If  NOT full screen, send image to Label as normal
                self.ImageLabel.MysetImage(self.img)
                if self.ImageLabel.Active: self.updateDiameters()
            else: #If it is, send to main window to handle
                self.mainWindow.update_frameFS(self.img,self.SerialNumber)
        return

    def updateDiameters(self):
        xcut = self.ImageLabel.xcut
        ycut = self.ImageLabel.ycut
        if self.mmperPxInput.text() == '': return
        mm= float(self.mmperPxInput.text())
        x = np.array(range(xcut.size)) *mm
        y = np.array(range(ycut.size)) *mm
        thresh = self.thresh
        xdiameter = self.GetSize(xcut,x,thresh)
        ydiameter = self.GetSize(ycut, y, thresh)

        self.xdiameters = np.roll(self.xdiameters, -1)
        self.ydiameters = np.roll(self.ydiameters, -1)
        self.xdiameters[-1] = xdiameter
        self.ydiameters[-1] = ydiameter

        self.XDiameterLabel.setText(f'X Diameter = {round(self.xdiameters.mean(),3)} mm')
        self.YDiameterLabel.setText(f'Y Diameter = {round(self.ydiameters.mean(),3)} mm')
        return

    def DiameterModeChanged(self):
        mode = self.DiameterModeBox.currentText()
        match mode:
            case "FWHM":
                self.thresh = 0.5
                self.ImageLabel.thresh = 0.5
            case "1/e":
                self.thresh = 0.3679
                self.ImageLabel.thresh = 0.3679
            case "1/e2":
                self.thresh = 0.135
                self.ImageLabel.thresh = 0.135
        self.writeToSetting("diameterMode", mode)
        return

    def GetSize(self,data,x,thresh):
        Normed = self.Norm(data)
        x2 = x[Normed>thresh]
        if len(x2) < 2: return 0
        return x2[-1] - x2[0]

    def Norm(self,data):
        if np.max(data) == 0: return data
        data2 = data-min(data)
        return data2/np.max(data2)

    def closeEvent(self, a0):
        self.mainWindow.DisableCamera(self)
        self.isStreaming = False
        self.isRecording = False
        self.Camera.Close()
        return

    def ApplySettings(self):
        # print('Applying Settings')
        self.Camera.SetGain(self.iconfigs["Gain"])
        self.TempGainSlider.setValue(round(self.iconfigs["Gain"]))
        # print(f'Gain slider JSON value = {self.iconfigs["Gain"]}')

        self.ExposureTime = self.iconfigs["ExposureTime"]
        self.Camera.setExposureTime(self.ExposureTime)

        self.nDiameters = self.iconfigs["nDiameters"]

        self.DiameterModeBox.setCurrentText(self.iconfigs["diameterMode"])

        self.mmperPxInput.setText(str(self.iconfigs["mmPerPx"]))

        self.LogSeconds = self.iconfigs["LogSeconds"]
        return

    def writeToSetting(self,setting,value):
        self.iconfigs[setting] = value
        self.updateJSON()
        return

    def updateJSON(self):
        self.mainWindow.configs[self.SerialNumber] = self.iconfigs
        with open("config.json", "w", encoding="utf-8") as f:
            json.dump(self.mainWindow.configs, f, indent=2)
        return

class BaslerSelectionClass(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        uic.loadUi('BaslerSelectionWindow.ui',self)
        
        #Getting all detectable camera

        self.SerialNumbers = BaslerCam.AllSerialNumbers()
        self.UserNames = BaslerCam.AllUserNames()
        self.ListDict = BaslerCam.GetSurveyedList()
        # self.NameAndNumber = self.UserNames + "_" + self.SerialNumbers
        self.NameAndNumber = BaslerCam.AllUserNamesAndNumbers()
        # self.SerialNumberBox.addItems(self.NameAndNumber)

        ii = 0
        for sernum in self.ListDict:
            self.SerialNumberBox.addItem(self.ListDict[sernum]['UserNameAndNumber'])
            self.ListDict[sernum]['ComboIndex'] = ii


            #Highlight red if camera is busy
            if self.ListDict[sernum]['Busy'] == True:
                self.SerialNumberBox.setItemData(ii, QColor("red"), Qt.ItemDataRole.BackgroundRole)

            ii += 1
        
        #Track active cameras
        self.ActiveCameras: list[int] = [] #List of cameras by number
        self.OpenedWindows = [] #window objects
        self.WindowToComboBoxInd = {}

        #Get Icons and gifs
        self.RecordIdleIcon  = QIcon(QPixmap("RecordStill.gif"))
        self.ActiveRecordingIcon = QMovie("Record2.gif")
        
        #Assign button commands
        self.OpenButton.clicked.connect(self.OpenPressed)
        self.RefreshButton.clicked.connect(self.Refresh)


        #Assign Record Button Toggle stuff
        self.RecordAllButton.ActiveFunction = self.RecordAll_TurnOn
        self.RecordAllButton.OfflineFunction = self.RecordAll_TurnOff
        self.RecordAllButton.onIcon = self.ActiveRecordingIcon
        self.RecordAllButton.offIcon = self.RecordIdleIcon

        #Shared buttons
        self.AllCamerasFrame.hide()
        self.folders = []

        self.FS_window = None

        #JSON
        self.configs = {}
        self.InitializeJSON()
        # print(f'Config: {self.configs}')

        self.setMaximumHeight(87)
        return

    def Refresh(self):
        self.SerialNumberBox.clear()
        self.ListDict = BaslerCam.GetSurveyedList()
        ii = 0
        for sernum in self.ListDict:
            self.SerialNumberBox.addItem(self.ListDict[sernum]['UserNameAndNumber'])
            self.ListDict[sernum]['ComboIndex'] = ii

            # Highlight red if camera is busy
            if self.ListDict[sernum]['Busy'] == True:
                self.SerialNumberBox.setItemData(ii, QColor("red"), Qt.ItemDataRole.BackgroundRole)

            ii += 1
        return

    def RecordAll_TurnOn(self):
        share_root_state = self.RootFolderCheckBox.isChecked()
        self.RootFolderCheckBox.setEnabled(False)
        if share_root_state:
            self.folders.append(self.getSharedFolder())
            for window in self.OpenedWindows:
                #Set up recording and folders for each camera here
                newFolder = os.path.join(self.folders[0], window.cameraName)
                os.makedirs(newFolder, exist_ok=True)
                window.RecordButton_clicked(newFolder)
        else:
            self.folders.append(self.getIndividualFolders())
            for window,folder in zip(self.OpenedWindows, self.folders):
                window.RecordButton_clicked(folder)
        return

    def RecordAll_TurnOff(self):
        self.RootFolderCheckBox.setEnabled(True)
        for window in self.OpenedWindows:
            window.RecordButton_clicked()
        self.folders = []
        return

    def getSharedFolder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select shared root folder")
        return folder

    def getIndividualFolders(self):
        for window in self.OpenedWindows:
            newFolder = QFileDialog.getExistingDirectory(self, f'Select folder for {window.cameraName}')
            self.folders.append(newFolder)
            print(f'Selected folder: {newFolder}')
        return

    def InitializeJSON(self):
        filename = "config.json"
        if not os.path.exists(filename):
            # File does not exist, create with default content
            with open(filename, "w", encoding="utf-8") as f:
                json.dump({}, f)
            print("File created.")
        else:
            with open(filename, "r", encoding="utf-8") as f:
                self.configs = json.load(f)
            print("File already exists.")
        return
    
    def OpenPressed(self):
        #Check if current selected camera is already opened
        # selected_sernum = int(BaslerCam.GetSerialNumberFromName(self.SerialNumberBox.currentText()))
        selected_sernum = self.GetSeralNumberFromComboBox()
        if self.ListDict[selected_sernum]['Busy'] == True:
            self.DetailsLabel.setText(f'Camera {selected_sernum} is occupied by another program')
            return

        self.DetailsLabel.setText(f'Camera {selected_sernum} opening...')
        matched = 0
        for activeCam in self.ActiveCameras:
            if activeCam == selected_sernum:
                matched = 1
        if matched == 1:
            self.DetailsLabel.setText(f'Camera {selected_sernum} is already opened')
            return
        
        self.ActiveCameras.append(selected_sernum)
        if len(self.ActiveCameras) >1 :
            self.AllCamerasFrame.show()
            self.setMaximumHeight(146)
        self.OpenCamera(self.ListDict[selected_sernum]['UserName'])
        self.DetailsLabel.setText(f'Camera {selected_sernum} opened')

        return

    def GetSeralNumberFromComboBox(self):
        current_text = self.SerialNumberBox.currentText()
        for sernum in self.ListDict:
            if current_text == self.ListDict[sernum]['UserNameAndNumber']:
                return sernum
        return 0
    
    def OpenCamera(self,UserName):
        # window = SingleCameraWindow(self.SerialNumberBox.currentText(),self)
        window = SingleCameraWindow(UserName, self)
        window.setWindowTitle(self.SerialNumberBox.currentText())
        window.show()
        self.OpenedWindows.append(window)
        
        return
    
    def closeEvent(self, a0):
        for window in self.OpenedWindows:
            window.Camera.Close()
        QApplication.closeAllWindows()
        return
    
    def DisableCamera(self,window):
        for iwindow,icamera in zip(self.OpenedWindows,self.ActiveCameras):
            #Active cameras is int list of serial numbers
            if iwindow == window:
                self.ActiveCameras.remove(str(iwindow.SerialNumber))
                self.OpenedWindows.remove(iwindow)
                self.DetailsLabel.setText(f'Camera {window.cameraName} closed')

        if len(self.OpenedWindows)<2:
            self.AllCamerasFrame.hide()
            self.setMaximumHeight(87)
            self.resize(413,87)
        return

    def FullScreenMode(self,sernum):
        #First, get a list of all windows actively streaming atm
        streaming_serials = []
        GraphingData = {}
        mmPerPxs = []
        names = []
        current_idx = 0
        for i_window , i  in zip(self.OpenedWindows,range(len(self.OpenedWindows))):
            if i_window.isStreaming| i_window.isRecording:
                iserial = i_window.SerialNumber
                streaming_serials.append(iserial)
                GraphingData[iserial] = {}
                GraphingData[iserial] = i_window.ImageLabel.GiveData()
                mmPerPxs.append(float(i_window.mmperPxInput.text()))
                i_window.isFullScreen = True
                names.append(i_window.cameraName)

                if i_window.SerialNumber == sernum: #Check who called us in this list. They get priority to the screen
                    current_idx = i
        if len(streaming_serials) == 0:
            return
        self.FS_window = FullScreenWindow(self,current_idx,streaming_serials,names,mmPerPxs,GraphingData)
        self.FS_window.GainSliderMove.connect(self.GainSliderMoved)
        self.FS_window.showFullScreen()
        return

    def exitFS(self):
        GraphingData = self.FS_window.GraphingData
        # serials = self.FS_window.SerialNumbers.streaming_serials
        for window in self.OpenedWindows:
            window.ImageLabel.RecieveData(GraphingData[window.SerialNumber])
            window.isFullScreen = False

        self.FS_window.close()
        return

    def GainSliderMoved(self,sernum,value):
        for window in self.OpenedWindows:
            if window.SerialNumber == sernum: window.TempGainSlider.setValue(round(value))
        return

    def update_frameFS(self,img,sernum):
        if not sernum == self.FS_window.streaming_serials[self.FS_window.current_idx]: return
        self.FS_window.setImage(img)
        return
    
    def ChangeCameraName(self,new,window):
        # for i in range(len(self.OpenedWindows)):
        #     if self.OpenedWindows[i] == window:
        #         self.SerialNumberBox.setItemText(i,new)
        self.Refresh()
        return

class TimeInputWindow(QtWidgets.QDialog):
    def __init__(self,parent= None):
        super().__init__(parent)
        uic.loadUi('TimeInput.ui',self)
        self.totalseconds = self.parent().LogSeconds
        self.secondsToInput()

        self.DialogButton.accepted.connect(self.accept)
        self.DialogButton.rejected.connect(self.reject)

        self.hour.setValidator(QIntValidator())
        self.minute.setValidator(QIntValidator())
        self.second.setValidator(QIntValidator())

        self.minute.setFocus()
        self.minute.selectAll()
        return

    def secondsToInput(self):
        self.hour.setText(str(self.totalseconds//3600))
        self.minute.setText(str((self.totalseconds % 3600) // 60))
        self.second.setText(str(self.totalseconds % 60))
        return

    def getValue(self):
        Hours = self.hour.text()
        if Hours == '':
            Hours = 0
        else:
            Hours = int(Hours)

        Minutes = self.minute.text()
        if Minutes == '':
            Minutes = 0
        else:
            Minutes = int(Minutes)

        Seconds = self.second.text()
        if Seconds == '':
            Seconds = 0
        else:
            Seconds = int(Seconds)
        return int(Hours * 3600) + int(Minutes * 60) + int(Seconds)

class SettingsWindowClass(QtWidgets.QMainWindow):
    def __init__(self,parent=None):
        super().__init__(parent)
        uic.loadUi('Settings.ui', self)

        #Button Commands
        self.CancelButton.clicked.connect(self.Cancel_clicked)
        self.SettingsApply.clicked.connect(self.SettingsApply_clicked)

        #Apply Current Settings to Entries
        p=self.parent()
        self.ExposureTimeInput.setText(str(p.ExposureTime//1000))
        self.DiameterN.setText(str(p.nDiameters))

        #Validators
        self.ExposureTimeInput.setValidator(QIntValidator())
        self.DiameterN.setValidator(QIntValidator())
        return

    def Cancel_clicked(self):
        self.close()
        return

    def SettingsApply_clicked(self):
        p = self.parent()
        p.ExposureTime = int(self.ExposureTimeInput.text())*1000
        p.Camera.setExposureTime(p.ExposureTime)
        #Need to reset the Qtimer

        p.nDiameters = int(self.DiameterN.text())
        p.ImageLabel.num = p.nDiameters
        p.writeToSetting("nDiameters",p.nDiameters)
        p.writeToSetting("ExposureTime",p.ExposureTime)

        self.close()
        return

class FullScreenWindow(QtWidgets.QMainWindow):
    GainSliderMove = pyqtSignal(str,int)
    def __init__(self,mainWindow,current_idx,streaming_serials,names,mmPerPxs,GraphingData,parent=None):
        super().__init__(parent)
        self.ImageLabel = AspectRatioGrapher()
        uic.loadUi('FullScreenUI.ui', self)

        self.mainWindow = mainWindow
        self.current_idx = current_idx
        self.streaming_serials = streaming_serials
        self.GraphingData = GraphingData
        self.names = names

        # Shortcut for Esc key to close window
        esc_shortcut = QShortcut(QKeySequence("Esc"), self)
        esc_shortcut.activated.connect(self.exitFS)

        # Shortcut for F key to close window
        f_shortcut = QShortcut(QKeySequence("F"), self)
        f_shortcut.activated.connect(self.exitFS)

        self.ImageLabel.Active = True
        self.ImageLabel.DoubleClickActive = True
        self.setFocus()

        #Get settings from previous windows
        self.mmPerPxs = mmPerPxs
        self.ImageLabel.RecieveData(GraphingData[streaming_serials[self.current_idx]])
        self.CameraName.setText(self.names[self.current_idx])

        #Connect sliders
        self.GainSlider.valueChanged.connect(self.changeGain)
        return

    def setImage(self,img):
        self.ImageLabel.MysetImage(img)
        self.updateDiameters()
        return

    def exitFS(self):
        self.GraphingData[self.streaming_serials[self.current_idx]] = self.ImageLabel.GiveData()
        self.mainWindow.exitFS()
        return

    def keyPressEvent(self, event):
        key = event.key()
        if key == Qt.Key.Key_Left:
            self.GraphingData[self.streaming_serials[self.current_idx]] = self.ImageLabel.GiveData()
            self.current_idx = (self.current_idx -1) % len(self.streaming_serials)
        elif key == Qt.Key.Key_Right:
            self.GraphingData[self.streaming_serials[self.current_idx]] = self.ImageLabel.GiveData()
            self.current_idx = (self.current_idx + 1) % len(self.streaming_serials)
        elif key == Qt.Key.Key_Up:
            print('pass')
        elif key == Qt.Key.Key_Down:
            print('pass')
        else:
            super().keyPressEvent(event)
        self.ImageLabel.RecieveData(self.GraphingData[self.streaming_serials[self.current_idx]])
        self.CameraName.setText(self.names[self.current_idx])
        return

    def updateDiameters(self):
        mm_str = self.mmPerPxs[self.current_idx]
        if mm_str == '': return
        mm = float(mm_str)
        xcut = self.ImageLabel.xcut
        ycut = self.ImageLabel.ycut
        if xcut is None: return
        x = np.array(range(xcut.size)) *mm
        y = np.array(range(ycut.size)) *mm
        thresh = self.ImageLabel.thresh
        xdiameter = self.GetSize(xcut,x,thresh)
        ydiameter = self.GetSize(ycut, y, thresh)


        self.XDiameterLabel.setText(f'X Diameter = {round(xdiameter,3)} mm')
        self.YDiameterLabel.setText(f'Y Diameter = {round(ydiameter,3)} mm')
        return

    def GetSize(self,data,x,thresh):
        Normed = self.Norm(data)
        x2 = x[Normed>thresh]
        if len(x2) < 2: return 0
        return x2[-1] - x2[0]

    def Norm(self,data):
        if np.max(data) == 0: return data
        data2 = data-min(data)
        return data2/np.max(data2)

    def changeGain(self):
        self.GainSliderMove.emit(self.streaming_serials[self.current_idx],self.GainSlider.value())
        return






if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    window = BaslerSelectionClass()
    window.show()
    
    # Get the list of screens (monitors)
    screens = app.screens()
    
    # Make sure there is a second screen
    if len(screens) > 1:
        second_screen = screens[1]
        # Get available geometry of second screen (avoids taskbar/dock)
        screen_geom = second_screen.availableGeometry()
    
        # Move window to top-left of second monitor
        window.move(screen_geom.topLeft())
    else:
        # Fallback if only one monitor
        window.move(0, 0)
    
    
    
    sys.exit(app.exec())