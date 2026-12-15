@echo off
setlocal
title Simulador de comunicaciones TDI
pushd "%~dp0" || goto :error
set "TDI_PYTHON=.venv\Scripts\python.exe"

if not exist "app_proyecto_final.py" goto :carpeta
if not exist "requirements-proyecto-final.txt" goto :carpeta
if exist "%TDI_PYTHON%" goto :comprobar_entorno

echo Buscando Python 3.12...
where py.exe >nul 2>&1
if not errorlevel 1 (
    py -3.12 -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))" >nul 2>&1
    if not errorlevel 1 (
        py -3.12 -m venv .venv
        if errorlevel 1 goto :error
        goto :comprobar_entorno
    )
)

for %%P in ("%LocalAppData%\Programs\Python\Python312\python.exe" "%ProgramFiles%\Python312\python.exe") do (
    call :probar_python "%%~P"
    if not errorlevel 1 goto :crear_entorno
)
rem Omite el acceso directo de Microsoft Store al buscar un interprete instalado.
for /f "delims=" %%P in ('where python.exe 2^>nul') do (
    if /i not "%%~dpP"=="%LocalAppData%\Microsoft\WindowsApps\" (
        call :probar_python "%%P"
        if not errorlevel 1 goto :crear_entorno
    )
)

echo Se necesita Python 3.12. Instala la version de python.org con "Add Python to PATH".
echo https://www.python.org/downloads/release/python-31210/
goto :error

:probar_python
if not exist "%~1" exit /b 1
"%~1" -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))" >nul 2>&1
if not errorlevel 1 (
    set "TDI_BASE_PYTHON=%~1"
    exit /b 0
)
exit /b 1

:crear_entorno
"%TDI_BASE_PYTHON%" -m venv .venv
if errorlevel 1 goto :error

:comprobar_entorno
"%TDI_PYTHON%" -c "import sys; sys.exit(sys.version_info[:2] != (3, 12))" >nul 2>&1
if errorlevel 1 (
    echo El entorno .venv esta danado o usa otra version de Python.
    echo Cambia el nombre de la carpeta .venv y vuelve a abrir este archivo.
    goto :error
)

"%TDI_PYTHON%" comprobar_entorno.py >nul 2>&1
if not errorlevel 1 goto :abrir
echo Instalando los paquetes del proyecto. Este paso requiere Internet.
"%TDI_PYTHON%" -m pip install -r requirements-proyecto-final.txt
if errorlevel 1 goto :error
"%TDI_PYTHON%" comprobar_entorno.py
if errorlevel 1 goto :error

:abrir
echo Manten abierta esta ventana mientras uses el simulador.
"%TDI_PYTHON%" -m streamlit run app_proyecto_final.py --server.address 127.0.0.1 --server.headless false --browser.gatherUsageStats false
if errorlevel 1 goto :error
popd
exit /b 0

:carpeta
echo Abre este archivo desde la carpeta del repositorio del proyecto.

:error
echo.
echo No se pudo iniciar el simulador. Consulta el mensaje anterior o el README.
pause
exit /b 1
