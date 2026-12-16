from PyQt5.QtWidgets import QApplication
a=QApplication([])
a.primaryScreen().grabWindow(0).scaledToWidth(800).save('screen.png')
