# -*- coding: utf-8 -*-
"""
Created on Wed Sep  3 14:26:46 2025

@author: tarka
"""
from numpy.f2py.auxfuncs import throw_error
from pypylon import pylon
import numpy as np
# from matplotlib import pyplot as plt
# from matplotlib import image as mpimg
# import image


class BaslerCam():
    
    def __init__(self,serial_number):
        tl_factory = pylon.TlFactory.GetInstance()
        devices = tl_factory.EnumerateDevices()
        
        info = None
        for device in devices:
            if device.GetSerialNumber() == str(serial_number):
                info = device
                break
        
        if info is not None:
            self.camera = pylon.InstantCamera(tl_factory.CreateDevice(info))
            self.Type = info.GetDeviceClass()
            # self.ImageFormat = self.camera.PixelFormat.GetValue()
            self.ModelName = self.camera.GetDeviceInfo().GetModelName()
            self.Open()
            print("Camera opened successfully!")
            self.SetDefaults()
            return
        print(f"Camera with serial number {serial_number} not found.")
                
        return
    
    def ChangeName(self,newName):
        self.camera.DeviceUserID.SetValue(newName)
        if self.Type == "BaslerUsb":
            self.camera.DeviceReset.Execute()
            # print('WARNING: Camera must be reset in order for change to be active!')
        return

    def GetUserFriendlyName(self):
        return self.camera.DeviceUserID.GetValue()

    def SetImageFormat(self,format):
        match format:
            case "Mono8":
                self.camera.PixelFormat.SetValue("Mono8")
        return

    def AvailableFormats(self) -> list[str]:
        Entries = self.camera.PixelFormat.GetEntries()
        formats = []
        for entry in Entries:
            formats.append(entry.GetSymbolic())
        return formats
    
    def Open(self):
        self.camera.Open()
        print(f"Camera type is {self.Type}")
        return
    
    def Close(self):
        self.camera.Close()
        return
    
    def SetDefaults(self): # Required attributes are Type, MaxGain MinGain
        if self.Type == "BaslerUsb":
            # self.camera.ExposureTimeRaw.SetValue(100000)
            defaultExposureTime = 100000
            currentExposure = self.camera.ExposureTime.Value
            self.camera.ExposureTime.Value = defaultExposureTime
            self.MaxGain = self.camera.Gain.Max
            self.MinGain = self.camera.Gain.Min
            self.camera.Gain.Value = self.MinGain
        elif self.Type == "BaslerGigE":
            self.MaxGain = self.camera.GainRaw.GetMax()
            self.MinGain = self.camera.GainRaw.GetMin()
            self.camera.GainRaw.SetValue(self.MinGain)  # Integer input
            self.camera.ExposureTimeAbs.SetValue(100000.0)
            
        return

    def setExposureTime(self,exposureTime:int):
        if self.Type == "BaslerUsb":
            self.camera.ExposureTime.Value = exposureTime
        elif self.Type == "BaslerGigE":
            self.camera.ExposureTimeAbs.SetValue(float(exposureTime))
    
    def SetGain(self,perc):
        range = self.MaxGain - self.MinGain
        if self.Type == "BaslerUsb":
            self.camera.Gain.Value = range*0.01*perc + self.MinGain
        elif self.Type == "BaslerGigE":
            val = range*0.01*perc + self.MinGain
            self.camera.GainRaw.SetValue(round(val)) #Integer input
            
    def StartStreaming(self):
        self.camera.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)
        print('Begun streaming with Last Image Strategy')
        return
    
    def StopStreaming(self):
        self.camera.StopGrabbing()
        print('Stopped grabbing')
        return

    def SinglePhoto(self):
        self.camera.StartGrabbing(1)
        img = self.GetImage()
        self.camera.StopGrabbing()
        return img

    def GetImage(self):
        # Returns numpy array
        try:
            grab_result = self.camera.RetrieveResult(1000, pylon.TimeoutHandling_Return)
            if grab_result.GrabSucceeded():
                img = grab_result.Array
                # height, width = img.shape
                # # Convert NumPy grayscale image to QImage
                # qimg = QImage(img.data, width, height, width, QImage.Format.Format_Grayscale8)
            else:
                img = None
            grab_result.Release()
        except pylon.TimeoutException:
            print("Timed out waiting for grabbing")
            img = None
        except Exception as e:
            print(f'GetImage Timeout error: {e}')
            img = None
        return img

    @staticmethod
    def AllSerialNumbers():
        tl_factory = pylon.TlFactory.GetInstance()
        devices = tl_factory.EnumerateDevices()
        
        SerialNumbers = []
        for device in devices:
            SerialNumbers.append(device.GetSerialNumber())
        return SerialNumbers
    
    @staticmethod
    def AllUserNames():
        tl_factory = pylon.TlFactory.GetInstance()
        devices = tl_factory.EnumerateDevices()
        
        names = []
        for device in devices:
            name = device.GetUserDefinedName()
            if name =='':
                names.append(device.GetFriendlyName())
            else:
                names.append(device.GetUserDefinedName())
        return names

    @staticmethod
    def AllUserNamesAndNumbers():
        tl_factory = pylon.TlFactory.GetInstance()
        devices = tl_factory.EnumerateDevices()

        names = []
        for device in devices:
            name = device.GetUserDefinedName()
            if name == '':
                names.append(device.GetFriendlyName())
            else:
                names.append(device.GetUserDefinedName() + " (" + str(device.GetSerialNumber()) + ")")
        return names
    
    @staticmethod
    def GetSerialNumberFromName(cameraName) -> str :
        tl_factory = pylon.TlFactory.GetInstance()
        devices = tl_factory.EnumerateDevices()
        
        for device in devices:
            if (cameraName == device.GetFriendlyName()) | (cameraName == device.GetUserDefinedName()):
                return device.GetSerialNumber()
        
        return

    @staticmethod
    def GetNameFromSerialNumber(serialNumber) -> str:
        tl_factory = pylon.TlFactory.GetInstance()
        devices = tl_factory.EnumerateDevices()

        for device in devices:
            if (serialNumber == device.GetSerialNumber()):
                return device.GetUserDefinedName()

        return "No Name Found"

    @staticmethod
    def GetSurveyedList():
        #Return list of all cameras by serial number, and if they're busy or not
        # For each serial number, we have" 'UserName','UserNameAndNumber','Busy'
        tl_factory = pylon.TlFactory.GetInstance()
        devices = tl_factory.EnumerateDevices()
        List = {}
        for device in devices:

            serialNumber = device.GetSerialNumber()
            List[str(serialNumber)] = {}
            List[str(serialNumber)]['UserName'] = device.GetUserDefinedName()
            List[str(serialNumber)]['UserNameAndNumber'] = device.GetUserDefinedName() + " (" + str(device.GetSerialNumber()) + ")"

            #Seeing if camera is busy
            try:
                cam = pylon.InstantCamera(tl_factory.CreateDevice(device))
                cam.Open()
                cam.Close()
                List[str(serialNumber)]['Busy'] = False
                del cam
            except:
                List[str(serialNumber)]['Busy'] = True

        return List


if __name__ == '__main__':
    print('dumbass')


    