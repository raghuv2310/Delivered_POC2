set "venv_path=venv\Scripts\"
call "%venv_path%activate.bat"
mkdir Build
cd Build
python -m PyInstaller ..\main.py --name "NoiseFrameClassifier" --onedir --clean ^
    --add-data "..\config.ini;." ^
    --add-data "..\Capture_Dll\CaptureStills.dll;Capture_Dll" ^
    --hidden-import scipy.signal ^
    --hidden-import _socket ^
    --hidden-import multiprocessing
cmd /k