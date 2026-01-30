import logging
import logging.handlers as log_handler
import os
from colorlog import ColoredFormatter as cl #ggg
print("web_serbice_log_version_20220520")



format_str = "%(asctime)s-[%(funcName)s]-[line:%(lineno)d]-[%(levelname)s]-[%(threadName)s]:%(message)s"
date_format = '%Y-%m-%d %H:%M:%S'
cformat = '%(log_color)s' + format_str
colors = {'DEBUG': 'green',
          'INFO': 'cyan',
          'INFO2':'yellow',
          'WARNING': 'bold_yellow',
          'ERROR': 'bold_red',
          'CRITICAL': 'bg_purple'}
formatter = cl(cformat, date_format, log_colors=colors)
def addLoggingLevel(levelName, levelNum, methodName=None):
    if not methodName:
        methodName = levelName.lower()
    
    if hasattr(logging, levelName):
        raise AttributeError('{} already defined in logging module'.format(levelName))
    if hasattr(logging, methodName):
        raise AttributeError('{} already defined in logging module'.format(methodName))
    if hasattr(logging.getLoggerClass(), methodName):
        raise AttributeError('{} already defined in logger class'.format(methodName))
    
    def logForLevel(self, message, *args, **kwargs):
        if self.isEnabledFor(levelNum):
            self._log(levelNum, message, args, **kwargs)
    def logToRoot(message, *args, **kwargs):
        logging.log(levelNum, message, *args, **kwargs)
    
    logging.addLevelName(levelNum, levelName)
    setattr(logging, levelName, levelNum)
    setattr(logging.getLoggerClass(), methodName, logForLevel)
    setattr(logging, methodName, logToRoot)

if not os.path.isdir("./log"):
    print("no file log")
    os.mkdir("./log")

#####################################################################################################################################


action_logger = logging.getLogger("action_logger")
action_logger.setLevel(logging.DEBUG)

streamLogHandler = logging.StreamHandler()
streamLogHandler.setLevel(logging.DEBUG)
streamLogHandler.setFormatter(formatter)
action_logger.addHandler(streamLogHandler)

filename = os.path.join("log", "action_logger.log")
LogFileHandler = log_handler.TimedRotatingFileHandler(filename, when='midnight', interval=1, backupCount=30, encoding="utf-8")
LogFileHandler.setLevel(logging.DEBUG)
LogFileHandler.setFormatter(logging.Formatter("%(asctime)s-[%(filename)s]-[%(funcName)s]-[line:%(lineno)d]-[%(levelname)s]-[%(threadName)s]: %(message)s"))
action_logger.addHandler(LogFileHandler)


#####################################################################################################################################
erack_logger=logging.getLogger("erack_logger")
erack_logger.setLevel(logging.DEBUG)
streamLogHandler=logging.StreamHandler()
streamLogHandler.setLevel(logging.DEBUG)
streamLogHandler.setFormatter(formatter)
erack_logger.addHandler(streamLogHandler)
filename=os.path.join("log", "erack_logger.log")
LogFileHandler=log_handler.TimedRotatingFileHandler(filename, when='midnight', interval=1, backupCount=30, encoding="utf-8")
LogFileHandler.setLevel(logging.DEBUG)
LogFileHandler.setFormatter(logging.Formatter("%(asctime)s-[%(filename)s]-[%(funcName)s]-[line:%(lineno)d]-[%(levelname)s]-[%(threadName)s]: %(message)s"))
erack_logger.addHandler(LogFileHandler)


#####################################################################################################################################
e88equipmen_logger=logging.getLogger("e88equipment_logger")
e88equipmen_logger.setLevel(logging.DEBUG)
streamLogHandler=logging.StreamHandler()
streamLogHandler.setLevel(logging.DEBUG)
streamLogHandler.setFormatter(formatter)
e88equipmen_logger.addHandler(streamLogHandler)
filename=os.path.join("log", "e88equipmen_logger.log")
LogFileHandler=log_handler.TimedRotatingFileHandler(filename, when='midnight', interval=1, backupCount=30, encoding="utf-8")
LogFileHandler.setLevel(logging.DEBUG)
LogFileHandler.setFormatter(logging.Formatter("%(asctime)s-[%(filename)s]-[%(funcName)s]-[line:%(lineno)d]-[%(levelname)s]-[%(threadName)s]: %(message)s"))
e88equipmen_logger.addHandler(LogFileHandler)

#####################################################################################################################################
erack_raw_data_logger=logging.getLogger("erack_raw_data")
erack_raw_data_logger.setLevel(logging.DEBUG)
filename=os.path.join("log", "erack_raw_data.log")
LogFileHandler=log_handler.TimedRotatingFileHandler(filename, when='M', interval=5, backupCount=10, encoding="utf-8")
LogFileHandler.setLevel(logging.DEBUG)
LogFileHandler.setFormatter(logging.Formatter("%(asctime)s-[%(filename)s]-[%(funcName)s]-[line:%(lineno)d]-[%(levelname)s]-[%(threadName)s]: %(message)s"))
erack_raw_data_logger.addHandler(LogFileHandler)


#####################################################################################################################################


route_logger = logging.getLogger("route_logger")
route_logger.setLevel(logging.DEBUG)

streamLogHandler = logging.StreamHandler()
streamLogHandler.setLevel(logging.DEBUG)
streamLogHandler.setFormatter(formatter)
route_logger.addHandler(streamLogHandler)

filename = os.path.join("log", "route_logger.log")
LogFileHandler = log_handler.TimedRotatingFileHandler(filename, when='H', interval=1, backupCount=30, encoding="utf-8")
LogFileHandler.setLevel(logging.DEBUG)
LogFileHandler.setFormatter(logging.Formatter("%(asctime)s-[%(filename)s]-[%(funcName)s]-[line:%(lineno)d]-[%(levelname)s]-[%(threadName)s]: %(message)s"))
route_logger.addHandler(LogFileHandler)