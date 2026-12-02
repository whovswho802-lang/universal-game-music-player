Set objShell = CreateObject("WScript.Shell")
objShell.CurrentDirectory = "C:\Users\zorog\AppData\Local\Temp\opencode\universal-music-player"
objShell.Run """C:\Users\zorog\AppData\Local\Programs\Python\Python312\python.exe"" ""universal-music-player.py""", 0, False
objShell.Run """C:\Users\zorog\AppData\Local\Programs\Python\Python312\python.exe"" ""configure.py""", 0, False
