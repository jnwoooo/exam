/* g++ 로 VS 코드를 문법 검사·실행하려고 넣는 대용 선언(시험 전용) */
#pragma once
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include <strings.h>
#include <stddef.h>
typedef int errno_t;
static inline errno_t strcpy_s(char* d, size_t n, const char* s) { strncpy(d, s, n); d[n - 1] = 0; return 0; }
static inline errno_t strcat_s(char* d, size_t n, const char* s) { strncat(d, s, n - strlen(d) - 1); return 0; }
#define sprintf_s snprintf
static inline int _stricmp(const char* a, const char* b) { return strcasecmp(a, b); }
static inline int stricmp(const char* a, const char* b) { return strcasecmp(a, b); }
static inline char* _itoa(int v, char* b, int r) { (void)r; sprintf(b, "%d", v); return b; }
static inline char* itoa(int v, char* b, int r) { (void)r; sprintf(b, "%d", v); return b; }
static inline errno_t _itoa_s(int v, char* b, size_t n, int r) { (void)r; snprintf(b, n, "%d", v); return 0; }
#define _countof(a) (sizeof(a) / sizeof((a)[0]))
