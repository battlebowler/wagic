// UCRT compatibility shim for decade-old static libs (libjpeg, built with VS2010/vc100) that
// reference __iob_func, which the Universal CRT removed in VS2015+. The headless TestSuite build
// only needs this to LINK; libjpeg uses it solely for warning text to stderr, which is irrelevant
// for automated card validation (and typically never fires on valid inputs).
#include <cstdio>
extern "C" FILE * __cdecl __iob_func(void)
{
    static FILE _iob[3] = { *stdin, *stdout, *stderr };
    return _iob;
}
