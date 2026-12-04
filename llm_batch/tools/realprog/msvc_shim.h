/* Linux 에서 MSVC 전용 CRT 이름으로 바뀐 코드를 컴파일·실행하기 위한 흉내. sprintf_s 는 잘리면 MSVC 처럼 멈춘다(잘림을 숨기지 않는다) */
#pragma once
#include <stdio.h>
#include <stdarg.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
static inline int sprintf_s(char* b, size_t n, const char* f, ...) {
    va_list a; va_start(a, f); int r = vsnprintf(b, n, f, a); va_end(a);
    if (r < 0 || (size_t)r >= n) { fprintf(stderr, "sprintf_s: 버퍼가 작음(%d >= %zu)\n", r, n); abort(); }
    return r; }
static inline int _unlink(const char* p) { return unlink(p); }
static inline int _close(int fd) { return close(fd); }
static inline char* _itoa(int v, char* b, int r) { (void)r; sprintf(b, "%d", v); return b; }
static inline int strcpy_s(char* d, size_t n, const char* s) {
    size_t l = strlen(s); if (l >= n) { fprintf(stderr, "strcpy_s: 버퍼가 작음\n"); abort(); } memcpy(d, s, l + 1); return 0; }
