@echo off
chcp 936 >nul
setlocal enabledelayedexpansion
cd /d "%~dp0"

rem ================== 配置区（改这里） ==================
rem 要删除的文件扩展名（不带点，空格分隔；留空则不处理文件）
set "FILE_EXTS=bmk lib pl"

rem 要删除的文件夹名（精确匹配，空格分隔；留空则不处理文件夹）
set "FOLDER_NAMES=Alarms Audiobooks LOST.DIR Notifications Podcasts Recordings Ringtones"

rem 是否递归搜索子目录（1=是 0=否；文件夹名匹配也会跟着递归）
set "RECURSE=0"
rem =======================================================

set "LIST=%TEMP%\clean_list_%RANDOM%%RANDOM%.txt"
set "N=0"

rem ---------- 收集：文件 ----------
if defined FILE_EXTS (
    set "FILE_PATS="
    for %%e in (%FILE_EXTS%) do set "FILE_PATS=!FILE_PATS! *.%%e"
    set "REC_OPT="
    if "!RECURSE!"=="1" set "REC_OPT=/s"
    for /f "delims=" %%f in ('dir /b /a-d !REC_OPT! !FILE_PATS! 2^>nul') do (
        echo   [文件] %%f
        echo "%%f">> "%LIST%"
        set /a N+=1
    )
)

rem ---------- 收集：文件夹 ----------
if defined FOLDER_NAMES (
    if "!RECURSE!"=="1" (
        for /d /r %%d in (*) do (
            for %%n in (%FOLDER_NAMES%) do (
                if /i "%%~nxd"=="%%n" (
                    echo   [目录] %%d
                    echo "%%d">> "%LIST%"
                    set /a N+=1
                )
            )
        )
    ) else (
        for /d %%d in (*) do (
            for %%n in (%FOLDER_NAMES%) do (
                if /i "%%~nxd"=="%%n" (
                    echo   [目录] %%d
                    echo "%%d">> "%LIST%"
                    set /a N+=1
                )
            )
        )
    )
)

if %N%==0 (
    echo 当前目录没有匹配的文件或文件夹。
    if exist "%LIST%" del "%LIST%" 2>nul
    pause & exit /b
)

choice /c YN /n /m "确认删除以上 %N% 项？[Y/N] "
if errorlevel 2 (
    echo 已取消。
    if exist "%LIST%" del "%LIST%" 2>nul
    pause & exit /b
)

rem ---------- 执行删除 ----------
for /f "usebackq delims=" %%p in ("%LIST%") do (
    if exist "%%~p" (
        if exist "%%~p\" (
            rem 是文件夹：先去掉内部只读/隐藏/系统属性，再递归删除
            attrib -r -h -s /s /d "%%~p\*" >nul 2>&1
            rd /s /q "%%~p"
        ) else (
            rem 是文件：去属性后强制删除
            attrib -r -h -s "%%~p" >nul 2>&1
            del /q /f /a "%%~p"
        )
    )
)
del "%LIST%" 2>nul

rem ---------- 复核 ----------
set "LEFT=0"
if defined FILE_EXTS (
    set "FILE_PATS="
    for %%e in (%FILE_EXTS%) do set "FILE_PATS=!FILE_PATS! *.%%e"
    set "REC_OPT="
    if "!RECURSE!"=="1" set "REC_OPT=/s"
    for /f "delims=" %%f in ('dir /b /a-d !REC_OPT! !FILE_PATS! 2^>nul') do set /a LEFT+=1
)
if defined FOLDER_NAMES (
    if "!RECURSE!"=="1" (
        for /d /r %%d in (*) do for %%n in (%FOLDER_NAMES%) do if /i "%%~nxd"=="%%n" set /a LEFT+=1
    ) else (
        for /d %%d in (*) do for %%n in (%FOLDER_NAMES%) do if /i "%%~nxd"=="%%n" set /a LEFT+=1
    )
)

if !LEFT! GTR 0 (
    echo 警告：仍有 !LEFT! 项未删除。
) else (
    echo 已删除。
)
pause