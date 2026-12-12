@echo off
rem Owner tasks: starts the dashboard server in a minimised window and opens the page.
rem A second start only opens the page. Closing the "Owner tasks" window stops the server.
rem Extra arguments go to server.py (--port, --root, --data). OWNER_DASHBOARD_NO_OPEN=1 leaves
rem the browser closed (tests). If the server cannot start (a port held by another program),
rem its window stays open in the taskbar with the reason.
setlocal
set "OPEN=--open"
if defined OWNER_DASHBOARD_NO_OPEN set "OPEN="
start "Owner tasks" /min cmd /c ""python" "%~dp0server.py" %OPEN% %* || (echo. & echo The dashboard did not start. & pause)"
endlocal
