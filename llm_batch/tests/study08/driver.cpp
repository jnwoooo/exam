/* 시험용 실행기: MES(-DMES) 와 PLC(-DPLC) 프로젝트를 따로 빌드한다(같은 이름의 함수가 두 프로젝트에 있다) */
#include <stdio.h>
#include <string.h>
static char g_raw[2][300]; static int g_rn[2]; static int g_k = 0;
#ifdef MES
int SendRaw(char* p, int n) { memcpy(g_raw[g_k], p, n); g_rn[g_k++] = n; return n; }
int BuildReq(const char*, const char*); int ParseRes(const char*, char*, char*); int ParseRes2(const char*, char*, char*); int DumpLots(char*); int CompatRun(char*);
int UseCalc1(int); int UseCalc2(int); int KeyLen(); int KeyName(char*);
#else
int PlcRaw(char* p, int n) { memcpy(g_raw[g_k], p, n); g_rn[g_k++] = n; return n; }
int PlcWrite(const char*, const char*); int UsePlcKey();
#endif
int main() {
#ifdef MES
    char u[16], t[16], o[200], o2[64], nm[32];
    printf("BuildReq=%d\n", BuildReq("user0001", "BODY"));
    printf("ParseRes=%d ", ParseRes("R001000100Auser0001235959", u, t)); printf("%s %s\n", u, t);
    printf("ParseRes2=%d ", ParseRes2("R001000100Auser0001235959", u, t)); printf("%s %s\n", u, t);
    printf("DumpLots=%d %s\n", DumpLots(o), o);
    printf("CompatRun=%d %s\n", CompatRun(o2), o2);
    printf("UseCalc1=%d UseCalc2=%d\n", UseCalc1(5), UseCalc2(5));
    printf("KeyLen=%d ", KeyLen()); KeyName(nm); printf("KeyName=%s\n", nm);
#else
    printf("PlcWrite=%d\n", PlcWrite("D0100", "1234"));
    printf("UsePlcKey=%d\n", UsePlcKey());
#endif
    for (int i = 0; i < g_k; i++) { printf("raw%d[%d]=", i, g_rn[i]); fwrite(g_raw[i], 1, g_rn[i], stdout); printf("\n"); }
    return 0;
}
