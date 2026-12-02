Set objFSO = CreateObject("Scripting.FileSystemObject")
Set objShell = CreateObject("WScript.Shell")
objShell.CurrentDirectory = objFSO.GetParentFolderName(WScript.ScriptFullName)
objShell.Run """pythonw.exe"" ""configure.py"" ""--play""", 0, False
Set objShell = Nothing
Set objFSO = Nothing
