@echo off
REM Native headless Wagic build (MSVC) - reusable. Arg1 = config (default Release).
REM Paths are relative to this script (projects/mtg/tools/pcbuild), so it works from any checkout.
set CFG=%1
if "%CFG%"=="" set CFG=Release
REM Adjust this to your Visual Studio install if different:
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvarsall.bat" x86 >nul
set HERE=%~dp0
REM Build the UCRT compat shim (x86) once; linked below via LINK env.
cl /nologo /c /EHsc /Fo"%HERE%compat_msvc.obj" "%HERE%compat_msvc.cpp"
REM Link boost_thread explicitly (BOOST_ALL_NO_LIB disables auto-link), plus legacy stdio + compat shim for old vc100 libs.
set LINK=libboost_thread-vc143-mt-1_44.lib legacy_stdio_definitions.lib "%HERE%compat_msvc.obj"
REM Build from projects/mtg (two levels up from tools/pcbuild).
cd /d "%HERE%..\.."
REM BOOST_NO_RVALUE_REFERENCES: Boost 1.44 only defines shared_ptr's move ctor under BOOST_HAS_RVALUE_REFS, which modern MSVC enables -> that deletes the copy ctor (C2280 in boost/thread/future + boost/exception). Suppressing it restores boost 1.44's pre-C++11 path and compiles cleanly. FIstdint.h fixes PTRDIFF_MAX in MSVC 14.5x <xlocnum>.
set CL=/DTESTSUITE /DBOOST_ALL_NO_LIB /DBOOST_NO_RVALUE_REFERENCES /D__STDC_LIMIT_MACROS /D__STDC_CONSTANT_MACROS /FIstdint.h
REM _CL_ is appended after the project's flags: /WX- turns off warnings-as-errors (decade-old code trips many new MSVC 14.5x warnings that are not real problems)
set _CL_=/WX-
msbuild template.vcxproj /p:Configuration=%CFG% /p:Platform=Win32 /p:PlatformToolset=v145 /p:WindowsTargetPlatformVersion=10.0 /m /nologo /verbosity:minimal
echo ==EXITCODE %ERRORLEVEL%==
