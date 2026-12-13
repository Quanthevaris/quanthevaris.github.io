@echo off
rem ============================================================
rem  SLEEP, MY LITTLE ONE 3 - fabrique SLEEP_MY_LITTLE_ONE_3.exe a partir de SLEEP_MY_LITTLE_ONE_3.py
rem  Mode d'emploi : double-cliquer sur ce fichier. Explications : LIRE-MOI.txt
rem ============================================================
setlocal
title SLEEP, MY LITTLE ONE 3 - fabrication du .exe
cd /d "%~dp0"

echo ============================================================
echo   SLEEP, MY LITTLE ONE 3 - fabrication de SLEEP_MY_LITTLE_ONE_3.exe
echo ============================================================
echo.

rem --- 1. Trouver Python : le lanceur "py" de python.org, sinon "python"
set "PY="
py -3 --version >nul 2>&1
if not errorlevel 1 set "PY=py -3"
if defined PY goto python_trouve
python --version >nul 2>&1
if not errorlevel 1 set "PY=python"
if defined PY goto python_trouve
echo Python est introuvable sur cet ordinateur.
echo Installe-le depuis https://www.python.org/downloads/ en cochant la case
echo "Add python.exe to PATH", puis relance ce fichier.
goto fin

:python_trouve
rem --- 2. Installer PyInstaller (seulement s'il manque). Le jeu n'a besoin d'aucune
rem        bibliotheque supplementaire : il utilise la bibliotheque standard de Python.
%PY% -c "import PyInstaller" >nul 2>&1
if not errorlevel 1 goto outils_prets
echo Installation de PyInstaller (connexion Internet necessaire)...
%PY% -m pip install --quiet pyinstaller
if errorlevel 1 goto echec_installation

:outils_prets
rem --- 3. Fabriquer puis tester le .exe
%PY% "%~dp0fabriquer_exe.py" %*
if errorlevel 1 goto echec_fabrication
echo.
echo C'est pret : SLEEP_MY_LITTLE_ONE_3.exe se trouve a cote de SLEEP_MY_LITTLE_ONE_3.py.
goto fin

:echec_installation
echo.
echo L'installation a echoue. Verifie la connexion Internet, puis relance ce fichier.
goto fin

:echec_fabrication
echo.
echo La fabrication a echoue : lis le message ci-dessus.

:fin
echo.
pause
endlocal
