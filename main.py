from PyQt5 import QtWidgets
from application import Ui_NoiseAnalysisWindow

if __name__ == "__main__":
    import sys
    app = QtWidgets.QApplication(sys.argv)
    NoiseAnalysisWindow = QtWidgets.QMainWindow()
    ui = Ui_NoiseAnalysisWindow()
    ui.setupUi(NoiseAnalysisWindow)
    NoiseAnalysisWindow.showMaximized()
    sys.exit(app.exec_())