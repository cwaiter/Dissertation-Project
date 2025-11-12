@echo off
REM Usage: profile_and_view.bat <datFilePath> [pythonModule]

SET "DAT_FILE_PATH=%~1"
SET "PYTHON_MODULE=%~2"

IF "%DAT_FILE_PATH%"=="" (
    echo Usage: profile_and_view.bat ^<datFilePath^> [pythonModule]
    exit /b 1
)

IF "%PYTHON_MODULE%"=="" (
    SET "PYTHON_MODULE=v3.Alfred_Quinn_fourth_year_project.PROJECT.track_layout_v3"
)

FOR %%FilePath IN ("%DAT_FILE_PATH%") DO (
    SET "DAT_FOLDER=%%~dpFilePath"
)

IF NOT EXIST "%DAT_FOLDER%" (
    mkdir "%DAT_FOLDER%"
)

python -m cProfile -o "%DAT_FILE_PATH%" -m "%PYTHON_MODULE%"

python -m snakeviz "%DAT_FILE_PATH%"
