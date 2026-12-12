@echo off
rem Lanzador Windows para panic-paginas — SOS por correo / SOS by email / Avisu SOS por corréu (delega en el .ps1 de esta carpeta)
setlocal
powershell -ExecutionPolicy Bypass -File "%~dp0panic-paginas.ps1" %*
exit /b %ERRORLEVEL%
