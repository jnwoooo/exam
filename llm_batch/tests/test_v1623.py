"""0.16.23: 2026-12-08 서버 설정(server.json)의 // 주석을 읽을 때 빼는 전처리를 시험한다. 문서 94.
사용: python test_v1623.py <vupdate.py 가 있는 폴더> <작업 폴더>"""
import json, os, shutil, subprocess, sys

vdir, work = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])   # 시험할 도구 폴더와 작업 폴더
sys.path.insert(0, vdir)                                       # 도구를 모듈로 읽는다
import vupdate as V

shutil.rmtree(work, ignore_errors=True)                        # 작업 폴더를 새로 만든다
os.makedirs(work)
checks = []                                                    # (이름, 통과) 목록


def check(name, cond):
    """시험 하나의 결과를 적는다"""
    checks.append((name, bool(cond)))


def put(name, text):
    """작업 폴더에 글 파일을 쓰고 경로를 돌려준다"""
    p = os.path.join(work, name)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return p


def load(text, name="s.json"):
    """서버 설정으로 읽기(실패하면 예외 글)"""
    try:
        return V.load_server_config(put(name, text))
    except V.UserInputError as e:
        return "오류: %s" % e


# 1. 줄 전체 주석: 그 항목은 빠지고 기본값이 남는다
c = load('{\n  "llm": {\n    // "endpoint": "http://old:8000/v1",\n    "model": "m1"\n  }\n}\n')
check("줄 전체 // 주석: 읽힘", isinstance(c, dict))
check("줄 전체 // 주석: 주석 항목은 빠짐(기본 endpoint 빈 값)", isinstance(c, dict) and c["llm"]["endpoint"] == "")
check("줄 전체 // 주석: 다른 값은 읽힘", isinstance(c, dict) and c["llm"]["model"] == "m1")

# 2. 값 뒤 주석
c = load('{\n  "limits": {\n    "compile_timeout_sec": 99, // 초\n    "fix_level": 2 // 끝\n  }\n}\n')
check("값 뒤 // 주석: 값은 읽힘", isinstance(c, dict) and c["limits"]["compile_timeout_sec"] == 99 and c["limits"]["fix_level"] == 2)

# 3. 문자열 안의 // 는 그대로(주소, 이스케이프한 따옴표, 경로 끝의 역슬래시)
c = load(r'{"llm": {"endpoint": "http://10.0.0.1:8000/v1", "model": "a\"//b", "api_key": "c:\\k\\"}}' + "\n")
check("문자열 안 //: http:// 주소 그대로", isinstance(c, dict) and c["llm"]["endpoint"] == "http://10.0.0.1:8000/v1")
check("문자열 안 //: 이스케이프한 따옴표 뒤의 // 그대로", isinstance(c, dict) and c["llm"]["model"] == 'a"//b')
check("문자열 안 //: 역슬래시로 끝나는 문자열 뒤도 바르게 읽음", isinstance(c, dict) and c["llm"]["api_key"] == "c:\\k\\")

# 4. 마지막 항목을 주석으로 빼서 남는 쉼표(객체, 배열)
c = load('{\n  "limits": {\n    "fix_level": 1,\n    // "build_error_files": 10\n  },\n  "llm": {"extra_body": {"stop": ["a", // 둘째\n  ]}}\n}\n')
check("마지막 항목 주석: } 앞 쉼표 처리", isinstance(c, dict) and c["limits"]["fix_level"] == 1 and c["limits"]["build_error_files"] == 3000)
check("마지막 항목 주석: ] 앞 쉼표 처리", isinstance(c, dict) and c["llm"]["extra_body"]["stop"] == ["a"])
c = load('{"llm": {"model": "a, }"}}\n')
check("문자열 안의 ', }' 는 그대로", isinstance(c, dict) and c["llm"]["model"] == "a, }")

# 5. 주석을 뺀 뒤에도 틀린 JSON 이면 원래 줄 번호로 알린다
c = load('{\n  // 주석\n  // 주석\n  "llm": {"model": "m" "x": 1}\n}\n')
check("틀린 JSON: 입력 오류", isinstance(c, str) and "JSON 형식 오류" in c)
check("틀린 JSON: 줄 번호가 원본과 같음(4째 줄)", isinstance(c, str) and "line 4" in c)

# 6. 주석이 없는 설정은 전과 같다(배포한 config/server.json)
real = os.path.join(vdir, "config", "server.json")
with open(real, encoding="utf-8-sig") as f:
    plain = json.load(f)
check("배포 server.json: 전과 같은 값", V.load_server_config(real) == V.deep_merge(json.loads(json.dumps(V.DEFAULT_SERVER)), plain))
sj = getattr(V, "strip_json_comments", None)                    # 옛 판에는 없다
check("전처리: 주석 없는 글은 그대로", sj is not None and sj(open(real, encoding="utf-8-sig").read()) == open(real, encoding="utf-8-sig").read())

# 7. 다른 JSON(요청사항·예외 등)은 지금처럼 주석을 받지 않는다(범위는 서버 설정만)
try:
    V.load_json(put("req.json", '{\n  // x\n  "a": 1\n}\n'), "요청사항")
    other = "읽힘"
except V.UserInputError:
    other = "오류"
check("요청사항 등 다른 JSON: 주석은 지금처럼 오류", other == "오류")

# 8. 명령줄: 주석 단 서버 설정으로 llmcheck 가 설정을 읽는다(주소가 없어 sLLM 점검은 못 하지만 JSON 오류로 멈추지 않는다)
scfg = put("cli_server.json", '{\n  // 주소는 나중에\n  "llm": {\n    "endpoint": "" // 비움\n  }\n}\n')
r = subprocess.run([sys.executable, os.path.join(vdir, "vupdate.py"), "llmcheck", "--server-config", scfg],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
check("명령줄: 주석 단 server.json 을 JSON 오류 없이 읽음", "JSON 형식 오류" not in (r.stdout + r.stderr) and "서버 설정 읽음" in (r.stdout + r.stderr))

# 9. 판
check("판 0.16.23 이상", tuple(int(x) for x in V.VERSION.split(".")) >= (0, 16, 23))

bad = [n for n, ok in checks if not ok]
for n, ok in checks:
    print("%s  %s" % ("통과" if ok else "실패", n))
print("결과: %d 개 중 %d 개 통과" % (len(checks), len(checks) - len(bad)))
sys.exit(1 if bad else 0)
