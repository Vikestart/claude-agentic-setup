@echo off
rem Owner tasks: starts the dashboard server in a minimised window and opens the page.
rem A second start only opens the page. Closing the "Owner tasks" window stops the server.
rem Extra arguments go to server.py (--port, --root, --data). If the server cannot start (a port
rem held by another program), --alert says so in a message box in front of every window: the
rem minimised window alone would make the shortcut seem to do nothing.
rem OWNER_DASHBOARD_NO_OPEN=1 (tests) leaves the browser closed and shows no message box, so
rem nothing waits for a click: the window closes once the server stops or fails.
setlocal
set "OPEN=--open --alert"
if defined OWNER_DASHBOARD_NO_OPEN set "OPEN="
start "Owner tasks" /min cmd /c ""python" "%~dp0server.py" %OPEN% %*"
endlocal
