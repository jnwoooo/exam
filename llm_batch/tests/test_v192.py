"""0.19.2: 백업 제외 판정 보강(2026-12-15 요청, 문서 120).
사용: python test_v192.py <vupdate.py 가 있는 폴더> <작업 폴더>

  A. 이름 판정
     1) backup 낱말: 구분자로 나뉜 것은 이름만으로, 붙여 쓴 것(MesBackup, BackupMes, Mesbackup)은 그 낱말을 뺀 이름이 같은 폴더에 있을 때
     2) 날짜: 공백을 빼고 '_'·'-' 뒤의 4·6·8자리(4자리는 연도나 월일). 그 표시를 뗀 이름이 같은 폴더에 있을 때
     3) 한글·깨진 문자: 그 글자를 빼고 공백·'_'·'-' 를 뺀 이름이 같은 폴더에 있을 때만
     4) 표시가 여럿 붙은 것(Mes_20231201_수정 (2))은 차례로 떼어 보고, 같은 폴더의 이름과는 구분자 차이를 무시하고 견준다
     5) 빼면 안 되는 것: 원래 이름이 없는 한글 이름, 한글 이름끼리, Step_1, Mes_new, 날짜가 아닌 숫자
  B. 실행: 위 이름의 파일·폴더가 실제로 백업제외가 되고, 쓰이는 것(프로젝트가 참조)은 되살리며, 리눅스에서 풀리지 않는 바이트 이름(CP949)도 실행을 깨지 않는다
모델과 컴파일러는 쓰지 않는다.
"""
import os as _os
_os.environ['VUPDATE_KEEP_WORK'] = '1'
import os, shutil, sqlite3, subprocess, sys

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path.insert(0, vdir)
import vupdate as V
NEW221 = tuple(int(x) for x in V.VERSION.split(".")[:3]) >= (0, 22, 1)   # (0.22.1) 종료 코드 1 의 뜻이 넓어지고(확인할 수정, 쓰이는 백업 이름 파일), 요청 대상의 미수정은 수동 검토, gets 는 지침의 꼴만 받는다
import vtest_shim  # noqa: F401  --out 을 시험 전용 환경변수로

shutil.rmtree(work, ignore_errors=True)
os.makedirs(work)
checks = []


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def cli(*args):
    """vupdate 를 명령행으로 돌린다"""
    en = dict(os.environ)
    en.pop("VUPDATE_LLM_ENDPOINT", None)
    p = subprocess.run([sys.executable, os.path.join(vdir, "vupdate.py"), "--console-encoding", "utf-8"] + list(args), capture_output=True, env=en, cwd=work)
    return p.returncode, (p.stdout + p.stderr).decode("utf-8", "replace")


def run_dir(root):
    """마지막 실행 폴더"""
    hits = sorted(b for b, _d, fs in os.walk(root) if "state.db" in fs)
    return hits[-1] if hits else ""


def write(pkg, rel, text):
    """CP949·CRLF 로 쓴다"""
    V.write_bytes(os.path.join(pkg, *rel.split("/")), text.replace("\n", "\r\n").encode("cp949"))


def bk(name, is_dir, sib):
    """이름 판정(백업이면 True)"""
    return bool(V.backup_reason(name, is_dir, {x.lower() for x in sib}))


F = ["MesProc.cpp", "Mes.cpp", "Report.cpp", "MesProc.h"]
D = ["Src", "Mes", "Common"]

# ---------------------------------------------------------------- A. 이름 판정
check("A1. backup 낱말: 구분자로 나뉜 것은 이름만으로, 붙여 쓴 것은 원래 이름이 있을 때(앞·뒤·소문자)",
      bk("Mes_backup.cpp", 0, []) and bk("Mes-Backup.cpp", 0, []) and bk("backup", 1, []) and bk("Src_backup", 1, [])
      and bk("MesBackup.cpp", 0, F) and bk("BackupMes.cpp", 0, F) and bk("Mesbackup.cpp", 0, F) and bk("BackupSrc", 1, D) and bk("SrcBackup", 1, D)
      and not bk("BackupMes.cpp", 0, ["Main.cpp"]) and not bk("Backup.cpp", 0, F))
check("A2. 날짜: 공백을 빼고 '_'·'-' 뒤의 4·6·8자리(원래 이름이 있을 때)",
      all(bk(n, 0, F) for n in ("Mes_20231201.cpp", "Mes-231201.cpp", "Mes_1201.cpp", "Mes_2023.cpp", "Mes _20231201.cpp", "Mes - 20231201.cpp",
                                "Mes_ 2023-12-01.cpp")) and bk("Src-1201", 1, D) and bk("Src_2023", 1, D) and bk("Mes_20231201", 1, D)
      and not bk("Mes_2023.cpp", 0, ["Main.cpp"]))
check("A3. 한글·깨진 문자: 그 글자와 공백·'_'·'-' 를 뺀 이름이 같은 폴더에 있으면(대체 문자, 풀지 못한 바이트, 잘못 푼 글자 포함)",
      all(bk(n, 0, F) for n in ("Mes_수정.cpp", "Mes(최종).cpp", "MesProc_수정본.cpp", "Mes_Proc_수정.cpp", "Mes 사본.cpp", "수정_Mes.cpp",
                                "Mes_��.cpp", "Mes_\udcbc\udcf6.cpp", "Mes_諛깆뾽.cpp", "Mes_°í.cpp")) and bk("Src_수정", 1, D))
check("A4. 표시가 여럿 붙은 것은 차례로 떼어 봄(날짜+번호, 날짜+(2), 날짜+old, 날짜+한글)",
      all(bk(n, 0, F) for n in ("Mes_20231201_1.cpp", "Mes_20231201 (2).cpp", "MesProc_20231201_old.cpp", "Mes_20231201_수정.cpp")))
check("A5. 빼면 안 되는 것: 원래 이름이 없는 한글 이름, 한글 이름끼리, Step_1, Mes_2, Mes_new, 날짜가 아닌 숫자, 확장자가 다른 것",
      not any(bk(n, 0, s_) for n, s_ in (("Mes_수정.cpp", ["Main.cpp"]), ("Mes_수정.cpp", ["Mes_최종.cpp"]), ("Step_1.cpp", ["Step.cpp"]),
                                          ("Mes_2.cpp", F), ("Mes_new.cpp", F), ("Mes_9999.cpp", F), ("Mes_1340.cpp", F), ("Mes_수정.h", ["Mes.cpp"]),
                                          ("설정.cpp", F), ("Report_월별.cpp", ["Main.cpp"]))))

# ---------------------------------------------------------------- B. 실행
SRC = "#include <string.h>\n\nint %s(char* p)\n{\n    strcpy(p, \"a\");\n    return 0;\n}\n"
pkg = os.path.join(work, "PKG")
LIVE = ["Src/Mes.cpp", "Src/MesProc.cpp", "Src/Calc.cpp", "Src/Step.cpp", "Src/Step_1.cpp", "Src/Mes_new.cpp", "Src/설정.cpp", "Src/Report_월별.cpp", "Src/Calc_수정.cpp"]
BACKUP = ["Src/Mes_수정.cpp", "Src/Mes(최종).cpp", "Src/Mes_Proc_수정.cpp", "Src/Mes_20231201_수정.cpp", "Src/Mes_1201.cpp", "Src/Mes_20231201 (2).cpp",
          "Src/MesProc_20231201_old.cpp", "Src/BackupMes.cpp", "Src/Mesbackup.cpp", "Src/Mes_諛깆뾽.cpp", "Src/Mes - 2023.cpp",
          "Src_수정/Mes.cpp", "Src-1201/Mes.cpp", "SrcBackup/Mes.cpp"]
for i, rel in enumerate(LIVE + BACKUP):
    write(pkg, rel, SRC % ("Fn%d" % i))
write(pkg, "PKG.vcxproj", '<?xml version="1.0" encoding="utf-8"?>\n<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003">\n  <ItemGroup>\n%s\n  </ItemGroup>\n</Project>\n'
      % "\n".join('    <ClCompile Include="%s" />' % r.replace("/", "\\") for r in LIVE))
bad = os.path.join(os.fsencode(pkg), b"Src", b"Mes_\xbc\xf6\xc1\xa4.cpp")   # CP949 '수정' 을 바이트 그대로(리눅스에서 풀리지 않는 이름)
with open(bad, "wb") as f_:
    f_.write((SRC % "FnBad").encode("cp949"))
with open(os.path.join(os.fsencode(pkg), b"Src", "테스트.cpp".encode("cp949")), "wb") as f_:   # 백업이 아닌 바이트 이름
    f_.write((SRC % "FnBad2").encode("cp949"))
code, txt = cli("run", "--package", pkg, "--out", os.path.join(work, "A"), "--from-vs", "2010", "--to-vs", "2022", "--no-compile", "--no-llm")
rd = run_dir(os.path.join(work, "A"))
fA = {}
if rd:
    con = sqlite3.connect(os.path.join(rd, "state.db"))
    con.row_factory = sqlite3.Row
    fA = {r["path"]: dict(r) for r in con.execute("SELECT path, kind, status, note FROM files")}
    con.close()
check("B1. 실행이 끝남(풀리지 않는 바이트 이름이 있어도)", code == (1 if NEW221 else 0) and bool(fA))   # (0.22.1) 이름이 백업 같아 고치지 않았지만 프로젝트가 참조하는 파일(Calc_수정.cpp)이 있어 1
check("B2. 위 이름의 파일과 폴더 아래 파일이 모두 백업제외", all(fA.get(r, {}).get("status") == "백업제외" for r in BACKUP))
check("B3. 원래 이름이 없는 것·번호·new 는 처리, 이름이 백업 같아도 프로젝트가 참조하는 Calc_수정.cpp 는 되살림",
      all(fA.get(r, {}).get("status") not in ("백업제외", None) for r in LIVE))
check("B4. 풀리지 않는 바이트 이름(Mes_\\xbc\\xf6\\xc1\\xa4.cpp)은 CP949 로 푼 이름으로 적고 Mes.cpp 의 백업으로 뺌(같은 이름이 있어 '[바이트 이름]')",
      fA.get("Src/Mes_수정.cpp [바이트 이름]", {}).get("status") == "백업제외")
check("B5. 백업이 아닌 풀리지 않는 바이트 이름(테스트.cpp)은 원래 이름으로 결과를 낼 수 없어 '제외'(까닭)",
      fA.get("Src/테스트.cpp", {}).get("status") == "제외" and "파일 이름을 풀 수 없음" in fA.get("Src/테스트.cpp", {}).get("note", ""))
lp = os.path.join(rd, "out", "backup_excluded.md") if rd else ""
lst = open(lp, encoding="utf-8").read() if lp and os.path.isfile(lp) else ""
check("B6. backup_excluded.md 에 까닭(같은 폴더의 원래 이름과 뗀 표시)과 되살린 파일이 적힘",
      "이름에 한글·깨진 문자" in lst and "이름에 1201" in lst and "Calc_수정.cpp" in lst)

check("판 0.19.2 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 19, 2))

ok = sum(1 for _n, c in checks if c)
for name, c in checks:
    print(("통과  " if c else "실패  ") + name)
print("결과: %d 개 중 %d 개 통과" % (len(checks), ok))
sys.exit(0 if ok == len(checks) else 1)
