set VENV_NAME=venv

echo Creating virtual environment...
python -m venv %VENV_NAME%
call %VENV_NAME%\Scripts\activate.bat

echo Installing dependencies...
python -m pip install -r requirements.txt

echo Environment Setup completed

pause