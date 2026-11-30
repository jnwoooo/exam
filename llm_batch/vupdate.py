#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
==============================================================================
vupdate.py  -  C++ 버전 업데이트 대응 자동화 (단일 파일 실행본)
==============================================================================
버전 : 0.11.0 (요청문 --ask 를 sLLM 이 의도별로 나누고 도구가 대상을 찾아 의도별로 수정 요청을 보내는 흐름으로 정리.
              환경 호환성 항목의 sLLM 호출은 --compat-llm 의 단계로 정한다. 당장 쓰지 않는 기능은 뺐다. 17_추가_0.9.0.md)
              0.9.1: OS·DB 의 원본/대상 옵션(--from-os, --to-os, --from-db, --to-db). 18_추가_0.9.1.md
              0.9.2: --compat-llm 을 단계 1|2|3 으로. 막힌 컴파일 검사를 통과로 치지 않는다. 옵션별 사용 예는 vupdate examples.
              0.9.3: 단계를 처리의 깊이로 다시 나눴다. 1: 기계적 변경만, 2: 1 + 선언을 읽어 판정하는 기계적 변환(보안 CRT),
                     3: 2 + 기계적 변경 뒤에 남은 것을 sLLM 에. 22_추가_0.9.3.md, 23_옵션별_사용예시.md
              0.10.0: 구조 분석. 전문 버퍼의 위치 접근(숫자 인덱스, 포인터 위치, 커서 증가)을 기존 구조체의 필드 접근으로,
                      한 함수의 지역 병렬 배열을 구조체의 배열로 바꾼다. 확정한 것은 규칙으로 바꾼다(0.10.3 부터 전문 버퍼의 남은 자리는 sLLM 에 맡긴다).
                      요청 파일의 buffer_fields, record_group. 24_검토_전문버퍼_병렬배열.md, 25_추가_0.10.0.md
              0.10.1: 백업으로 보이는 폴더와 파일(bak, backup, 백업, 복사본, old 폴더, _old·날짜를 붙인 사본 등)을 처리 대상에서 뺀다(기본).
                      쓰이고 있는 것(프로젝트 파일이 참조, 소스가 include)은 빼지 않는다. --backups keep 으로 끈다. 26_추가_0.10.1.md
              0.10.2: 요청문의 의미 분석 답(원문)과 해석 결과, 의도별 처리 건수(대상, 규칙 수정, sLLM 수정 요청, 미수정과 비고),
                      처리 단계(--compat-llm 1·2·3)별 건수를 run.log, 보고서, out/ask_trace.md 에 남긴다. 동작은 바꾸지 않았다. 28_추가_0.10.2.md
              0.10.3: --compat-llm 3 은 1, 2단계 뒤에 남은 사용 중단 경고 줄을 모두 sLLM 에 보낸다. 요청문의 구조 변환은 규칙이 못 정한
                      자리를 sLLM 에 맡긴다. 요청 연결, 멤버 구조체의 sizeof, 값으로 채우는 묶음, include 경로, 보고서의 보장 문구를 고쳤다.
                      29_추가_0.10.3.md
              0.10.4: 이름 없는 구조체(struct { ... } 변수;)가 sLLM 에 줄 구조체 후보에 들어가 S5 가 IndexError 로 멈추던 결함을 고쳤다.
                      남은 자리를 sLLM 에 맡기는 단계와 기록(추적 파일, 집계)의 오류가 실행을 멈추지 않게 했다. 30_추가_0.10.4.md
              0.10.5: 이름이 없어 대상에서 뺀 구조체를 조용히 빼지 않는다. 어느 파일 몇째 줄의 구조체를 왜 뺐는지 run.log, out/struct_scan.md,
                      보고서의 구조 분석 절에 남긴다. 30_추가_0.10.4.md 의 5절
              0.10.6: 구조 분석 요청을 처리하다 난 오류를 그 함수(버퍼, 묶음) 하나나 그 요청 하나의 범위로 가둔다. 실행은 끝까지 가고,
                      오류가 난 자리는 바꾸지 않고 사유와 함께 남긴다. 31_점검_0.10.5.md
              0.10.7: 요청문의 이름이 코드에 없을 때 단계별로 넓혀 찾는다(--ask-match 1 정확히 / 2 대소문자 무시 / 3 낱말 단위 / 4 글자 포함).
                      sLLM 단계에서 응답을 받는 대로 진행 상황을 로그에 남기고 답을 캐시에 넣는다. 33_추가_0.10.7.md
              0.10.8: 병렬 배열 묶음의 채우는 문장에서 값이 상수 매크로인 것(memset(a, SPACE, sizeof(a)))과 함수 꼴 매크로로 감싼 것(INIT_SPACE(a))을 읽는다.
                      같은 이름의 구조체 정의가 여러 헤더에 있으면 파일마다 그 파일에서 보이는 정의를 고르고, 구조체 안에서 정의한 구조체의 배치를 계산한다.
                      35_추가_0.10.8.md
              0.11.0: --force-fix true: 모델이 요청한 정의를 찾지 못해도 수동 검토로 돌리지 않고, 그 이름에 기대지 않는 수정만 하라고 다시 묻는다.
                      그 이름에 크기·필드·캐스팅을 새로 붙인 수정은 받지 않는다. 받은 수정은 '근거 없이 강제 수정'으로 표시한다. 36_추가_0.11.0.md
                      수정의 영향도: 수정 전후의 선언을 견주어 인터페이스 변경을 판정한다(--impact report 기본 / limit 막음 / propagate 함께 고침).
                      수정 뒤 검사: 병합한 결과를 컴파일(가능할 때)하거나 sLLM 이 재검토(--post-check true)하고, 걸린 sLLM 수정은 오류를 붙여
                      한 번 더 고치게 한다(고정). 37_설계_영향도.md
목적 : 레거시 C++ 패키지를 새 Visual Studio 환경(예: 2008 -> 2022)에 맞게
       고치는 작업을 한 명령으로 수행한다. 규칙으로 고칠 수 있는 것은 규칙으로,
       규칙으로 못 고치는 것만 sLLM에 맡기고, 결과를 별도 폴더에 낸다.
배포 : 표준 라이브러리만 사용한다(폐쇄망 배포용). 외부 패키지 설치가 필요 없다.
       exe 생성: pyinstaller --onefile --name vupdate vupdate.py
문서 : 04_개발구조.md (구조), 03_확인사항.md (환경 점검)

[사용 예]
  vupdate run --package D:\\src\\PKG_A --from-vs 2008 --to-vs 2022
  vupdate run --package D:\\src\\PKG_A --from-vs 2015 --to-vs 2022 --platform x64 --only Src/Net/*
  vupdate rules --from-vs 2015 --to-vs 2022      (이 환경값에서 켜지는 규칙 보기)
  vupdate preflight --package D:\\src\\PKG_A      (환경 점검만)
  vupdate selftest                               (설치 확인용 자체 시험)
  vupdate llmcheck                               (실제 sLLM 서버가 기대대로 답하는지 점검)
  vupdate run --package D:\\src\\PKG_A --from-vs 2008 --to-vs 2022 --max-calls 200   (호출 200회까지만. 남으면 종료 코드 4)
  vupdate run --retry <실행 폴더>                  (끝난 실행의 out/retry_list.md 에서 '다시: 예'로 고른 실패만 다시 처리. 새 실행 폴더에 낸다)
  vupdate run ... --ask "WriteLog 호출에 줄 번호 인자를 추가하고 g_data 배열을 구조체로 바꾼다"   (요청문. 형식 없이 글로 적는다)
  vupdate run ... --compat-llm 3                  (환경 호환성 항목의 처리 깊이. 1: 기계적 변경만(기본), 2: 1 + 선언을 읽어 판정하는
                                                   기계적 변환(지역 배열에 쓰는 보안 CRT 호출), 3: 2 + 남은 것을 sLLM 의 판단에 맡김)
  vupdate run ... --request req.json              (요청 파일. 전문 버퍼의 위치 접근을 기존 구조체의 필드로(buffer_fields),
                                                   지역 병렬 배열을 구조체의 배열로(record_group). 규칙만 쓴다. 25_추가_0.10.0.md)
  vupdate run ... --backups keep                  (백업으로 보이는 폴더와 파일도 처리한다. 기본은 skip: 빼고 out/backup_excluded.md 에 목록을 낸다)
  vupdate run ... --compat-llm 3 --impact limit          (다른 곳이 쓰는 선언을 바꾼 sLLM 수정은 받지 않는다. propagate 면 영향받는 곳까지 고친다)
  vupdate run ... --no-compile --post-check true        (빌드할 수 없는 PC: 수정 범위 모두를 sLLM 이 재검토하고 걸린 것은 다시 고치게 한다)
  vupdate run ... --compat-llm 3 --force-fix true       (모델이 요청한 정의를 못 찾아도 그 이름에 기대지 않는 수정만 하라고 다시 묻는다)
  vupdate run ... --ask "..." --ask-match 3      (요청문의 이름을 넓혀 찾는다. 1 정확히(기본) / 2 대소문자 무시 / 3 낱말 단위 / 4 글자 포함.
                                                   무엇이 잡혔는지는 out/ask_trace.md 에서 본다)
  vupdate examples                               (옵션별 사용 예 전체)

[이 파일의 구획]  수정할 때는 해당 구획만 고친다. 구획 사이의 호출은
                  실행기(M10)가 넘겨주는 ctx 객체와 저장소(M03)만 거친다.
  M01 공통      상수, 로그([모듈][함수명] 접두어), 작은 유틸
  M02 설정      버전 대응표, 프로필/요청사항/서버 설정 읽기와 검증
  M03 저장소    실행 상태 DB(SQLite 파일 하나)
  M04 어휘분석  인코딩 판별, 주석/문자열 마스킹, 함수 경계, 초기화 목록
  M04 구조분석  블록 트리, 제어문 범위, 선언 찾기(0.8.0). 대상 판단과 조각 구성, 수용 검사가 여기에 기댄다
  M05 규칙      규칙 카탈로그(T0~T3)와 탐지 함수
  M06 sLLM연결  토큰 추정과 보정, HTTP 호출, 오류 분류(한도 초과/과부하/거절)
  M07 컴파일    Visual Studio 찾기, cl /Zs 호출(환경 등급 '나'에서만)
  S0  준비      환경 점검(03_확인사항 자동화), 원본 스냅샷, 백업으로 보이는 폴더와 파일 가려내기
  S1  인벤토리  파일 분류, 인코딩, 함수 경계, include 수집
  S2  탐지      규칙 스캔 -> 이슈
  S3  설정흡수  코드 변경 없이 옵션/매크로로 해결할 항목 정리
  S4  규칙적용  T1/T2 규칙 -> 수정 레코드
  S5  영향분석  요청문의 의미 분석(sLLM), 대상 찾기, 배열·표 -> 구조체, 구조 분석(전문 버퍼의 필드 접근, 지역 병렬 배열), 헤더 의존 파일 파악
  S6  sLLM수정  T3 이슈를 조각으로 잘라 sLLM에 보내고 수정 블록 수용 검사
  S7  병합      수정 레코드를 적용해 결과 파일 생성
  S8  검증      L0~L2 (+ 환경 '나'면 L3 컴파일 검사), 불합격 시 되돌림
  S9  산출      diff, 보고서, 매니페스트, 수동 검토 목록
  M10 실행기    단계 순서 실행, 재개, 오류 처리
  M12 부가명령  서버 점검(llmcheck)
[0.9.0 에서 뺀 것]  0.8.0 에 있다(git 브랜치 add-vupdate-v0.8.0). 필요해지면 거기서 되살린다
  문장 요청(--say), 요청문의 문법(대상: 요청문, [if], /정규식/, @파일), 배열 요청의 정책 키, 구조체 변경 요청(struct_change),
  빌드 로그 되먹임(--build-log, buildlog), MCP 경유 호출과 중계 서버 참고 구현, 환경값 축과 프로필(--axis, --profile),
  --caller, --no-chunk, 실행 사이 공용 캐시
  M11 명령줄    run / preflight / status / rules / selftest / llmcheck / examples
  M13 사용 예   옵션별 사용 예의 표(vupdate examples, 23_옵션별_사용예시.md 의 원본)

[로그 규칙]  모든 로그 줄은  "시각 수준 [모듈][함수명] 내용"  형식이다.
             실행 폴더의 logs/run.log 에 전부 남는다. 오류가 나면 이 접두어로
             어느 구획의 어느 함수인지 바로 찾을 수 있다.

[구현하지 않은 것]  (17_추가_0.9.0.md 5절 참조)
  - 프로젝트 변환과 전체 빌드(환경 등급 '다')
  - .rc/.idl/.def 의 규칙 탐지
  - 보내기 전에 토큰 수를 정확히 세는 것. 글자 수로 추정하고, 서버가 응답에 담아 준 실제 값으로 보정한다
  - DB, HMI 제품의 판별 세부 규칙(널리 쓰이는 DB 접근 기술과 HMI 구성 요소는 0.6.0 에서 기본 규칙으로 넣었다)
  - 컴파일러 수준의 영향범위 분석. 배열·표 변환의 사용처 분류는 글자 기준의 근사다
  - .vcxproj 가 가져오는 .props 파일의 설정
  - 평면 배열(레코드 간격 stride)의 구조체 변환, 열 타입을 바꿀 때의 값 범위 검사, 유형 사전(config/types.json)
  - 실제 sLLM 으로 확인한 것은 없다. 요청문의 의미 분석, 조각 구성, 수용 검사는 모두 모의 모델로만 확인했다
"""

import argparse
import bisect
import collections
import csv
import difflib
import fnmatch
import getpass
import glob
import hashlib
import json
import os
import posixpath
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor, as_completed

# ============================================================================
# [M01 공통]  상수, 로그, 작은 유틸
# 목적: 모든 구획이 같이 쓰는 최소한의 도구. 로그 접두어 규칙을 여기서 보장한다.
# ============================================================================
APP = "vupdate"
VERSION = "0.14.4"

STAGES = [("S0", "준비"), ("S1", "인벤토리"), ("S2", "탐지"), ("S3", "설정흡수"),
          ("S4", "규칙적용"), ("S5", "영향분석"), ("S6", "sLLM수정"), ("S7", "병합"),
          ("S8", "검증"), ("S9", "산출")]

EXIT_OK, EXIT_REVIEW, EXIT_FAIL, EXIT_INPUT = 0, 1, 2, 3
EXIT_PENDING = 4                                  # sLLM 에 보내지 못한 작업이 남았다(호출 예산, 서버 한도). out/retry_list.md 에서 골라 --retry 로 보낸다


class UserInputError(Exception):
    """입력(경로, 프로필, 버전 값) 오류. 종료 코드 3."""


class _Sink:
    """로그 출력 대상(콘솔 + 파일). 실행 폴더가 생기기 전의 줄은 모아 뒀다가 쓴다."""

    def __init__(self):
        self.lock = threading.Lock()
        self.fh = None
        self.early = []
        self.console_debug = False

    def open(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with self.lock:
            self.fh = open(path, "a", encoding="utf-8")
            for line in self.early:
                self.fh.write(line + "\n")
            self.early = []
            self.fh.flush()

    def close(self):
        with self.lock:
            if self.fh:
                self.fh.close()
                self.fh = None

    def write(self, level, line):
        with self.lock:
            if level != "DEBUG" or self.console_debug:
                try:
                    print(line, flush=True)
                except Exception:
                    pass
            if self.fh:
                self.fh.write(line + "\n")
                self.fh.flush()
            else:
                self.early.append(line)


_SINK = _Sink()

CASE_HELP = (
    "# 실제 시험 뒤 확인할 사례 (vupdate %s)",
    "# 줄 꼴: 시각 [번호][모듈][함수명] 내용. 번호로 찾는다. 예) findstr /L /C:\"[36]\" review_cases.log",
    "# 같은 줄이 run.log 에도 있다(앞뒤 흐름을 볼 때). 이 파일이 없으면 확인할 사례가 없었다는 뜻이다(이어서 실행하면 뒤에 덧붙는다).",
    "#",
    "# [36] 커서를 바꾸는 '인자 있는 매크로'를 펼쳐 커서 값을 셈(예: STEP(nPos, 5) 를 nPos += 5 로).",
    "#      S5 줄: 파일:줄, 함수, 매크로 호출, 펼친 글. S8 줄: 그 파일의 배치 검사 결과(통과/불합격/미수행).",
    "#      확인할 것: 매크로 정의와 펼친 글이 같은 뜻인지, 그 커서로 만든 offsetof 치환(out/diff)이 맞는지.",
    "#      미수행(컴파일러 없음)은 아무도 확인하지 않은 값이다. 결정할 것: 컴파일러가 없을 때도 펼칠지(지금) / 있을 때만 펼칠지.",
    "# [39] 겹지정 판단에서 인자가 멤버·전역 변수라 종류를 정하지 않고 '확인 필요'로 받음(지역 변수·함수 인자만 본다).",
    "#      줄: 파일:줄, 바뀐 호출, 그 변수의 선언(찾은 경우), 멤버·전역까지 봤다면 내렸을 판단.",
    "#      결정할 것: 멤버·전역 변수의 선언도 볼지(보면 그 판단대로 받거나 수동 검토로 돌린다).",
    "#")


class _CaseSink:
    """(0.13.0) 실제 시험 뒤 사람이 확인할 사례만 모으는 파일(logs/review_cases.log). 콘솔에는 내지 않는다."""

    def __init__(self):
        self.lock = threading.Lock()
        self.fh, self.path, self.early, self.count = None, None, [], {}

    def open(self, path):
        """파일은 첫 사례가 생길 때 만든다(사례가 없으면 파일도 없다)"""
        self.close()
        with self.lock:
            self.path, self.count = path, {}
            early, self.early = self.early, []
        for num, line in early:
            self.write(num, line)

    def close(self):
        with self.lock:
            if self.fh:
                self.fh.close()
            self.fh, self.path = None, None

    def write(self, num, line):
        with self.lock:
            self.count[num] = self.count.get(num, 0) + 1
            if self.fh is None and self.path:
                os.makedirs(os.path.dirname(self.path), exist_ok=True)
                new = not os.path.exists(self.path) or os.path.getsize(self.path) == 0
                self.fh = open(self.path, "a", encoding="utf-8")
                if new:                                        # 처음 만들 때만 안내를 붙인다(이어서 실행하면 뒤에 덧붙는다)
                    self.fh.write("\n".join(CASE_HELP) % VERSION + "\n")
            if self.fh:
                self.fh.write(line + "\n")
                self.fh.flush()
            else:
                self.early.append((num, line))


_CASES = _CaseSink()

TRACE_HELP = (
    "# 추적 기록 (vupdate %s). 실제 시험 한 번으로 원인을 잡기 위한 체크포인트 기록이다. 동작에는 영향이 없다.",
    "# 줄 꼴: 시각 [체크포인트][모듈][함수명] 키=값 … . 찾기 예) findstr /L /C:\"[C22]\" trace.log",
    "# C00 실행 환경   C01 도구·컴파일러   C02 개발자 환경(VsDevCmd)   C10 단계 시작·끝과 상태 건수",
    "# C20 sLLM 호출(모든 종류)   C21 작업 계획   C22 작업 판정   C23 수정 블록 판정   C24 수정 기록   C25 수정 빼기·되살림",
    "# C30 컴파일 한 번(실제 cl 명령 포함)   C31 컴파일 기록 다시 씀/새로 함",
    "# C40 재처리 분류   C41 재처리 곳마다 붙인 글   C42 재처리 다시 연 곳   C43 대상 없음·비슷한 이름   C44 밀어내기   C45 고친 줄 합치기",
    "# C90 경고와 함께 잡힌 예외의 호출 경로   C99 끝 요약(자세한 것은 trace_summary.md, 표는 db/*.csv)",
    "#")


class _TraceSink:
    """(0.14.2) 체크포인트 기록(logs/trace.log)과 끝 요약의 재료. 콘솔에는 내지 않는다"""

    def __init__(self):
        self.lock = threading.Lock()
        self.fh, self.count, self.stat = None, {}, {}

    def open(self, path):
        self.close()
        with self.lock:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            new = not os.path.exists(path) or os.path.getsize(path) == 0
            self.fh = open(path, "a", encoding="utf-8")
            self.count, self.stat = {}, {}
            if new:
                self.fh.write("\n".join(TRACE_HELP) % VERSION + "\n")
            self.fh.flush()

    def close(self):
        with self.lock:
            if self.fh:
                self.fh.close()
            self.fh = None

    def write(self, code, line):
        with self.lock:
            self.count[code] = self.count.get(code, 0) + 1
            if self.fh:
                self.fh.write(line + "\n")
                self.fh.flush()

    def add(self, name, value):
        """끝 요약용 값 모으기"""
        with self.lock:
            self.stat.setdefault(name, []).append(value)


_TRACE = _TraceSink()


def _tv(v, n=300):
    """추적 줄의 값: 줄바꿈을 보이게, 길면 자른다"""
    t = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, default=str)
    t = t.replace("\r", "\\r").replace("\n", "\\n")
    return t if len(t) <= n else t[:n] + "…(%d자)" % len(t)


def _qh(text):
    """물음 글의 짧은 지문(sLLM 호출 줄과 작업 판정 줄을 잇는다)"""
    return hashlib.sha256((text or "").encode("utf-8", "replace")).hexdigest()[:10]


class Log:
    """구획별 로거. 접두어 [모듈][함수명]의 함수명은 호출한 함수 이름을 자동으로 넣는다."""

    def __init__(self, module):
        self.module = module

    def _emit(self, level, msg):
        func = sys._getframe(2).f_code.co_name
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        _SINK.write(level, "%s %-5s [%s][%s] %s" % (ts, level, self.module, func, msg))

    def debug(self, msg):
        self._emit("DEBUG", msg)

    def info(self, msg):
        self._emit("INFO", msg)

    def warn(self, msg):
        self._emit("WARN", msg)
        if sys.exc_info()[0] is not None:                      # (0.14.2) 예외를 잡고 경고만 낸 곳: 호출 경로를 추적 기록에 남긴다
            self._trace("C90", "경고=%s 예외=%s" % (_tv(msg, 300), _tv(traceback.format_exc().strip(), 2500)))

    def trace(self, code, msg):
        """(0.14.2) 체크포인트 기록: logs/trace.log 에 '[코드][모듈][함수명] 키=값' 꼴로 남긴다"""
        self._trace(code, msg)

    def _trace(self, code, msg):
        func = sys._getframe(2).f_code.co_name
        _TRACE.write(code, "%s [%s][%s][%s] %s" % (time.strftime("%Y-%m-%d %H:%M:%S"), code, self.module, func, msg))

    def error(self, msg):
        self._emit("ERROR", msg)

    def exception(self, msg):
        self._emit("ERROR", msg + "\n" + traceback.format_exc().rstrip())

    def case(self, num, msg):
        """(0.13.0) 실제 시험 뒤 확인할 사례: logs/review_cases.log 에 '[번호][모듈][함수명]' 꼴로 따로 남긴다. run.log 에도 같은 글을 DEBUG 로 둔다"""
        func = sys._getframe(1).f_code.co_name
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        _CASES.write(num, "%s [%s][%s][%s] %s" % (ts, num, self.module, func, msg))
        _SINK.write("DEBUG", "%s DEBUG [%s][%s] [%s] %s" % (ts, self.module, func, num, msg))


LOG = Log("M01.공통")


def app_dir():
    """exe(또는 이 .py)가 놓인 폴더. config/ 를 여기서 찾는다."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def write_bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def write_text(path, text, encoding="utf-8"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding=encoding, newline="\n") as f:
        f.write(text)


def norm_rel(path):
    """DB와 보고서에 쓰는 상대 경로 표기(구분자는 항상 /)."""
    return path.replace("\\", "/")


def md_escape(s):
    return str(s).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


# ============================================================================
# [M02 설정]  버전 대응표, 프로필/요청사항/서버 설정
# 목적: 입력값을 한 곳에서 검증한다. VS 제품 연도, 툴셋, C++ 언어 표준은 숫자
#       체계가 서로 달라 헷갈리기 쉬우므로 축별로 형식을 검사한다(요구사항 B9).
# 수정: 새 VS 버전이 나오면 VERSION_MAP 에 한 줄 추가한다.
# ============================================================================
LOGC = Log("M02.설정")

VERSION_MAP = {
    2005: {"product": "8.0", "toolset": "v80", "msc_ver": 1400},
    2008: {"product": "9.0", "toolset": "v90", "msc_ver": 1500},
    2010: {"product": "10.0", "toolset": "v100", "msc_ver": 1600},
    2012: {"product": "11.0", "toolset": "v110", "msc_ver": 1700},
    2013: {"product": "12.0", "toolset": "v120", "msc_ver": 1800},
    2015: {"product": "14.0", "toolset": "v140", "msc_ver": 1900},
    2017: {"product": "15.x", "toolset": "v141", "msc_ver": 1910},
    2019: {"product": "16.x", "toolset": "v142", "msc_ver": 1920},
    2022: {"product": "17.x", "toolset": "v143", "msc_ver": 1930},
}
STD_ORDER = ["c++14", "c++17", "c++20", "c++latest"]

DEFAULT_SERVER = {
    "llm": {
        "endpoint": "",              # 예: http://localhost:8000/v1  (비우면 sLLM 단계는 수동 검토로 넘긴다)
        "model": "gemma4-31b",
        "api_key": "",
        "use_system_role": True,
        "max_total_tokens": 24000,   # 요청 1건의 입력+출력 합계 한도
        "max_output_tokens": 3000,
        "max_parallel": 4,           # 서버가 허용하는 동시 요청 수. --max-parallel 은 이 값 이하로만 낮출 수 있다
        "timeout_sec": 300,
        "retries": 2,                # 수정 블록 기각 시 재요청 횟수
        "need_context_rounds": 2,
        "server_prompt_reserve_tokens": 0,  # 서버가 공통 프롬프트를 덧붙일 때 그 몫으로 비워 둘 토큰 수
        "busy_retries": 5,           # 과부하 응답(429, 503)일 때 기다렸다 다시 보내는 횟수
        "extra_body": {},            # 요청 본문에 그대로 더할 값(추론 모드 끄기 등 서버별 옵션. 요구사항 D13)
        "calibrate_first": True,     # 첫 요청 1건으로 실제 토큰 수를 확인한 뒤 나머지를 보낸다
    },
    "limits": {
        "big_init_chars": 2000,      # 이보다 긴 초기화 목록은 sLLM에 보내지 않고 자리표시자로 바꾼다
        "slice_context_lines": 25,   # 수정 지점 앞뒤로 같이 보낼 줄 수
        "cluster_gap_lines": 30,     # 이 줄 수 안의 수정 지점은 한 작업으로 묶는다
        "chunk_enabled": True,       # 한도를 넘는 구간을 나눠 순서대로 처리(분할 순차). False 면 수동 검토로 보낸다
        "chunk_ledger_chars": 1500,  # 뒤 조각에 넘기는 "앞 조각에서 바꾼 내용"의 최대 글자 수
        "ask_max_sites": 0,          # 사용자 요청문 하나가 sLLM 에 맡길 줄 수의 상한. 0 이면 두지 않는다(양은 --max-calls 로 조절한다)
        "task_max_targets": 8,       # 독립 수정: 작업 하나에 넣는 수정 지점의 최대 수. 0 이면 나누지 않는다(0.7.1 방식)
        "task_max_lines": 150,       # 독립 수정: 작업 하나의 첫 지점과 끝 지점 사이의 최대 줄 수. 0 이면 보지 않는다
        "ref_decl": True,            # 대상 줄에 쓰인 이름의 선언과 감싼 구문의 머리를 [참고]로 붙인다
        "ref_chars": 1500,           # [참고: 선언]에 넣는 글자 수의 상한
        "new_name_check": "mark",    # 수정에 조각·패키지 어디에도 없는 이름이 생겼을 때: mark(검토 메모만) / reject(기각하고 다시 요청) / off
        "known_names": [],           # 새 이름 검사에서 아는 이름으로 칠 것(사내 공용 함수 등). 표준 C·CRT 의 흔한 이름은 내장돼 있다
        "scrt_raw_calls": [],        # --compat-llm 2 이상: 버퍼를 바이트 단위로 쓰는 자체 함수의 이름(예: SendPacket). 이 함수에 넘기는 버퍼는 보안 CRT 변환에서 뺀다
        "word_suffixes": ["s", "er", "ger", "ing", "ging", "ed", "ged"],   # 요청문: 낱말 뒤에 붙어도 같은 낱말로 보는 꼴(log -> logs, logger, logging)
        "ask_max_candidates": 600,   # 요청문: 낱말로 고른 후보 이름의 최대 수(많이 쓰인 순서로 자른다)
        "ask_check_over": 8,         # 요청문: 낱말로 고른 후보가 이 수를 넘으면 sLLM 에 번호로 추리게 한다. 0 이면 묻지 않고 전부 대상으로 한다
        "impact_mode": "report",     # (0.11.0) 수정의 영향도: report(받고 목록만) / limit(바깥에 영향을 주는 sLLM 수정을 막음) / propagate(영향받는 곳까지 고침). --impact
        "post_check": False,         # (0.11.0) 빌드로 확인할 수 없는 파일의 수정을 sLLM 이 재검토한다. --post-check
        "force_fix": False,          # (0.11.0) 모델이 요청한 정의를 찾지 못했을 때: False 면 수동 검토로, True 면 그 이름에 기대지 않는 수정만 하라고 다시 묻는다(--force-fix)
        "ask_match_level": 1,        # 요청문: 이름을 찾는 범위. 1 정확히 같은 이름만 / 2 대소문자만 다른 이름까지 / 3 그 낱말이 든 모든 이름까지 / 4 그 글자가 든 모든 이름까지(--ask-match 가 우선)
        "ask_widen_max": 30,         # 요청문: 이름 하나를 넓혀 찾았을 때 대상으로 삼는 이름의 최대 수(많이 쓰인 순서로 자른다)
        "progress_every": 10,        # sLLM 단계: 응답을 이만큼 받을 때마다 진행 상황을 로그에 적는다
        "progress_sec": 60,          # sLLM 단계: 응답이 뜸해도 이 시간(초)마다 한 번은 진행 상황을 적는다(응답이 올 때 적는다)
        "soft_retry": 0,             # sLLM 단계: 고치지 않아도 설정으로 해결되는 줄(3단계의 남은 사용 중단 경고)만 든 작업의 답이 모두 걸러졌을 때 다시 물을지(0 묻지 않음, 1 물음)
        "ask_log_chars": 6000,       # 요청문: 의미 분석의 답 원문을 run.log 에 적을 때의 글자 수 상한(넘으면 자르고 원문 파일을 알려 준다. 0 이면 적지 않는다)
        "tally_log_notes": 8,        # 집계: run.log 에 적는 미수정·오류 비고의 수(단계마다, 의도마다. 전체는 보고서와 out/ask_trace.md 에 있다)
        "decl_change_check": True,   # 선언을 없앴는데 다른 줄에서 쓰이거나, 이미 있는 이름을 다시 선언한 수정을 기각한다
        "size_arg_check": True,      # 새로 쓴 sizeof(이름) 의 이름이 포인터로 확정되면 기각한다
        "rule_candidate_min": 3,     # 보고서의 규칙 후보: sLLM 이 같은 수정을 이 횟수 이상 했을 때 알린다
        "chunk_head_lines": 25,      # 뒤 조각에 참고로 붙이는 함수 앞부분 줄 수
        "compile_timeout_sec": 180,
        "compile_parallel": 0,       # 컴파일 검사 동시 수. 0 이면 CPU 수에 맞춘다(--compile-parallel 로도 지정)
        "keep_work": False,          # (0.14.2) 끝난 실행의 snapshot, work 를 남긴다. 기본은 지운다(문제를 직접 컴파일해 볼 때만 true)
    },
    "compile": {"mode": "changed"},  # off | changed (변경 파일만 검사)
}


def load_json(path, what):
    try:
        with open(path, "r", encoding="utf-8-sig") as f:
            return json.load(f)
    except FileNotFoundError:
        raise UserInputError("%s 파일이 없습니다: %s" % (what, path))
    except json.JSONDecodeError as e:
        raise UserInputError("%s 파일의 JSON 형식 오류: %s (%s)" % (what, path, e))


def find_config(name, sub):
    """설정 파일 찾기. 경로를 그대로 주거나, config/<sub>/<name>.json 의 이름만 줘도 된다."""
    if os.path.isfile(name):
        return name
    cand = os.path.join(app_dir(), "config", sub, name if name.endswith(".json") else name + ".json")
    if os.path.isfile(cand):
        return cand
    raise UserInputError("설정을 찾을 수 없습니다: %s (찾아본 곳: %s)" % (name, cand))


def deep_merge(base, over):
    out = dict(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_server_config(path):
    cfg = json.loads(json.dumps(DEFAULT_SERVER))
    cand = path or os.path.join(app_dir(), "config", "server.json")
    if os.path.isfile(cand):
        cfg = deep_merge(cfg, load_json(cand, "서버 설정"))
        LOGC.info("서버 설정 읽음: %s" % cand)
    elif path:
        raise UserInputError("서버 설정 파일이 없습니다: %s" % path)
    else:
        LOGC.info("서버 설정 파일 없음. 기본값 사용(sLLM 주소 미설정)")
    return cfg


_AXIS_HELP = ("버전 값은 세 가지 체계가 있습니다. "
              "VS 제품 연도(2008, 2022) / 툴셋(v90, v143) / C++ 언어 표준(c++14, c++17, c++20). "
              "9, 13, 14 처럼 어느 체계인지 알 수 없는 값은 받지 않습니다.")


def _parse_vs(value, label):
    try:
        year = int(str(value).strip())
    except ValueError:
        year = -1
    if year not in VERSION_MAP:
        raise UserInputError("%s 값이 올바르지 않습니다: %r. 사용할 수 있는 값: %s. %s"
                             % (label, value, ", ".join(str(y) for y in sorted(VERSION_MAP)), _AXIS_HELP))
    return year


_COMPILER_KEYS = {"vs", "toolset", "cpp_standard", "conformance", "platform", "charset"}


ENV_AXES = (("os", "OS"), ("db", "DB"))        # 컴파일러 말고 원본/대상을 받는 환경값(키, 표시 이름). 축을 늘리려면 여기와 명령줄 인자에 더한다


def _env_text(args, name):
    return " ".join(str(getattr(args, name, None) or "").split())[:80]


def env_axis_text(a):
    """원본/대상 값을 한 줄로: 'Windows 7 -> Windows 11', 대상만 있으면 'Windows 11', 원본만 있으면 'Windows 7 (대상 미지정)'"""
    f, t = (a or {}).get("from") or "", (a or {}).get("to") or ""
    if f and t and f.lower() != t.lower():
        return "%s -> %s" % (f, t)
    return t or (("%s (대상 미지정)" % f) if f else "")


def build_env(args):
    """명령줄 인자로 환경값을 만든다. 주지 않은 값은 기본값(B9). (프로필 파일과 환경값 축은 0.9.0 에서 뺐다)"""
    f, t, pol = {}, {}, {}
    if getattr(args, "from_vs", None):
        f["vs"] = args.from_vs
    if getattr(args, "to_vs", None):
        t["vs"] = args.to_vs
    if getattr(args, "cpp_standard", None):
        t["cpp_standard"] = args.cpp_standard
    for key in ("platform", "conformance", "charset"):
        if getattr(args, key, None):
            t[key] = getattr(args, key)
    if getattr(args, "deprecated", None):
        pol["deprecated_warnings"] = args.deprecated
    if "vs" not in f or "vs" not in t:
        raise UserInputError("원본과 대상의 VS 제품 연도가 필요합니다. --from-vs 2008 --to-vs 2022 처럼 "
                             "줍니다.")
    from_vs = _parse_vs(f["vs"], "원본 VS(from.vs)")
    to_vs = _parse_vs(t["vs"], "대상 VS(to.vs)")
    if to_vs <= from_vs:
        raise UserInputError("대상 VS(%d)는 원본 VS(%d)보다 뒤여야 합니다." % (to_vs, from_vs))

    std = t.get("cpp_standard")
    if to_vs < 2015:
        std = None                       # 2015 이전에는 언어 표준 선택 옵션이 없다
    else:
        std = str(std or "c++14").strip().lower()
        if std not in STD_ORDER:
            raise UserInputError("C++ 언어 표준 값이 올바르지 않습니다: %r. 사용할 수 있는 값: %s. %s"
                                 % (t.get("cpp_standard"), ", ".join(STD_ORDER), _AXIS_HELP))
    from_std = str(getattr(args, "from_cpp_standard", None) or f.get("cpp_standard") or "").strip().lower() or None
    if from_std and from_std not in STD_ORDER:
        raise UserInputError("원본 쪽 C++ 언어 표준 값이 올바르지 않습니다: %r. 사용할 수 있는 값: %s"
                             % (from_std, ", ".join(STD_ORDER)))
    toolset = VERSION_MAP[to_vs]["toolset"]
    if t.get("toolset"):
        ts = str(t["toolset"]).strip().lower()
        if not re.match(r"^v\d{2,3}$", ts):
            raise UserInputError("툴셋 값이 올바르지 않습니다: %r (예: v143). %s" % (t["toolset"], _AXIS_HELP))
        if ts != toolset:
            LOGC.warn("프로필의 툴셋 %s 이(가) VS %d 의 기본 툴셋 %s 과(와) 다릅니다. 프로필 값을 씁니다."
                      % (ts, to_vs, toolset))
        toolset = ts

    def pick(d, key, allowed, default):
        v = str(d.get(key, default)).strip().lower()
        if v not in allowed:
            raise UserInputError("%s 값이 올바르지 않습니다: %r. 사용할 수 있는 값: %s"
                                 % (key, d.get(key, default), ", ".join(allowed)))
        return v

    env = {
        "from_vs": from_vs, "to_vs": to_vs, "from_std": from_std,
        "from_toolset": VERSION_MAP[from_vs]["toolset"], "to_toolset": toolset,
        "cpp_standard": std,
        "conformance": pick(t, "conformance", ["off", "on"], "off"),
        "platform": pick(t, "platform", ["keep", "x86", "x64"], "keep"),
        "charset": pick(t, "charset", ["keep", "mbcs", "unicode"], "keep"),
        "policy": {"deprecated_warnings": pick(pol, "deprecated_warnings", ["suppress", "fix"], "suppress")},
        # OS 와 DB 의 원본/대상(선택). 제품 이름과 판을 글로 적는다(예: "Windows 7", "Oracle 19c"). 쓰이는 곳:
        # 모든 sLLM 요청의 [환경], 보고서, WINVER 를 올릴 값(to_os), 규칙의 발동 조건(when 의 os, db, os_changed, db_changed)
        "os": {"from": _env_text(args, "from_os"), "to": _env_text(args, "to_os")},
        "compat": compat_level_of(getattr(args, "compat_llm", None)),     # 환경 호환성 항목의 처리 깊이(1, 2, 3). 규칙의 조건(when 의 compat)에 쓴다
        "db": {"from": _env_text(args, "from_db"), "to": _env_text(args, "to_db")},
    }
    if std in ("c++20", "c++latest") and env["conformance"] == "off":
        env["conformance"] = "on"
        LOGC.warn("언어 표준 %s 은(는) 준수 모드(/permissive-)를 함께 켠다(VS2019 16.11 부터). 준수 모드를 켠 것으로 처리한다. "
                  "끄려면 프로젝트에 /permissive 를 따로 줘야 한다" % std)
    LOGC.info("환경값 확정: VS %d(%s) -> VS %d(%s), 언어 표준 %s, 준수 모드 %s, 플랫폼 %s, 문자셋 %s, "
              "deprecated 경고 %s" % (from_vs, env["from_toolset"], to_vs, toolset, std or "(선택 없음)",
                                    env["conformance"], env["platform"], env["charset"],
                                    env["policy"]["deprecated_warnings"]))
    return env


def env_summary_lines(env):
    """환경값을 사람이 읽는 줄 목록으로. 보고서와 sLLM 프롬프트의 [환경]에 그대로 들어간다."""
    lines = [
        "VS 제품: %d -> %d" % (env["from_vs"], env["to_vs"]),
        "툴셋: %s -> %s" % (env["from_toolset"], env["to_toolset"]),
        "C++ 언어 표준: %s" % (env["cpp_standard"] or "(선택 없음)"),
        "준수 모드(/permissive-): %s" % env["conformance"],
        "플랫폼: %s" % env["platform"],
        "문자셋: %s" % env["charset"],
        "deprecated 경고 처리: %s" % env["policy"]["deprecated_warnings"],
    ]
    for key, label in ENV_AXES:
        txt = env_axis_text(env.get(key))
        if txt:
            lines.append("%s: %s" % (label, txt))
    return lines


def _load_request_file(args):
    """요청 파일(--request) 읽기. 없으면 빈 요청.
    features: 기능 변경(배열 -> 구조체 등). 규칙으로 처리할 수 있는 부분은 규칙으로 처리한다.
    common  : 공통 요청. 문장 목록이며 sLLM 에 보내는 모든 조각의 [수정 지침] 뒤에 붙는다. 규칙 수정에는 영향이 없다."""
    if not getattr(args, "request", None):
        return {"features": [], "common": [], "_asks_raw": []}
    path = find_config(args.request, "requests")
    req = load_json(path, "요청사항")
    feats = req.get("features") or []
    base = os.path.dirname(os.path.abspath(path))
    for ft in feats:
        if "id" not in ft or "type" not in ft:
            raise UserInputError("요청사항의 각 항목에는 id 와 type 이 필요합니다: %r" % (ft,))
        if ft["type"] == "array_to_struct":
            if "target" not in ft:
                raise UserInputError("array_to_struct 요청에는 target(배열 이름)이 필요합니다: %s" % ft["id"])
            mp = ft.get("mapping")
            if isinstance(mp, str):          # CSV 파일: 인덱스,필드명
                mpath = mp if os.path.isabs(mp) else os.path.join(base, mp)
                table = {}
                try:
                    with open(mpath, "r", encoding="utf-8-sig", newline="") as f:
                        for row in csv.reader(f):
                            if len(row) >= 2 and row[0].strip() and not row[0].strip().startswith("#"):
                                table[row[0].strip()] = row[1].strip()
                except FileNotFoundError:
                    raise UserInputError("매핑표 파일이 없습니다: %s" % mpath)
                ft["mapping"] = table
            elif not isinstance(mp, dict) or not mp:
                raise UserInputError("array_to_struct 요청에는 mapping(인덱스 -> 필드명)이 필요합니다: %s" % ft["id"])
            old = [k for k in _ARR_OLD_KEYS if k in ft]
            if old:
                LOGC.warn("요청 %s: %s 은(는) 0.9.0 에서 뺀 키라 읽지 않습니다. 기계적으로 못 바꾸는 사용처는 sLLM 에 맡기고, "
                          "하나라도 실패하면 요청 전체를 되돌립니다" % (ft["id"], ", ".join(old)))
        elif ft["type"] in ("buffer_fields", "record_group"):
            tg = ft.get("targets", [])
            if isinstance(tg, str):
                ft["targets"] = tg = [tg]
            if not isinstance(tg, list) or not all(isinstance(x, str) and x.strip() for x in tg):
                raise UserInputError("%s 요청의 targets 는 이름(함수, 버퍼, 배열, 파일 패턴)의 목록입니다: %s" % (ft["type"], ft["id"]))
            if ft.get("cast") not in (None, "existing", "add"):
                raise UserInputError("buffer_fields 요청의 cast 는 existing(기본) 또는 add 입니다: %s" % ft["id"])
            if ft.get("method") not in (None, "offset", "local_copy"):
                raise UserInputError("buffer_fields 요청의 method 는 offset(기본) 또는 local_copy 입니다: %s" % ft["id"])
            if ft.get("cursor") not in (None, "keep", "replace"):
                raise UserInputError("buffer_fields 요청의 cursor 는 keep(기본) 또는 replace 입니다: %s" % ft["id"])
            if ft.get("struct") is not None and not isinstance(ft["struct"], (str, dict)):
                raise UserInputError("buffer_fields 요청의 struct 는 구조체 이름이거나 {함수 이름: 구조체 이름} 입니다: %s" % ft["id"])
            for k in ("var_name", "struct_name"):
                if ft.get(k) is not None and not re.match(r"^[A-Za-z_]\w*$", str(ft[k])):
                    raise UserInputError("record_group 요청의 %s 는 C 의 이름이어야 합니다: %s" % (k, ft["id"]))
    common = req.get("common") or []
    if isinstance(common, str):
        common = [common]
    common = [" ".join(str(x).split()) for x in common if str(x).strip()]
    if sum(len(x) for x in common) > 1500:
        raise UserInputError("공통 요청(common)이 너무 깁니다(합계 1,500자 이내). 모든 sLLM 요청에 붙으므로 짧게 적습니다.")
    LOGC.info("요청사항 읽음: %s (기능 변경 %d건, 공통 요청 %d건)" % (path, len(feats), len(common)))
    raw = []                                  # 요청 파일의 asks: 요청문 글의 목록(글 또는 {"text"})
    for it in req.get("asks") or []:
        raw.append(str(it.get("text", "")) if isinstance(it, dict) else str(it))
    return {"features": feats, "common": common, "_asks_raw": raw}


# ----------------------------------------------------------------------------
# 실행 옵션: 실행할 때마다 사람이 정하는 값(ctx.opts)과 PC 마다 다른 값(환경변수)
# 값이 놓이는 자리(06_충족점검.md 5.3)
#   실행 옵션   : 대상과 환경값, 처리 범위, 단계 건너뛰기, 동시 수 낮추기, 호출자
#   환경변수    : sLLM(중계 서버) 주소, Visual Studio 설치 폴더. exe 에 주소를 넣어 배포하지 않기 위한 것이다
#   서버 설정   : 토큰 한도, 허용 동시 수, 모델 이름. 서버가 정하는 값이며 py 는 받아 쓰기만 한다
# ----------------------------------------------------------------------------
ENV_LLM_ENDPOINT = "VUPDATE_LLM_ENDPOINT"     # sLLM(또는 중계 서버) 주소. --llm-endpoint 를 주지 않았을 때 쓴다
ENV_VS_PATH = "VUPDATE_VS_PATH"               # Visual Studio 설치 폴더. --vs-path 를 주지 않았을 때 쓴다
ENV_SDK_PATH = "VUPDATE_SDK_PATH"             # Windows SDK 폴더. --sdk-path 를 주지 않았을 때 쓴다
ENV_SDK_PATH_TYPO = "VUPDATE_SKD_PATH"        # 흔한 오타. 값이 있으면 받아 주되 경고한다


def load_exceptions(path):
    """예외 파일을 읽는다(요구사항 C11 프로젝트별 예외, J4 고유 매크로). 경로가 없으면 빈 예외를 돌려준다.
    형식: {"rules_off": ["규칙 ID"],
           "skip": [{"path": "Src/Legacy/*", "rules": ["규칙 ID"], "lines": "120-140"}],
           "brace_macros": {"open": ["BEGIN_NS"], "close": ["END_NS"], "ignore": ["DECLARE_X"]},
           "exports": ["ExportedFunc"]}   (0.11.0: 패키지 밖에서 쓰는 이름. --impact 가 이 이름의 선언 변경을 막는다)
    skip 항목에서 rules 를 생략하면 모든 규칙, lines 를 생략하면 파일 전체다. path 는 패키지 기준 경로(와일드카드 가능)다."""
    exc = {"rules_off": [], "skip": [], "brace_macros": {"open": [], "close": [], "ignore": []}, "exports": []}
    if not path:
        return exc
    raw = load_json(path, "예외")
    if not isinstance(raw, dict):
        raise UserInputError("예외 파일은 JSON 객체여야 합니다: %s" % path)
    exc["rules_off"] = [str(x).strip() for x in raw.get("rules_off") or [] if str(x).strip()]
    for it in raw.get("skip") or []:
        if not isinstance(it, dict) or not it.get("path"):
            raise UserInputError("예외 파일의 skip 항목에는 path 가 필요합니다: %r" % (it,))
        lines = None
        if it.get("lines"):
            m = re.match(r"^\s*(\d+)\s*(?:-\s*(\d+))?\s*$", str(it["lines"]))
            if not m:
                raise UserInputError("예외 파일의 lines 는 '120' 또는 '120-140' 으로 적습니다: %r" % (it["lines"],))
            lines = (int(m.group(1)), int(m.group(2) or m.group(1)))
        rules = it.get("rules") or ["*"]
        rules = [rules] if isinstance(rules, str) else rules
        exc["skip"].append({"path": str(it["path"]).replace("\\", "/").strip("/").lower(),
                            "rules": {str(x).upper() for x in rules}, "lines": lines})
    exc["exports"] = [str(x).strip() for x in raw.get("exports") or [] if re.match(r"^[A-Za-z_]\w*$", str(x).strip())]   # (0.11.0) 패키지 밖에서 쓰는 이름
    bm = raw.get("brace_macros") or {}
    for k in ("open", "close", "ignore"):
        exc["brace_macros"][k] = [str(x) for x in bm.get(k) or [] if re.match(r"^[A-Za-z_]\w*$", str(x))]
    LOGC.info("예외 파일 읽음: %s (끈 규칙 %d개, 제외 항목 %d개, 고유 매크로 %d개)"
              % (path, len(exc["rules_off"]), len(exc["skip"]), sum(len(v) for v in exc["brace_macros"].values())))
    return exc


def exc_skip(exc, rel, rule_id, line):
    """탐지 지점이 예외 파일의 skip 항목에 걸리면 True."""
    r = rel.lower()
    for it in exc.get("skip") or []:
        p = it["path"]
        if not (fnmatch.fnmatch(r, p) or r.startswith(p + "/") or os.path.basename(r) == p):
            continue
        if "*" not in it["rules"] and rule_id.upper() not in it["rules"]:
            continue
        if it["lines"] and not (it["lines"][0] <= line <= it["lines"][1]):
            continue
        return True
    return False


_ASK_MAX_CHARS = 4000


def load_request(args):
    """요청사항 전체를 읽는다.
      - 요청 파일(--request)의 정형 요청(features: 배열 -> 구조체), 공통 요청(common), 요청문(asks: 글의 목록)
      - 명령줄의 요청문(--ask. 줄 때마다 요청 하나)과 요청문 파일(--ask-file. 파일 전체가 요청 하나. # 으로 시작하는 줄은 뺀다)
    요청문에는 정해진 형식이 없다. 적힌 글을 그대로 sLLM 의 의미 분석에 보내고(S5 의 _analyze_asks), 거기서 의도별로 나뉜다.
    돌려주는 값: {"features", "common", "common_base", "asks_raw": [{"id", "text"}], "asks": []}. 실행 정보에 저장된다."""
    req = _load_request_file(args)
    texts = list(req.pop("_asks_raw", []))
    path = getattr(args, "ask_file", None)
    if path:
        if not os.path.isfile(path):
            raise UserInputError("요청문 파일이 없습니다: %s" % path)
        body = "\n".join(l for l in read_log_text(path).splitlines() if not l.lstrip().startswith("#")).strip()
        if body:
            texts.append(body)
    texts += [str(x) for x in (getattr(args, "ask", None) or [])]
    req["asks_raw"] = []
    for t in texts:
        t = str(t).replace("\ufeff", "").strip()
        if not t:
            continue
        if len(t) > _ASK_MAX_CHARS:
            raise UserInputError("요청문이 너무 깁니다(%d자. 한 건에 %d자 이내). 요청을 나눠 --ask 를 여러 번 줍니다." % (len(t), _ASK_MAX_CHARS))
        req["asks_raw"].append({"id": "ASK-%d" % (len(req["asks_raw"]) + 1), "text": t})
    req["asks"] = []
    req["common"] = list(req.get("common") or [])
    req["common_base"] = list(req["common"])
    if req["asks_raw"]:
        LOGC.info("요청문 %d건을 읽음(영향범위 단계에서 sLLM 이 의도별로 나눈다)" % len(req["asks_raw"]))
    return req


def default_caller():
    """호출자 표시의 기본값: PC 이름\\계정. 서버 쪽 기록에서 누가 보낸 요청인지 가리는 데 쓴다."""
    host = os.environ.get("COMPUTERNAME") or os.environ.get("HOSTNAME") or ""
    if not host:
        try:
            host = socket.gethostname()
        except Exception:
            host = "unknown-pc"
    user = os.environ.get("USERNAME") or os.environ.get("USER") or ""
    if not user:
        try:
            user = getpass.getuser()
        except Exception:
            user = "unknown"
    return "%s\\%s" % (host, user)


def _split_patterns(values):
    """--only, --exclude 값(여러 번 주거나 쉼표로 이어 준 것)을 패턴 목록으로 만든다."""
    out = []
    for v in values or []:
        for p in str(v).split(","):
            p = p.strip().replace("\\", "/").strip("/").lower()
            if p and p not in out:
                out.append(p)
    return out


def in_scope(rel, only, exclude):
    """처리 범위에 드는 파일인가. 패턴은 패키지 기준 상대 경로에 대는 와일드카드(*, ?)이고 대소문자를 가리지 않는다.
    와일드카드 없이 폴더나 파일 이름만 줘도 된다(Src/Net, Main.cpp)."""
    r = rel.lower()

    def hit(p):
        return fnmatch.fnmatchcase(r, p) or fnmatch.fnmatchcase(r, "*/" + p) or ("/" + p + "/") in ("/" + r)

    if only and not any(hit(p) for p in only):
        return False
    return not any(hit(p) for p in exclude or [])


def collect_opts(args, saved=None):
    """실행 옵션 묶음(ctx.opts)을 만든다.
    재처리할 때(saved 가 None 이 아닐 때)는 기준 실행의 값에서 시작하고, 명령줄에 다시 준 값만 덮어쓴다(_make_ctx 가 RETRY_OPTS_OK 밖의 값은 되돌린다).
    처리 범위(only, exclude)와 호출자는 처음 실행의 값을 그대로 쓴다(중간에 바꾸면 앞 단계 결과와 어긋난다)."""
    o = {"no_llm": False, "no_compile": False, "compat_llm": 1, "only": [], "exclude": [], "caller": "",
         "max_parallel": 0, "compile_parallel": -1, "disable_rules": [], "exceptions": "", "backups": "skip", "ask_match": 0, "force_fix": None, "impact": None, "post_check": None}
    if saved is not None:
        o.update({k: saved[k] for k in o if k in saved})
    for k in ("no_llm", "no_compile"):
        if getattr(args, k, False):
            o[k] = True
    # 환경 호환성 항목의 sLLM 수정 단계(1, 2, 3). 명령줄에 주지 않았으면 처음 실행의 값(없으면 1)을 쓴다
    o["compat_llm"] = compat_level_of(getattr(args, "compat_llm", None), compat_level_of(o.get("compat_llm")))
    v = getattr(args, "max_parallel", None)
    if v is not None:
        if int(v) < 1:
            raise UserInputError("--max-parallel 은 1 이상이어야 합니다: %s" % v)
        o["max_parallel"] = int(v)
    v = getattr(args, "compile_parallel", None)
    if v is not None:
        if int(v) < 0:
            raise UserInputError("--compile-parallel 은 0(자동) 이상이어야 합니다: %s" % v)
        o["compile_parallel"] = int(v)
    v = getattr(args, "max_calls", None)      # 호출 예산은 실행할 때마다 새로 준다(재처리할 때 앞의 값을 물려받지 않는다)
    if v is not None and int(v) < 1:
        raise UserInputError("--max-calls 는 1 이상이어야 합니다: %s" % v)
    o["max_calls"] = int(v) if v is not None else 0
    if saved is None:                         # 예외 파일도 처음 실행의 값을 그대로 쓴다
        o["disable_rules"] = [x.strip() for v in (getattr(args, "disable_rule", None) or []) for x in str(v).split(",") if x.strip()]
        for key, what in (("exceptions", "예외 파일"),):
            p = getattr(args, key, None) or ""
            if p and not os.path.isfile(p):
                raise UserInputError("%s이 없습니다: %s" % (what, p))
            o[key] = os.path.abspath(p) if p else ""
    v = getattr(args, "ask_match", None)       # 요청문의 이름을 찾는 범위(1~4). 주지 않으면 설정(limits.ask_match_level)을 쓴다. 이어서 실행할 때 다시 줄 수 있다
    if v is not None:
        if str(v) not in ("1", "2", "3", "4"):
            raise UserInputError("--ask-match 는 1, 2, 3, 4 가운데 하나입니다: %s" % v)
        o["ask_match"] = int(v)
    v = getattr(args, "force_fix", None)       # (0.11.0) 주지 않으면 설정(limits.force_fix)을 쓴다. 이어서 실행할 때 다시 줄 수 있다
    if v is not None:
        o["force_fix"] = str(v).lower() == "true"
    v = getattr(args, "impact", None)          # (0.11.0) 수정의 영향도. 주지 않으면 설정(limits.impact_mode)
    if v is not None:
        o["impact"] = str(v)
    v = getattr(args, "post_check", None)      # (0.11.0) 수정 뒤 sLLM 재검토. 주지 않으면 설정(limits.post_check)
    if v is not None:
        o["post_check"] = str(v).lower() == "true"
    only, excl = _split_patterns(getattr(args, "only", None)), _split_patterns(getattr(args, "exclude", None))
    bk = getattr(args, "backups", None)
    if saved is not None:
        if (only and only != o["only"]) or (excl and excl != o["exclude"]):
            LOGC.warn("재처리에서는 처리 범위(--only, --exclude)를 바꿀 수 없습니다. 기준 실행의 값을 씁니다")
        if bk and bk != o["backups"]:
            LOGC.warn("재처리에서는 백업 처리(--backups)를 바꿀 수 없습니다. 기준 실행의 값(%s)을 씁니다" % o["backups"])
        o["caller"] = o["caller"] or default_caller()
    else:
        o["only"], o["exclude"] = only, excl
        o["backups"] = bk or "skip"                # 백업으로 보이는 폴더와 파일: skip(빼기, 기본) / keep(그대로 처리)
        o["caller"] = (getattr(args, "caller", None) or "").strip() or default_caller()
    return o


# ============================================================================
# [M03 저장소]  실행 상태 DB
# 목적: 단계 사이에 주고받는 모든 자료(파일, 함수, 이슈, 수정 레코드, 작업)를
#       실행 폴더의 state.db 한 파일에 둔다. 중단 후 재개와 보고서의 근거가 된다.
# 주의: DB는 주 스레드에서만 쓴다. 병렬 작업은 결과를 돌려주기만 한다.
# ============================================================================
LOGS = Log("M03.저장소")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS files(path TEXT PRIMARY KEY, size INTEGER, sha256 TEXT, kind TEXT,
    encoding TEXT, bom INTEGER, eol TEXT, roundtrip INTEGER, parse_ok INTEGER, n_lines INTEGER,
    status TEXT, verify_level TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS functions(id INTEGER PRIMARY KEY, path TEXT, name TEXT, sig_start INTEGER,
    body_start INTEGER, end INTEGER, start_line INTEGER, end_line INTEGER, est_tokens INTEGER);
CREATE TABLE IF NOT EXISTS big_inits(id INTEGER PRIMARY KEY, path TEXT, start INTEGER, end INTEGER,
    length INTEGER, sha256 TEXT);
CREATE TABLE IF NOT EXISTS includes(path TEXT, header TEXT, angle INTEGER);
CREATE TABLE IF NOT EXISTS issues(id INTEGER PRIMARY KEY, path TEXT, start INTEGER, end INTEGER,
    line INTEGER, source TEXT, rule_id TEXT, tier TEXT, llm INTEGER, title TEXT, detail TEXT,
    after TEXT, review INTEGER, status TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS edits(id INTEGER PRIMARY KEY, path TEXT, base TEXT, start INTEGER,
    end INTEGER, before TEXT, after TEXT, origin TEXT, ref TEXT, issue_ids TEXT, review INTEGER,
    status TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, path TEXT, start_line INTEGER,
    end_line INTEGER, issue_ids TEXT, status TEXT, attempts INTEGER, note TEXT,
    grp INTEGER, part INTEGER, parts INTEGER);
CREATE TABLE IF NOT EXISTS llm_calls(id INTEGER PRIMARY KEY, task_id INTEGER, attempt INTEGER,
    prompt_file TEXT, response_file TEXT, est_in INTEGER, ms INTEGER, ok INTEGER, note TEXT,
    tok_in INTEGER, tok_out INTEGER, kind TEXT);
CREATE TABLE IF NOT EXISTS llm_cache(key TEXT PRIMARY KEY, response TEXT);
CREATE TABLE IF NOT EXISTS verifications(id INTEGER PRIMARY KEY, path TEXT, level TEXT,
    result TEXT, detail TEXT);
"""


class Store:
    def __init__(self, path):
        self.path = path
        self.con = sqlite3.connect(path)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(_SCHEMA)
        # 이전 판으로 만든 실행 폴더를 이어서 쓸 때를 위한 열 추가(이미 있으면 건너뛴다)
        for tbl, col in (("tasks", "grp INTEGER"), ("tasks", "part INTEGER"), ("tasks", "parts INTEGER"),
                         ("llm_calls", "tok_in INTEGER"), ("llm_calls", "tok_out INTEGER"), ("llm_calls", "kind TEXT")):
            try:
                self.con.execute("ALTER TABLE %s ADD COLUMN %s" % (tbl, col))
            except sqlite3.OperationalError:
                pass
        self.con.commit()

    def x(self, sql, params=()):
        return self.con.execute(sql, params)

    def many(self, sql, rows):
        self.con.executemany(sql, rows)

    def q(self, sql, params=()):
        return self.con.execute(sql, params).fetchall()

    def one(self, sql, params=()):
        row = self.con.execute(sql, params).fetchone()
        return row[0] if row else None

    def commit(self):
        self.con.commit()

    def close(self):
        self.con.commit()
        self.con.close()

    def get_meta(self, key, default=None):
        v = self.one("SELECT value FROM meta WHERE key=?", (key,))
        return json.loads(v) if v is not None else default

    def set_meta(self, key, value):
        self.x("INSERT OR REPLACE INTO meta(key,value) VALUES(?,?)", (key, json.dumps(value, ensure_ascii=False)))
        self.con.commit()


# ============================================================================
# [M04 어휘분석]  인코딩 판별, 주석/문자열 마스킹, 함수 경계, 초기화 목록
# 목적: 컴파일러 없이도 "코드인 부분"과 "주석/문자열"을 가르고, 함수와 큰 상수
#       배열의 범위를 찾는다. 규칙 탐지와 sLLM 조각 자르기의 기반이다.
# 한계: 전처리기를 실행하지 않는다. 매크로가 문법을 바꾸거나 #if 가 괄호를
#       나누는 파일은 parse_ok=False 로 표시하고 줄 단위 처리로 내려간다.
# ============================================================================
LOGX = Log("M04.어휘분석")

# 임베디드 SQL 의 선행 컴파일 소스(.pc Pro*C, .tbc tbESQL, .pgc ECPG, .sqc, .ec)도 소스로 본다(요구사항 A3). C 문법에 EXEC SQL 이 섞인 파일이다
SOURCE_EXT = {".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".inl", ".pc", ".tbc", ".pgc", ".sqc", ".ec"}
PROJECT_EXT = {".sln", ".vcproj", ".vcxproj", ".dsw", ".dsp", ".filters", ".vsprops", ".props"}
TEXT_OTHER_EXT = {".rc", ".rc2", ".idl", ".odl", ".def", ".bat", ".cmd", ".mak", ".pc"}
BINARY_EXT = {".lib", ".dll", ".exe", ".obj", ".pdb", ".ocx", ".res", ".ilk", ".exp", ".pch", ".ncb",
              ".suo", ".aps", ".tlb", ".bmp", ".ico", ".png", ".jpg", ".gif", ".zip", ".chm"}


def classify(rel):
    ext = os.path.splitext(rel)[1].lower()
    if ext in SOURCE_EXT:
        return "source"
    if ext in PROJECT_EXT:
        return "project"
    if ext in TEXT_OTHER_EXT:
        return "text"
    if ext in BINARY_EXT:
        return "binary"
    return "other"


def decode_bytes(data):
    """바이트를 글자로. 돌려주는 값: (본문, 코덱, 표시용 이름, BOM 바이트) 또는 None(판별 불가)."""
    if data[:3] == b"\xef\xbb\xbf":
        bom, codec, label = data[:3], "utf-8", "utf-8-bom"
    elif data[:2] == b"\xff\xfe":
        bom, codec, label = data[:2], "utf-16-le", "utf-16-le"
    elif data[:2] == b"\xfe\xff":
        bom, codec, label = data[:2], "utf-16-be", "utf-16-be"
    else:
        bom = b""
        if b"\x00" in data:
            return None
        try:
            data.decode("ascii")
            codec, label = "cp949", "ascii"     # 순수 영문 파일. 기록은 ascii, 쓰기는 cp949 로 한다
        except UnicodeDecodeError:
            try:
                data.decode("utf-8")
                codec, label = "utf-8", "utf-8"
            except UnicodeDecodeError:
                try:
                    data.decode("cp949")
                    codec, label = "cp949", "cp949"
                except UnicodeDecodeError:
                    return None
    try:
        return data[len(bom):].decode(codec), codec, label, bom
    except UnicodeDecodeError:
        return None


def normalize_eol(raw_text):
    """줄끝이 전부 CRLF 인 파일만 LF 로 바꿔 작업한다. 섞여 있으면 원문 그대로 둔다."""
    n_crlf = raw_text.count("\r\n")
    n_lf = raw_text.count("\n") - n_crlf
    n_cr = raw_text.count("\r") - n_crlf
    if n_crlf and not n_lf and not n_cr:
        return raw_text.replace("\r\n", "\n"), "crlf"
    if not n_crlf and not n_cr:
        return raw_text, "lf"
    return raw_text, "mixed"


_TOKEN_RE = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', re.S)
_NONNL_RE = re.compile(r"[^\r\n]")
_PP_RE = re.compile(r"^[ \t]*#(?:\\\r?\n|[^\n])*", re.M)


def _blank(s):
    return _NONNL_RE.sub(" ", s)


def mask_code(text):
    """주석 전체와 문자열/문자 상수의 내용을 공백으로 바꾼다. 길이와 줄 위치는 그대로다.
    돌려주는 값: (마스킹한 본문, 큰따옴표 문자열의 (시작, 끝) 목록)"""
    parts, strings, last = [], [], 0
    for m in _TOKEN_RE.finditer(text):
        s, e = m.span()
        tok = m.group()
        parts.append(text[last:s])
        if tok[0] == "/":
            parts.append(_blank(tok))
        else:
            parts.append(tok[0] + _blank(tok[1:-1]) + tok[-1])
            if tok[0] == '"':
                strings.append((s, e))
        last = e
    parts.append(text[last:])
    return "".join(parts), strings


def mask_preprocessor(code):
    """전처리 지시문 줄을 공백으로 바꾼다(괄호 짝 분석용)."""
    return _PP_RE.sub(lambda m: _blank(m.group()), code)


_BR_RE = re.compile(r"[{};]")
_CONTAINER_RE = re.compile(r'^(?:template\s*<[^{};]*>\s*)?(?:typedef\s+)?(?:class|struct|union|namespace)\b|^extern\s*"')
_ENUM_RE = re.compile(r"^(?:typedef\s+)?enum\b")
_DECLSPEC_RE = re.compile(r"__declspec\s*\([^)]*\)")
_TAIL_QUAL_RE = re.compile(r"(?:\b(?:const|override|final|volatile)\b|\bthrow\s*\([^()]*\))\s*$")
_CTOR_INIT_RE = re.compile(r"\)\s*:(?!:)")
_NAME_TAIL_RE = re.compile(r"([A-Za-z_~][\w~]*(?:\s*::\s*[A-Za-z_~][\w~]*)*|operator\s*[^\s(]+)\s*$")
_CTRL_WORDS = {"if", "for", "while", "switch", "catch", "else", "do", "try", "return", "sizeof"}


def _func_name(header):
    """'{' 앞의 글에서 함수 이름과 그 위치를 찾는다. 함수가 아니면 ('', -1)."""
    h = header.rstrip()
    while True:
        h2 = _TAIL_QUAL_RE.sub("", h).rstrip()
        if h2 == h:
            break
        h = h2
    m = _CTOR_INIT_RE.search(h)
    if m:
        h = h[:m.start() + 1]
    if not h.endswith(")"):
        return "", -1
    depth, j = 0, len(h) - 1
    while j >= 0:
        if h[j] == ")":
            depth += 1
        elif h[j] == "(":
            depth -= 1
            if depth == 0:
                break
        j -= 1
    if j < 0:
        return "", -1
    m2 = _NAME_TAIL_RE.search(h[:j])
    if not m2:
        return "", -1
    name = re.sub(r"\s+", "", m2.group(1))
    if name.split("::")[-1] in _CTRL_WORDS:
        return "", -1
    return name, m2.start(1)


def analyze_structure(struct):
    """괄호 짝으로 함수와 초기화 목록의 범위를 찾는다.
    돌려주는 값: (함수 목록, 초기화 목록 (시작, 끝) 목록, 괄호 짝이 맞았는지)"""
    stack, funcs, inits, ok, stmt = [], [], [], True, 0
    for m in _BR_RE.finditer(struct):
        i = m.start()
        c = struct[i]
        if c == ";":
            stmt = i + 1
        elif c == "{":
            header = struct[stmt:i]
            hs = header.strip()
            parent = stack[-1][0] if stack else None
            kind, name, sig = "other", "", i
            if hs.endswith("="):
                kind = "init"
            elif parent in (None, "container"):
                hs2 = _DECLSPEC_RE.sub("", hs)
                if _ENUM_RE.match(hs2):
                    kind = "other"
                elif _CONTAINER_RE.match(hs2) and ")" not in hs2:
                    kind = "container"
                elif ")" in hs:
                    name, pos = _func_name(header)
                    if name:
                        kind = "func"
                        sig = stmt + header.rfind("\n", 0, pos) + 1
            stack.append((kind, i, sig, name))
            stmt = i + 1
        else:
            if not stack:
                ok = False
            else:
                kind, op, sig, name = stack.pop()
                if kind == "func":
                    funcs.append({"name": name, "sig_start": sig, "body_start": op, "end": i + 1})
                elif kind == "init":
                    inits.append((op, i + 1))
            stmt = i + 1
    if stack:
        ok = False
    return funcs, inits, ok


class Doc:
    """파일 하나의 분석 결과.
    text   : 작업 본문(줄끝이 전부 CRLF 면 LF 로 바꾼 것). 모든 위치 값은 이 본문 기준이다.
    code   : 주석과 문자열 내용을 가린 본문(규칙 탐지용)
    struct : code 에서 전처리 지시문까지 가린 본문(괄호 짝 분석용)"""

    def __init__(self):
        self.rel = ""
        self.ok = False
        self.note = ""
        self.codec = self.label = self.eol = ""
        self.bom = b""
        self.roundtrip = False
        self.text = self.code = self.struct = ""
        self.strings, self.funcs, self.inits, self.line_starts = [], [], [], [0]
        self.parse_ok = False
        self._blocks, self.blocks_ok = None, False       # 블록 목록은 get_blocks 가 필요할 때 만든다

    def line_of(self, pos):
        return bisect.bisect_right(self.line_starts, pos)

    def line_span(self, line):
        """line(1부터)의 (시작, 끝) 위치. 끝은 줄바꿈 문자 앞이다."""
        s = self.line_starts[line - 1]
        e = self.line_starts[line] - 1 if line < len(self.line_starts) else len(self.text)
        return s, e

    @property
    def n_lines(self):
        return len(self.line_starts)

    def get_blocks(self):
        """블록 목록(block_tree). 처음 부를 때 한 번 만든다. 프로젝트 고유의 괄호 매크로를 반영한 본문으로 만든다."""
        if self._blocks is None:
            self._blocks, self.blocks_ok = block_tree(_apply_brace_macros(self.struct))
        return self._blocks


def encode_work(doc, work_text):
    """작업 본문을 원본과 같은 인코딩/BOM/줄끝의 바이트로 되돌린다."""
    raw = work_text.replace("\n", "\r\n") if doc.eol == "crlf" else work_text
    return doc.bom + raw.encode(doc.codec)


_BRACE_MACROS = {"open": [], "close": [], "ignore": []}     # 프로젝트 고유 매크로(J4). set_brace_macros 로만 바꾼다


def set_brace_macros(bm):
    """문법을 바꾸는 프로젝트 고유 매크로를 정한다(예외 파일의 brace_macros). 함수 경계 분석에만 쓰인다.
    이 값은 실행을 시작할 때 한 번 정하고, 그 뒤에는 바꾸지 않는다(분석 결과가 파일마다 달라지면 안 된다)."""
    for k in _BRACE_MACROS:
        _BRACE_MACROS[k] = list((bm or {}).get(k) or [])


def _apply_brace_macros(struct):
    """고유 매크로를 같은 길이의 괄호나 공백으로 바꾼 사본을 돌려준다. 글자 위치는 원문과 같다.
    open 은 '{', close 는 '}' 로 본다. ignore 는 이름과 바로 뒤의 인자 목록을 지우고 끝에 ';' 를 둔다
    (세미콜론 없이 쓰는 선언 매크로가 다음 함수의 머리로 읽히는 것을 막는다)."""
    if not any(_BRACE_MACROS.values()):
        return struct
    for names, ch in ((_BRACE_MACROS["open"], "{"), (_BRACE_MACROS["close"], "}")):
        if names:
            rx = re.compile(r"\b(?:%s)\b" % "|".join(re.escape(n) for n in names))
            struct = rx.sub(lambda m, ch=ch: ch + " " * (len(m.group(0)) - 1), struct)
    if _BRACE_MACROS["ignore"]:
        rx = re.compile(r"\b(?:%s)\b(?:[ \t]*\([^()\n]*\))?" % "|".join(re.escape(n) for n in _BRACE_MACROS["ignore"]))
        struct = rx.sub(lambda m: " " * (len(m.group(0)) - 1) + ";", struct)
    return struct


def make_doc(rel, data, analyze=True):
    d = Doc()
    d.rel = rel
    dec = decode_bytes(data)
    if dec is None:
        d.note = "인코딩 판별 불가"
        return d
    raw_text, d.codec, d.label, d.bom = dec
    d.text, d.eol = normalize_eol(raw_text)
    try:
        d.roundtrip = encode_work(d, d.text) == data
    except UnicodeEncodeError:
        d.roundtrip = False
    d.line_starts = [0] + [m.end() for m in re.finditer("\n", d.text)]
    if analyze:
        d.code, d.strings = mask_code(d.text)
        d.struct = mask_preprocessor(d.code)
        d.funcs, d.inits, d.parse_ok = analyze_structure(_apply_brace_macros(d.struct))
    d.ok = True
    return d


def balance_of(struct):
    """괄호 종류별 (여는 수 - 닫는 수)와 #if/#endif 차이. 검증 L0 에서 원본과 비교한다."""
    return (struct.count("{") - struct.count("}"), struct.count("(") - struct.count(")"),
            struct.count("[") - struct.count("]"))


_PP_IF_RE = re.compile(r"^[ \t]*#[ \t]*(if|ifdef|ifndef|endif)\b", re.M)


def pp_balance_of(code):
    n = 0
    for m in _PP_IF_RE.finditer(code):
        n += -1 if m.group(1) == "endif" else 1
    return n


# ============================================================================
# [M04 구조분석]  블록, 제어문 범위, 문장 경계, 선언 찾기, 초기화 목록의 모양 (0.8.0)
# 목적: "이 위치가 어떤 구문 안인가", "이 이름은 어디서 어떻게 선언됐는가"를 컴파일러 없이 답한다.
#       대상 판단(S5), 조각 구성(S6), 수용 검사(S6)가 모두 여기에 기댄다(15_구분별_검토현황과_구현명세 3절).
# 방식: 주석·문자열·전처리기를 가린 본문(Doc.struct)에서 괄호 짝과 문장 끝(;)만 보고 판단한다.
# 한계: 전처리기를 실행하지 않는다. 괄호를 숨긴 매크로, #if 로 갈라진 문장은 틀릴 수 있다. 그런 곳은
#       certain=False 나 None 으로 돌려주고, 부르는 쪽이 "확정 아님"으로 다룬다.
# 이 구획의 함수
#   블록          block_tree, block_at, func_at
#   제어문·문장   ctrl_ranges, is_stmt_start, stmt_start_of
#   선언          decl_regex, find_decl
#   초기화 목록   init_shape
#   그 밖         const_value, comment_spans, word_parts
# ============================================================================
LOGS = Log("M04.구조분석")

_CTRL_HEAD_RE = re.compile(r"^\s*(?:else\s+)?(if|for|while|switch|catch)\b")
_CONTAINER_NAME_RE = re.compile(r"\b(?:class|struct|union|namespace)\s+([A-Za-z_]\w*)")
_NOT_DECL_WORDS = {"return", "delete", "goto", "case", "else", "throw", "new", "sizeof", "typedef", "using", "break", "continue"}
_NOT_CALL_WORDS = {"if", "for", "while", "switch", "return", "sizeof", "catch", "defined", "else", "do", "case", "new", "delete",
                   "throw", "static_cast", "reinterpret_cast", "const_cast", "dynamic_cast", "typeid", "alignof", "decltype",
                   "operator", "void", "int", "char", "long", "short", "unsigned", "signed", "float", "double", "bool",
                   "wchar_t", "auto", "noexcept", "__declspec", "__attribute__", "__pragma"}


def block_tree(struct):
    """중괄호 블록의 목록을 만든다(여는 위치 순서). 돌려주는 값: (블록 목록, 괄호 짝이 맞았는지)
    블록: {"kind", "name", "head", "open", "close", "parent"}. head 는 머리글이 시작하는 위치, parent 는 목록의 번호(없으면 -1).
    kind: func, container(class/struct/union/namespace), init(= 뒤의 초기화 목록), if, for, while, switch, catch, else, do, try, other
    초기화 목록 안쪽의 중괄호(표의 행)는 블록으로 남기지 않는다. 150만 자 표에서 행이 수만 개여도 느려지지 않게 하기 위한 것이다."""
    blocks, stack, ok, stmt, skip = [], [], True, 0, 0
    for m in _BR_RE.finditer(struct):
        i = m.start()
        c = struct[i]
        if c == ";":
            stmt = i + 1
            continue
        if c == "{":
            if skip or (stack and blocks[stack[-1]]["kind"] == "init"):
                skip += 1                                   # 초기화 목록 안쪽: 깊이만 센다
                continue
            header, hstart = struct[stmt:i], stmt
            if header.count(")") > header.count("("):
                # for (a; b; c) 의 머리: 괄호 안의 ; 에서 문장이 끊겨 "c)" 만 남았다. 앞의 for 까지 거슬러 올라가 머리를 다시 잡는다
                back = struct.rfind("for", max(0, stmt - 2000), stmt)
                while back >= 0:
                    cand = struct[back:i]
                    if (re.match(r"for\s*\(", cand) and cand.count("(") == cand.count(")")
                            and (back == 0 or not (struct[back - 1].isalnum() or struct[back - 1] == "_"))):
                        header, hstart = cand, back
                        break
                    back = struct.rfind("for", max(0, stmt - 2000), back)
            hs = header.strip()
            parent = stack[-1] if stack else -1
            pkind = blocks[parent]["kind"] if parent >= 0 else None
            kind, name = "other", ""
            if hs.endswith("="):
                kind = "init"
            elif pkind in (None, "container"):
                hs2 = _DECLSPEC_RE.sub("", hs)
                if _ENUM_RE.match(hs2):
                    kind = "other"
                elif _CONTAINER_RE.match(hs2) and ")" not in hs2:
                    kind = "container"
                    nm = _CONTAINER_NAME_RE.search(hs2)
                    name = nm.group(1) if nm else ""
                elif ")" in hs:
                    fname, _pos = _func_name(header)
                    if fname:
                        kind, name = "func", fname
            else:
                cm = _CTRL_HEAD_RE.match(hs)
                if cm:
                    kind = cm.group(1)
                elif hs in ("else", "do", "try"):
                    kind = hs
                elif _CONTAINER_RE.match(hs) and ")" not in hs:   # 함수 안에서 정의한 구조체
                    kind = "container"
                    nm = _CONTAINER_NAME_RE.search(hs)
                    name = nm.group(1) if nm else ""
            blocks.append({"kind": kind, "name": name, "head": hstart + (len(header) - len(header.lstrip())),
                           "open": i, "close": -1, "parent": parent})
            stack.append(len(blocks) - 1)
            stmt = i + 1
        else:
            if skip:
                skip -= 1
                continue
            if not stack:
                ok = False
            else:
                blocks[stack.pop()]["close"] = i + 1
            stmt = i + 1
    if stack or skip:
        ok = False
    for b in blocks:                                         # 닫히지 않은 블록은 파일 끝까지로 둔다(위치 판단이 멈추지 않게)
        if b["close"] < 0:
            b["close"] = len(struct)
    return blocks, ok


def block_at(blocks, pos, kinds=None):
    """pos 를 포함하는 가장 안쪽 블록의 번호(없으면 -1). kinds 를 주면 그 종류인 가장 안쪽 블록을 찾는다.
    블록 안쪽이란 여는 중괄호 뒤부터 닫는 중괄호 앞까지다."""
    lo, hi = 0, len(blocks)
    while lo < hi:                                           # open <= pos 인 마지막 블록
        mid = (lo + hi) // 2
        if blocks[mid]["open"] < pos:
            lo = mid + 1
        else:
            hi = mid
    k = lo - 1
    while k >= 0 and not (blocks[k]["open"] < pos < blocks[k]["close"]):
        k = blocks[k]["parent"] if blocks[k]["open"] < pos else k - 1
    while k >= 0 and kinds and blocks[k]["kind"] not in kinds:
        k = blocks[k]["parent"]
    return k


def func_at(doc, pos):
    """pos 를 본문에 품은 함수(Doc.funcs 의 항목). 없으면 None."""
    for f in doc.funcs:
        if f["body_start"] < pos < f["end"]:
            return f
    return None


def _match_fwd(s, pos, o, c, limit=400000):
    """pos 의 여는 괄호 o 와 짝이 되는 닫는 괄호 c 의 위치(없으면 -1). limit 글자 안에서만 찾는다."""
    d = 0
    for i in range(pos, min(len(s), pos + limit)):
        ch = s[i]
        if ch == o:
            d += 1
        elif ch == c:
            d -= 1
            if d == 0:
                return i
    return -1


_CTRL_KW_RE = {k: re.compile(r"(?<![\w#])%s\s*\(" % k) for k in ("if", "for", "while", "switch")}
_ELSE_RE = re.compile(r"\s*else\b")


def _stmt_end(s, pos):
    """pos 에서 시작하는 문장 하나의 끝 위치(끝 문자 다음). 중괄호 블록이면 짝까지, 제어문이면 그 범위까지, 아니면 ; 까지."""
    n = len(s)
    while pos < n and s[pos].isspace():
        pos += 1
    if pos >= n:
        return n
    if s[pos] == "{":
        e = _match_fwd(s, pos, "{", "}")
        return e + 1 if e >= 0 else n
    for k, rx in _CTRL_KW_RE.items():
        if rx.match(s, pos):
            return _ctrl_end(s, pos, k)[1]
    m = re.compile(r"(?:else|do|try)\b").match(s, pos)
    if m:
        e = _stmt_end(s, m.end())
        if s.startswith("do", pos):                           # do 본문 뒤의 while (...) ;
            w = re.compile(r"\s*while\s*\(").match(s, e)
            if w:
                c = _match_fwd(s, w.end() - 1, "(", ")", 5000)
                sc = s.find(";", c) if c >= 0 else -1
                return sc + 1 if sc >= 0 else e
        return e
    d = 0
    for i in range(pos, n):
        ch = s[i]
        if ch in "({[":
            d += 1
        elif ch in ")}]":
            if d == 0:
                return i                                      # 감싼 블록의 끝에 닿았다(; 없이 끝난 문장)
            d -= 1
        elif ch == ";" and d == 0:
            return i + 1
    return n


def _ctrl_end(s, pos, kind):
    """pos 에서 시작하는 제어문의 (조건 괄호 끝, 문장 끝). 조건 괄호의 짝을 못 찾으면 (-1, -1).
    if 는 뒤따르는 else 와 else if 까지 한 범위로 본다."""
    p = s.find("(", pos)
    c = _match_fwd(s, p, "(", ")", 5000) if p >= 0 else -1
    if c < 0:
        return -1, -1
    end = _stmt_end(s, c + 1)
    if kind == "if":
        m = _ELSE_RE.match(s, end)
        if m:
            end = _stmt_end(s, m.end())
    return c + 1, end


def ctrl_ranges(struct, kinds=("if",)):
    """제어문의 범위 목록. 돌려주는 값: [{"kind", "start", "cond_end", "end"}] (시작 위치 순서), 범위를 못 정한 개수
    else if 로 이어진 것은 맨 앞 if 의 범위에 들어 있으므로 따로 올리지 않는다. do 의 꼬리인 while (...) ; 도 올리지 않는다.
    struct 는 전처리기까지 가린 본문이어야 한다(#if 는 가려져 있어 잡히지 않는다)."""
    out, bad = [], 0
    for k in kinds:
        k2 = {"loop": None}.get(k, k)
        for kw in (("for", "while") if k2 is None else (k2,)):
            for m in _CTRL_KW_RE[kw].finditer(struct):
                pre = struct[max(0, m.start() - 12):m.start()].rstrip()
                if kw == "if" and pre.endswith("else"):
                    continue                                  # else if: 앞 if 의 연쇄에 들어 있다
                ce, end = _ctrl_end(struct, m.start(), kw)
                if ce < 0:
                    bad += 1
                    continue
                if kw == "while" and pre.endswith("}") and struct[ce:end].strip() == ";":
                    continue                                  # do { } while (...); 의 꼬리
                out.append({"kind": kw, "start": m.start(), "cond_end": ce, "end": end})
    out.sort(key=lambda r: r["start"])
    return out, bad


def is_stmt_start(struct, pos):
    """pos(줄의 시작)가 문장이 시작할 수 있는 자리인가: 그 앞의 마지막 코드 문자가 ; { } 이거나 파일의 처음이다."""
    i = pos - 1
    while i >= 0 and struct[i].isspace():
        i -= 1
    return i < 0 or struct[i] in ";{}"


def stmt_start_of(struct, pos):
    """pos 를 품은 문장이 시작하는 위치(첫 코드 문자). 선언 머리를 찾을 때 쓴다(예: 큰 초기화 목록의 '{' 에서 선언의 처음으로)."""
    i = pos - 1
    d = 0
    while i >= 0:
        ch = struct[i]
        if ch in ")]":
            d += 1
        elif ch in "([":
            d -= 1
        elif ch in ";{}" and d <= 0:
            break
        i -= 1
    i += 1
    while i < pos and struct[i].isspace():
        i += 1
    return i


def decl_regex(name):
    """문장 하나가 name 을 선언하는지 보는 정규식. 그룹 1 은 이름 뒤의 [..] 들이다.
    '타입 [*&] 이름 [..] (= , ; { ( 또는 끝)' 꼴을 본다. 앞 선언자를 건너뛰는 꼴(char *a, name[10])도 받는다."""
    return re.compile(r"^\s*(?:(?:const|static|unsigned|signed|long|short|struct|volatile|constexpr|thread_local|extern|register|mutable)\s+)*"
                      r"(?!(?:%s)\b)[A-Za-z_][\w:]*(?:\s*<[^;{}]*>)?(?:\s*(?:const|\*|&))*[\s\*&]+"
                      r"(?:[^;=(){}]*?,\s*[\*&\s]*)?%s\s*((?:\[[^\]]*\])*)\s*(?:=|,|\{|\(|$)"
                      % ("|".join(sorted(_NOT_DECL_WORDS)), re.escape(name)), re.S)


def _decl_before(text, name):
    """(0.13.0, 37) 선언 글에서 name 이 선언자로 나온 자리 앞의 글. name 은 대소문자까지 같은 한 낱말로만 찾는다
    (요청문의 --ask-match 1단계와 같은 기준. 선언 찾기는 늘 이 기준이다). char *pn, n 에서 n 은 pn 안의 n 이 아니다.
    선언자 꼴(이름 뒤에 [ ] = , ; { ( ) 또는 끝)을 먼저 찾고, 없으면 그 낱말이 처음 나온 자리. 낱말이 없으면 글 전체"""
    w = r"(?<![\w$])%s(?![\w$])" % re.escape(name)
    m = re.search(w + r"(?=\s*(?:\[[^\]]*\]\s*)*(?:=|,|;|\{|\(|\)|$))", text) or re.search(w, text)
    return text[:m.start()] if m else text


def _decl_info(kind, stmt, name, arr, pos, head=""):
    """선언 문장에서 배열·포인터 여부를 읽어 결과 dict 를 만든다."""
    text = " ".join(stmt.split())
    before = _decl_before(text, name)                          # (0.13.0, 37) 정확히 같은 한 낱말
    # 포인터 여부: 이름 바로 앞 선언자에 * 가 붙었는가(char *a, b[10] 에서 b 는 포인터가 아니다)
    last = before.rsplit(",", 1)[-1]
    return {"kind": kind, "text": text[:200], "pos": pos, "is_array": bool(arr), "is_pointer": "*" in last and not arr,
            "certain": True, "head": head}


def find_decl(struct, pos, name, big=()):
    """pos 에서 쓰인 name 의 선언을 함수 안에서 찾는다. 돌려주는 값: dict 또는 None
      kind: "local"(지역 변수) / "param"(함수 인자) / "outside"(함수 안에는 선언이 없다. head 에 함수 머리글이 들어 있다)
    방법: pos 에서 거꾸로 가며 문장을 하나씩 본다. 이미 닫힌 블록( } ... { ) 안의 선언은 범위 밖이므로 보지 않는다.
          감싼 블록의 '{' 를 만나면 그 블록의 첫 문장도 검사한 뒤 바깥 블록으로 나간다. 함수 머리에 닿으면 인자 목록을 본다.
    big: 큰 초기화 목록의 (시작, 끝) 목록. 그 안은 건너뛴다(수만 줄짜리 표를 한 글자씩 보지 않기 위한 것)."""
    rx = decl_regex(name)
    spans = sorted(big)
    depth, end, i, steps = 0, pos, pos - 1, 0
    while i >= 0 and steps < 600000:
        steps += 1
        for s0, e0 in spans:                                  # 큰 초기화 목록 안이면 그 시작으로 건너뛴다
            if s0 < i < e0 - 1:
                i = s0
                break
        ch = struct[i]
        if ch == "}":
            if depth == 0:
                stmt = struct[i + 1:end]
                m = rx.match(stmt)
                if m:
                    return _decl_info("local", stmt, name, m.group(1), i + 1)
            depth += 1
        elif ch == "{":
            if depth > 0:
                depth -= 1
                if depth == 0:
                    end = i
            else:
                stmt = struct[i + 1:end]
                m = rx.match(stmt)
                if m:
                    return _decl_info("local", stmt, name, m.group(1), i + 1)
                hs, func_like = _block_head(struct, i)       # (0.14.4) for (…; …; i++) { 의 'i++)' 를 함수 머리로 보지 않는다
                head = struct[hs:i]
                if func_like:
                    pm = re.search(r"[(,]\s*([^(),]*?[\s\*&])%s\s*(\[[^\]]*\])?\s*(?:=[^,)]*)?[,)]" % re.escape(name), head)
                    if pm:
                        return _decl_info("param", pm.group(1) + name + (pm.group(2) or ""), name, pm.group(2), hs, head)
                    return {"kind": "outside", "text": "", "pos": hs, "is_array": False, "is_pointer": False,
                            "certain": False, "head": " ".join(head.split())}
                fm = re.search(r"\bfor\s*\(([^;]*);", head)   # for (int i = 0; ...) 의 선언
                if fm:
                    m2 = rx.match(fm.group(1))
                    if m2:
                        return _decl_info("local", fm.group(1), name, m2.group(1), hs)
                end = i
        elif ch == ";" and depth == 0:
            stmt = struct[i + 1:end]
            m = rx.match(stmt)
            if m:
                return _decl_info("local", stmt, name, m.group(1), i + 1)
            end = i
        i -= 1
    return None


_CTRL_KW = ("if", "for", "while", "switch", "catch")
_TAIL_KW = ("const", "override", "final", "volatile", "noexcept")


def _paren_open_back(struct, close):
    """close 위치의 ')' 와 짝인 '(' 의 위치(뒤에서 앞으로). 못 찾으면 -1"""
    depth = 0
    for j in range(close, -1, -1):
        ch = struct[j]
        if ch == ")":
            depth += 1
        elif ch == "(":
            depth -= 1
            if depth == 0:
                return j
        elif ch in "{};" and depth <= 1 and ch != ";":
            return -1                                          # 괄호 안에 중괄호가 나오면 짝을 잃은 것
    return -1


def _block_head(struct, brace):
    """(0.14.4) brace 위치의 '{' 앞 머리글의 시작과, 그 머리가 함수(또는 함수 같은 것: 생성자 초기화 목록, 람다 등)인가.
    '{' 앞이 ')' 면 짝인 '(' 를 찾아 그 앞 낱말을 본다: if·for·while·switch·catch 면 제어문, 그 밖이면 함수.
    for 의 괄호 안의 ';' 에서 머리글이 끊기지 않게, 머리글의 시작은 '(' 앞에서 찾는다.
    const·override·noexcept 같은 꼬리 낱말과 throw(…)·noexcept(…) 는 건너뛴다. '{' 앞이 ')' 가 아니면(else, do, try, struct, = 등) 함수가 아니다"""
    def start_before(x):
        return max(struct.rfind(";", 0, x), struct.rfind("}", 0, x), struct.rfind("{", 0, x)) + 1
    j = brace - 1
    for _ in range(8):
        while j >= 0 and struct[j].isspace():
            j -= 1
        m = re.search(r"([A-Za-z_]\w*)$", struct[max(0, j - 40):j + 1]) if j >= 0 else None
        if m and m.group(1) in _TAIL_KW:
            j -= len(m.group(1))
            continue
        if j < 0 or struct[j] != ")":
            return start_before(brace), False
        k = _paren_open_back(struct, j)
        if k < 0:
            return start_before(brace), True
        w = re.search(r"([A-Za-z_]\w*)\s*$", struct[max(0, k - 60):k])
        word = w.group(1) if w else ""
        if word in ("throw", "noexcept"):                      # void f() throw() { : 그 앞의 ')' 로 다시 본다
            j = k - len(word) - 1
            continue
        return start_before(k), word not in _CTRL_KW
    return start_before(brace), False


def init_shape(struct, open_pos):
    """초기화 목록( = { ... } )의 모양을 센다. open_pos 는 여는 중괄호의 위치다.
    돌려주는 값: {"end", "rows", "row_counts": {요소 수: 행 수}, "flat": 맨 바깥 깊이의 요소 수, "macro_rows", "ok"}
      rows       안쪽 중괄호로 묶인 행의 수(2차원 표의 행)
      flat       안쪽 중괄호 없이 놓인 요소의 수(1차원 배열, 또는 괄호를 생략한 표)
      macro_rows 행을 매크로 호출로 쓴 표인가(이름( 꼴이 바깥 깊이에 있다). 그러면 요소 수를 믿을 수 없다"""
    depth = rows = n = flat = 0
    had = macro = False
    counts = {}
    end = -1
    for i in range(open_pos, len(struct)):
        ch = struct[i]
        if ch == "{":
            depth += 1
            if depth == 2:
                n, had = 0, False
        elif ch == "}":
            if depth == 2:
                rows += 1
                k = n + (1 if had else 0)
                counts[k] = counts.get(k, 0) + 1
            elif depth == 1 and had:
                flat += 1
            depth -= 1
            if depth == 0:
                end = i + 1
                break
            if depth == 1:
                had = False                                    # 행 하나가 끝났다. 바깥 깊이의 요소로는 세지 않는다
        elif depth == 2:
            if ch == ",":
                n += 1
                had = False
            elif not ch.isspace():
                had = True
        elif depth == 1:
            if ch == ",":
                if had:
                    flat += 1
                had = False
            elif ch == "(":
                macro = True
            elif not ch.isspace():
                had = True
    return {"end": end, "rows": rows, "row_counts": counts, "flat": flat, "macro_rows": macro, "ok": end > 0}


def const_value(expr, names):
    """정수 상수식의 값을 구한다. names 는 {이름: 값}. 숫자, 이름, + - * / 와 괄호만 받는다. 그 밖이면 None.
    eval 을 쓰지 않는다(소스에서 읽은 글자를 실행하지 않기 위한 것)."""
    toks = re.findall(r"0[xX][0-9a-fA-F]+[uUlL]*|\d+[uUlL]*|[A-Za-z_]\w*|[-+*/()]|\S", expr)
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def atom():
        t = peek()
        if t is None:
            return None
        pos[0] += 1
        if t == "(":
            v = add()
            if peek() != ")":
                return None
            pos[0] += 1
            return v
        if t in "+-":
            v = atom()
            return None if v is None else (v if t == "+" else -v)
        if re.match(r"0[xX]|\d", t):
            return int(t.rstrip("uUlL"), 0)
        if re.match(r"[A-Za-z_]", t):
            return names.get(t)
        return None

    def mul():
        v = atom()
        while v is not None and peek() in ("*", "/"):
            op = toks[pos[0]]
            pos[0] += 1
            w = atom()
            if w is None or (op == "/" and w == 0):
                return None
            v = v * w if op == "*" else int(v / w)
        return v

    def add():
        v = mul()
        while v is not None and peek() in ("+", "-"):
            op = toks[pos[0]]
            pos[0] += 1
            w = mul()
            if w is None:
                return None
            v = v + w if op == "+" else v - w
        return v

    if not toks:
        return None
    v = add()
    return v if pos[0] == len(toks) else None


def comment_spans(text):
    """주석의 (시작, 끝) 목록. mask_code 와 같은 토큰 규칙을 쓴다."""
    return [m.span() for m in _TOKEN_RE.finditer(text) if m.group()[0] == "/"]


def word_parts(name):
    """식별자를 낱말로 쪼갠다(소문자). writeCertVerifLog -> [write, cert, verif, log], WR_EVT_LOG -> [wr, evt, log]"""
    return [w.lower() for w in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", name)]


# ============================================================================
# [M05 규칙]  규칙 카탈로그와 탐지
# 목적: 버전 변경으로 문제가 되는 코드 패턴을 정의한다. sLLM 없이 처리하는 범위를
#       넓히려면 여기에 규칙을 추가한다.
# 단계: T0 설정 흡수(코드 무변경) / T1 자동 치환 / T2 치환 + 검토 표시 /
#       T3 탐지만(llm=True 면 sLLM, False 면 수동 검토)
# when: 규칙이 켜지는 조건(요구사항 B5, B10). 비우면 항상 켜진다. 판정은 rule_state().
#   since     이 문제가 생긴 VS 제품 연도. "원본 < since <= 대상"일 때만 켠다.
#             원본 버전에서 이미 겪은 문제는 다시 잡지 않고, 대상 버전에 아직 없는 문제도 잡지 않는다.
#   standing  True 면 원본 버전에서도 있던 것이라도 "since <= 대상"이면 켠다. 오류가 아니라 경고라서
#             고치지 않은 채 남아 있을 수 있는 것에 쓴다(예: C4996 사용 중단 경고).
#   min_std   대상 언어 표준이 이 값 이상일 때 / platform, conformance / deprecated(suppress, fix)
# 그 밖의 속성: ext "cpp" 면 .c 파일에는 적용하지 않는다 / ref 근거(커버리지 표와 문서용)
#   새 규칙을 넣을 때는 "어느 VS 버전에서 바뀌었는가"를 since 로 적는다. 모르면 비워 두되 주석에 남긴다.
#   내장 규칙의 since 근거: 2015(리터럴 접합, snprintf 매크로, FILE 내부, hash_map)와 2012(make_pair)는
#   MS 의 "Visual C++ change history 2003-2015" 문서. 2010(stdint.h 추가), 2013(Winsock 사용 중단 경고,
#   Windows SDK 8.1), 2015(좁히기 변환 C4838/C2397)는 MS 경고 문서와 공개된 빌드 사례. 2005(CRT 경고)는 통설.
# 규칙은 다시 실행해도 같은 결과여야 한다(이미 고친 곳을 또 잡지 않는다).
# 수정: 규칙 추가는 RULES 에 항목을 더한다. 정규식은 code(주석/문자열 가린 본문)에 적용된다.
# ============================================================================
LOGR = Log("M05.규칙")

_NONSTDC = r"strdup|stricmp|strnicmp|strcmpi|memicmp|itoa|ltoa|ultoa|strlwr|strupr|getch|getche|kbhit|putch|wcsdup|wcsicmp|wcsnicmp"
_STD17_REMOVED = r"auto_ptr|bind1st|bind2nd|ptr_fun|mem_fun|mem_fun_ref|random_shuffle|unary_function|binary_function"

RULES = [
    {"id": "R-T0-CRT-SECURE", "tier": "T0", "category": "CRT", "collapse": True,
     "title": "보안 CRT 경고 대상 함수 사용(C4996)", "when": {"since": 2005, "standing": True},
     "pattern": r"(?<![\w.>:])(?:strcpy|strcat|sprintf|vsprintf|sscanf|scanf|fopen|strncpy|strncat|strtok|gets|"
                r"localtime|gmtime|ctime|asctime|getenv|wcscpy|wcscat|swscanf|_snprintf|_vsnprintf|_splitpath|"
                r"_makepath|mbstowcs|wcstombs|_itoa|_ltoa|_ultoa|_i64toa|_ui64toa|_itow|_ltow|_ultow|_strlwr|_strupr|"
                r"_wcslwr|_wcsupr|_mktemp|_ecvt|_fcvt|_gcvt)\s*\(",
     "setting": "전처리기 정의 추가: _CRT_SECURE_NO_WARNINGS"},
    {"id": "R-T2-CRT-SECURE-LOCAL", "tier": "T2", "category": "CRT", "review": True, "detector": "scrt_local",
     "title": "지역 char 배열에 쓰는 strcpy/strcat/sprintf 를 보안 CRT 함수로(--compat-llm 2 이상)",
     "review_note": "버퍼가 모자랄 때의 동작이 달라진다(옛 함수는 넘쳐 썼고 보안 함수는 프로그램을 끝낸다). Debug 에서는 문자열 뒤가 0xFE 로 채워진다",
     "when": {"since": 2005, "standing": True, "compat": 2}},
    {"id": "R-T0-CRT-NONSTDC", "tier": "T0", "category": "CRT", "collapse": True,
     "title": "POSIX 이름 함수 사용(C4996)", "when": {"since": 2005, "standing": True, "deprecated": "suppress"},
     "pattern": r"(?<![\w.>:])(?:%s)\s*\(" % _NONSTDC,
     "setting": "전처리기 정의 추가: _CRT_NONSTDC_NO_DEPRECATE"},
    {"id": "R-T1-CRT-NONSTDC", "tier": "T1", "category": "CRT",
     "title": "POSIX 이름 함수를 밑줄 이름으로 치환",
     "when": {"since": 2005, "standing": True, "deprecated": "fix"},
     "pattern": r"(?<![\w.>:])(%s)\s*\(" % _NONSTDC, "group": 1, "action": {"type": "prefix", "text": "_"}},
    {"id": "R-T3-CRT-SECURE-REST", "tier": "T3", "category": "CRT", "llm": True, "soft": True, "detector": "crt_rest",
     "title": "보안 CRT 경고(C4996)가 남은 호출을 sLLM 의 판단으로(--compat-llm 3)",
     "when": {"since": 2005, "standing": True, "compat": 3},
     "guidance": "이 호출은 사용 중단 경고(C4996) 대상이다. [근거: 보안 함수로 바꿀 수 있는지]에서 도구가 '바꿀 수 있다'고 판정한 호출만 바꾼다. "
                 "판정의 조건(받는 쪽 검사도 같다): 목적지가 이 함수의 지역 char 배열이거나 이 파일의 static char 배열이고, 크기를 숫자로 알며, "
                 "memcpy·send 같은 바이트 단위 함수에 쓰이지 않고, 쓸 내용의 최대 길이 + NUL 이 그 배열에 들어간다(원본이 리터럴이거나 크기를 아는 "
                 "char 배열, 형식의 최대 길이를 정할 수 있음). 보안 함수의 이름은 옛 이름 뒤에 _s 만 붙인 것이고(strcpy -> strcpy_s, _itoa -> _itoa_s), "
                 "크기 인자는 sizeof(목적지) 다. '바꾸지 않는다(HOLD)'인 호출, 근거가 없는 호출(입력의 최대 길이나 값의 범위를 모름)은 바꾸지 않고 "
                 "HOLD: 사유 를 쓴다. NO_CHANGE 는 고칠 필요가 없을 때만 쓴다. strncpy·strncat, 반환값을 쓰는 호출, fopen·localtime·strtok·getenv·sscanf "
                 "처럼 문장의 구조가 달라지는 것은 바꾸지 않는다. (바꾸지 않은 줄의 경고는 프로젝트 설정으로 꺼진다)"},
    {"id": "R-T3-WINSOCK-REST", "tier": "T3", "category": "Windows API", "llm": True, "soft": True, "detector": "winsock_rest",
     "title": "사용 중단된 Winsock 주소 변환 함수를 sLLM 의 판단으로(--compat-llm 3)",
     "when": {"since": 2013, "compat": 3},
     "guidance": "inet_addr 과 inet_ntoa 는 사용 중단 경고(C4996) 대상이다. 결과를 받는 변수와 그 사용처가 이 조각 안에 모두 보일 때만 고친다. "
                 "inet_addr(문자열) 의 결과를 주소 변수에 넣는 문장은 inet_pton(AF_INET, 문자열, &주소변수) 로 고친다(반환값의 뜻이 다르다: 1 이 성공). "
                 "inet_ntoa(주소) 는 이 조각에 선언이 보이는 char 배열이 있을 때만 inet_ntop(AF_INET, &주소, 배열, sizeof(배열)) 로 고친다. "
                 "반환값을 바로 비교하거나 다른 함수에 넘기는 꼴, 확실하지 않은 꼴은 고치지 않는다. 고칠 줄이 없으면 NO_CHANGE 를 쓴다."},
    {"id": "R-T0-WINSOCK-DEPR", "tier": "T0", "category": "Windows API", "collapse": True,
     "title": "사용 중단된 Winsock 함수 사용(C4996)", "when": {"since": 2013},
     "pattern": r"(?<![\w.>:])(?:inet_addr|inet_ntoa|gethostbyname|gethostbyaddr|WSAAsyncSelect)\s*\(",
     "setting": "전처리기 정의 추가: _WINSOCK_DEPRECATED_NO_WARNINGS",
     # (0.9.1 까지는 사용 줄을 sLLM 에 보내는 지침이 있었다. 새 함수는 인자와 반환값의 꼴이 달라 도구가 안전을 판정할 조건이 없어 뺐다)
    },
    {"id": "R-T0-STD17-REMOVED", "tier": "T0", "category": "C++ 표준", "collapse": True,
     "title": "C++17에서 제거된 표준 라이브러리 기능 사용",
     "when": {"min_std": "c++17", "deprecated": "suppress"},
     "pattern": r"\b(?:%s)\b" % _STD17_REMOVED,
     "setting": "전처리기 정의 추가: _HAS_AUTO_PTR_ETC=1 (또는 언어 표준을 C++14로 유지)"},
    {"id": "R-T3-STD17-REMOVED", "tier": "T3", "category": "C++ 표준", "llm": False,
     "title": "C++17에서 제거된 표준 라이브러리 기능 사용",
     "when": {"min_std": "c++17", "deprecated": "fix"},
     "pattern": r"\b(?:%s)\b" % _STD17_REMOVED,
     "guidance": "소유권 이전 등 타입에 따라 고치는 방법이 달라진다. 수동 검토 대상이다."},
    {"id": "R-T1-LITERAL-SPACE", "tier": "T1", "category": "언어 준수성",
     "title": "문자열 리터럴 뒤에 붙은 매크로 사이에 공백 삽입", "detector": "literal_ident",
     "when": {"since": 2015}},
    {"id": "R-T1-SNPRINTF-MACRO", "tier": "T1", "category": "CRT",
     "title": "snprintf/vsnprintf 매크로 정의를 구 컴파일러 전용으로 제한", "detector": "snprintf_macro",
     "when": {"since": 2015}},
    {"id": "R-T1-TR1-NAMESPACE", "tier": "T1", "category": "C++ 표준",
     "title": "std::tr1:: 를 std:: 로 치환", "when": {"min_std": "c++17"},
     "pattern": r"\bstd\s*::\s*tr1\s*::", "action": {"type": "replace", "text": "std::"}},
    {"id": "R-T2-MAKE-PAIR", "tier": "T2", "category": "C++ 표준", "review": True,
     "title": "make_pair 의 명시적 템플릿 인자 제거", "when": {"since": 2012},
     "pattern": r"\bmake_pair\s*(<[^;(){}]*?>)\s*\(", "group": 1, "action": {"type": "delete"}},
    {"id": "R-T3-NARROWING-CHAR", "tier": "T3", "category": "C++ 표준", "llm": False, "when": {"since": 2015},
     "title": "char 배열 초기값의 좁히기 변환(C2397/C4838)", "detector": "narrowing_char_init",
     "guidance": "요소 타입을 unsigned char 로 바꾸거나 값을 캐스팅해야 한다. 타입을 바꾸면 사용처에 "
                 "영향이 있으므로 수동 검토 대상이다."},
    {"id": "R-T3-STDINT-TYPEDEF", "tier": "T3", "category": "C++ 표준", "llm": True, "when": {"since": 2010},
     "title": "stdint 타입 이름의 자체 typedef(C2371 재정의)", "detector": "stdint_typedef",
     "guidance": "VS2010 이후 <stdint.h> 가 같은 이름을 정의하므로 재정의 오류가 날 수 있다. 해당 typedef 줄을 "
                 "바로 위의 '#if !defined(_MSC_VER) || _MSC_VER < 1600' 줄과 바로 아래의 '#endif' 줄로 감싼다. "
                 "typedef 줄 자체는 바꾸지 않는다. 연속한 typedef 줄은 한 번에 감싼다."},
    {"id": "R-T3-FILE-INTERNALS", "tier": "T3", "category": "CRT", "llm": False, "when": {"since": 2015},
     "title": "FILE 구조체 내부 필드 또는 _iob 직접 사용",
     "pattern": r"->\s*_(?:ptr|cnt|base|flag|file|bufsiz|charbuf)\b|\b_iob\b|\b__iob_func\b",
     "guidance": "VS2015 이후 FILE 내부는 공개되지 않는다. 표준 함수로 다시 작성해야 한다."},
    {"id": "R-T3-HASH-MAP", "tier": "T3", "category": "C++ 표준", "llm": False,
     "when": {"since": 2015, "deprecated": "fix"},
     "title": "hash_map/hash_set 사용",
     "pattern": r"\bhash_(?:map|set|multimap|multiset)\b",
     "guidance": "unordered_map/unordered_set 으로 바꾸고 include 도 함께 바꿔야 한다."},
    {"id": "R-T3-PTR-TRUNC", "tier": "T3", "category": "64비트", "llm": False, "when": {"platform": "x64"},
     "title": "포인터를 32비트 정수로 캐스팅",
     "pattern": r"\(\s*(?:int|long|DWORD|UINT|ULONG|LONG|unsigned\s+int|unsigned\s+long)\s*\)\s*"
                r"(?:this\b|\(\s*(?:void|LPVOID|HANDLE|HWND|char|BYTE)\s*\*?\s*\))",
     "guidance": "x64 에서는 포인터가 64비트다. INT_PTR/DWORD_PTR 등으로 바꿔야 한다."},
    {"id": "R-T3-WINDOWLONG", "tier": "T3", "category": "64비트", "llm": True, "when": {"platform": "x64"},
     "title": "SetWindowLong/GetWindowLong 계열 사용",
     "pattern": r"\b(?:Set|Get)(?:Window|Class)Long[AW]?\s*\(",
     "guidance": "포인터나 핸들을 다루는 호출이면 함수 이름 끝에 Ptr 을 붙이고(SetWindowLongPtr 등), 인덱스 상수 "
                 "GWL_WNDPROC, GWL_USERDATA, GWL_HINSTANCE, GWL_HWNDPARENT, GWL_ID, DWL_* 는 GWLP_*, DWLP_* 로 "
                 "바꾼다. GWL_STYLE, GWL_EXSTYLE 호출은 그대로 둔다."},
    {"id": "R-T3-INLINE-ASM", "tier": "T3", "category": "64비트", "llm": False, "when": {"platform": "x64"},
     "title": "인라인 어셈블리 사용", "pattern": r"\b_?_asm\b",
     "guidance": "x64 컴파일러는 인라인 어셈블리를 지원하지 않는다."},
    # ---- 0.4.0 에서 더한 규칙 ------------------------------------------------------------
    # 원칙: 빌드를 막지 않는 경고와 설정 한 줄로 풀리는 것은 T0(코드 무변경). 고치는 방법이 하나로 정해지는 것만
    #       T1/T2. 나머지는 탐지만 한다. ref 는 근거이며 커버리지 표(KNOWN_CHANGES)와 문서에 쓴다.
    {"id": "R-T2-WINABLE-H", "tier": "T2", "category": "Windows API", "review": True, "when": {"since": 2008},
     "title": "없어진 헤더 winable.h 를 winuser.h 로(C1083)",
     "pattern": r"(?i)^[ \t]*#[ \t]*include[ \t]*<winable\.h>", "action": {"type": "replace", "text": "#include <winuser.h>"},
     "ref": "MS 변경 이력 2008: Winable.h 제거"},
    {"id": "R-T3-OSVER-GLOBALS", "tier": "T3", "category": "CRT", "llm": False, "when": {"since": 2008},
     "title": "없어진 CRT 전역 변수(_osver, _winmajor 등) 사용",
     "pattern": r"(?<![\w.>])_(?:osver|winmajor|winminor|winver|osplatform)\b",
     "guidance": "VS2008 부터 이 전역 변수가 없다(C2065). OS 버전이 필요하면 VerifyVersionInfo 등으로 바꾼다.",
     "ref": "MS 변경 이력 2008: _osver 등 제거"},
    {"id": "R-T2-AUTO-STORAGE", "tier": "T2", "category": "C++ 표준", "review": True, "when": {"since": 2010},
     "title": "저장 클래스로 쓴 auto 제거(C3530/C4430)",
     "pattern": r"\bauto[ \t]+(?=(?:(?:const|unsigned|signed|static|volatile)[ \t]+)*(?:int|char|short|long|float|double|bool|"
                r"unsigned|signed|struct|BOOL|BYTE|WORD|DWORD|UINT|LONG|ULONG|TCHAR|CString)\b)",
     "action": {"type": "delete"}, "ref": "MS 변경 이력 2010: auto 키워드의 뜻이 바뀜"},
    {"id": "R-T0-ITER-DEBUG", "tier": "T0", "category": "C++ 표준", "collapse": True, "when": {"since": 2010},
     "title": "_SECURE_SCL / _HAS_ITERATOR_DEBUGGING 정의 사용",
     "pattern": r"\b(?:_SECURE_SCL|_HAS_ITERATOR_DEBUGGING)\b",
     "setting": "조치 없이 빌드된다(_ITERATOR_DEBUG_LEVEL 로 통합됨). 단, 함께 링크하는 모든 .lib 와 값이 같아야 한다. 다르면 LNK2038",
     "ref": "MS 변경 이력 2010, 2013: 반복자 디버그 수준과 불일치 검사"},
    {"id": "R-T2-MAKE-PAIR-NULL", "tier": "T2", "category": "C++ 표준", "review": True, "when": {"since": 2010},
     "title": "make_pair 인자의 NULL 을 nullptr 로(C2440/C2664)",
     "pattern": r"\bmake_pair\s*\((?:[^;()]|\([^()]*\))*?\b(NULL)\b", "group": 1,
     "action": {"type": "replace", "text": "nullptr"}, "ref": "MS 변경 이력 2010: CComPtr 의 정수 생성자 제거"},
    {"id": "R-T2-WINVER-OLD", "tier": "T2", "category": "Windows API", "review": True, "when": {"since": 2010},
     "title": "WINVER / _WIN32_WINNT 값이 0x0501 미만(MFC, ATL 에서 C1189)", "detector": "winver_old",
     "ref": "MS 문서 'Update WINVER and _WIN32_WINNT'와 MFC 의 C1189 사례. 바꿀 값은 환경값의 대상 OS 로 정한다"},
    {"id": "R-T0-KEYWORD-MACRO", "tier": "T0", "category": "C++ 표준", "collapse": True, "when": {"since": 2012},
     "title": "키워드를 매크로로 정의(C1189: forbids macroizing keywords)",
     "pattern": r"^[ \t]*#[ \t]*define[ \t]+(?:for|if|else|while|do|switch|case|default|break|continue|return|goto|private|"
                r"protected|public|inline|const|static|virtual|explicit|typename|template|class|struct|union|enum|namespace|"
                r"using|try|catch|throw|operator|sizeof|this|true|false|bool|char|short|int|long|float|double|signed|"
                r"unsigned|void|wchar_t|override|final|noexcept|nullptr|constexpr|decltype|static_assert|alignas|alignof|"
                r"thread_local|char16_t|char32_t)\b",
     "setting": "전처리기 정의 추가: _ALLOW_KEYWORD_MACROS (표준 라이브러리 헤더와 함께 쓰일 때의 C1189 를 끈다). 가능하면 매크로를 없앤다",
     "ref": "MS 변경 이력 2012: 키워드 매크로 진단(new 는 예외)"},
    {"id": "R-T3-GETVERSIONEX", "tier": "T3", "category": "Windows API", "llm": False, "when": {"since": 2013},
     "title": "GetVersion / GetVersionEx 사용(사용 중단. 돌려주는 버전이 실제와 다를 수 있음)",
     "pattern": r"(?<![\w.>:])(?:GetVersionEx[AW]?|GetVersion)\s*\(",
     "guidance": "빌드는 된다(경고 C4996). 다만 Windows 8.1 이후에는 매니페스트에 적힌 버전까지만 돌려주므로, OS 버전으로 "
                 "갈라지는 코드의 동작이 달라질 수 있다. <VersionHelpers.h> 의 IsWindows...OrGreater 로 바꾸는 것을 검토한다.",
     "ref": "Windows SDK 8.1(VS2013)의 사용 중단 경고 사례"},
    {"id": "R-T2-C99-MATH-MACRO", "tier": "T2", "category": "CRT", "review": True, "when": {"since": 2013},
     "title": "C99 함수와 같은 이름의 매크로 정의(round, isnan 등)를 구 컴파일러 전용으로 제한", "detector": "guard_macro",
     "names": "round|roundf|lround|llround|trunc|rint|nearbyint|log2|log1p|expm1|cbrt|exp2|fmin|fmax|fdim|copysign|"
              "nextafter|isnan|isinf|isfinite|isnormal|signbit|fpclassify|erf|erfc|tgamma|lgamma|asinh|acosh|atanh|"
              "strtoll|strtoull|va_copy", "msc_ver": 1800,
     "ref": "VS2013 의 C99 라이브러리 추가. 매크로가 헤더보다 먼저 정의되면 헤더의 선언이 깨진다"},
    {"id": "R-T3-C99-MATH-FUNC", "tier": "T3", "category": "CRT", "llm": False, "when": {"since": 2013},
     "title": "C99 함수와 같은 이름의 함수 정의(round, isnan 등)",
     "pattern": r"^[ \t]*(?:(?:static|inline|__inline|__forceinline)[ \t]+)*(?:double|float|long[ \t]+long|__int64|long|int)[ \t]+"
                r"(?:__cdecl[ \t]+)?(?:round|roundf|lround|llround|trunc|rint|log2|cbrt|fmin|fmax|isnan|isinf|strtoll|"
                r"strtoull)[ \t]*\([^;{}]*\)[ \t\r\n]*\{",
     "guidance": "VS2013 부터 <math.h>, <stdlib.h> 가 같은 이름의 함수를 제공한다(C2084, C2556 등). 정의 전체를 "
                 "'#if !defined(_MSC_VER) || _MSC_VER < 1800' 과 '#endif' 로 감싸거나 이름을 바꾼다.",
     "ref": "VS2013 의 C99 라이브러리 추가"},
    {"id": "R-T3-GETS-REMOVED", "tier": "T3", "category": "CRT", "llm": True, "when": {"since": 2015},
     "title": "없어진 함수 gets 사용(C3861)", "pattern": r"(?<![\w.>:])gets\s*\(",
     "guidance": "VS2015 부터 gets 가 없다. 인자가 이 조각 안에서 선언된 배열이면 gets_s(이름, _countof(이름)) 으로 바꾼다. "
                 "배열인지 알 수 없거나 포인터면 NO_CHANGE 를 쓴다.",
     "ref": "MS 변경 이력 2015: gets, _getws 제거"},
    {"id": "R-T3-TIMESPEC", "tier": "T3", "category": "CRT", "llm": True, "when": {"since": 2015},
     "title": "struct timespec 의 자체 정의(C2011 재정의)", "detector": "guarded_decl",
     "pattern": r"^[ \t]*(?:typedef[ \t]+)?struct[ \t]+timespec\b[^;{()]*\{",
     "guidance": "VS2015 부터 <time.h> 가 struct timespec 을 정의한다. 이 구조체 정의 전체(struct 줄부터 닫는 '};' 줄까지)를 "
                 "바로 위의 '#if !defined(_MSC_VER) || _MSC_VER < 1900' 줄과 바로 아래의 '#endif' 줄로 감싼다. "
                 "구조체 안의 내용은 바꾸지 않는다.",
     "ref": "VS2015 의 범용 CRT. pthreads 계열 헤더와의 충돌 사례"},
    {"id": "R-T3-CHAR16-TYPEDEF", "tier": "T3", "category": "C++ 표준", "llm": True, "when": {"since": 2015},
     "title": "char16_t / char32_t 의 자체 typedef(C2628)", "detector": "guarded_decl",
     "pattern": r"^[ \t]*typedef\b[^;{}()]*?\b(?:char16_t|char32_t)[ \t]*;",
     "guidance": "VS2015 부터 char16_t, char32_t 는 내장 형식이다. 해당 typedef 줄을 바로 위의 "
                 "'#if !defined(_MSC_VER) || _MSC_VER < 1900' 줄과 바로 아래의 '#endif' 줄로 감싼다. typedef 줄 자체는 바꾸지 않는다.",
     "ref": "MS 변경 이력 2015: char16_t, char32_t 가 내장 형식이 됨"},
    {"id": "R-T0-WCSTOK", "tier": "T0", "category": "CRT", "collapse": True, "when": {"since": 2015},
     "title": "wcstok 사용(인자 2개짜리는 표준과 달라 C4996 오류)", "pattern": r"(?<![\w.>:])wcstok\s*\(",
     "setting": "전처리기 정의 추가: _CRT_NON_CONFORMING_WCSTOK (인자 2개짜리 wcstok 을 쓰는 경우. 3개짜리면 필요 없다)",
     "ref": "MS 변경 이력 2015: wcstok 이 표준 형태(인자 3개)로 바뀜"},
    {"id": "R-T0-HASH-MAP", "tier": "T0", "category": "C++ 표준", "collapse": True,
     "title": "hash_map/hash_set 사용(C1189 사용 중단)", "when": {"since": 2015, "deprecated": "suppress"},
     "pattern": r"\bhash_(?:map|set|multimap|multiset)\b",
     "setting": "전처리기 정의 추가: _SILENCE_STDEXT_HASH_DEPRECATION_WARNINGS (VS2022 17.4 까지 통하는 것을 확인. "
                "이후 판에서 헤더가 없어지면 unordered_map/unordered_set 으로 바꿔야 한다)",
     "ref": "MS 변경 이력 2015: hash_map, hash_set 사용 중단"},
    {"id": "R-T0-EXP-FILESYSTEM", "tier": "T0", "category": "C++ 표준", "collapse": True, "when": {"since": 2019},
     "title": "<experimental/filesystem> 사용(C1189 사용 중단)",
     "pattern": r"^[ \t]*#[ \t]*include[ \t]*<experimental/filesystem>",
     "setting": "전처리기 정의 추가: _SILENCE_EXPERIMENTAL_FILESYSTEM_DEPRECATION_WARNING. 가능하면 <filesystem> 과 "
                "std::filesystem 으로 바꾼다(C++17 필요)",
     "ref": "VS2019 16.3: experimental/filesystem 사용 중단"},
    {"id": "R-T0-STD17-DEPRECATED", "tier": "T0", "category": "C++ 표준", "collapse": True, "ext": "cpp",
     "title": "C++17 에서 사용 중단된 표준 라이브러리 기능 사용(경고 C4996)", "when": {"min_std": "c++17"},
     "pattern": r"\bstd\s*::\s*(?:iterator\s*<|uncaught_exception\s*\(|result_of\b|not1\b|not2\b|unary_negate\b|binary_negate\b|"
                r"get_temporary_buffer\b|return_temporary_buffer\b|raw_storage_iterator\b|is_literal_type\b|"
                r"codecvt_utf8(?:_utf16)?\b|codecvt_utf16\b|wstring_convert\b|wbuffer_convert\b|allocator\s*<\s*void\s*>)|"
                r"^[ \t]*#[ \t]*include[ \t]*<codecvt>",
     "setting": "경고만 난다(오류 아님). 끄려면 전처리기 정의 추가: _SILENCE_ALL_CXX17_DEPRECATION_WARNINGS",
     "ref": "C++17 의 사용 중단 항목(std::iterator, codecvt 등)"},
    {"id": "R-T0-STD-BYTE", "tier": "T0", "category": "C++ 표준", "collapse": True, "ext": "cpp",
     "title": "using namespace std 사용(C++17 의 std::byte 와 Windows 헤더의 byte 가 충돌할 수 있음: C2872)",
     "when": {"min_std": "c++17"}, "pattern": r"\busing\s+namespace\s+std\s*;",
     "setting": "C2872 'byte': 모호한 기호 가 나면 전처리기 정의 추가: _HAS_STD_BYTE=0",
     "ref": "C++17 std::byte 와 rpcndr.h 의 byte 충돌 사례"},
    {"id": "R-T0-REGISTER", "tier": "T0", "category": "C++ 표준", "collapse": True, "ext": "cpp",
     "title": "register 저장 클래스 사용(C++17 에서 없어짐. 경고 C5033)", "when": {"min_std": "c++17"},
     "pattern": r"\bregister[ \t]+(?=[A-Za-z_])",
     "setting": "경고만 난다(오류 아님). 조치 불필요. 끄려면 컴파일러 옵션 /wd5033",
     "ref": "C++17: register 키워드 제거"},
    {"id": "R-T0-DYN-EXCEPT", "tier": "T0", "category": "C++ 표준", "collapse": True, "ext": "cpp",
     "title": "동적 예외 지정 throw(형식) 사용(C++17 에서 없어짐. 경고 C5040)", "when": {"min_std": "c++17"},
     "detector": "dyn_except_spec",
     "setting": "경고만 난다(오류 아님). 조치 불필요. 끄려면 컴파일러 옵션 /wd5040",
     "ref": "C++17: 동적 예외 지정 제거"},
    {"id": "R-T0-STRICT-STRINGS", "tier": "T0", "category": "언어 준수성", "collapse": True,
     "title": "문자열 리터럴을 const 가 아닌 char* 로 받음(준수 모드에서 C2440/C2664)", "when": {"conformance": "on"},
     "pattern": r"(?<!const\s)\b(?:char|wchar_t|TCHAR|CHAR|WCHAR)\s*\*\s*\w+\s*(?:\[\s*\d*\s*\])?\s*=\s*(?:\{\s*)?"
                r"(?:L|_T\s*\(\s*|TEXT\s*\(\s*)?\"|\b(?:LPSTR|LPTSTR|LPWSTR|PSTR|PTSTR|PWSTR|PCHAR)\s+\w+\s*=\s*"
                r"(?:L|_T\s*\(\s*|TEXT\s*\(\s*)?\"",
     "setting": "컴파일러 옵션 추가: /Zc:strictStrings- (준수 모드는 켠 채로 이 검사만 끈다). 함수 인자로 넘기는 경우도 같은 옵션으로 풀린다",
     "ref": "/permissive- 가 /Zc:strictStrings 를 켠다(MS 문서)"},
    # ---- DB 접근 기술과 HMI/UI 구성 요소 (0.6.0) -------------------------------------------------------
    # 버전 전환에서 "코드가 쓰는 제품"에 따라 달라지는 것들이다. 어떤 제품을 쓰는지는 코드의 헤더, 클래스, 연결 문자열로
    # 알아낸다(탐지 함수 tech: include 는 #include/#import 의 파일 이름, strings 는 문자열 리터럴, code 는 본문).
    # T0 는 코드가 아니라 설치·설정으로 맞출 것(project_settings.md 2절), T3 는 코드를 바꿔야 하는 것(수동 검토)이다.
    # 제품별 세부는 제조사 문서를 따른다. 여기 적은 것은 널리 알려진 일반 사항이다.
    {"id": "R-T0-DB-ESQL", "tier": "T0", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] 임베디드 SQL(EXEC SQL: Pro*C, tbESQL, APRE, ESQL/C, ECPG 등) 사용", "code": r"\bEXEC\s+SQL\b",
     "include": r"(?i)^(?:sqlca|sqlcpr|oraca|sqlda|sqlhdr)\.h$",
     "setting": "선행 컴파일러(proc, tbpc, apre, esql, ecpg 등)를 대상 DB 클라이언트 판의 것으로 다시 실행해 .c/.cpp 를 새로 만든다. "
                "선행 컴파일러가 새 Visual Studio 의 시스템 헤더를 읽지 못하면 헤더 분석 범위를 줄인다(Pro*C: PARSE=NONE 또는 PARTIAL, "
                "CODE=CPP, SYS_INCLUDE). 링크하는 클라이언트 라이브러리의 이름(orasql<판>.lib 등)과 비트(x86/x64)를 대상 판에 맞춘다"},
    {"id": "R-T0-DB-ESQL-GENERATED", "tier": "T0", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] 선행 컴파일러가 만든 파일(Pro*C 출력)", "code": r"\bsqlcxt\s*\(|\bsqlcud0\b",
     "setting": "이 파일은 .pc 에서 만들어진다. 이 도구가 여기서 고친 내용은 다시 선행 컴파일하면 사라진다. 원본(.pc)을 고치고 다시 만든다. "
                "이 파일은 --exclude 로 빼는 것이 좋다"},
    {"id": "R-T0-DB-OCI", "tier": "T0", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] Oracle OCI 사용", "include": r"(?i)^(?:oci|ociap|ocidfn|oratypes)\.h$", "code": r"\bOCI(?:EnvCreate|Initialize|Logon2?|ServerAttach)\s*\(",
     "setting": "Oracle 클라이언트와 oci.lib 을 대상 판과 같은 비트(x64 면 64비트 클라이언트)로 맞춘다. 10g 이하의 클라이언트는 "
                "12c 이후 서버에 기본 설정으로는 접속하지 못한다(ORA-28040)"},
    {"id": "R-T3-DB-OO4O", "tier": "T3", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] Oracle Objects for OLE(OO4O) 사용. 11.2 가 마지막 지원 판이다. OCI, OLE DB, ODBC 로 바꿔야 한다",
     "include": r"(?i)^oracl\.h$", "code": r"\b(?:ODatabase|ODynaset|OSession|OStartup)\b", "strings": r"OracleInProcServer",
     "ref": "Oracle 문서: Oracle Objects for OLE Developer's Guide 11.2 의 지원 종료 안내"},
    {"id": "R-T3-DB-MSDAORA", "tier": "T3", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] Microsoft 의 Oracle 공급자(MSDAORA, Microsoft ODBC for Oracle) 사용. 32비트 전용이고 더 이상 개발되지 않는다. "
              "Oracle 의 공급자(OraOLEDB.Oracle, Oracle ODBC 드라이버)로 바꾼다",
     "strings": r"(?i)MSDAORA|Microsoft ODBC for Oracle"},
    {"id": "R-T3-DB-SQLNCLI", "tier": "T3", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] SQL Server 의 구 공급자(SQLOLEDB, SQL Server Native Client) 사용. MSOLEDBSQL 이나 ODBC Driver for SQL Server 로 바꾼다. "
              "새 드라이버(OLE DB 19, ODBC 18)는 암호화가 기본이라 연결 문자열에 Encrypt, TrustServerCertificate 를 정해야 한다",
     "include": r"(?i)^sqlncli\.h$", "strings": r"(?i)SQLNCLI\d*|SQL Server Native Client|Provider\s*=\s*SQLOLEDB|Driver\s*=\s*\{SQL Server\}",
     "ref": "MS 문서: SQL Server Native Client 는 SQL Server 2022 와 SSMS 19 에서 빠졌다"},
    {"id": "R-T3-DB-DBLIB", "tier": "T3", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] DB-Library 사용(SQL Server 의 구 API). 지금의 SQL Server 에는 없다. ODBC 나 OLE DB 로 다시 써야 한다",
     "include": r"(?i)^(?:sqlfront|sqldb)\.h$", "code": r"\b(?:dbopen|dblogin|dbsqlexec|dbnextrow)\s*\("},
    {"id": "R-T3-DB-DAO", "tier": "T3", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] DAO 사용(MFC 의 CDao 클래스). 32비트 전용이고 x64 에서는 컴파일되지 않는다. ODBC(CDatabase)나 ADO/OLE DB 로 바꾸는 것을 검토한다",
     "include": r"(?i)^(?:afxdao|dbdao)\.h$", "code": r"\bCDao(?:Database|Recordset|Workspace|QueryDef|TableDef|Exception)\b"},
    {"id": "R-T0-DB-ADO-IMPORT", "tier": "T0", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] ADO 형식 라이브러리를 #import", "include": r"(?i)msado\d+\.(?:dll|tlb)$|msadox\.dll$",
     "setting": "빌드 PC 의 ADO 로 래퍼가 다시 만들어진다. Windows 7 SP1 이후의 PC 에서 빌드한 실행 파일은 그보다 앞선 OS 에서 ADO 인터페이스를 "
                "찾지 못할 수 있다(구 OS 에서도 돌아야 하면 msado28.tlb 나 msado60_Backcompat.tlb 를 가져온다). x64 빌드에서는 #import 경로가 "
                "64비트 쪽(Program Files\\Common Files\\System\\ado)이어야 한다"},
    {"id": "R-T3-DB-ODBC-LEN", "tier": "T3", "category": "DB", "collapse": True, "detector": "tech", "when": {"platform": "x64"},
     "title": "[DB] ODBC 함수의 길이·표시자 인자(x64). SQLINTEGER 가 아니라 SQLLEN, SQLULEN 이어야 한다(64비트에서 8바이트)",
     "code": r"\bSQL(?:BindCol|BindParameter|GetData|RowCount|ColAttribute|DescribeCol|DescribeParam|ExtendedFetch|PutData|SetPos|"
             r"GetDescField|SetDescField|ParamOptions)\s*\("},
    {"id": "R-T0-DB-ODBC", "tier": "T0", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] ODBC 사용(API 또는 MFC 의 CDatabase)", "include": r"(?i)^(?:sql|sqlext|sqltypes|sqlucode|odbcinst|afxdb)\.h$",
     "code": r"\bSQL(?:AllocHandle|Connect|DriverConnect)\s*\(|\bCRecordset\b|\bCDatabase\b",
     "setting": "대상 PC 에 대상 DB 의 ODBC 드라이버를 프로그램과 같은 비트로 설치한다. DSN 도 같은 비트의 ODBC 관리자에서 만든다"
                "(32비트 프로그램은 32비트 DSN 만 본다). 드라이버 이름이 바뀌면 연결 문자열의 Driver= 값도 바꾼다"},
    {"id": "R-T0-DB-OLEDB", "tier": "T0", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] OLE DB 사용(ATL 소비자 템플릿 등)", "include": r"(?i)^(?:atldbcli|oledb|oledberr|msdasc)\.h$",
     "setting": "쓰는 OLE DB 공급자가 대상 PC 에 프로그램과 같은 비트로 있어야 한다. 구 공급자(Jet 4.0, MSDAORA, SQLOLEDB)는 64비트 판이 없거나 "
                "더 이상 개발되지 않는다. 연결 문자열의 Provider= 값을 확인한다"},
    {"id": "R-T0-DB-MYSQL", "tier": "T0", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] MySQL C API 사용", "include": r"(?i)(?:^|/)mysql\.h$",
     "setting": "libmysql(또는 MariaDB Connector/C)을 대상 판과 같은 비트로 맞춘다. MySQL 8.0 서버는 기본 인증 방식(caching_sha2_password)이 "
                "달라 구 클라이언트 라이브러리로는 접속하지 못할 수 있다. 문자셋 기본값(utf8mb4)도 확인한다"},
    {"id": "R-T3-DB-MYSQL-MYBOOL", "tier": "T3", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] my_bool 사용. MySQL 8.0 의 헤더에는 없다. 클라이언트를 8.0 이상으로 올리면 bool 로 바꾼다", "code": r"\bmy_bool\b"},
    {"id": "R-T0-DB-VENDOR-SDK", "tier": "T0", "category": "DB", "collapse": True, "detector": "tech",
     "title": "[DB] DB 제조사의 클라이언트 SDK 사용(CLI, CT-Library, libpq, CCI 등)",
     "include": r"(?i)^(?:sqlcli1?|ctpublic|sybdb|sybfront|libpq-fe|ecpglib|cas_cci|ibase|sqlite3)\.h$",
     "setting": "클라이언트 SDK 의 include 와 lib 를 대상 DB 판, 프로그램과 같은 비트, 같은 런타임 라이브러리(/MD, /MT)로 맞춘다. "
                "구 툴셋으로 만든 정적 .lib 는 새 툴셋에 링크되지 않을 수 있다(LNK2038)"},
    {"id": "R-T0-HMI-ACTIVEX", "tier": "T0", "category": "HMI", "collapse": True, "detector": "tech",
     "title": "[HMI] ActiveX 컨트롤(OCX) 사용", "include": r"(?i)\.ocx$",
     "code": r"\bAfxEnableControlContainer\s*\(|\bDECLARE_EVENTSINK_MAP\b|\bCreateControl\s*\(",
     "setting": "OCX 는 프로그램과 같은 비트여야 한다(x64 로 가면 64비트 OCX 가 있어야 한다). 대상 PC 에 등록(regsvr32)과 라이선스가 필요하다. "
                "64비트 Windows 에서 32비트 OCX 는 SysWOW64 쪽에 등록한다. #import 나 클래스 마법사로 만든 래퍼는 대상 OCX 판으로 다시 만든다"},
    {"id": "R-T3-HMI-VB6-OCX", "tier": "T3", "category": "HMI", "collapse": True, "detector": "tech", "when": {"platform": "x64"},
     "title": "[HMI] Visual Basic 6 시절의 ActiveX 컨트롤(MSComm, MSFlexGrid, MSChart, Winsock 등) 사용(x64). 32비트 전용이라 x64 에서는 쓸 수 없다. 다른 구현으로 바꾼다",
     "include": r"(?i)(?:mscomm32|msflxgrd|mshflxgd|mschrt20|mswinsck|mscomctl|mscomct2|comctl32|comdlg32|richtx32|tabctl32|msmask32)\.ocx$",
     "code": r"\bCMS(?:Comm|FlexGrid|HFlexGrid|Chart|Winsock)\b"},
    {"id": "R-T0-HMI-VB6-OCX", "tier": "T0", "category": "HMI", "collapse": True, "detector": "tech",
     "title": "[HMI] Visual Basic 6 시절의 ActiveX 컨트롤(MSComm, MSFlexGrid, MSChart, Winsock 등) 사용",
     "include": r"(?i)(?:mscomm32|msflxgrd|mshflxgd|mschrt20|mswinsck|mscomctl|mscomct2|comctl32|comdlg32|richtx32|tabctl32|msmask32)\.ocx$",
     "code": r"\bCMS(?:Comm|FlexGrid|HFlexGrid|Chart|Winsock)\b",
     "setting": "32비트 전용 컨트롤이다. 프로그램을 x86 로 유지해야 쓸 수 있고, 대상 PC 에 OCX 를 배포·등록해야 한다(새 Windows 에 기본으로 없다)"},
    {"id": "R-T0-HMI-OPC-DA", "tier": "T0", "category": "HMI", "collapse": True, "detector": "tech",
     "title": "[HMI] OPC DA(COM/DCOM) 사용", "include": r"(?i)^(?:opcda|opccomn|opcerror|opc_ae|opchda)(?:_i)?\.[hc]$",
     "code": r"\bIOPC(?:Server|ItemMgt|SyncIO|AsyncIO2?|GroupStateMgt|DataCallback|Common)\b|\bOPCITEMDEF\b",
     "setting": "다른 PC 의 OPC 서버에 붙는다면 Windows 의 DCOM 보안 강화(KB5004442. 2023년 3월부터 끌 수 없다)의 영향을 받는다. 클라이언트와 "
                "서버의 DCOM 인증 수준을 패킷 무결성(RPC_C_AUTHN_LEVEL_PKT_INTEGRITY) 이상으로 맞춘다(CoInitializeSecurity 인자, dcomcnfg). "
                "x64 로 가면 OPC Core Components 의 64비트 프록시가 필요하다",
     "ref": "MS KB5004442(CVE-2021-26414)"},
    {"id": "R-T3-HMI-NETDDE", "tier": "T3", "category": "HMI", "collapse": True, "detector": "tech",
     "title": "[HMI] NetDDE 사용. Windows Vista 부터 없다. 다른 통신 방식(소켓, OPC 등)으로 바꿔야 한다",
     "include": r"(?i)^nddeapi\.h$", "code": r"\bNDde(?:ShareAdd|ShareDel|SetTrustedShare|GetShareSecurity)\w*\s*\("},
    {"id": "R-T0-HMI-DDE", "tier": "T0", "category": "HMI", "collapse": True, "detector": "tech",
     "title": "[HMI] DDE 사용", "include": r"(?i)^ddeml\.h$", "code": r"\bDde(?:Initialize|Connect|ClientTransaction)[AW]?\s*\(",
     "setting": "DDE 는 남아 있지만 권한 수준이 다른 프로세스 사이에서는 통하지 않는다(한쪽만 관리자 권한이면 연결되지 않는다). "
                "상대 프로그램(HMI 패키지)의 대상 판이 DDE 를 계속 지원하는지 확인한다"},
    {"id": "R-T3-HMI-GLAUX", "tier": "T3", "category": "HMI", "collapse": True, "detector": "tech",
     "title": "[HMI] GLAUX 사용(glaux.h). 새 Windows SDK 에 없다(C1083). 비트맵 읽기 등은 다른 방법으로 바꾼다",
     "include": r"(?i)(?:^|/)glaux\.h$", "code": r"\baux(?:DIBImageLoad|InitWindow|MainLoop)[AW]?\s*\("},
    {"id": "R-T0-HMI-DIRECTX", "tier": "T0", "category": "HMI", "collapse": True, "detector": "tech",
     "title": "[HMI] 구 DirectX(D3DX, DirectDraw, DirectInput 등) 사용", "include": r"(?i)^(?:d3dx\d*\w*|ddraw|dinput|dsound|dxerr\d?|d3drm)\.h$",
     "setting": "D3DX(d3dx9.h 등)와 dxerr 는 Windows SDK 에 없다. 2010년 6월의 DirectX SDK 를 따로 설치해 include·lib 경로에 넣거나 다른 구현으로 "
                "바꾼다. DirectDraw 와 DirectInput 은 SDK 에 남아 있지만 더 이상 개발되지 않는다"},
    {"id": "R-T3-HMI-WINHELP", "tier": "T3", "category": "HMI", "collapse": True, "detector": "tech",
     "title": "[HMI] WinHelp(.hlp) 도움말 호출. Windows Vista 부터 WinHlp32 가 기본으로 없다. HTML Help(.chm, HtmlHelp)로 바꾼다",
     "code": r"(?<![\w.>])(?:::)?WinHelp[AW]?\s*\(", "strings": r"(?i)\.hlp\b"},
    {"id": "R-T0-HMI-QT", "tier": "T0", "category": "HMI", "collapse": True, "detector": "tech",
     "title": "[HMI] Qt 사용", "include": r"^Q(?:Application|Widget|Object|MainWindow|Dialog|String)$|^Qt(?:Gui|Core|Widgets)(?:/|$)", "code": r"\bQ_OBJECT\b",
     "setting": "Qt 는 컴파일러 판마다 바이너리가 다르다. 대상 Visual Studio 용 Qt 를 설치하고 moc, uic, rcc 를 다시 돌린다. Qt 의 주 버전을 올려야 "
                "하면(예: Qt 4 에서 5, 6) 소스 변경이 커서 이 도구의 범위 밖이다"},
    {"id": "R-T0-HMI-UILIB", "tier": "T0", "category": "HMI", "collapse": True, "detector": "tech",
     "title": "[HMI] 서드파티 MFC UI 라이브러리(BCGControlBar, Codejock, Stingray, Ultimate Toolbox, ChartDirector 등) 사용",
     "include": r"(?i)(?:^|/)(?:BCGCBProInc|BCGCBInc|XTToolkitPro|XTPro|secall|gxall|OXAllInc|chartdir)\.h$",
     "setting": "라이브러리를 대상 툴셋, 프로그램과 같은 비트, 같은 문자셋으로 다시 빌드하거나 대상 Visual Studio 를 지원하는 판을 받는다. "
                "구 판의 소스는 새 MFC 헤더에서 컴파일되지 않을 수 있다"},
    {"id": "R-T0-HMI-SCADA-SDK", "tier": "T0", "category": "HMI", "collapse": True, "detector": "tech",
     "title": "[HMI] HMI/SCADA 제품의 개발 도구(iFIX EDA, Citect CTAPI, InTouch, WinCC ODK, CIMPLICITY, RSLinx 등) 사용",
     "include": r"(?i)(?:^|/)(?:fixeda|fixtools|ctapi|ptacc|dmclient|ap_def|pdlrtapi|ptmap|dtl)\.h$",
     "setting": "제조사 SDK 는 HMI 제품의 판, 비트, 런타임 라이브러리가 맞아야 한다. 대상 HMI 제품 판의 SDK 로 include 와 lib 를 바꾸고, "
                "제조사가 대상 Visual Studio 와 x64 를 지원하는지 확인한다(32비트 전용인 경우가 많다)"},
]

_RX_CACHE = {}


def _rx(pattern):
    if pattern not in _RX_CACHE:
        _RX_CACHE[pattern] = re.compile(pattern, re.M)
    return _RX_CACHE[pattern]


def std_rank(std):
    return STD_ORDER.index(std) if std in STD_ORDER else -1


def rule_state(rule, env):
    """규칙이 이 환경값에서 켜지는지와 그 이유. 돌려주는 값: (켜짐 여부, 이유)
    조건은 모두 만족해야 켜진다. 버전 구간(since)은 VS 제품 연도로 비교한다."""
    w = rule.get("when") or {}
    if "since" in w:
        y = int(w["since"])
        if env["to_vs"] < y:
            return False, "대상 VS %d 에는 아직 없는 문제(VS %d 부터)" % (env["to_vs"], y)
        if env["from_vs"] >= y and not w.get("standing"):
            return False, "원본 VS %d 에서 이미 겪은 문제(VS %d 부터)" % (env["from_vs"], y)
    if "min_std" in w and std_rank(env["cpp_standard"]) < std_rank(w["min_std"]):
        return False, "언어 표준 %s 이상에서만 해당(지금 %s)" % (w["min_std"], env["cpp_standard"] or "선택 없음")
    if "min_std" in w and env.get("from_std") and std_rank(env["from_std"]) >= std_rank(w["min_std"]):
        return False, "원본도 이미 언어 표준 %s 이상으로 빌드하던 코드(원본 %s)" % (w["min_std"], env["from_std"])
    if "platform" in w and env["platform"] != w["platform"]:
        return False, "플랫폼 %s 에서만 해당(지금 %s)" % (w["platform"], env["platform"])
    if "conformance" in w and env["conformance"] != w["conformance"]:
        return False, "준수 모드 %s 에서만 해당(지금 %s)" % (w["conformance"], env["conformance"])
    if "deprecated" in w and env["policy"]["deprecated_warnings"] != w["deprecated"]:
        return False, "deprecated 처리 방침 %s 에서만 해당(지금 %s)" % (w["deprecated"], env["policy"]["deprecated_warnings"])
    if "compat" in w and int(env.get("compat") or 1) < int(w["compat"]):       # 환경 호환성 항목의 처리 깊이(--compat-llm)
        return False, "--compat-llm %d 이상에서만 해당(지금 %d)" % (int(w["compat"]), int(env.get("compat") or 1))
    for key, label in ENV_AXES:                    # OS, DB 조건: 값(원본 -> 대상)에 그 낱말이 있을 때 / 원본과 대상이 다를 때
        a = env.get(key) or {}
        have = env_axis_text(a)
        if key in w and str(w[key]).lower() not in ("%s -> %s" % (a.get("from") or "", a.get("to") or "")).lower():
            return False, "%s 에 '%s' 이(가) 있을 때만 해당(지금 %s)" % (label, w[key], have or "미지정")
        if w.get(key + "_changed") and not (a.get("from") and a.get("to") and a["from"].lower() != a["to"].lower()):
            return False, "%s 이(가) 바뀔 때만 해당(지금 %s)" % (label, have or "미지정")
    return True, ""


def rule_active(rule, env):
    return rule_state(rule, env)[0]


def rule_when_text(rule):
    """규칙의 발동 조건을 한 줄로 적는다(규칙 목록과 보고서용)."""
    w = rule.get("when") or {}
    parts = []
    if "since" in w:
        parts.append("VS%s부터%s" % (w["since"], "(원본이 그 뒤여도)" if w.get("standing") else ""))
    for key, label in (("min_std", "표준>="), ("platform", "플랫폼="), ("conformance", "준수모드="), ("deprecated", "deprecated=")):
        if key in w:
            parts.append(label + str(w[key]))
    if "compat" in w:
        parts.append("--compat-llm>=%s" % w["compat"])
    for key, label in ENV_AXES:
        if key in w:
            parts.append("%s~%s" % (label, w[key]))
        if w.get(key + "_changed"):
            parts.append("%s 변경" % label)
    return ", ".join(parts) or "항상"


def load_rules(extra_path):
    """내장 규칙 + (있으면) 외부 규칙 파일. 외부 파일은 RULES 와 같은 형식의 JSON 배열이다."""
    rules = list(RULES)
    cand = extra_path or os.path.join(app_dir(), "config", "rules.json")
    if os.path.isfile(cand):
        extra = load_json(cand, "규칙")
        ids = {r["id"] for r in rules}
        for r in extra:
            if not all(k in r for k in ("id", "tier", "title")) or not (r.get("pattern") or r.get("detector")):
                raise UserInputError("규칙 형식 오류(id, tier, title, pattern 필요): %r" % (r,))
            since = (r.get("when") or {}).get("since")
            if since is not None and since not in VERSION_MAP:
                raise UserInputError("규칙 %s 의 when.since 값이 올바르지 않습니다: %r. VS 제품 연도(%s)로 적습니다"
                                     % (r["id"], since, ", ".join(str(y) for y in sorted(VERSION_MAP))))
            if r["id"] in ids:
                rules = [x for x in rules if x["id"] != r["id"]]
            rules.append(r)
        LOGR.info("외부 규칙 %d건 읽음: %s" % (len(extra), cand))
    elif extra_path:
        raise UserInputError("규칙 파일이 없습니다: %s" % extra_path)
    return rules


# 규칙의 시험 예(요구사항 C9). 규칙마다 "잡아야 하는 코드"와 "잡지 말아야 하는 코드"를 둔다. vupdate rules --test 가 돌린다.
# 외부 규칙 파일(config/rules.json)에서는 규칙 안에 "tests": [...] 로 같은 모양을 적는다.
#   code  : 시험할 코드 한 토막        hits : 탐지돼야 하는 곳의 수(0 이면 잡지 말아야 한다)
#   after : (선택) 자동 치환한 뒤의 코드   file : (선택) 파일 이름. 기본 t.cpp
RULE_TESTS = {
    "R-T2-CRT-SECURE-LOCAL": [
        {"code": "void f() { char b[32]; strcpy(b, \"hello\"); }", "hits": 1,
         "after": "void f() { char b[32]; strcpy_s(b, sizeof(b), \"hello\"); }"},
        {"code": "void f(int n) { char b[16]; sprintf(b, \"%04d\", n); strcpy(b, \"x\"); }", "hits": 2,
         "after": "void f(int n) { char b[16]; sprintf_s(b, sizeof(b), \"%04d\", n); strcpy_s(b, sizeof(b), \"x\"); }"},
        {"code": "void f(const char* s, int a, int b, double x) {\n char p[32];\n strcpy(p, s);\n char c[6];\n sprintf(c, \"%02d-%02d\", a, b);\n"
                 " char d[6] = \"12345\";\n strcat(d, \"X\");\n char t[19];\n strcpy(t, \"1234567890123456789\");\n"
                 " char g[40];\n sprintf(g, \"%f\", x);\n sprintf(g, \"%s\", s);\n}", "hits": 0},
        {"code": "struct M { char seq[6]; };\nvoid f(M* m, char* p, int n) {\n char q[6];\n sprintf(m->seq, \"%06d\", n);\n strcpy(p, \"a\");\n"
                 " sprintf(q, \"%06d\", n);\n strncpy(q, p, 6);\n memcpy(p, q, 6);\n}", "hits": 0}],
    "R-T1-CRT-NONSTDC": [{"code": "char* p = strdup(s);", "hits": 1, "after": "char* p = _strdup(s);"},
                         {"code": "char* p = _strdup(s); q = obj.strdup(s);", "hits": 0}],
    "R-T1-TR1-NAMESPACE": [{"code": "std::tr1::shared_ptr<int> p;", "hits": 1, "after": "std::shared_ptr<int> p;"},
                           {"code": "// std::tr1::shared_ptr 는 쓰지 않는다\nint a;", "hits": 0}],
    "R-T2-MAKE-PAIR": [{"code": "x = std::make_pair<int, int>(a, b);", "hits": 1, "after": "x = std::make_pair(a, b);"},
                       {"code": "x = std::make_pair(a, b);", "hits": 0}],
    "R-T2-WINABLE-H": [{"code": "#include <winable.h>", "hits": 1, "after": "#include <winuser.h>"},
                       {"code": "#include <winuser.h>", "hits": 0}],
    "R-T2-AUTO-STORAGE": [{"code": "void f() { auto int i = 0; }", "hits": 1, "after": "void f() { int i = 0; }"},
                          {"code": "void f() { auto i = 0; }", "hits": 0}],
    "R-T2-MAKE-PAIR-NULL": [{"code": "m.insert(std::make_pair(k, NULL));", "hits": 1, "after": "m.insert(std::make_pair(k, nullptr));"},
                            {"code": "m.insert(std::make_pair(k, v)); p = NULL;", "hits": 0}],
    "R-T3-GETS-REMOVED": [{"code": "void f(char* b) { gets(b); }", "hits": 1}, {"code": "void f(char* b) { fgets(b, 10, stdin); }", "hits": 0}],
    "R-T3-STDINT-TYPEDEF": [{"code": "typedef unsigned char uint8_t;", "hits": 1}, {"code": "typedef unsigned char BYTE8;", "hits": 0}],
    "R-T3-WINDOWLONG": [{"code": "void f(HWND h) { SetWindowLong(h, GWL_USERDATA, 0); }", "hits": 1},
                        {"code": "void f(HWND h) { SetWindowLongPtr(h, GWLP_USERDATA, 0); }", "hits": 0}],
    "R-T1-LITERAL-SPACE": [{"code": 'const char* s = "abc"PFX;', "hits": 1, "after": 'const char* s = "abc" PFX;'},
                           {"code": 'const char* s = "abc" PFX;', "hits": 0}],
    "R-T3-DB-DAO": [{"code": "#include <afxdao.h>\nCDaoDatabase db;", "hits": 2}, {"code": "#include <afxdb.h>\nCDatabase db;", "hits": 0}],
    "R-T3-DB-SQLNCLI": [{"code": 'const char* cs = "Provider=SQLNCLI11;Server=x";', "hits": 1},
                        {"code": 'const char* cs = "Provider=MSOLEDBSQL;Server=x";', "hits": 0}],
    "R-T0-DB-ESQL": [{"code": "void f() { EXEC SQL COMMIT; }", "hits": 1}, {"code": "// EXEC SQL COMMIT;\nvoid f() {}", "hits": 0}],
    "R-T0-HMI-OPC-DA": [{"code": '#include "opcda.h"\nIOPCServer* p;', "hits": 2}, {"code": '#include "myopc.h"', "hits": 0}],
    "R-T3-HMI-GLAUX": [{"code": "#include <gl/glaux.h>", "hits": 1}, {"code": "#include <gl/glu.h>", "hits": 0}],
}


def run_rule_tests(rules):
    """규칙에 붙은 시험 예를 돌린다. 돌려주는 값: [(규칙 ID, 번호, 통과 여부, 설명)]
    규칙의 발동 조건(when)은 보지 않는다. 탐지와 치환만 본다."""
    env = {"from_vs": 2005, "to_vs": 2022, "cpp_standard": "c++17", "conformance": "on", "platform": "x64", "charset": "keep",
           "policy": {"deprecated_warnings": "fix"}}
    out = []
    for r in rules:
        for no, t in enumerate(list(r.get("tests") or []) or RULE_TESTS.get(r["id"], []), 1):
            d = make_doc(str(t.get("file") or "t.cpp"), str(t.get("code", "")).encode("utf-8"))
            try:
                hits = rule_hits(r, d, env)
            except Exception as e:
                out.append((r["id"], no, False, "탐지 중 오류: %s" % e))
                continue
            want = int(t.get("hits", 1))
            ok, msg = len(hits) == want, "탐지 %d곳(기대 %d곳)" % (len(hits), want)
            if ok and "after" in t:
                text = d.text
                for h in sorted(hits, key=lambda h: h["start"], reverse=True):
                    if h.get("after") is not None:
                        text = text[:h["start"]] + h["after"] + text[h["end"]:]
                ok = text.strip() == str(t["after"]).strip()
                msg += ", 치환 결과 %s" % ("일치" if ok else "다름: %r" % text.strip()[:100])
            out.append((r["id"], no, ok, msg))
    return out


def _apply_action(act, before):
    t = act["type"]
    if t == "prefix":
        return act["text"] + before
    if t == "suffix":
        return before + act["text"]
    if t == "replace":
        return act["text"]
    if t == "delete":
        return ""
    raise ValueError("알 수 없는 action: %r" % (t,))


def _prev_line(doc, pos):
    """pos 가 있는 줄의 바로 윗줄(빈 줄은 건너뜀)의 내용."""
    line = doc.line_of(pos) - 1
    while line >= 1:
        s, e = doc.line_span(line)
        txt = doc.text[s:e].strip()
        if txt:
            return txt
        line -= 1
    return ""


def _is_msc_guard(line_text):
    return line_text.startswith("#") and "_MSC_VER" in line_text and "if" in line_text


def _det_literal_ident(rule, doc, env=None):
    hits = []
    n = len(doc.code)
    for s, e in doc.strings:
        if e < n and (doc.code[e].isalpha() or doc.code[e] == "_"):
            hits.append({"start": e - 1, "end": e, "after": '" ',
                         "detail": doc.text[max(s, e - 20):min(n, e + 20)].strip()})
    return hits


_SNPRINTF_RE = re.compile(r"^[ \t]*#[ \t]*define[ \t]+(v?snprintf)[ \t]+_\1[ \t]*(?=\r?$)", re.M)


def _det_snprintf_macro(rule, doc, env=None):
    hits = []
    for m in _SNPRINTF_RE.finditer(doc.code):
        if _is_msc_guard(_prev_line(doc, m.start())):
            continue                                   # 이미 감싼 곳
        before = doc.text[m.start():m.end()]
        hits.append({"start": m.start(), "end": m.end(), "detail": before.strip(),
                     "after": "#if defined(_MSC_VER) && _MSC_VER < 1900\n" + before + "\n#endif"})
    return hits


_STDINT_RE = re.compile(r"^[ \t]*typedef\b[^;{}()]*?\b(u?int(?:8|16|32|64)_t)[ \t]*;", re.M)


def _det_stdint_typedef(rule, doc, env=None):
    hits = []
    for m in _STDINT_RE.finditer(doc.code):
        line = doc.line_of(m.start())
        guarded = False
        while line > 1:                                # 연속한 typedef 줄 위쪽의 가드를 찾는다
            line -= 1
            s, e = doc.line_span(line)
            txt = doc.text[s:e].strip()
            if not txt or txt.startswith("typedef"):
                continue
            guarded = _is_msc_guard(txt)
            break
        if not guarded:
            hits.append({"start": m.start(), "end": m.end(), "detail": doc.text[m.start():m.end()].strip()})
    return hits


_CHAR_ARR_RE = re.compile(r"\b(?:signed\s+)?char\s+(\w+)\s*\[[^\]]*\]\s*=\s*\{")
_OVER_RE = re.compile(r"\b0[xX]0*([89a-fA-F][0-9a-fA-F])\b|(?<![\w.])(12[89]|1[3-9]\d|2[0-4]\d|25[0-5])(?![\w.])")


def _det_narrowing_char_init(rule, doc, env=None):
    hits = []
    ends = dict(doc.inits)
    for m in _CHAR_ARR_RE.finditer(doc.struct):
        if doc.struct[:m.start()].rstrip().endswith("unsigned"):
            continue
        brace = m.end() - 1
        end = ends.get(brace)
        if not end:
            continue
        over = _OVER_RE.findall(doc.struct[brace:end])
        if over:
            first = _OVER_RE.search(doc.struct[brace:end]).group(0)
            hits.append({"start": m.start(), "end": brace,
                         "detail": "배열 %s: char 범위를 넘는 값 %d개(예: %s)" % (m.group(1), len(over), first)})
    return hits


def _det_guarded_decl(rule, doc, env=None):
    """rule['pattern'] 에 맞는 선언 중 아직 '_MSC_VER' 가드로 감싸지 않은 것. 한 번 감싼 곳은 다시 잡지 않는다."""
    hits = []
    for m in _rx(rule["pattern"]).finditer(doc.code):
        line, guarded = doc.line_of(m.start()), False
        while line > 1:                                # 연속한 typedef 줄 위쪽의 가드를 찾는다
            line -= 1
            s, e = doc.line_span(line)
            txt = doc.text[s:e].strip()
            if not txt or txt.startswith("typedef"):
                continue
            guarded = _is_msc_guard(txt)
            break
        if not guarded:
            hits.append({"start": m.start(), "end": m.end(), "detail": doc.text[m.start():m.end()].strip()[:120]})
    return hits


def _det_guard_macro(rule, doc, env=None):
    """이름이 rule['names'] 인 매크로 정의(역슬래시로 이어지는 줄 포함)를 '_MSC_VER < rule[msc_ver]' 가드로 감싼다."""
    rx = _rx(r"^[ \t]*#[ \t]*define[ \t]+(?:%s)\b(?:[^\n]*\\\n)*[^\n]*" % rule["names"])
    hits = []
    for m in rx.finditer(doc.code):
        if _is_msc_guard(_prev_line(doc, m.start())):
            continue                                   # 이미 감싼 곳
        before = doc.text[m.start():m.end()]
        hits.append({"start": m.start(), "end": m.end(), "detail": before.strip().split("\n")[0][:120],
                     "after": "#if !defined(_MSC_VER) || _MSC_VER < %d\n%s\n#endif" % (int(rule["msc_ver"]), before)})
    return hits


_WINVER_RE = re.compile(r"^[ \t]*#[ \t]*define[ \t]+(WINVER|_WIN32_WINNT)[ \t]+(0[xX][0-9A-Fa-f]{3,4})\b", re.M)




def winver_for_os(os_text):
    """대상 OS 이름에서 WINVER 값을 정한다. 알아보지 못하면 None."""
    t = " ".join(str(os_text or "").lower().split())
    for pat, val in ((r"(?:windows|win)\s*1[01]\b|server\s*20(?:16|19|22|25)", "0x0A00"), (r"8\.1|2012\s*r2", "0x0603"),
                     (r"(?:windows|win)\s*8\b|server\s*2012", "0x0602"), (r"(?:windows|win)\s*7\b|2008\s*r2", "0x0601"),
                     (r"vista|server\s*2008", "0x0600")):
        if re.search(pat, t):
            return val
    return None


def _det_winver_old(rule, doc, env=None):
    """WINVER, _WIN32_WINNT 정의 중 0x0501 미만인 것. 바꿀 값은 환경값의 대상 OS 에서 정하고,
    대상 OS 를 모르면 지금의 Visual Studio 가 지원하는 하한인 Windows 7(0x0601)로 한다."""
    os_to = (((env or {}).get("os") or {}).get("to") or "").strip()
    want = winver_for_os(os_to)                    # 대상 OS(--to-os)를 알면 그 값으로, 모르면 Windows 7 값으로 올린다
    new = want or "0x0601"
    why = ("대상 OS %s" % os_to) if want else "대상 OS 를 몰라 지금의 Visual Studio 가 지원하는 하한인 Windows 7 값으로 함"
    hits = []
    for m in _WINVER_RE.finditer(doc.code):
        if int(m.group(2), 16) >= 0x0501:
            continue
        hits.append({"start": m.start(2), "end": m.end(2), "after": new,
                     "detail": "%s %s -> %s (%s)" % (m.group(1), m.group(2), new, why)})
    return hits


_DYN_EXCEPT_RE = re.compile(r"\)\s*(?:const\s*)?throw\s*\(\s*[A-Za-z_][\w:\s,<>\*&]*\)\s*(?:\{|;|=\s*0\s*;)")
_NOT_FUNC_WORDS = {"if", "while", "for", "switch", "catch", "return", "sizeof"}


def _det_dyn_except_spec(rule, doc, env=None):
    """함수 선언 뒤의 throw(형식). 'if (조건) throw (값);' 같은 throw 식은 제외한다."""
    hits = []
    code = doc.code
    for m in _DYN_EXCEPT_RE.finditer(code):
        depth, i = 0, m.start()
        while i >= 0:                                  # throw 앞의 닫는 괄호와 짝이 되는 여는 괄호를 찾는다
            c = code[i]
            if c == ")":
                depth += 1
            elif c == "(":
                depth -= 1
                if depth == 0:
                    break
            i -= 1
        word = re.search(r"([A-Za-z_]\w*)\s*$", code[max(0, i - 40):max(0, i)])
        if i < 0 or (word and word.group(1) in _NOT_FUNC_WORDS):
            continue
        hits.append({"start": m.start(), "end": m.end(), "detail": doc.text[m.start():m.end()].strip()[:120]})
    return hits


_INCLUDE_LINE_RE = re.compile(r"^[ \t]*(#)[ \t]*(?:include|import)[ \t]*[<\"]([^>\"\n]+)[>\"]", re.M)


def _det_tech(rule, doc, env=None):
    """코드가 쓰는 제품(DB 접근 기술, HMI 구성 요소)을 알아내는 탐지 함수.
    규칙의 include 는 #include/#import 의 파일 이름에, strings 는 문자열 리터럴 안에, code 는 본문(주석·문자열 제외)에 댄다.
    따옴표로 쓴 #include "x.h" 는 문자열로 마스킹돼 본문 패턴으로는 잡히지 않으므로 include 로 따로 본다."""
    hits = []
    if rule.get("include"):
        rx = _rx(rule["include"])
        for m in _INCLUDE_LINE_RE.finditer(doc.text):
            if doc.code[m.start(1)] != "#":         # 주석 안의 줄
                continue
            name = m.group(2).strip().replace("\\", "/")
            if rx.search(name) or rx.search(name.rsplit("/", 1)[-1]):
                hits.append({"start": m.start(1), "end": m.end(), "detail": doc.text[m.start(1):m.end()][:120]})
    if rule.get("strings"):
        rx = _rx(rule["strings"])
        for s, e in doc.strings:
            m = rx.search(doc.text[s:e])
            if m:
                hits.append({"start": s + m.start(), "end": s + m.end(), "detail": doc.text[s:e][:120]})
    if rule.get("code"):
        for m in _rx(rule["code"]).finditer(doc.code):
            hits.append({"start": m.start(), "end": m.end(), "detail": doc.text[m.start():m.end()].strip()[:120]})
    hits.sort(key=lambda h: h["start"])
    return hits






# ---- 보안 CRT 의 기계적 변환(규칙 R-T2-CRT-SECURE-LOCAL, --compat-llm 2 이상. 0.9.3) ------------------------
# 지역 char 배열에 쓰는 strcpy / strcat / sprintf 를 strcpy_s(배열, sizeof(배열), ...) 꼴로 바꾼다. sLLM 을 쓰지 않는다.
# 바꿔도 동작이 같다고 판정할 수 있는 줄만 바꾼다. 조건을 도구가 판정하므로 수정도 기계적으로 만들 수 있다(결과가 늘 같고 호출이 들지 않는다).
#   바꾸는 줄: 문장 하나로 쓰인 호출이고, 첫 인자가 같은 함수에서 선언된 1차원 char 지역 배열의 이름이고, 배열 크기를 숫자로 알 수 있고,
#              그 배열이 바이트 단위 함수의 인자로 쓰이지 않고, 쓸 내용의 최소 길이와 NUL 이 배열에 들어가는 줄
#   바꾸지 않는 줄과 그 사유는 _SCRT_WHY 에 있다. 사유별 줄 수는 보고서에 낸다.
# 배경: 0.9.1 은 보안 CRT 경고에 걸린 줄을 모두 sLLM 에 보냈고, 실제 코드에서 고정 길이 필드를 문자열 버퍼로 다루는 수정이 나왔다
#       (21_실코드시험_결함분석.md). strncpy, 구조체 멤버, 버퍼의 위치에 쓰는 줄에는 동작이 같은 보안 함수 꼴이 없다. 그런 줄은 누구도 바꾸지 않는다.
_SCRT_RULE = "R-T2-CRT-SECURE-LOCAL"
_SCRT_MAP = OrderedDict([("strcpy", "strcpy_s"), ("strcat", "strcat_s"), ("sprintf", "sprintf_s")])     # 옛 이름 -> 새 이름. 이 표 밖의 변환은 하지 않는다
_SCRT_RAW = ("memcpy", "memmove", "memcmp", "CopyMemory", "MoveMemory", "fwrite", "WriteFile", "send", "sendto", "_write", "write")   # 버퍼를 바이트 단위로 쓰는 함수
_SCRT_SIZES = {"MAX_PATH": 260, "_MAX_PATH": 260, "_MAX_DRIVE": 3, "_MAX_DIR": 256, "_MAX_FNAME": 256, "_MAX_EXT": 256, "BUFSIZ": 512}
_SCRT_WHY = OrderedDict([
    ("func", "대상 함수가 아님(strncpy, strncat, fopen 등. 동작이 같은 보안 함수 꼴이 없거나 인자·반환값이 달라진다)"),
    ("member", "구조체 멤버에 쓰는 줄(고정 길이 필드일 수 있다)"),
    ("offset", "버퍼의 위치에 쓰는 줄(포인터 연산, 첨자, 주소)"),
    ("dest", "첫 인자가 단순한 이름이 아님"),
    ("value", "반환값을 쓰거나 다른 식 안에 있는 호출"),
    ("scope", "함수 밖의 코드이거나 호출의 괄호 짝을 읽지 못함(매크로 정의 등)"),
    ("notlocal", "첫 인자가 이 함수의 지역 배열이 아님(인자, 전역, 멤버, 포인터)"),
    ("type", "char 1차원 배열이 아님"),
    ("size", "배열 크기를 숫자로 확인하지 못함"),
    ("raw", "바이트 단위 함수(memcpy, send, fwrite 등)에도 쓰이는 버퍼"),
    ("format", "sprintf 의 형식이 문자열 리터럴이 아니거나 읽지 못함"),
    ("small", "쓸 내용의 최소 길이와 NUL 도 배열에 들어가지 않음(원래 코드가 넘친다. 사람이 확인해야 함)"),
    ("maybe", "쓸 내용의 최대 길이와 NUL 이 배열에 들어간다고 증명하지 못함(원본이 변수, strcat 의 기존 내용, %s·%f·너비 * 처럼 "
              "길이를 정할 수 없는 형식, 범위를 모르는 값이 배열을 넘을 수 있음). 원래 호출을 그대로 두고 보류"),
    ("line", "같은 줄의 다른 호출이 조건에 맞지 않음"),
])
_FMT_RE = re.compile(r"%([-+ #0]*)(\d+|\*)?(?:\.(\d+|\*))?(hh|h|ll|l|L|I64|I32|I|z|j|t|w)?([A-Za-z%])")
_STR_LIT_RE = re.compile(r'"((?:[^"\\\n]|\\.)*)"')
# 탐지 단계(S2)가 넣어 주는 값. ctx: 배열 크기의 이름을 패키지 전체에서 찾을 때 쓴다. stat: 판정 결과의 집계(보고서용).
# S2 밖(규칙 시험, 검증 단계의 재탐지)에서는 둘 다 None 이고, 그때는 그 파일 안의 #define 만 본다.
_DET = {"ctx": None, "stat": None, "pattern": None, "raw": None}


def _paren_close(s, op, allow_semi=False):
    """s[op] 의 여는 괄호와 짝이 되는 닫는 괄호의 위치. 짝을 찾지 못하면 -1. s 는 문자열과 주석을 가린 본문이어야 한다.
    괄호 안에서 { } ; 를 만나면 호출이 아니라고 보고 그만둔다(allow_semi 면 ; 는 허용한다. for 의 머리)."""
    if op < 0 or op >= len(s) or s[op] != "(":
        return -1
    depth = 0
    for i in range(op, min(len(s), op + 20000)):
        ch = s[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        elif ch in "{}" or (ch == ";" and not allow_semi):
            return -1
    return -1


def _split_top(s, a, b):
    """s[a:b] 를 맨 바깥의 쉼표에서 나눈다. 돌려주는 값: [(시작, 끝)]. 괄호 안의 쉼표에서는 나누지 않는다."""
    out, depth, last = [], 0, a
    for i in range(a, b):
        ch = s[i]
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == "," and depth == 0:
            out.append((last, i))
            last = i + 1
    if s[last:b].strip() or out:
        out.append((last, b))
    return out


def _c_literals(text):
    """text 가 문자열 리터럴(하나, 또는 공백으로 이어 쓴 여럿)이면 그 안의 글을 목록으로 돌려준다. 아니면 None"""
    t = (text or "").strip()
    if not t or not re.match(r'^(?:"(?:[^"\\\n]|\\.)*"\s*)+$', t):
        return None
    return _STR_LIT_RE.findall(t)


def _lit_min_len(bodies, codec, fmt):
    """문자열 리터럴이 차지하는 바이트 수의 하한(NUL 제외). fmt 면 printf 형식으로 읽어 출력의 최소 길이를 센다.
    폭을 준 변환(%06d)은 그 폭, 정수는 1, %s 는 0 으로 센다. 읽지 못하는 형식이면 None"""
    n = 0
    for body in bodies:
        i = 0
        while i < len(body):
            ch = body[i]
            if ch == "\\" and i + 1 < len(body):
                m = re.match(r"\\(?:x[0-9a-fA-F]+|[0-7]{1,3}|.)", body[i:], re.S)
                i += len(m.group(0))
                n += 1
                continue
            if fmt and ch == "%":
                m = _FMT_RE.match(body, i)
                if not m:
                    return None
                _flags, width, prec, _len, conv = m.groups()
                i = m.end()
                if conv == "%":
                    n += 1
                    continue
                w = int(width) if width and width != "*" else 0
                p = int(prec) if prec and prec != "*" else None
                if conv in "diouxX":
                    base = 1 if p is None else p
                elif conv in "cC":
                    base = 1
                elif conv in "sSn":
                    base = 0
                elif conv in "fF":
                    base = 1 + (1 + (6 if p is None else p) if (p is None or p > 0) else 0)
                elif conv in "eEgGaAp":
                    base = 1
                else:
                    return None
                n += max(w, base)
                continue
            try:
                n += len(ch.encode(codec or "utf-8", "replace"))
            except LookupError:
                n += len(ch.encode("utf-8"))
            i += 1
    return n


# (0.14.3) 변환 하나가 낼 수 있는 가장 긴 글(부호 포함). 길이 꾸밈말별. 64비트 값은 20자(부호 포함 -9223372036854775808)
_FMT_SIGNED = {"": 11, "hh": 4, "h": 6, "l": 11, "w": 11, "I32": 11, "ll": 20, "L": 20, "I64": 20, "I": 20, "z": 20, "j": 20, "t": 20}
_FMT_UNSIGNED = {"": 10, "hh": 3, "h": 5, "l": 10, "w": 10, "I32": 10, "ll": 20, "L": 20, "I64": 20, "I": 20, "z": 20, "j": 20, "t": 20}
_FMT_HEX = {"": 8, "hh": 2, "h": 4, "l": 8, "w": 8, "I32": 8, "ll": 16, "L": 16, "I64": 16, "I": 16, "z": 16, "j": 16, "t": 16}
_FMT_OCT = {"": 11, "hh": 3, "h": 6, "l": 11, "w": 11, "I32": 11, "ll": 22, "L": 22, "I64": 22, "I": 22, "z": 22, "j": 22, "t": 22}


def _lit_max_len(bodies, codec, fmt, args=None, size_of=None):
    """(0.14.3) 문자열 리터럴이 쓸 수 있는 바이트 수의 상한(NUL 제외). fmt 면 printf 형식으로 읽어 출력의 최대 길이를 센다.
    값의 범위를 모르는 정수는 그 타입의 가장 긴 글로 센다(%d 11자, %lld 20자). 길이를 정할 수 없는 변환(%s 정밀도 없음, %f, %ls,
    너비·정밀도 *, %n)이 있으면 None(증명하지 못함)
    (0.14.4) args(형식 뒤의 인자 글)와 size_of(이름 -> char 배열의 바이트 또는 None)를 주면, %s 의 인자가 크기를 아는 char 배열일 때
    그 크기-1 로, 정수 변환의 인자가 숫자 리터럴이면 그 글자 수로 센다"""
    n, ci = 0, 0
    for body in bodies:
        i = 0
        while i < len(body):
            ch = body[i]
            if ch == "\\" and i + 1 < len(body):
                m = re.match(r"\\(?:x[0-9a-fA-F]+|[0-7]{1,3}|.)", body[i:], re.S)
                i += len(m.group(0))
                n += 1
                continue
            if fmt and ch == "%":
                m = _FMT_RE.match(body, i)
                if not m:
                    return None
                flags, width, prec, ln, conv = m.groups()
                i = m.end()
                if conv == "%":
                    n += 1
                    continue
                if width == "*" or prec == "*" or conv == "n":
                    return None
                ln = ln or ""
                p = int(prec) if prec else None
                arg = (args[ci].strip() if args and ci < len(args) else "")
                ci += 1
                if conv in "diuxXo" and re.fullmatch(r"-?\d+", arg):   # (0.14.4) 숫자 리터럴 인자: 그 글자 수
                    v = int(arg)
                    lit = (format(v, "x") if conv in "xX" else format(v, "o") if conv == "o" else str(abs(v))) if (v >= 0 or conv in "di") else None
                    if lit is not None:
                        base = max(len(lit), p or 0) + (1 if (v < 0 or "+" in (flags or "") or " " in (flags or "")) and conv in "di" else 0)
                        n += max(int(width) if width else 0, base)
                        continue
                if conv == "s" and p is None and ln not in ("l", "w", "ll") and size_of and re.fullmatch(r"[A-Za-z_]\w*", arg):
                    sz = size_of(arg)                         # (0.14.4) 크기를 아는 char 배열: 그 크기-1 자까지
                    if sz:
                        n += max(int(width) if width else 0, sz - 1)
                        continue
                if conv in "di":
                    base = _FMT_SIGNED.get(ln)
                    base = None if base is None else max(base, (p or 0) + 1)
                elif conv in "uxXo":
                    base = (_FMT_UNSIGNED if conv == "u" else _FMT_HEX if conv in "xX" else _FMT_OCT).get(ln)
                    base = None if base is None else max(base, p or 0) + (2 if "#" in (flags or "") and conv in "xX" else 1 if "#" in (flags or "") and conv == "o" else 0)
                elif conv == "c":
                    base = 2 if ln in ("l", "w") else 1          # 넓은 글자는 다중 바이트로 2바이트까지(cp949)
                elif conv == "C":
                    base = 2
                elif conv == "s":
                    base = p if (p is not None and ln not in ("l", "w", "ll")) else None   # 정밀도가 없거나 넓은 글자열이면 모른다
                elif conv == "S":
                    base = None
                elif conv in "eE":
                    base = max(9, 1 + 1 + ((1 + (6 if p is None else p)) if (p is None or p > 0 or "#" in (flags or "")) else 0) + 5)
                elif conv in "gG":
                    q = 6 if p is None else max(1, p)
                    base = max(9, q + 7)
                elif conv in "aA":
                    base = max(9, 1 + 3 + ((1 + (13 if p is None else p)) if (p is None or p > 0) else 0) + 6)
                elif conv == "p":
                    base = 16
                else:                                         # f, F: 값의 크기에 따라 300자를 넘을 수 있다
                    base = None
                if base is None:
                    return None
                n += max(int(width) if width else 0, base)
                continue
            try:
                n += len(ch.encode(codec or "utf-8", "replace"))
            except LookupError:
                n += len(ch.encode("utf-8"))
            i += 1
    return n


def _scrt_need(name, arg_texts, codec, size_of=None):
    """(0.14.3) 보안 CRT 호출이 목적지에 쓸 바이트 수(NUL 제외)의 (하한, 상한, 상한을 모르는 까닭).
    name 은 옛 이름이나 _s 이름. arg_texts 는 목적지 다음의 인자 글(크기 인자는 뺀 것). 상한을 모르면 상한은 None.
    (0.14.4) size_of(이름 -> char 배열의 바이트 또는 None)를 주면 원본이 크기를 아는 char 배열일 때 그 크기-1 을 상한으로 쓴다"""
    base = name[:-2] if name.endswith("_s") else name
    if base == "strcpy":
        lits = _c_literals(arg_texts[0]) if arg_texts else None
        if lits is None:
            a0 = (arg_texts[0] if arg_texts else "").strip()
            sz = size_of(a0) if (size_of and re.fullmatch(r"[A-Za-z_]\w*", a0)) else None
            if sz:
                return 0, sz - 1, ""
            return 0, None, "복사할 원본이 문자열 리터럴이 아니라 길이를 알 수 없음(원본 %s 는 크기를 아는 char 배열도 아니다)" % (a0[:30] or "?")
        k = _lit_max_len(lits, codec, False)
        return k, k, ""
    if base == "strcat":
        lits = _c_literals(arg_texts[0]) if arg_texts else None
        return (_lit_min_len(lits, codec, False) if lits else 0), None, "목적지에 이미 든 글의 길이를 확인하지 못함(strcat 은 기존 길이 + 붙일 길이 + NUL 이 필요)"
    if base == "sprintf":
        lits = _c_literals(arg_texts[0]) if arg_texts else None
        if lits is None:
            return None, None, "형식이 문자열 리터럴이 아님"
        mx = _lit_max_len(lits, codec, True, args=arg_texts[1:], size_of=size_of)
        return _lit_min_len(lits, codec, True), mx, ("" if mx is not None else "형식의 출력 최대 길이를 정할 수 없음(%s 의 인자가 크기를 아는 char 배열이 아님, %f, 너비 *, %n 등)")
    if base in ("_strlwr", "_strupr"):
        return 0, 0, ""                                       # 제자리에서 바꾼다(길이가 그대로다)
    if base in ("_itoa", "_ltoa", "_ultoa", "_i64toa", "_ui64toa"):
        radix = arg_texts[-1].strip() if arg_texts else ""          # 진법은 마지막 인자다(_itoa_s(값, 버퍼, 크기, 진법))
        if not re.match(r"^\d+$", radix) or not 2 <= int(radix) <= 36:
            return 0, None, "진법 인자가 숫자가 아님"
        r = int(radix)
        bits = 64 if "64" in base else 32
        digits, v = 0, (1 << bits) - 1
        while v:
            v //= r
            digits += 1
        if r == 10:
            digits = {"_itoa": 11, "_ltoa": 11, "_ultoa": 10, "_i64toa": 20, "_ui64toa": 20}[base]
        return 1, digits, ""
    return 0, None, "쓸 길이를 정할 수 없는 함수(%s)" % name


def _scrt_args(d, m):
    """(0.14.3) 호출 m 의 (함수 이름, 인자 범위 목록). 괄호 짝을 읽지 못하면 None"""
    name = d.code[m.start():m.end()].rstrip("( \t\r\n").strip()
    cl = _paren_close(d.struct, m.end() - 1)
    if cl < 0:
        return None
    return name, _split_top(d.struct, m.end(), cl)


def _is_plain_stmt(struct, pos):
    """pos 에서 시작하는 호출이 문장의 처음에 있는가(반환값을 쓰지 않는다).
    if (..), else, for (..), while (..), do, case 값:, 이름표: 뒤는 문장의 처음으로 본다."""
    s = struct[stmt_start_of(struct, pos):pos]
    for _ in range(8):
        s = s.strip()
        if not s:
            return True
        m = re.match(r"(?:else|do)\b", s)
        if m:
            s = s[m.end():]
            continue
        m = re.match(r"(?:if|while|for|switch)\s*\(", s)
        if m:
            c = _paren_close(s, m.end() - 1, allow_semi=True)
            if c < 0:
                return False
            s = s[c + 1:]
            continue
        m = re.match(r"(?:case\b[^:;]*|default\s*|[A-Za-z_]\w*\s*):(?!:)", s)
        if m:
            s = s[m.end():]
            continue
        return False
    return False


def _scrt_values(names, doc, ctx=None):
    """배열 크기 식에 나온 이름의 값을 찾는다. 돌려주는 값: {이름: 값 또는 None}
    S2 안에서는(또는 ctx 를 주면) 패키지 전체의 #define·enum 을 보고(_resolve_names), 그 밖에서는 이 파일의 #define 만 본다."""
    ctx = ctx or _DET["ctx"]
    if ctx is not None:
        need = [n for n in names if n not in ctx._scrt_vals]
        if need:
            if ctx._scrt_files is None:
                ctx._scrt_files = [r["path"] for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path")]
            found = _resolve_names(ctx, ctx._scrt_files, need)
            for n in need:
                ctx._scrt_vals[n] = found.get(n)
        return {n: ctx._scrt_vals.get(n) for n in names}
    out = {n: None for n in names}
    for m in re.finditer(r"^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)[ \t]+\(?[ \t]*(%s)[uUlL]*[ \t]*\)?[ \t]*$" % _INT_LIT, doc.code, re.M):
        if m.group(1) in out:
            out[m.group(1)] = _to_int(m.group(2))
    return out


def _scrt_raw_re():
    """버퍼를 바이트 단위로 쓰는 함수의 호출을 찾는 정규식. 내장 목록에 설정 limits.scrt_raw_calls 의 이름을 더한다."""
    ctx = _DET["ctx"]
    extra = []
    if ctx is not None:
        if ctx._scrt_raw is not None:
            return ctx._scrt_raw
        extra = [str(x) for x in ((ctx.cfg.get("limits") or {}).get("scrt_raw_calls") or []) if re.match(r"^[A-Za-z_]\w*$", str(x))]
    elif _DET["raw"] is not None:
        return _DET["raw"]
    rx = re.compile(r"(?<![\w.>:])(?:%s)\s*\(" % "|".join(re.escape(x) for x in list(_SCRT_RAW) + extra))
    if ctx is not None:
        ctx._scrt_raw = rx
    else:
        _DET["raw"] = rx
    return rx


def _scrt_size(expr, doc, ctx=None):
    """배열 선언의 크기 식을 정수로 만든다. 숫자, #define·enum 값, 널리 쓰이는 상수(MAX_PATH 등)와 + - * / 만 읽는다. 못 읽으면 None"""
    expr = (expr or "").strip()
    if not expr:
        return None
    names = set(re.findall(r"[A-Za-z_]\w*", re.sub(r"0[xX][0-9a-fA-F]+", " ", expr)))
    vals = {n: _SCRT_SIZES[n] for n in names if n in _SCRT_SIZES}
    rest = [n for n in names if n not in vals]
    if rest:
        vals.update(_scrt_values(rest, doc, ctx))
    if any(v is None for v in vals.values()):
        return None
    s = re.sub(r"\b[A-Za-z_]\w*\b", lambda m: str(vals[m.group(0)]) if m.group(0) in vals else m.group(0), expr)
    s = re.sub(r"(?<=[0-9a-fA-F])[uUlL]+\b", "", s).replace("/", "//")
    if not re.match(r"^[0-9a-fA-FxX\s+\-*/()]+$", s):
        return None
    try:
        v = eval(s, {"__builtins__": {}}, {})          # 숫자와 사칙연산 기호만 남은 식이다(위의 정규식이 걸러 낸다)
    except Exception:
        return None
    return int(v) if isinstance(v, int) else None


def _scrt_site(d, blocks, big, m):
    """보안 CRT 경고에 걸린 호출 하나(m)를 기계적으로 바꿀 수 있는지 판정한다.
    돌려주는 값: (바꾸지 않는 사유의 키 또는 "", 정보). 바꿀 수 있으면 정보는 {"name", "dest", "size", "arg_end": 첫 인자의 끝 위치} 다."""
    name = d.code[m.start():m.end()].rstrip("( \t\r\n").strip()
    if name not in _SCRT_MAP:
        return "func", {"name": name}
    op = m.end() - 1
    cl = _paren_close(d.struct, op)
    if cl < 0:
        return "scope", {}
    parts = _split_top(d.struct, op + 1, cl)
    if len(parts) < 2:
        return "scope", {}
    dest = d.code[parts[0][0]:parts[0][1]].strip()
    if not re.match(r"^[A-Za-z_]\w*$", dest):
        return ("member" if re.search(r"->|\.", dest) else "offset" if re.search(r"[+\-\[&*(]", dest) else "dest"), {}
    j = cl + 1
    while j < len(d.struct) and d.struct[j].isspace():
        j += 1
    if j >= len(d.struct) or d.struct[j] != ";" or not _is_plain_stmt(d.struct, m.start()):
        return "value", {}
    fi = block_at(blocks, m.start(), kinds=("func",))
    if fi < 0:
        return "scope", {}
    r = find_decl(d.struct, m.start(), dest, big)
    if not r or r["kind"] != "local" or not r.get("certain") or not r.get("is_array"):
        return "notlocal", {}
    dm = re.search(r"\b%s\s*((?:\[[^\]]*\])+)" % re.escape(dest), r["text"])
    if not dm or dm.group(1).count("[") != 1 or not re.match(r"^(?:(?:static|const)\s+)*(?:char|CHAR)\b", r["text"]):
        return "type", {}
    size = _scrt_size(dm.group(1)[1:-1], d)
    if size is None or size <= 0:
        return "size", {}
    fb = blocks[fi]
    for rm in _scrt_raw_re().finditer(d.code, fb["open"], fb["close"]):
        rc = _paren_close(d.struct, rm.end() - 1)
        if rc > 0 and re.search(r"\b%s\b" % re.escape(dest), d.code[rm.end():rc]):
            return "raw", {}
    def local_size(nm):                                       # (0.14.4) 같은 함수의 지역 char 1차원 배열의 바이트
        rr = find_decl(d.struct, m.start(), nm, big)
        if not rr or rr["kind"] != "local" or not rr.get("certain") or not rr.get("is_array"):
            return None
        mm = re.search(r"\b%s\s*((?:\[[^\]]*\])+)" % re.escape(nm), rr["text"])
        if not mm or mm.group(1).count("[") != 1 or not re.match(r"^(?:(?:static|const)\s+)*(?:char|CHAR)\b", rr["text"]):
            return None
        return _scrt_size(mm.group(1)[1:-1], d)
    mn, mx, why = _scrt_need(name, [d.text[a:b] for a, b in parts[1:]], d.codec, local_size)     # (0.14.3) 최소가 아니라 최대 길이로 판정한다
    if mn is None:
        return "format", {}
    if mn + 1 > size:
        return "small", {"need": mn, "size": size}
    if mx is None or mx + 1 > size:
        return "maybe", {"need": mx, "size": size, "why": why or "쓸 내용의 최대 %d바이트와 NUL 이 배열 %d바이트에 들어가지 않을 수 있음" % (mx, size)}
    return "", {"name": name, "dest": dest, "size": size, "need": mx,
                "arg_end": parts[0][0] + len(d.code[parts[0][0]:parts[0][1]].rstrip())}


def _det_scrt_local(rule, doc, env=None):
    """지역 char 배열에 쓰는 strcpy / strcat / sprintf 호출을 찾아 보안 CRT 함수로 바꾸는 수정을 만든다.
    한 줄에 보안 CRT 경고 대상 호출이 여럿이면 모두 조건에 맞아야 그 줄을 바꾼다.
    바꾸는 범위는 함수 이름부터 첫 인자의 끝까지다: strcpy(buf  ->  strcpy_s(buf, sizeof(buf)   (나머지 인자와 공백은 건드리지 않는다)"""
    if _DET["pattern"] is None:
        _DET["pattern"] = next(r["pattern"] for r in RULES if r["id"] == "R-T0-CRT-SECURE")
    by_line = OrderedDict()
    for m in _rx(_DET["pattern"]).finditer(doc.code):
        if doc.code[m.start():m.end()].rstrip("( \t\r\n") == "gets":
            continue                                          # gets 는 없어진 함수다. 다른 규칙(R-T3-GETS-REMOVED)이 맡는다
        by_line.setdefault(doc.line_of(m.start()), []).append(m)
    if not by_line:
        return []
    blocks, big, stat, hits = doc.get_blocks(), list(doc.inits or []), _DET["stat"], []
    for line, ms in by_line.items():
        key, found = "", []
        for k, m in enumerate(ms):
            try:
                key, info = _scrt_site(doc, blocks, big, m)
            except Exception:                                  # 판정하다 실패한 줄은 바꾸지 않는다(이 판정은 바꾸는 쪽을 좁히는 장치다)
                key, info = "scope", {}
            LOG2.trace("C46", "자동규칙 %s:%d 판정=%s 정보=%s" % (doc.rel, line, key or "바꿈", _tv(info, 200)))
            if key:
                key = key if k == 0 else "line"
                break
            found.append((m, info))
        la, lb = doc.line_span(line)
        if stat is not None:
            stat["seen"] += 1
            if key:
                stat["why"][key] = stat["why"].get(key, 0) + 1
                if len(stat["samples"].setdefault(key, [])) < 3:
                    stat["samples"][key].append("%s:%d  %s" % (doc.rel, line, doc.text[la:lb].strip()[:100]))
        if key:
            continue
        for m, info in found:
            before, n = doc.text[m.start():info["arg_end"]], len(info["name"])
            hits.append({"start": m.start(), "end": info["arg_end"], "detail": doc.text[la:lb].strip()[:120],
                         "after": before[:n] + "_s" + before[n:] + ", sizeof(%s)" % info["dest"]})
    return hits


# ---- 3단계(--compat-llm 3): 1, 2단계 뒤에 남은 사용 중단 경고 줄을 sLLM 의 판단에 맡긴다(0.10.3)
_CRT_REST_POSIX = r"(?<![\w.>:])(?:itoa|ltoa|ultoa|strlwr|strupr)\s*\("     # 밑줄 이름으로 바꾼 뒤에도 보안 CRT 경고가 남는 POSIX 이름


def _det_crt_rest(rule, doc, env=None):
    """보안 CRT 경고(C4996)에 걸린 호출 전부. 이슈의 범위는 여는 괄호 한 글자다.
    그래야 이름만 바꾸는 규칙(itoa -> _itoa)의 수정과 겹치지 않고, 2단계가 바꾼 호출(이름부터 첫 인자까지)과는 겹쳐서 저절로 빠진다."""
    if _DET["pattern"] is None:
        _DET["pattern"] = next(r["pattern"] for r in RULES if r["id"] == "R-T0-CRT-SECURE")
    hits, seen = [], set()
    for pat in (_DET["pattern"], _CRT_REST_POSIX):
        for m in _rx(pat).finditer(doc.code):
            if doc.code[m.start():m.end()].rstrip("( \t\r\n") == "gets" or m.end() in seen:
                continue                                      # gets 는 없어진 함수다. R-T3-GETS-REMOVED 가 맡는다
            seen.add(m.end())
            la, lb = doc.line_span(doc.line_of(m.start()))
            h = {"start": m.end() - 1, "end": m.end(), "detail": doc.text[la:lb].strip()[:120]}
            hold = _crt_rest_hold(doc, m)
            if hold:
                h["hold"] = hold
            hits.append(h)
    return sorted(hits, key=lambda h: h["start"])


def _crt_rest_hold(doc, m):
    """(0.14.3) 남은 보안 CRT 경고 줄 가운데 길이 때문에 바꿀 수 없음을 이미 아는 줄. sLLM 에 보내지 않고 보류로 남긴다.
      - 원래 코드가 이미 넘친다고 볼 수 있는 줄(쓸 내용의 최소 길이도 배열에 안 들어간다)
      - 지역 배열인데 쓸 내용의 최대 길이를 증명하지 못하는 줄(원본이 변수, strcat, %s·%f). 받는 쪽 검사도 같은 까닭으로 보류한다
    그 밖의 꼴(지역 배열이 아님, 바이트 단위 사용 등)은 sLLM 에 보내고, 받는 쪽 검사(_scrt_llm_proof)가 증명하지 못하면 보류한다.
    돌려주는 값: 보류 사유(보낼 줄이면 "")"""
    try:
        a = _scrt_args(doc, m)                                 # 함수 이름과 인자 위치
        if not a or a[0] not in _SCRT_MAP or len(a[1]) < 2:
            return ""                                          # 판정할 수 없는 꼴은 보낸다(받는 쪽에서 다시 검사)
        name = a[0]
        key, info = _scrt_site(doc, doc.get_blocks(), list(doc.inits or []), m)
        if key == "small":                                     # 최소 길이도 안 들어간다: 원래 코드의 넘침
            return ("보류(원래 코드가 넘침 의심): %s 이 쓸 내용의 최소 %d바이트와 NUL 이 배열 %d바이트에 들어가지 않는다. 사람이 확인해야 함"
                    % (name, info.get("need", 0), info.get("size", 0)))
        if key == "maybe":                                     # 최대 길이를 증명하지 못함: sLLM 이 바꿔도 받는 쪽 검사가 같은 까닭으로 보류한다
            return ("보류(안전성 미입증): %s: %s. 원래 호출을 그대로 둔다(같은 까닭으로 sLLM 의 변환도 증명할 수 없어 보내지 않음)"
                    % (name, info.get("why") or "쓸 내용의 최대 길이와 NUL 이 배열에 들어간다고 증명하지 못함"))
    except Exception:
        return ""                                              # 탐지 단계의 판정 실패는 보내고, 받는 쪽 검사가 막는다
    return ""


def _det_winsock_rest(rule, doc, env=None):
    """사용 중단된 Winsock 주소 변환 함수(inet_addr, inet_ntoa). 새 함수는 <ws2tcpip.h> 에 있으므로 그 헤더를 이미 include 한 파일만 대상이다
    (조각 단위의 수정으로는 include 를 더할 수 없다)."""
    if not re.search(r"#\s*include\s*[<\"]\s*ws2tcpip\.h", doc.text, re.I):
        return []
    hits = []
    for m in _rx(r"(?<![\w.>:])(?:inet_addr|inet_ntoa)\s*\(").finditer(doc.code):
        la, lb = doc.line_span(doc.line_of(m.start()))
        hits.append({"start": m.end() - 1, "end": m.end(), "detail": doc.text[la:lb].strip()[:120]})
    return hits


_DETECTORS = {"crt_rest": _det_crt_rest, "winsock_rest": _det_winsock_rest, "scrt_local": _det_scrt_local, "tech": _det_tech, "literal_ident": _det_literal_ident, "snprintf_macro": _det_snprintf_macro,
              "stdint_typedef": _det_stdint_typedef, "narrowing_char_init": _det_narrowing_char_init,
              "guarded_decl": _det_guarded_decl, "guard_macro": _det_guard_macro, "winver_old": _det_winver_old,
              "dyn_except_spec": _det_dyn_except_spec}


def rule_hits(rule, doc, env=None):
    """규칙 하나를 파일 하나에 적용한 결과. 각 항목: start, end, detail, (자동 치환이면) after
    env 는 환경값(탐지 함수가 대상 OS 같은 값을 쓸 때 필요). 규칙에 "ext": "cpp" 가 있으면 .c 파일에는 적용하지 않는다."""
    if rule.get("ext") == "cpp" and doc.rel.lower().endswith(".c"):
        return []
    det = rule.get("detector")
    if det:
        return _DETECTORS[det](rule, doc, env)
    grp, act, hits = rule.get("group", 0), rule.get("action"), []
    for m in _rx(rule["pattern"]).finditer(doc.code):
        s, e = m.span(grp)
        h = {"start": s, "end": e, "detail": doc.text[m.start():m.end()].strip()[:120]}
        if act:
            h["after"] = _apply_action(act, doc.text[s:e])
        hits.append(h)
    return hits


# ----------------------------------------------------------------------------
# 커버리지 표: 알려진 변경 항목과 이 도구의 처리 방식 (요구사항 C15, G8)
# 범위: MS 의 "Visual C++ change history 2003 - 2015" 문서에서 레거시 코드 전환에 걸리는 항목과,
#       2017 이후의 주요 항목을 추린 것이다. 문서의 모든 항목을 옮긴 것이 아니다
#       (MFC 클래스별 시그니처 변경 수십 건은 한 줄로 묶었다).
# 처리 방식: 규칙(코드를 고치거나 탐지) / 설정(옵션·매크로로 흡수) / 프로젝트 점검(.vcproj 설정 확인) /
#           오류표(빌드해야 드러난다. 오류 코드를 알려 주기만 한다) / 환경값 / 없음(다루지 않음)
# 수정: 규칙을 더하면 여기의 해당 줄을 '규칙'으로 바꾸고 규칙 ID 를 적는다.
# ----------------------------------------------------------------------------
KNOWN_CHANGES = [
    # (기준, 분류, 변경 항목, 처리 방식, 규칙 ID 또는 오류 코드, 비고)
    ("2005", "CRT", "보안 CRT 함수 사용 중단 경고(C4996)", "설정", "R-T0-CRT-SECURE, R-T2-CRT-SECURE-LOCAL, R-T3-CRT-SECURE-REST",
     "설정으로 경고를 끈다. --compat-llm 2 이상이면 지역 char 배열에 쓰는 호출만 규칙으로 바꾸고, 3 이면 남은 호출을 sLLM 의 판단에 맡긴다"),
    ("2005", "CRT", "POSIX 이름 함수 사용 중단(strdup 등)", "규칙", "R-T0-CRT-NONSTDC, R-T1-CRT-NONSTDC", "방침에 따라 설정 또는 치환"),
    ("2005", "CRT", "swprintf 에 크기 인자 필요", "오류표", "C4996, C2664", "인자 수를 세어야 해서 규칙으로 잡지 않는다"),
    ("2005", "CRT", "time_t 가 64비트", "없음", "", "빌드는 된다. 구조체 크기와 파일 형식이 달라질 수 있어 동작 확인 대상"),
    ("2005", "CRT", "pow(int, int) 등 오버로드 제거", "오류표", "C2668", "타입 정보가 필요하다"),
    ("2005", "CRT", "단일 스레드 CRT(/ML) 제거", "프로젝트 점검", "LNK1104", ""),
    ("2005", "언어", "for 문 변수의 범위(/Zc:forScope 기본)", "프로젝트 점검", "C2065", "변수 사용처는 컴파일해야 알 수 있다"),
    ("2005", "언어", "wchar_t 가 내장 형식(/Zc:wchar_t 기본)", "프로젝트 점검", "LNK2019", ""),
    ("2005", "언어", "형식 생략 시 int 로 보지 않음", "오류표", "C4430", ""),
    ("2008", "SDK", "WINVER, _WIN32_WINNT 하한 상승", "규칙", "R-T2-WINVER-OLD", "0x0501 미만을 대상 OS 값으로"),
    ("2008", "SDK", "winable.h 제거", "규칙", "R-T2-WINABLE-H", ""),
    ("2008", "CRT", "_osver, _winmajor 등 전역 변수 제거", "규칙", "R-T3-OSVER-GLOBALS", "탐지만"),
    ("2010", "언어", "auto 키워드의 뜻이 바뀜", "규칙", "R-T2-AUTO-STORAGE", ""),
    ("2010", "언어", "static_assert, nullptr 가 키워드가 됨(이름 충돌)", "설정", "R-T0-KEYWORD-MACRO", "매크로로 정의한 경우만. 변수·함수 이름 충돌은 잡지 않는다"),
    ("2010", "표준 라이브러리", "<iterator> 등이 자동으로 포함되지 않음", "오류표", "C2039, C3861", "전처리 없이는 판단할 수 없다"),
    ("2010", "표준 라이브러리", "stdint.h 추가(자체 typedef 와 충돌)", "규칙", "R-T3-STDINT-TYPEDEF", "sLLM"),
    ("2010", "표준 라이브러리", "CComPtr 의 정수 생성자 제거(NULL 대입)", "규칙", "R-T2-MAKE-PAIR-NULL", "make_pair 인자인 경우만"),
    ("2010", "표준 라이브러리", "반복자 디버그 매크로가 _ITERATOR_DEBUG_LEVEL 로 통합", "설정", "R-T0-ITER-DEBUG", "불일치는 LNK2038"),
    ("2010", "표준 라이브러리", "checked_, unchecked_ 함수 제거", "오류표", "C2039", "드물다"),
    ("2010", "프로젝트", "프로젝트 형식이 .vcxproj 로 바뀜", "없음", "", "변환은 Visual Studio 가 한다(build_guide.md)"),
    ("2012", "표준 라이브러리", "make_pair 의 명시적 템플릿 인자", "규칙", "R-T2-MAKE-PAIR", ""),
    ("2012", "표준 라이브러리", "키워드를 매크로로 정의하면 오류", "설정", "R-T0-KEYWORD-MACRO", ""),
    ("2012", "링크", "다른 버전·다른 런타임으로 만든 .lib 의 혼용 검사", "오류표", "LNK2038", "매니페스트의 .lib 목록(project_settings.md 3절)"),
    ("2012", "링크", "x86 에서 /SAFESEH 기본", "오류표", "LNK2026", ""),
    ("2012", "언어", "초기화되지 않은 포인터 검사 강화", "오류표", "C4703", ""),
    ("2012", "MFC", "MFC 클래스의 함수 시그니처 변경 다수", "오류표", "C2511, C2555, C2664", "재정의한 함수에서만 난다. 컴파일해야 알 수 있다"),
    ("2013", "SDK", "Winsock 구 함수 사용 중단(C4996)", "설정", "R-T0-WINSOCK-DEPR, R-T3-WINSOCK-REST",
     "설정으로 경고를 끈다. --compat-llm 3 이면 <ws2tcpip.h> 를 include 한 파일의 inet_addr, inet_ntoa 를 sLLM 의 판단에 맡긴다"),
    ("2013", "SDK", "GetVersionEx 사용 중단", "규칙", "R-T3-GETVERSIONEX", "탐지만. 동작 확인 대상"),
    ("2013", "CRT", "C99 수학 함수 추가(자체 round 등과 충돌)", "규칙", "R-T2-C99-MATH-MACRO, R-T3-C99-MATH-FUNC", "매크로는 가드, 함수는 탐지만"),
    ("2013", "표준 라이브러리", "std::min, std::max 에 <algorithm> 필요", "오류표", "C2039, C3861", ""),
    ("2013", "언어", "집합 초기화의 좁히기 변환이 오류", "규칙", "R-T3-NARROWING-CHAR", "char 배열의 상수 초기값만 탐지"),
    ("2013", "MFC", "MFC 의 멀티바이트(MBCS) 라이브러리 분리", "프로젝트 점검", "MSB8031, LNK1104", ""),
    ("2013", "MFC", "메시지 처리 함수의 시그니처 검사 강화", "오류표", "C2440", "컴파일해야 알 수 있다"),
    ("2015", "CRT", "snprintf, vsnprintf 를 매크로로 정의하면 오류", "규칙", "R-T1-SNPRINTF-MACRO", ""),
    ("2015", "언어", "문자열 리터럴 뒤에 붙은 매크로(사용자 정의 리터럴로 해석)", "규칙", "R-T1-LITERAL-SPACE", ""),
    ("2015", "CRT", "FILE 구조체가 불투명해짐", "규칙", "R-T3-FILE-INTERNALS", "탐지만"),
    ("2015", "링크", "구 .lib 가 참조하는 stdio 기호(_iob, _sprintf 등)", "오류표", "LNK2019", "printf 계열은 legacy_stdio_definitions.lib, _iob 는 .lib 를 다시 빌드"),
    ("2015", "표준 라이브러리", "hash_map, hash_set 사용 중단", "규칙", "R-T0-HASH-MAP, R-T3-HASH-MAP", "방침에 따라 설정 또는 탐지"),
    ("2015", "CRT", "gets 제거", "규칙", "R-T3-GETS-REMOVED", "sLLM"),
    ("2015", "CRT", "struct timespec 정의 추가", "규칙", "R-T3-TIMESPEC", "sLLM"),
    ("2015", "언어", "char16_t, char32_t 가 내장 형식", "규칙", "R-T3-CHAR16-TYPEDEF", "sLLM"),
    ("2015", "CRT", "wcstok 이 인자 3개 형태로", "설정", "R-T0-WCSTOK", ""),
    ("2015", "언어", "좁히기 변환 진단(C2397, C4838)", "규칙", "R-T3-NARROWING-CHAR", "char 배열의 상수 초기값만 탐지"),
    ("2015", "CRT", "<math.h> 의 C++ 오버로드가 <cmath> 로 이동", "오류표", "C4244, C2668", "타입 정보가 필요하다"),
    ("2015", "CRT", "printf 형식 문자열 검사 경고", "오류표", "C4477", ""),
    ("2015", "언어", "/Zc:forScope- 사용 중단", "프로젝트 점검", "D9035", ""),
    ("2015", "배포", "CRT 가 범용 CRT 로 분리", "없음", "", "실행 환경의 재배포 패키지 문제. 소스와 무관"),
    ("2017", "언어", "준수 모드(/permissive-): 문자열 리터럴의 const", "설정", "R-T0-STRICT-STRINGS", "준수 모드를 켤 때만"),
    ("2017", "언어", "준수 모드: 2단계 이름 조회 등 그 밖의 검사", "오류표", "C3861, C2065, C7510", "컴파일해야 알 수 있다"),
    ("2017", "표준 라이브러리", "C++17: auto_ptr, bind1st 등 제거", "규칙", "R-T0-STD17-REMOVED, R-T3-STD17-REMOVED", "방침에 따라 설정 또는 탐지"),
    ("2017", "표준 라이브러리", "C++17: std::tr1 이름공간", "규칙", "R-T1-TR1-NAMESPACE", ""),
    ("2017", "표준 라이브러리", "C++17: std::iterator, codecvt 등 사용 중단", "설정", "R-T0-STD17-DEPRECATED", "경고"),
    ("2017", "표준 라이브러리", "C++17: std::byte 와 Windows 헤더의 byte 충돌", "설정", "R-T0-STD-BYTE", ""),
    ("2017", "언어", "C++17: register, 동적 예외 지정 제거", "설정", "R-T0-REGISTER, R-T0-DYN-EXCEPT", "경고"),
    ("2017", "설치", "MFC, ATL 이 선택 설치 구성 요소", "프로젝트 점검", "MSB8041, C1083", ""),
    ("2019", "표준 라이브러리", "<experimental/filesystem> 사용 중단", "설정", "R-T0-EXP-FILESYSTEM", ""),
    ("2019", "언어", "/std:c++20 이 준수 모드를 켬(16.11 부터)", "환경값", "", "c++20 이상이면 준수 모드를 켠 것으로 처리"),
    ("2019", "언어", "C++20: 집합체 규칙, char8_t, 비교 연산자 재작성 등", "없음", "", "레거시 코드에서 드물다. 컴파일로 확인"),
    ("2019", "옵션", "/Gm 등 옵션 사용 중단", "오류표", "D9035", "경고"),
    ("2022", "환경", "64비트 호스트 도구 기본, 구 플랫폼 지원 종료", "없음", "", "소스와 무관"),
    ("x64", "64비트", "포인터를 32비트 정수로 캐스팅", "규칙", "R-T3-PTR-TRUNC", "탐지만"),
    ("x64", "64비트", "SetWindowLong 계열과 GWL_ 상수", "규칙", "R-T3-WINDOWLONG", "sLLM"),
    ("x64", "64비트", "인라인 어셈블리", "규칙", "R-T3-INLINE-ASM", "탐지만"),
    ("x64", "64비트", "size_t 를 int 로 받는 변환 경고", "오류표", "C4267, C4244", "경고"),
    ("x64", "64비트", "printf 형식의 포인터·size_t 폭", "없음", "", "타입 정보가 필요하다"),
    ("문자셋", "문자셋", "멀티바이트에서 유니코드로 전환", "없음", "", "범위가 커서 규칙이 없다. 문자셋은 유지를 권한다"),
    ("인코딩", "인코딩", "CP949 소스를 다른 코드 페이지로 해석", "오류표", "C4819, C2001", "빌드 PC 의 시스템 로캘 또는 /source-charset"),
    ("제품", "DB", "임베디드 SQL 과 선행 컴파일러", "설정", "R-T0-DB-ESQL, R-T0-DB-ESQL-GENERATED", "선행 컴파일을 다시 한다"),
    ("제품", "DB", "Oracle OCI, DB 제조사 클라이언트 SDK, MySQL C API", "설정", "R-T0-DB-OCI, R-T0-DB-VENDOR-SDK, R-T0-DB-MYSQL", "판과 비트를 맞춘다"),
    ("제품", "DB", "ODBC, OLE DB, ADO 형식 라이브러리", "설정", "R-T0-DB-ODBC, R-T0-DB-OLEDB, R-T0-DB-ADO-IMPORT", "드라이버와 공급자의 비트"),
    ("제품", "DB", "없어졌거나 32비트 전용인 접근 기술(OO4O, MSDAORA, SQLNCLI, DB-Library, DAO)", "규칙",
     "R-T3-DB-OO4O, R-T3-DB-MSDAORA, R-T3-DB-SQLNCLI, R-T3-DB-DBLIB, R-T3-DB-DAO", "탐지만. 다른 기술로 바꾸는 것은 사람이 한다"),
    ("제품", "DB", "ODBC 길이 인자의 64비트 타입, MySQL 8 의 my_bool", "규칙", "R-T3-DB-ODBC-LEN, R-T3-DB-MYSQL-MYBOOL", "탐지만"),
    ("제품", "HMI", "ActiveX 컨트롤, OPC DA, DDE, 구 DirectX, Qt, 서드파티 UI 라이브러리, HMI/SCADA 개발 도구", "설정",
     "R-T0-HMI-ACTIVEX, R-T0-HMI-VB6-OCX, R-T0-HMI-OPC-DA, R-T0-HMI-DDE, R-T0-HMI-DIRECTX, R-T0-HMI-QT, R-T0-HMI-UILIB, R-T0-HMI-SCADA-SDK",
     "설치, 등록, 비트, 보안 설정"),
    ("제품", "HMI", "없어진 구성 요소(NetDDE, GLAUX, WinHelp)와 x64 에서 쓸 수 없는 VB6 컨트롤", "규칙",
     "R-T3-HMI-NETDDE, R-T3-HMI-GLAUX, R-T3-HMI-WINHELP, R-T3-HMI-VB6-OCX", "탐지만"),
]


def coverage_rows(rules):
    """커버리지 표를 줄 목록으로 만든다. 규칙 ID 가 실제 규칙에 없으면 표가 낡은 것이므로 오류로 알린다."""
    ids = {r["id"] for r in rules}
    rows = []
    for since, area, item, how, by, note in KNOWN_CHANGES:
        if how in ("규칙", "설정"):
            for rid in [x.strip() for x in by.split(",") if x.strip()]:
                if rid not in ids:
                    raise ValueError("커버리지 표의 규칙 ID 가 규칙 목록에 없습니다: %s" % rid)
        rows.append((since, area, item, how, by or "-", note or ""))
    return rows


def coverage_summary():
    """처리 방식별 건수."""
    n = OrderedDict((k, 0) for k in ("규칙", "설정", "프로젝트 점검", "환경값", "오류표", "없음"))
    for row in KNOWN_CHANGES:
        n[row[3]] = n.get(row[3], 0) + 1
    return n


# ============================================================================
# [M06 sLLM연결]  토큰 추정과 보정, HTTP 호출, 오류 분류
# 목적: sLLM 서버와의 통신을 한 곳에 모은다. 주소, 한도, 동시 수는 서버 설정에서 읽는다.
# 전제: OpenAI 호환 /chat/completions 규격. 다르면 llm_chat() 과 classify_llm_error() 만 고치면 된다.
# 토큰 한도를 다루는 방식(06_충족점검.md 6절)
#   1. 보내기 전: 글자 수로 추정한다(est_tokens). py 는 토크나이저를 직접 부르지 않는다.
#   2. 응답을 받으면: 서버가 알려 준 실제 입력 토큰 수로 추정식을 보정한다(learn_tokens).
#        실제 = 비율 x 추정 + 고정분.  비율은 토크나이저 차이, 고정분은 서버가 덧붙이는 프롬프트다.
#   3. 서버가 한도 초과로 거절하면: 같은 요청을 다시 보내지 않는다. 서버가 알려 준 한도와 토큰 수를
#        반영해 S6 가 더 작게 다시 계획한다(_replan).
#   4. 서버가 프롬프트를 덧붙이는 구성이면 설정의 server_prompt_reserve_tokens 에 그 상한을 적어 둔다.
#        그 안에서 프롬프트가 늘어나는 동안은 py 쪽에서 바꿀 것이 없다.
# ============================================================================
LOGL = Log("M06.sLLM연결")
_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_THINK_RE = re.compile(r"<think>.*?</think>", re.S)


def est_tokens(text):
    """토큰 수 추정(보정 전). 영문/기호는 2.8자당 1토큰, 한글 등은 1자당 1.2토큰으로 넉넉하게 잡는다."""
    n_ascii = len(text.encode("ascii", "ignore"))
    return int(n_ascii / 2.8 + (len(text) - n_ascii) * 1.2) + 8


def count_tokens(llm_cfg, text):
    """프롬프트 크기 판단에 쓰는 토큰 수. 추정치에 실행 중 배운 보정 비율(_ratio)을 곱한다.
    py 는 토크나이저를 직접 부르지 않는다(05_기능정의 4.2). 실제 값은 서버 응답으로만 배운다(learn_tokens)."""
    return int(est_tokens(text) * float(llm_cfg.get("_ratio", 1.0)))


def overhead_tokens(llm_cfg):
    """요청마다 py 가 보낸 본문 말고 더 드는 입력 토큰(서버가 덧붙이는 공통 프롬프트, 대화 틀).
    설정의 예약량(server_prompt_reserve_tokens)과 실행 중 배운 값(_overhead) 중 큰 쪽이다."""
    return max(int(llm_cfg.get("server_prompt_reserve_tokens", 0) or 0), int(llm_cfg.get("_overhead", 0) or 0))


def fits_limit(llm_cfg, need):
    """입력이 need 토큰(count_tokens 값)인 요청이 한도 안에 드는가. 여유 10%, 출력 상한, 서버 몫을 뺀다."""
    return int(need * 1.1) + int(llm_cfg["max_output_tokens"]) + overhead_tokens(llm_cfg) <= int(llm_cfg["max_total_tokens"])


def _refit_tokens(llm_cfg):
    """모아 둔 표본으로 (비율, 고정분)을 다시 구한다. 모형: 실제 입력 토큰 = 비율 x 추정 + 고정분.
    표본이 4개 이상이고 크기가 2배 넘게 벌어져 있으면 둘을 함께 구하고(최소제곱), 아니면 고정분을
    설정의 예약량으로 두고 비율만 구한다. 어느 쪽이든 모든 표본을 덮도록 올려 잡는다
    (작게 잡아 한도를 넘는 것보다 크게 잡아 조각이 조금 작아지는 쪽이 안전하다)."""
    hist = llm_cfg.get("_tok_hist") or []
    base = float(int(llm_cfg.get("server_prompt_reserve_tokens", 0) or 0))
    a, b = 1.0, base
    if hist:
        xs = [x for x, _y in hist]
        n, fit = len(hist), None
        if n >= 4 and max(xs) >= 2 * min(xs):
            mx, my = sum(xs) / n, sum(y for _x, y in hist) / n
            sxx = sum((x - mx) ** 2 for x in xs)
            a1 = min(3.0, max(0.5, sum((x - mx) * (y - my) for x, y in hist) / sxx))
            b1 = max(y - a1 * x for x, y in hist)
            if b1 >= 0:
                fit = (a1, b1)
        if fit is None:
            fit = (min(3.0, max(0.5, max((y - base) / x for x, y in hist))), base)
        a, b = fit
    for x, y in llm_cfg.get("_tok_floor") or []:   # 수치 없이 거절된 요청: "적어도 이만큼은 된다"는 하한
        if a * x + b < y:
            a = min(3.0, (y - b) / x)
    return a, max(b, base)


def learn_tokens(llm_cfg, raw_est, actual, floor=False):
    """서버가 알려 준 실제 입력 토큰 수(actual)로 추정식을 보정한다. raw_est 는 보정 전 추정치(est_tokens).
    floor=True 는 실제 값을 모르고 "적어도 actual 이상"이라는 것만 아는 경우다(수치 없는 한도 초과 거절).
    주 스레드에서만 부른다."""
    if not actual or raw_est < 50:
        return
    key = "_tok_floor" if floor else "_tok_hist"
    hist = llm_cfg.setdefault(key, [])
    hist.append((int(raw_est), int(actual)))
    del hist[:-40]
    old_a, old_b = float(llm_cfg.get("_ratio", 1.0)), int(llm_cfg.get("_overhead", 0) or 0)
    a, b = _refit_tokens(llm_cfg)
    llm_cfg["_ratio"], llm_cfg["_overhead"] = round(a, 4), int(b)
    if abs(a - old_a) >= 0.03 or abs(b - old_b) >= 100:
        LOGL.info("토큰 추정 보정: 비율 %.2f -> %.2f, 고정분 %d -> %d토큰 (표본 %d개%s)"
                  % (old_a, a, old_b, b, len(llm_cfg.get("_tok_hist") or []),
                     ", 수치 없는 거절 %d건 반영" % len(llm_cfg["_tok_floor"]) if llm_cfg.get("_tok_floor") else ""))


_LIMIT_MSG_RE = re.compile(r"context length|context size|context window|maximum model length|too many tokens|"
                      r"token limit|over_limit|reduce the length", re.I)
_LIMIT_NUM_RES = [re.compile(p, re.I) for p in (
    r"maximum context length is (\d+)", r"maximum (?:model|context) length of (\d+)", r'"limit"\s*:\s*(\d+)')]
_ASKED_IN_RES = [re.compile(p, re.I) for p in (
    r"\((\d+) in the messages", r"request has (\d+) input tokens", r"prompt \(length (\d+)\)",
    r'"input_tokens"\s*:\s*(\d+)')]


def classify_llm_error(status, body):
    """오류 응답을 분류한다. 돌려주는 값: (종류, 서버 한도 또는 None, 실제 입력 토큰 또는 None)
    종류: over_limit 토큰 한도 초과(줄여서 다시 계획) / busy 과부하(기다렸다 다시 보냄) /
          bad_request 요청 자체가 거절됨(다시 보내도 같으므로 수동 검토) / error 그 밖(다시 보냄)
    문구는 서버마다 다르다. 알아보지 못한 400 응답은 bad_request 가 되어 같은 요청을 반복하지 않는다.
    호출이 MCP 서버 경유로 바뀌면 오류 코드를 그대로 받도록 이 함수만 고치면 된다(05_기능정의 4.5)."""
    body = body or ""
    if status in (429, 503, 529):
        return "busy", None, None
    if status in (400, 413, 422):
        if _LIMIT_MSG_RE.search(body):
            lim = next((int(m.group(1)) for m in (r.search(body) for r in _LIMIT_NUM_RES) if m), None)
            a_in = next((int(m.group(1)) for m in (r.search(body) for r in _ASKED_IN_RES) if m), None)
            return "over_limit", lim, a_in
        return "bad_request", None, None
    if status in (401, 403):
        return "bad_request", None, None
    return "error", None, None


def _llm_headers(llm_cfg):
    headers = {"Content-Type": "application/json"}
    if llm_cfg.get("api_key"):
        headers["Authorization"] = "Bearer " + llm_cfg["api_key"]
    if llm_cfg.get("_caller"):                    # 호출자 표시(서버 기록용). 한글이 있을 수 있어 % 부호화한다
        headers["X-Vupdate-Caller"] = urllib.parse.quote(llm_cfg["_caller"], safe="")
    if llm_cfg.get("_run_id"):
        headers["X-Vupdate-Run"] = urllib.parse.quote(llm_cfg["_run_id"], safe="")
    return headers




















def llm_probe(llm_cfg):
    """서버에 모델 목록을 물어 토큰 한도를 받아 온다(vLLM 은 /models 응답에 max_model_len 을 준다).
    돌려주는 값: (한도 또는 None, 모델 이름 목록). 서버가 이 주소를 제공하지 않으면 (None, []).
    서버가 허용 동시 수(max_parallel), 예약량(reserve_tokens), 출력 상한(max_output_tokens)도 알려 주면
    llm_cfg["_server_info"] 에 담는다(S6 가 설정값보다 작은 쪽을 쓴다)."""
    llm_cfg["_server_info"] = {}
    try:
        req = urllib.request.Request(llm_cfg["endpoint"].rstrip("/") + "/models", headers=_llm_headers(llm_cfg))
        with _NO_PROXY_OPENER.open(req, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8"))
        items = [x for x in (data.get("data") or []) if isinstance(x, dict)]
        ids = [str(x.get("id")) for x in items if x.get("id")]
        mine = [x for x in items if x.get("id") == llm_cfg["model"]] or items
        lim = next((x["max_model_len"] for x in mine if isinstance(x.get("max_model_len"), int)), None)
        first = mine[0] if mine else {}
        llm_cfg["_server_info"] = {k: first[k] for k in ("max_parallel", "reserve_tokens", "max_output_tokens") if isinstance(first.get(k), int)}
        return lim, ids
    except Exception as e:
        LOGL.debug("서버 모델 목록 조회를 건너뜁니다: %s" % e)
        return None, []


def llm_chat(llm_cfg, system, user):
    """sLLM 한 번 호출. 돌려주는 값: (성공 여부, 응답 본문 또는 오류 설명, 소요 ms, 부가 정보)
    부가 정보(dict): in/out 서버가 알려 준 실제 토큰 수, finish 응답이 끝난 이유(length 면 출력 상한에서 잘림),
                     think 응답에 추론 블록(<think>)이 있었는지,
                     kind 오류 종류(classify_llm_error), limit 서버 한도, asked_in 실제 입력 토큰
    과부하(429, 503)는 여기서 기다렸다 다시 보낸다. 토큰 한도 초과는 다시 보내지 않고 호출자에게 알린다
    (같은 요청을 그대로 다시 보내면 결과가 달라지지 않는다. 줄이는 일은 S6 가 한다).
    이 함수는 병렬 스레드에서 불린다. llm_cfg 를 읽기만 하고 고치지 않는다."""
    url = llm_cfg["endpoint"].rstrip("/") + "/chat/completions"
    if llm_cfg.get("use_system_role", True):
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    else:
        messages = [{"role": "user", "content": system + "\n\n" + user}]
    payload = {"model": llm_cfg["model"], "messages": messages, "temperature": 0, "max_tokens": llm_cfg["max_output_tokens"]}
    payload.update(llm_cfg.get("extra_body") or {})          # 서버별 추가 옵션(추론 모드 끄기 등)
    body = json.dumps(payload).encode("utf-8")
    busy_max = max(0, int(llm_cfg.get("busy_retries", 5) or 0))
    t0 = time.time()

    def ms():
        return int((time.time() - t0) * 1000)

    for wait_no in range(busy_max + 1):
        try:
            req = urllib.request.Request(url, data=body, headers=_llm_headers(llm_cfg))
            with _NO_PROXY_OPENER.open(req, timeout=llm_cfg["timeout_sec"]) as r:
                data = json.loads(r.read().decode("utf-8"))
            choice = data["choices"][0]
            raw = choice["message"].get("content") or ""
            content = _THINK_RE.sub("", raw).strip()
            usage = data.get("usage") or {}
            info = {"in": usage.get("prompt_tokens"), "out": usage.get("completion_tokens"),
                    "finish": choice.get("finish_reason") or "", "kind": "", "think": bool(_THINK_RE.search(raw))}
            _trace_llm(user, True, ms(), info, wait_no, raw=raw, content=content)
            return True, content, ms(), info
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8", "replace")[:800]
            except Exception:
                pass
            kind, lim, a_in = classify_llm_error(e.code, detail)
            if kind == "busy" and wait_no < busy_max:
                ra = (e.headers.get("Retry-After") or "").strip() if e.headers else ""
                try:
                    wait = min(30.0, max(0.2, float(ra)))
                except ValueError:
                    wait = min(30.0, float(2 ** wait_no))
                LOGL.debug("서버 과부하(HTTP %s). %.1f초 뒤 다시 보냅니다(%d/%d)" % (e.code, wait, wait_no + 1, busy_max))
                time.sleep(wait)
                continue
            _trace_llm(user, False, ms(), {"kind": kind, "limit": lim, "asked_in": a_in}, wait_no, err="HTTP %s %s %s" % (e.code, e.reason, detail))
            return False, "HTTP %s %s %s" % (e.code, e.reason, detail[:300]), ms(), {
                "kind": kind, "limit": lim, "asked_in": a_in}
        except Exception as e:
            _trace_llm(user, False, ms(), {"kind": "error"}, wait_no, err="%s: %s" % (type(e).__name__, e))
            return False, "%s: %s" % (type(e).__name__, e), ms(), {"kind": "error"}
    _trace_llm(user, False, ms(), {"kind": "busy"}, busy_max, err="과부하 응답이 계속됨")
    return False, "과부하 응답이 계속됨", ms(), {"kind": "busy"}


def _trace_llm(user, ok, ms, info, waits, err="", raw="", content=""):
    """(0.14.2) C20: sLLM 호출 한 번. q 는 물음의 지문(작업 판정 줄 C22 의 q 와 같다)"""
    try:
        head = re.search(r"\[(요청 원문|수정 지침|새로 쓰인 이름|검토할 변경|후보)\]", user or "")
        LOGL.trace("C20", "q=%s 종류=%s 물음=%d자 성공=%s ms=%d 과부하대기=%d 입력토큰=%s 출력토큰=%s 끝=%s think=%s 오류종류=%s 답=%d자 %s" % (
            _qh(user), head.group(1) if head else "-", len(user or ""), ok, ms, waits, info.get("in") or info.get("asked_in"), info.get("out"),
            info.get("finish", ""), info.get("think", ""), info.get("kind", ""), len(content or ""),
            ("오류=" + _tv(err, 600)) if err else ("답앞=" + _tv((content or "")[:160], 200))))
        _TRACE.add("llm", {"ok": ok, "ms": ms, "finish": info.get("finish"), "kind": info.get("kind"), "think": info.get("think"),
                           "in": info.get("in"), "out": info.get("out"), "err": err[:300]})
    except Exception:
        pass


# ============================================================================
# [M07 컴파일]  Visual Studio 찾기, cl /Zs 호출
# 목적: 03_확인사항.md 의 4.1~4.4(컴파일러, SDK, MFC, 동작 확인)를 자동으로 점검하고,
#       가능하면 파일 단위 컴파일 검사(링크 없음)를 수행한다.
# 주의: 이 구획은 Windows 에서만 동작한다. v0.3.0 까지 Windows 실기에서 검증하지 못했다.
#       문제가 생기면 로그의 [M07.컴파일] 줄을 확인한다.
# ============================================================================
LOGB = Log("M07.컴파일")
_DIAG_RE = re.compile(r"^(.*?)\((\d+)(?:,\d+)?\)\s*:\s*(fatal error|error|warning)\s+([A-Z]+\d+)\s*:\s*(.*)$")


def _ver_key(name):
    """'10.0.19041.0' 같은 판 이름을 견줄 수 있는 값으로."""
    return tuple(int(x) if x.isdigit() else 0 for x in str(name).split("."))


def resolve_sdk(sdk_path):
    """직접 지정한 Windows SDK 폴더에서 헤더 폴더들을 찾는다(--sdk-path 또는 환경변수 VUPDATE_SDK_PATH).
    받는 모양(어느 것이든 된다)
      C:\\Program Files (x86)\\Windows Kits\\10                       키트 폴더. Include 아래의 가장 높은 판을 쓴다
      C:\\Program Files (x86)\\Windows Kits\\10\\Include              Include 폴더
      C:\\Program Files (x86)\\Windows Kits\\10\\Include\\10.0.19041.0  판 폴더(이 판을 쓴다)
      C:\\Program Files (x86)\\Windows Kits\\8.1                      판 폴더가 없는 키트(Include\\um, shared)
      C:\\Program Files (x86)\\Microsoft SDKs\\Windows\\v7.1A          구 SDK(Include\\windows.h)
    돌려주는 값: {"given", "version", "include_dirs", "math_h", "windows_h"}. 못 찾으면 include_dirs 가 비어 있다."""
    out = {"given": sdk_path or "", "version": "", "include_dirs": [], "math_h": "", "windows_h": ""}
    if not sdk_path:
        return out
    root = os.path.abspath(sdk_path.strip().strip('"'))
    has = lambda base: os.path.isdir(os.path.join(base, "um")) or os.path.isdir(os.path.join(base, "ucrt"))
    cands = []                                    # (판 이름, ucrt·um·shared 가 들어 있는 폴더)
    for base in (root, os.path.join(root, "Include")):
        if has(base):
            cands.append((os.path.basename(base) if base == root else "", base))
        for d in sorted(glob.glob(os.path.join(base, "*"))):
            if os.path.isdir(d) and has(d):
                cands.append((os.path.basename(d), d))
    if cands:
        cands.sort(key=lambda x: _ver_key(x[0]))
        out["version"], base = cands[-1]
        out["include_dirs"] = [p for p in (os.path.join(base, n) for n in ("ucrt", "shared", "um", "winrt", "cppwinrt")) if os.path.isdir(p)]
    else:
        for base in (os.path.join(root, "Include"), root):
            if os.path.isfile(os.path.join(base, "windows.h")) or os.path.isfile(os.path.join(base, "Windows.h")):
                out["include_dirs"] = [base]
                break
    for d in out["include_dirs"]:
        for key, names in (("math_h", ("math.h",)), ("windows_h", ("windows.h", "Windows.h"))):
            hit = next((os.path.join(d, n) for n in names if os.path.isfile(os.path.join(d, n))), "")
            out[key] = out[key] or hit
    return out


def find_tools(vs_path="", sdk_path=""):
    """컴파일러, Windows SDK, MFC 의 설치 여부를 파일 존재로 확인한다.
    vs_path: Visual Studio 설치 폴더(또는 그 안의 VsDevCmd.bat)를 직접 지정한 값. 자동 탐지가 틀릴 때 쓴다
             (--vs-path 또는 환경변수 VUPDATE_VS_PATH). 예: C:\\Program Files\\Microsoft Visual Studio\\2022\\Professional
    sdk_path: Windows SDK 폴더를 직접 지정한 값(--sdk-path 또는 환경변수 VUPDATE_SDK_PATH). 받는 모양은 resolve_sdk 를 본다.
             지정하면 그 SDK 의 헤더 폴더를 컴파일 검사의 INCLUDE 맨 앞에 넣는다(get_vs_env).
             SDK 를 설치하지 않고 폴더만 복사해 둔 PC, 여러 판 가운데 하나를 골라야 하는 PC 에서 쓴다."""
    info = {"platform": sys.platform, "cl_all": [], "cl_modern": "", "cl_2008": "", "sdk_math_h": "",
            "mfc_afxwin_h": "", "vs_root": "", "vsdevcmd": "", "cl_in_path": shutil.which("cl") or "",
            "vs_path_given": vs_path or "", "sdk_path_given": sdk_path or "", "sdk_include": [], "sdk_version": ""}
    if sdk_path:                                  # 경로 해석은 운영체제와 무관하다(시험과 preflight 표시를 위해 먼저 한다)
        sdk_info = resolve_sdk(sdk_path)
        if sdk_info["include_dirs"]:
            info["sdk_include"], info["sdk_version"] = sdk_info["include_dirs"], sdk_info["version"]
            info["sdk_math_h"] = sdk_info["math_h"] or sdk_info["windows_h"]
            LOGB.info("지정한 Windows SDK 경로를 씁니다: %s (판 %s, 헤더 폴더 %d개)"
                      % (sdk_path, sdk_info["version"] or "표기 없음", len(sdk_info["include_dirs"])))
        else:
            LOGB.warn("지정한 Windows SDK 경로에서 헤더 폴더(ucrt, um 또는 windows.h)를 찾지 못했습니다. 자동 탐지 결과를 씁니다: %s" % sdk_path)
    if not sys.platform.startswith("win"):
        LOGB.info("Windows 가 아니므로 컴파일러 점검을 건너뜁니다(%s)" % sys.platform)
        return info
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    pf86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    cl = []
    for root in (pf, pf86):
        cl += glob.glob(os.path.join(root, "Microsoft Visual Studio", "*", "*", "VC", "Tools", "MSVC", "*",
                                     "bin", "Host*", "*", "cl.exe"))
        cl += glob.glob(os.path.join(root, "Microsoft Visual Studio *", "VC", "bin", "cl.exe"))
    info["cl_all"] = sorted(cl)
    modern = [p for p in cl if os.sep + "Tools" + os.sep + "MSVC" + os.sep in p]
    if vs_path:
        root = os.path.abspath(vs_path)
        if os.path.isfile(root):                  # VsDevCmd.bat 을 가리킨 경우: <설치 폴더>\Common7\Tools\VsDevCmd.bat
            root = os.path.dirname(os.path.dirname(os.path.dirname(root)))
        own = glob.glob(os.path.join(root, "VC", "Tools", "MSVC", "*", "bin", "Host*", "*", "cl.exe"))
        if own:
            modern = own
            LOGB.info("지정한 Visual Studio 경로를 씁니다: %s" % root)
        else:
            LOGB.warn("지정한 Visual Studio 경로에서 컴파일러를 찾지 못했습니다. 자동 탐지 결과를 씁니다: %s" % root)
    modern.sort(key=lambda p: (("2022" in p), ("Hostx64" in p), p.lower().endswith(os.path.join("x86", "cl.exe"))))
    if modern:
        info["cl_modern"] = modern[-1]
        info["vs_root"] = modern[-1].split(os.sep + "VC" + os.sep + "Tools")[0]
        bat = os.path.join(info["vs_root"], "Common7", "Tools", "VsDevCmd.bat")
        info["vsdevcmd"] = bat if os.path.isfile(bat) else ""
        mfc = glob.glob(os.path.join(info["vs_root"], "VC", "Tools", "MSVC", "*", "atlmfc", "include", "afxwin.h"))
        info["mfc_afxwin_h"] = mfc[-1] if mfc else ""
    old = [p for p in cl if "Visual Studio 9.0" in p]
    info["cl_2008"] = old[0] if old else ""
    sdk = glob.glob(os.path.join(pf86, "Windows Kits", "10", "Include", "*", "ucrt", "math.h"))
    if not info["sdk_include"]:                   # 직접 지정한 SDK 가 없을 때만 자동 탐지 결과를 쓴다
        info["sdk_math_h"] = sorted(sdk, key=lambda p: _ver_key(os.path.basename(os.path.dirname(os.path.dirname(p)))))[-1] if sdk else ""
    LOGB.info("컴파일러: %s" % (info["cl_modern"] or "없음"))
    LOGB.info("VS2008 컴파일러: %s" % (info["cl_2008"] or "없음"))
    LOGB.info("Windows SDK(math.h): %s" % (info["sdk_math_h"] or "없음"))
    LOGB.info("MFC(afxwin.h): %s" % (info["mfc_afxwin_h"] or "없음"))
    return info


_VS_ENV = {}


def get_vs_env(tools, arch="x86"):
    """컴파일러를 부를 때 쓸 환경변수. 이미 개발자 창이면 현재 환경을, 아니면 VsDevCmd.bat 을 불러 얻는다."""
    if arch in _VS_ENV:
        return _VS_ENV[arch]
    env = None
    if tools.get("cl_in_path"):
        env = dict(os.environ)
        LOGB.info("현재 창에 컴파일러 경로가 잡혀 있어 그대로 씁니다")
    elif tools.get("vsdevcmd"):
        cmd = 'cmd.exe /s /c ""%s" -arch=%s -no_logo && set"' % (tools["vsdevcmd"], arch)
        try:
            out = subprocess.run(cmd, capture_output=True, timeout=120)
            text = out.stdout.decode("mbcs", "replace")
            env = {}
            for line in text.splitlines():
                if "=" in line and not line.startswith("="):
                    k, v = line.split("=", 1)
                    env[k] = v
            if "INCLUDE" not in {k.upper() for k in env}:
                LOGB.warn("VsDevCmd.bat 실행 결과에 INCLUDE 가 없습니다. 개발자 환경을 얻지 못했습니다")
                env = None
            else:
                LOGB.info("VsDevCmd.bat 으로 개발자 환경을 얻었습니다(%s)" % arch)
        except Exception as e:
            LOGB.warn("VsDevCmd.bat 실행 실패: %s" % e)
            env = None
    if env is not None and tools.get("sdk_include"):     # 직접 지정한 SDK 의 헤더가 먼저 잡히게 INCLUDE 맨 앞에 넣는다
        key = next((k for k in env if k.upper() == "INCLUDE"), "INCLUDE")
        env[key] = os.pathsep.join(list(tools["sdk_include"]) + ([env[key]] if env.get(key) else []))
        LOGB.info("INCLUDE 앞에 지정한 Windows SDK 의 헤더 폴더 %d개를 넣었습니다" % len(tools["sdk_include"]))
    _VS_ENV[arch] = env
    try:                                                       # (0.14.2) C02: 개발자 환경(실제 Windows 에서 경로 문제를 볼 때)
        if env is None:
            LOGB.trace("C02", "arch=%s 개발자환경=없음 cl_in_path=%s vsdevcmd=%s" % (arch, tools.get("cl_in_path"), tools.get("vsdevcmd")))
        else:
            g = lambda n: next((v for k, v in env.items() if k.upper() == n), "")
            LOGB.trace("C02", "arch=%s INCLUDE=%s LIB=%s PATH앞=%s VSCMD_VER=%s WindowsSDKVersion=%s" % (
                arch, _tv(g("INCLUDE"), 1500), _tv(g("LIB"), 600), _tv(g("PATH"), 800), g("VSCMD_VER"), g("WINDOWSSDKVERSION")))
    except Exception:
        pass
    return env


def run_cl_syntax(tools, src_abs, cwd, flags, timeout, arch="x86"):
    """cl /Zs 로 파일 하나를 검사한다. 돌려주는 값: (실행됐는지, 진단 목록, 원문 출력)
    arch: 대상 플랫폼(x86, x64). 환경값의 플랫폼이 x64 면 x64 용 개발자 환경으로 검사한다."""
    env = get_vs_env(tools, arch)
    if env is None:
        return False, [], "개발자 환경 없음"
    path_var = next((v for k, v in env.items() if k.upper() == "PATH"), "")
    cl = shutil.which("cl", path=path_var) or tools.get("cl_in_path") or tools.get("cl_modern") or "cl"
    cmd = [cl, "/nologo", "/Zs", "/EHsc", "/W3"] + flags + [src_abs]
    t0 = time.time()
    try:
        out = subprocess.run(cmd, capture_output=True, timeout=timeout, env=env, cwd=cwd)
    except Exception as e:
        LOGB.trace("C30", "cl 실행 실패 명령=%s cwd=%s 오류=%s: %s" % (_tv(subprocess.list2cmdline(cmd), 1500), cwd, type(e).__name__, e))
        return False, [], "%s: %s" % (type(e).__name__, e)
    enc = "mbcs" if sys.platform.startswith("win") else "utf-8"
    text = (out.stdout + out.stderr).decode(enc, "replace")
    LOGB.trace("C30", "cl 명령=%s cwd=%s 종료코드=%s 초=%.1f 출력=%d자 출력앞=%s" % (
        _tv(subprocess.list2cmdline(cmd), 1500), cwd, out.returncode, time.time() - t0, len(text), _tv(text[:400], 450)))
    diags = []
    for line in text.splitlines():
        m = _DIAG_RE.match(line.strip())
        if m:
            diags.append({"file": m.group(1), "line": int(m.group(2)), "kind": m.group(3),
                          "code": m.group(4), "msg": m.group(5)})
    return True, diags, text


_CFG_RE = re.compile(r"<Configuration\b(.*?)</Configuration>", re.S)
_ATTR_RE = re.compile(r'\b(\w+)\s*=\s*"([^"]*)"')
_FILE_RE = re.compile(r'<File\b[^>]*\bRelativePath\s*=\s*"([^"]*)"')


def parse_vcproj(text):
    """VS2008 .vcproj 에서 구성별 설정과 소스 목록을 뽑는다(정규식 기반)."""
    configs = []
    for m in _CFG_RE.finditer(text):
        block = m.group(1)
        head = block.split(">", 1)[0]
        attrs = dict(_ATTR_RE.findall(head))
        cfg = {"name": attrs.get("Name", ""), "charset": attrs.get("CharacterSet", ""),
               "use_mfc": attrs.get("UseOfMFC", ""), "includes": [], "defines": [], "runtime": "", "libs": [], "cl": {}}
        for tool in re.findall(r"<Tool\b([^>]*)>", block, re.S):
            ta = dict(_ATTR_RE.findall(tool))
            if ta.get("Name") == "VCCLCompilerTool":
                cfg["includes"] = [x.strip() for x in re.split(r"[;,]", ta.get("AdditionalIncludeDirectories", "")) if x.strip()]
                cfg["defines"] = [x.strip() for x in ta.get("PreprocessorDefinitions", "").split(";") if x.strip()]
                cfg["runtime"] = ta.get("RuntimeLibrary", "")
                cfg["cl"] = {k: ta[k] for k in ("WarnAsError", "TreatWChar_tAsBuiltInType", "ForceConformanceInForLoopScope",
                                                "Detect64BitPortabilityProblems") if k in ta}
                if re.search(r"(?<![\w/-])[/-]sdl(?![\w-])", ta.get("AdditionalOptions", "")):
                    cfg["cl"]["SDLCheck"] = "true"          # 추가 옵션에 /sdl 을 직접 적은 경우
            elif ta.get("Name") in ("VCLinkerTool", "VCLibrarianTool"):
                cfg["libs"] += [x for x in ta.get("AdditionalDependencies", "").split() if x]
        configs.append(cfg)
    files = [norm_rel(f).lstrip("./") for f in _FILE_RE.findall(text)]
    return {"configs": configs, "files": files}


_VCX_GROUP_RE = re.compile(r"<(PropertyGroup|ItemDefinitionGroup)\b([^>]*)>(.*?)</\1>", re.S)
_VCX_COND_RE = re.compile(r"==\s*'([^'|]+\|[^']+)'")
_VCX_ITEM_RE = re.compile(r"<(?:ClCompile|ClInclude)\s+Include=\"([^\"]+)\"")
_VCX_CODES = {"charset": {"unicode": "1", "multibyte": "2", "notset": "0"},
              "use_mfc": {"static": "1", "dynamic": "2", "false": "0"},
              "runtime": {"multithreaded": "0", "multithreadeddebug": "1", "multithreadeddll": "2", "multithreadeddebugdll": "3"}}


def _vcx_tag(block, name):
    m = re.search(r"<%s>(.*?)</%s>" % (name, name), block, re.S)
    if not m:
        return None
    return m.group(1).strip().replace("&quot;", '"').replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")


def parse_vcxproj(text):
    """VS2010 이후의 .vcxproj 에서 구성별 설정과 소스 목록을 뽑는다(정규식 기반). 돌려주는 모양은 parse_vcproj 와 같다.
    문자셋, MFC 사용, 런타임 라이브러리는 .vcproj 의 숫자 코드로 바꿔 담는다(뒤의 점검과 cl 옵션 구성이 같은 코드를 쓴다).
    한계: 프로젝트가 가져오는 .props 파일의 설정과 조건식이 복잡한 그룹은 읽지 않는다."""
    cfgs = OrderedDict()

    def cfg_of(name):
        if name not in cfgs:
            cfgs[name] = {"name": name, "charset": "", "use_mfc": "", "includes": [], "defines": [], "runtime": "",
                          "libs": [], "cl": {}, "toolset": "", "sdk": "", "std": "", "conformance": ""}
        return cfgs[name]

    for m in re.finditer(r"<ProjectConfiguration\s+Include=\"([^\"]+)\"", text):
        cfg_of(m.group(1))
    if not cfgs:
        cfg_of("")
    for kind, attrs, body in _VCX_GROUP_RE.findall(text):
        cm = _VCX_COND_RE.search(attrs)
        if "Condition" in attrs and not cm:
            continue                              # 구성 이름이 아닌 조건식은 해석하지 않는다
        targets = [cfg_of(cm.group(1))] if cm else list(cfgs.values())
        for c in targets:
            if kind == "PropertyGroup":
                for key, tag in (("charset", "CharacterSet"), ("use_mfc", "UseOfMfc")):
                    v = _vcx_tag(body, tag)
                    if v is not None:
                        c[key] = _VCX_CODES[key].get(v.lower(), "")
                for key, tag in (("toolset", "PlatformToolset"), ("sdk", "WindowsTargetPlatformVersion")):
                    v = _vcx_tag(body, tag)
                    if v:
                        c[key] = v
                continue
            cl = re.search(r"<ClCompile>(.*?)</ClCompile>", body, re.S)
            if cl:
                b = cl.group(1)
                v = _vcx_tag(b, "AdditionalIncludeDirectories")
                if v is not None:
                    c["includes"] = [x.strip() for x in v.split(";") if x.strip() and "%(" not in x]
                v = _vcx_tag(b, "PreprocessorDefinitions")
                if v is not None:
                    c["defines"] = [x.strip() for x in v.split(";") if x.strip() and "%(" not in x]
                v = _vcx_tag(b, "RuntimeLibrary")
                if v is not None:
                    c["runtime"] = _VCX_CODES["runtime"].get(v.lower(), "")
                for key, tag in (("WarnAsError", "TreatWarningAsError"), ("TreatWChar_tAsBuiltInType", "TreatWChar_tAsBuiltInType"),
                                 ("ForceConformanceInForLoopScope", "ForceConformanceInForLoopScope")):
                    v = _vcx_tag(b, tag)
                    if v is not None:
                        c["cl"][key] = v
                v = _vcx_tag(b, "SDLCheck")                 # SDL 검사(/sdl): C4996 등을 오류로 올린다
                if v is not None:
                    c["cl"]["SDLCheck"] = v
                if re.search(r"(?<![\w/-])[/-]sdl(?![\w-])", _vcx_tag(b, "AdditionalOptions") or ""):
                    c["cl"]["SDLCheck"] = "true"
                c["std"] = _vcx_tag(b, "LanguageStandard") or c["std"]
                c["conformance"] = _vcx_tag(b, "ConformanceMode") or c["conformance"]
            for tag in ("Link", "Lib"):
                lk = re.search(r"<%s>(.*?)</%s>" % (tag, tag), body, re.S)
                v = _vcx_tag(lk.group(1), "AdditionalDependencies") if lk else None
                if v:
                    c["libs"] += [x.strip() for x in v.split(";") if x.strip() and "%(" not in x]
    files = [norm_rel(f).lstrip("./") for f in _VCX_ITEM_RE.findall(text)]
    return {"configs": list(cfgs.values()), "files": files}


def pick_config(proj):
    """검사에 쓸 구성 하나를 고른다(Release|Win32 우선)."""
    cfgs = proj.get("configs") or []
    for want in ("Release|Win32", "Debug|Win32"):
        for c in cfgs:
            if c["name"] == want:
                return c
    return cfgs[0] if cfgs else None


def project_checks(projects):
    """프로젝트 파일(.vcproj)의 설정 가운데 버전 전환에서 문제가 되는 것을 찾는다(소스가 아니라 설정의 문제).
    돌려주는 값: [{"project", "configs", "item", "note"}]. 같은 항목은 구성 이름을 모아 한 줄로 낸다.
    out/project_settings.md 의 4절에 실린다. .vcxproj 도 같은 모양으로 읽어 점검한다(parse_vcxproj)."""
    found = OrderedDict()

    def add(pf, cfg_name, item, note):
        found.setdefault((pf, item), {"project": pf, "configs": [], "item": item, "note": note})["configs"].append(cfg_name)

    for pf, proj in sorted(projects.items()):
        for c in proj.get("configs") or []:
            cl, name = c.get("cl") or {}, c.get("name", "")
            val = lambda k: str(cl.get(k, "")).strip().lower()
            if str(c.get("toolset", "")).lower().endswith("_xp"):
                add(pf, name, "Windows XP 용 툴셋(%s)" % c["toolset"], "새 Visual Studio 에는 XP 용 툴셋이 없거나 따로 설치해야 한다. "
                    "대상 툴셋으로 바꾸면 XP 에서는 실행되지 않는다. WINVER, _WIN32_WINNT 값도 함께 올린다")
            if val("WarnAsError") in ("true", "1"):
                add(pf, name, "경고를 오류로 처리(/WX)", "새 컴파일러의 경고(C4996 등)가 전부 빌드 오류가 된다. 2절의 설정 항목을 "
                    "빠짐없이 적용하거나, 전환이 끝날 때까지 이 옵션을 끈다")
            if val("SDLCheck") in ("true", "1"):
                add(pf, name, "SDL 검사(/sdl)", "사용 중단 경고(C4996)가 빌드 오류가 된다. 2절의 전처리기 정의(_CRT_SECURE_NO_WARNINGS 등)를 "
                    "빠짐없이 적용하거나, 전환이 끝날 때까지 SDL 검사를 끈다")
            if val("TreatWChar_tAsBuiltInType") in ("false", "0"):
                add(pf, name, "wchar_t 를 내장 형식으로 보지 않음(/Zc:wchar_t-)", "새 MFC, ATL, 표준 라이브러리와 이름이 맞지 않아 "
                    "LNK2019 가 날 수 있다. 가능하면 기본값(예)으로 바꾸고, 함께 링크하는 .lib 도 같은 설정으로 다시 빌드한다")
            if val("ForceConformanceInForLoopScope") in ("false", "0"):
                add(pf, name, "for 문 변수의 범위를 표준과 다르게 둠(/Zc:forScope-)", "사용 중단된 옵션이다(경고 D9035). 옵션을 빼면 "
                    "for 문 밖에서 루프 변수를 쓰는 코드가 C2065 오류가 된다. 그 변수를 for 문 앞에서 선언하게 고친다")
            if val("Detect64BitPortabilityProblems") in ("true", "1"):
                add(pf, name, "64비트 이식성 검사(/Wp64)", "없어진 옵션이다. 변환 뒤 경고(D9002, D9035)만 나며 빌드에는 지장 없다")
            if c.get("runtime") in ("4", "5"):
                add(pf, name, "단일 스레드 CRT(/ML, /MLd)", "없어진 라이브러리다(LNK1104 LIBC.lib). /MT 또는 /MD 로 바꾼다")
            if c.get("use_mfc") in ("1", "2"):
                add(pf, name, "MFC 사용", "대상 Visual Studio 에 MFC 구성 요소가 설치돼 있어야 한다. 없으면 MSB8041 또는 "
                    "C1083(afxwin.h)")
                if c.get("charset") == "2":
                    add(pf, name, "MFC 를 멀티바이트 문자셋으로 사용", "MFC 의 멀티바이트(MBCS) 라이브러리가 있어야 한다. VS2013 은 "
                        "따로 내려받아 설치하고, 그 뒤의 판은 설치 관리자에서 구성 요소를 확인한다. 없으면 MSB8031 또는 LNK1104")
    return list(found.values())


def cl_flags_for(env, cfg, proj_dir, alt_dir=None, extra_dirs=()):
    """프로젝트 구성에서 cl 옵션을 만든다.
    alt_dir: 원본 패키지에서의 프로젝트 폴더. 상대 include 경로를 스냅샷 기준으로 넣은 뒤 원본 기준의 폴더도 더한다(0.10.3).
             스냅샷에는 패키지 폴더 밖의 헤더(..\\..\\Common\\Inc)와 복사하지 않은 파일이 없기 때문이다. 원본은 읽기만 한다.
    extra_dirs: 끝에 더할 폴더(원본에서의 소스 폴더. "../x.h" 꼴의 include 를 찾는다)."""
    flags = []
    if env["cpp_standard"]:
        flags.append("/std:" + env["cpp_standard"])
    if env["conformance"] == "on":
        flags.append("/permissive-")
    if cfg:
        for inc in cfg["includes"]:
            inc = re.sub(r"\$\((?:ProjectDir|SolutionDir|InputDir)\)", "", inc).strip('"')
            if "$(" in inc:
                continue
            flags.append("/I" + (inc if os.path.isabs(inc) else os.path.normpath(os.path.join(proj_dir, inc))))
            if alt_dir and not os.path.isabs(inc):
                alt = os.path.normpath(os.path.join(alt_dir, inc))
                if os.path.isdir(alt) and ("/I" + alt) not in flags:
                    flags.append("/I" + alt)
        for d in cfg["defines"]:
            if "$(" not in d:
                flags.append("/D" + d)
        charset = cfg["charset"] if env["charset"] == "keep" else {"mbcs": "2", "unicode": "1"}[env["charset"]]
        if charset == "1":
            flags += ["/DUNICODE", "/D_UNICODE"]
        elif charset == "2":
            flags.append("/D_MBCS")
        flags.append({"0": "/MT", "1": "/MTd", "2": "/MD", "3": "/MDd"}.get(cfg["runtime"], "/MT"))
        if cfg["use_mfc"] == "2":
            flags.append("/D_AFXDLL")
    for d in extra_dirs:
        if d and os.path.isdir(d) and ("/I" + d) not in flags:
            flags.append("/I" + d)
    return flags


# ============================================================================
# [실행 문맥]  단계 함수들이 공유하는 값 묶음
# ============================================================================
class Ctx:
    """실행 한 번의 문맥. 단계 함수는 이 객체와 저장소(ctx.store)만으로 자료를 주고받는다."""

    def __init__(self):
        self.package = self.pkg_name = self.run_dir = ""
        self.cfg, self.env, self.request = {}, {}, {"features": []}
        self.rules, self.rule_by_id = [], {}
        self.store = None
        self.tools, self.grade = {}, "가"
        self.dry_run = False
        self.opts = {}                            # 실행 옵션(collect_opts). 처리 범위, 단계 건너뛰기, 호출자 등
        self.rules_off = []                       # 이 환경값에서 꺼진 규칙: (ID, 제목, 이유)
        self.exceptions = {"rules_off": [], "skip": [], "brace_macros": {}}     # 예외 파일(load_exceptions)
        self._docs = OrderedDict()
        self._aux = {}                            # 파일별 참고 재료(plan_tasks 가 만든다)
        self._gdecl = self._classes = None        # 파일 범위 선언 색인, 구조체 본문 색인(처음 필요할 때 만든다)
        self._names = None                        # 아는 이름(코드 + 규칙 지침. 새 이름 검사에 쓴다. 처음 필요할 때 만든다)
        self._code_names = None                   # 코드에 실제로 나오는 이름(요청문 분석에 쓴다)
        self._calls = None                        # 호출 꼴로 쓰인 이름의 색인(요청문 분석에서 낱말로 이름을 고를 때 쓴다)
        self._ask_calls = []                      # 요청문 분석용 호출의 기록(태그, 성공, 걸린 시간, 호출인지 캐시인지)
        self._ask_trace = {}                      # 요청문별 의미 분석의 기록(알려 준 이름, 답 원문, 해석하면서 바꾼 것)
        self._ask_checks = {}                     # 의도별 후보 확인의 기록(남긴 이름)
        self._scrt_vals = {}                      # 배열 크기 식에 나온 이름의 값(보안 CRT 의 기계적 변환에 쓴다. 못 찾은 이름은 None)
        self._scrt_files = None                   # 위의 값을 찾을 소스 목록(처음 필요할 때 만든다)
        self._scrt_raw = None                     # 바이트 단위 함수의 정규식(내장 목록 + 설정의 scrt_raw_calls)
        self._snips = {}                          # 심볼 정의 조각의 기억
        self._sx_const = self._sx_st = self._sx_res = None   # 구조 분석: 정수 상수, 구조체 표, 함수별 분석 결과(처음 필요할 때 만든다)
        self.llm_calls = 0                        # 이번 실행에서 실제로 보낸 sLLM 호출 수(--max-calls 예산에 쓴다)

    def p(self, *parts):
        return os.path.join(self.run_dir, *parts)

    def snap(self, rel):
        return os.path.join(self.run_dir, "snapshot", *rel.split("/"))


def get_doc(ctx, rel):
    """스냅샷의 파일을 읽어 분석한 Doc. 최근 것 몇 개만 메모리에 둔다."""
    c = ctx._docs
    if rel in c:
        c.move_to_end(rel)
        return c[rel]
    d = make_doc(rel, read_bytes(ctx.snap(rel)))
    c[rel] = d
    if len(c) > 24:
        c.popitem(last=False)
    return d


# ============================================================================
# [S0 준비]  환경 점검과 원본 스냅샷
# 목적: (1) 이 PC에서 컴파일 검사가 가능한지 판정한다(환경 등급 가/나).
#       (2) 원본을 스냅샷으로 복사한다. 이후 단계는 스냅샷만 읽고 원본은 건드리지 않는다.
# 산출: snapshot/, files 테이블, meta(tools, grade)
# ============================================================================
LOG0 = Log("S0.준비")
_SKIP_DIRS = {".git", ".svn", ".hg", ".vs"}


def smoke_test_compiler(ctx):
    """03_확인사항 4.4: math.h 를 쓰는 두 줄짜리 소스를 실제로 검사해 본다."""
    t = ctx.tools
    if not (t.get("cl_modern") or t.get("cl_in_path")):
        return False, "컴파일러 없음"
    tmp = ctx.p("logs", "smoke_test.cpp")
    write_text(tmp, "#include <math.h>\nint main() { return (int)sqrt(4.0); }\n", encoding="ascii")
    ran, diags, raw = run_cl_syntax(t, tmp, ctx.p("logs"), [], 120)
    write_text(ctx.p("logs", "smoke_test.log"), raw)
    if not ran:
        return False, "컴파일러 실행 실패: %s" % raw[:200]
    errs = [d for d in diags if d["kind"] != "warning"]
    if errs:
        return False, "오류 %d건(예: %s %s)" % (len(errs), errs[0]["code"], errs[0]["msg"][:120])
    if "math.h" in raw and "C1083" in raw:
        return False, "math.h 를 찾지 못함(Windows SDK 확인)"
    return True, "정상"


def decide_grade(tools):
    """환경 등급. 가: 컴파일 검사 불가 / 나: 파일 단위 컴파일 검사 가능."""
    if tools.get("smoke_ok"):
        return "나"
    return "가"


# ----------------------------------------------------------------------------
# 백업으로 보이는 폴더와 파일 (0.10.1. 26_추가_0.10.1.md)
# 목적: 패키지 안에 남아 있는 백업(복사해 둔 폴더, 이름에 bak·old·날짜를 붙인 파일)을 처리 대상에서 뺀다.
#       백업까지 읽으면 같은 구조체와 함수가 두 번 정의된 것으로 보여 분석이 막히고, 쓰지 않는 코드에 탐지와 호출이 든다.
# 판정: 이름만 본다(backup_reason). 확실한 표시(bak, backup, 백업, 복사본, 'Copy of', ' - Copy', 이중 확장자, old 폴더)는 그것만으로,
#       약한 표시(_old, _org, _copy, 날짜, (2), ...Old)는 그 표시를 뗀 이름이 같은 폴더에 있을 때만 백업으로 본다.
# 되살림: 이름은 백업 같아도 쓰이고 있으면 빼지 않는다(s0_prepare).
#       (1) 백업이 아닌 프로젝트 파일(.sln, .vcxproj, .vcproj, .dsp)이 그 파일을 참조한다
#       (2) 백업이 아닌 소스가 그 헤더를 include 하고, 같은 이름의 헤더가 백업 밖에는 없다
# 끄기: --backups keep.  산출: files(kind='backup', status='백업제외'), meta(backup_stat), out/backup_excluded.md
# 한계: 이름으로만 본다. 이름에 표시가 없는 백업(예: Src2)은 못 찾는다. 그런 것은 --exclude 로 뺀다.
# ----------------------------------------------------------------------------
_BK_TOKEN_RX = re.compile(r"^(?:bak\d*|bkup\d*|backup\d*|backups)$")
_BK_KO = ("백업", "복사본", "구버전")
_BK_COPY_RX = re.compile(r"^(?:copy of .+|.+ - copy(?: \(\d+\))?|복사본 - .+)$")
_BK_EXT = (".bak", ".old", ".orig", ".org", ".backup", ".bk")
_BK_WEAK = (
    (re.compile(r"^(?P<base>.+?)[_\-. ](?P<mark>(?:backup|back|old|org|orig|original|copy|cpy|prev|previous|save|sav)\d*)$", re.I), "word"),
    (re.compile(r"^(?P<base>.+?)[_\-. ]?(?P<mark>(?:19|20)\d{2}[-_.]?\d{2}[-_.]?\d{2}(?:[_\-. ]?\d{4,6})?)$"), "date8"),
    (re.compile(r"^(?P<base>.+?)[_\-](?P<mark>\d{6})$"), "date6"),
    (re.compile(r"^(?P<base>.+?) ?(?P<mark>\(\d+\))$"), "word"),
    (re.compile(r"^(?P<base>.+?[a-z0-9])(?P<mark>(?:Backup|Bak|Old|Org|Orig)\d*)$"), "word"),
)
_BK_HEADER_EXT = (".h", ".hh", ".hpp", ".hxx", ".inl")
_BK_REF_RX = re.compile(r'(?:Include|RelativePath)\s*=\s*"([^"\r\n]+)"|^[ \t]*SOURCE=[ \t]*"?([^"\r\n]+?)"?[ \t]*$'
                        r'|"([^"\r\n]+\.(?:vcxproj|vcproj|dsp))"', re.M)
_BK_INC_RX = re.compile(rb'^[ \t]*#[ \t]*include[ \t]*[<"]([^>"\r\n]+)[>"]', re.M)


def _bk_date_ok(digits):
    """숫자 6자리(YYMMDD)나 8자리 이상(YYYYMMDD...)이 날짜로 읽히는가"""
    d = re.sub(r"\D", "", digits)
    mm, dd = (d[2:4], d[4:6]) if len(d) == 6 else (d[4:6], d[6:8])
    return mm.isdigit() and dd.isdigit() and 1 <= int(mm) <= 12 and 1 <= int(dd) <= 31


def backup_reason(name, is_dir, siblings):
    """이름이 백업으로 보이면 그 까닭을, 아니면 빈 글을 돌려준다. siblings 는 같은 폴더에 있는 같은 종류(폴더끼리, 파일끼리)의 이름들(소문자)이다.
    확실한 표시는 이름만으로 판정하고, 약한 표시는 그 표시를 뗀 이름이 같은 폴더에 있을 때만 백업으로 본다
    (Report_2023.cpp 나 Threshold.cpp 같은 보통 이름을 빼지 않기 위한 것이다)."""
    stem, ext = (name, "") if is_dir else os.path.splitext(name)
    low = stem.lower()
    if not is_dir and (ext.lower() in _BK_EXT or name.endswith("~")):
        return "확장자가 %s" % (ext.lower() or "~")
    if is_dir and low.lstrip("_.~#") == "old":
        return "폴더 이름이 old"
    tokens = [t for t in re.split(r"[\s_\-.()\[\]]+", low) if t]
    for t in tokens:
        if _BK_TOKEN_RX.match(t) and (is_dir or len(tokens) >= 2):      # 파일 이름 전체가 Backup 인 것(Backup.cpp)은 기능 이름일 수 있어 빼지 않는다
            return "이름에 %s" % t
    for w in _BK_KO:
        if w in stem:
            return "이름에 %s" % w
    if _BK_COPY_RX.match(low):
        return "복사본의 이름 꼴"
    if not is_dir and low.endswith(_BK_EXT):
        return "이중 확장자(%s%s)" % (os.path.splitext(stem)[1].lower(), ext.lower())
    for rx, kind in _BK_WEAK:
        m = rx.match(stem)
        if not m:
            continue
        if kind in ("date8", "date6") and not _bk_date_ok(m.group("mark")):
            continue
        base = m.group("base").rstrip("_-. ")
        if base and (base + ext).lower() in siblings and (base + ext).lower() != name.lower():
            return "같은 폴더에 %s 이(가) 있고 이름 끝에 %s" % (base + ext, m.group("mark"))
    return ""


def _bk_project_refs(rel, data):
    """프로젝트 파일(또는 솔루션)이 참조하는 파일의 경로들(패키지 기준, 소문자). 매크로($(..))가 든 경로와 패키지 밖은 뺀다."""
    out = set()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp949", "replace")
    base = os.path.dirname(rel)
    for m in _BK_REF_RX.finditer(text):
        ref = (m.group(1) or m.group(2) or m.group(3) or "").strip()
        if not ref or "$(" in ref or "%(" in ref or "*" in ref:
            continue
        p = norm_rel(os.path.normpath(os.path.join(base, ref.replace("\\", "/"))))
        if not p.startswith(".."):
            out.add(p.lower())
    return out


def _bk_write_report(ctx, stat):
    """백업으로 보여 뺀 것의 목록을 out/backup_excluded.md 에 쓴다."""
    L = ["# 백업으로 보여 처리하지 않은 폴더와 파일", "",
         "- 이름만 보고 판정했다. 확실한 표시(bak, backup, 백업, 복사본, 'Copy of', 이중 확장자, old 폴더)는 그것만으로, 약한 표시(_old, _org, 날짜, (2) 등)는 "
         "그 표시를 뗀 이름이 같은 폴더에 있을 때만 백업으로 봤다.",
         "- 여기 있는 파일은 읽지 않았다(탐지, 수정, 구조 분석, 이름 색인 모두). 스냅샷에도 복사하지 않았다.",
         "- 잘못 뺀 것이 있으면 `--backups keep` 으로 전부 처리하고, 진짜 백업은 `--exclude` 로 뺀다.", "",
         "파일 %d개(소스 %d개)를 뺐다." % (stat["files"], stat["source"]), ""]
    if stat["dirs"]:
        L += ["## 폴더", ""] + _table(["폴더", "파일 수", "까닭"], [(d, n, w) for d, w, n in stat["dirs"]]) + [""]
    if stat["single"]:
        L += ["## 파일(위의 폴더 밖)", ""] + _table(["파일", "까닭"], stat["single"][:3000])
        if len(stat["single"]) > 3000:
            L.append("- 그 밖 %d개는 manifest.csv 에 있다" % (len(stat["single"]) - 3000))
        L.append("")
    if stat["kept"]:
        L += ["## 이름은 백업 같지만 쓰이고 있어 처리한 파일", ""] + _table(["파일", "백업으로 보인 까닭", "처리한 까닭"], stat["kept"][:1000]) + [""]
    os.makedirs(ctx.p("out"), exist_ok=True)
    write_text(ctx.p("out", "backup_excluded.md"), "\n".join(L) + "\n")


def s0_prepare(ctx):
    st = ctx.store
    LOG0.info("환경 점검 시작")
    ctx.tools = find_tools(ctx.opts.get("vs_path", ""), ctx.opts.get("sdk_path", ""))
    ok, detail = smoke_test_compiler(ctx)
    ctx.tools["smoke_ok"], ctx.tools["smoke_detail"] = ok, detail
    LOG0.info("컴파일러 동작 확인: %s" % detail)
    ctx.grade = decide_grade(ctx.tools)
    st.set_meta("tools", ctx.tools)
    st.set_meta("grade", ctx.grade)
    LOG0.info("환경 등급: %s (%s)" % (ctx.grade, "파일 단위 컴파일 검사 가능" if ctx.grade == "나"
                                  else "컴파일 검사 불가. 텍스트/구문 수준으로 진행"))

    LOG0.info("원본 스냅샷 생성: %s" % ctx.package)
    st.x("DELETE FROM files")
    run_abs, pkg_abs = os.path.abspath(ctx.run_dir), os.path.abspath(ctx.package)
    skip_bk = (ctx.opts.get("backups") or "skip") != "keep"
    counts = {"copy": 0, "skip": 0}
    rows, entries, dir_bk = [], [], {"": None}
    # 1) 파일 목록을 만들며 이름으로 백업 후보를 가린다. 백업 폴더 아래의 것은 모두 후보다
    for root, dirs, names in os.walk(ctx.package):
        dirs[:] = sorted(d for d in dirs if d not in _SKIP_DIRS
                         and not os.path.abspath(os.path.join(root, d)) == run_abs)
        rel_dir = "" if os.path.abspath(root) == pkg_abs else norm_rel(os.path.relpath(root, ctx.package))
        mine = dir_bk.get(rel_dir)
        low_dirs, low_names = {d.lower() for d in dirs}, {n.lower() for n in names}
        for d in dirs:
            child = (rel_dir + "/" + d) if rel_dir else d
            why = "" if mine else backup_reason(d, True, low_dirs)
            dir_bk[child] = mine or ((child, why) if why else None)
        for name in sorted(names):
            src = os.path.join(root, name)
            rel = norm_rel(os.path.relpath(src, ctx.package))
            why = "" if mine else backup_reason(name, False, low_names)
            entries.append((src, rel, classify(rel), mine or (("", why) if why else None)))

    def take(src, rel, kind):
        """파일 하나를 목록에 넣는다. 소스, 프로젝트, 글 파일은 스냅샷에 복사한다. 돌려주는 값: 읽은 바이트(복사하지 않았으면 None)"""
        try:
            size = os.path.getsize(src)
            if kind in ("source", "project", "text"):
                data = read_bytes(src)
                write_bytes(ctx.snap(rel), data)
                rows.append((rel, size, sha256_bytes(data), kind, "대기", ""))
                counts["copy"] += 1
                return data
            rows.append((rel, size, "", kind, "제외", "수정 대상이 아닌 종류(%s)" % kind))
            counts["skip"] += 1
        except OSError as e:
            LOG0.warn("파일을 읽지 못해 제외합니다: %s (%s)" % (rel, e))
            rows.append((rel, 0, "", kind, "제외", "읽기 실패: %s" % e))
        return None

    # 2) 후보가 아닌 파일을 복사하면서, 프로젝트 파일이 참조하는 경로와 소스가 include 하는 헤더 이름을 모은다
    proj_refs, inc_names, live_names, cands = set(), set(), set(), []
    for src, rel, kind, bk in entries:
        if bk is not None:
            cands.append((src, rel, kind, bk))
            continue
        data = take(src, rel, kind)
        live_names.add(os.path.basename(rel).lower())
        if data is not None and kind == "project":
            proj_refs |= _bk_project_refs(rel, data)
        elif data is not None and kind == "source":
            inc_names.update(os.path.basename(x.decode("latin-1").replace("\\", "/")).lower() for x in _BK_INC_RX.findall(data))
    # 3) 후보 가운데 쓰이고 있는 것은 되살리고, 나머지는 백업으로 뺀다(읽지도 복사하지도 않는다)
    stat = {"mode": "skip" if skip_bk else "keep", "files": 0, "source": 0, "dirs": [], "single": [], "kept": [], "seen": len(cands),
            "seen_source": sum(1 for c in cands if c[2] == "source")}
    per_dir = OrderedDict()
    kept_idx, inc_more, grew = set(), set(), bool(skip_bk)
    while grew:                                               # (0.10.3) 되살린 헤더가 include 하는 헤더도 되살린다(더 되살릴 것이 없을 때까지)
        grew = False
        for idx, (src, rel, kind, (top, why)) in enumerate(cands):
            if idx in kept_idx:
                continue
            low, base, keep_why = rel.lower(), os.path.basename(rel).lower(), ""
            if low in proj_refs:
                keep_why = "백업이 아닌 프로젝트 파일이 참조함"
            elif low.endswith(_BK_HEADER_EXT) and base in inc_names and base not in live_names:
                keep_why = "백업이 아닌 소스가 include 하고, 같은 이름의 헤더가 백업 밖에 없음"
            elif low.endswith(_BK_HEADER_EXT) and base in inc_more and base not in live_names:
                keep_why = "되살린 헤더가 include 하고, 같은 이름의 헤더가 백업 밖에 없음"
            if not keep_why:
                continue
            kept_idx.add(idx)
            data = take(src, rel, kind)
            stat["kept"].append((rel, (("폴더 %s: " % top) if top else "") + why, keep_why))
            if data is not None and kind == "source":
                new = {os.path.basename(x.decode("latin-1").replace("\\", "/")).lower() for x in _BK_INC_RX.findall(data)} - inc_names - inc_more
                if new:
                    inc_more |= new
                    grew = True
    for idx, (src, rel, kind, (top, why)) in enumerate(cands):
        if idx in kept_idx:
            continue
        if not skip_bk:
            take(src, rel, kind)
            continue
        try:
            size = os.path.getsize(src)
        except OSError:
            size = 0
        rows.append((rel, size, "", "backup", "백업제외", "백업으로 보여 처리하지 않음(%s%s)" % (("폴더 %s: " % top) if top else "", why)))
        stat["files"] += 1
        stat["source"] += 1 if kind == "source" else 0
        if top:
            per_dir.setdefault(top, [why, 0])[1] += 1
        else:
            stat["single"].append((rel, why))
    stat["dirs"] = [(d, w, n) for d, (w, n) in per_dir.items()]
    st.many("INSERT INTO files(path,size,sha256,kind,status,note) VALUES(?,?,?,?,?,?)", rows)
    st.set_meta("backup_stat", stat)
    st.commit()
    if not rows:
        raise UserInputError("패키지 폴더에 파일이 없습니다: %s" % ctx.package)
    LOG0.info("스냅샷 완료: 복사 %d개, 복사 제외(바이너리 등) %d개" % (counts["copy"], counts["skip"]))
    root_why = backup_reason(os.path.basename(pkg_abs), True, set())
    if root_why:
        LOG0.warn("패키지 폴더의 이름이 백업으로 보입니다(%s). 지정한 폴더이므로 그대로 처리합니다" % root_why)
    if not skip_bk:
        if stat["seen"]:
            LOG0.info("백업으로 보이는 파일 %d개(소스 %d개)가 있습니다. --backups keep 이어서 그대로 처리합니다" % (stat["seen"], stat["seen_source"]))
    elif stat["files"] or stat["kept"]:
        _bk_write_report(ctx, stat)
        LOG0.warn("백업으로 보이는 파일 %d개(소스 %d개, 폴더 %d곳 포함)를 처리 대상에서 뺐습니다. 목록과 까닭: %s (빼지 않으려면 --backups keep)"
                  % (stat["files"], stat["source"], len(stat["dirs"]), ctx.p("out", "backup_excluded.md")))
        for d, w, n in stat["dirs"][:8]:
            LOG0.info("  백업 폴더: %s (%s, 파일 %d개)" % (d, w, n))
        if stat["kept"]:
            LOG0.info("이름은 백업 같지만 쓰이고 있어 처리하는 파일 %d개(예: %s)" % (len(stat["kept"]), stat["kept"][0][0]))
        if stat["source"] and not any(r[3] == "source" for r in rows):
            LOG0.warn("소스가 모두 백업으로 판정됐습니다. 판정이 틀렸으면 --backups keep 으로 다시 실행합니다")


# ============================================================================
# [S1 인벤토리]  파일 조사
# 목적: 파일마다 인코딩, 줄끝, 함수 경계, 큰 초기화 목록, include 를 파악한다.
#       프로젝트 파일에서 설정을 뽑고, 환경 점검 보고서(preflight.md)를 쓴다.
# 산출: files(갱신), functions, big_inits, includes, meta(projects), out/preflight.md
# ============================================================================
LOG1 = Log("S1.인벤토리")
_INC_RE = re.compile(r'^[ \t]*#[ \t]*include[ \t]*([<"])([^>"\r\n]*)[>"]', re.M)

_KNOWN_SYS = set("""assert.h ctype.h errno.h float.h limits.h locale.h math.h setjmp.h signal.h stdarg.h
stddef.h stdio.h stdlib.h string.h time.h wchar.h wctype.h stdint.h inttypes.h memory.h malloc.h io.h
direct.h process.h conio.h fcntl.h share.h tchar.h mbstring.h crtdbg.h search.h sys/types.h sys/stat.h
sys/timeb.h windows.h windowsx.h winsock.h winsock2.h ws2tcpip.h winbase.h winuser.h wingdi.h winnt.h
windef.h winerror.h commctrl.h commdlg.h shellapi.h shlobj.h shlwapi.h ole2.h oleauto.h objbase.h
unknwn.h comdef.h mmsystem.h winreg.h winsvc.h tlhelp32.h psapi.h iphlpapi.h wininet.h richedit.h
sql.h sqlext.h sqltypes.h odbcinst.h rpc.h rpcndr.h dbghelp.h imm.h htmlhelp.h gdiplus.h""".split())


def classify_headers(ctx):
    """include 된 헤더를 출처별로 나눈다(03_확인사항 4.7). 외부 의존성 후보를 찾는 것이 목적이다."""
    st = ctx.store
    tree = {os.path.basename(r["path"]).lower() for r in st.q("SELECT path FROM files")}
    sysset = None
    t = ctx.tools
    if t.get("sdk_math_h") and t.get("vs_root"):
        sysset = set()
        inc_root = os.path.dirname(os.path.dirname(t["sdk_math_h"]))        # ...\Include\<버전>
        dirs = list(t.get("sdk_include") or []) or [os.path.join(inc_root, d) for d in ("ucrt", "um", "shared")]
        dirs += glob.glob(os.path.join(t["vs_root"], "VC", "Tools", "MSVC", "*", "include"))
        dirs += glob.glob(os.path.join(t["vs_root"], "VC", "Tools", "MSVC", "*", "atlmfc", "include"))
        for d in dirs:
            try:
                sysset.update(n.lower() for n in os.listdir(d))
            except OSError:
                pass
    out = {"내부": set(), "표준/Windows": set(), "MFC": set(), "ATL": set(), "외부 후보": set()}
    for r in st.q("SELECT DISTINCT header FROM includes"):
        h = norm_rel(r["header"]).strip()
        base = os.path.basename(h).lower()
        if base in tree:
            out["내부"].add(h)
        elif base.startswith("afx"):
            out["MFC"].add(h)
        elif base.startswith("atl"):
            out["ATL"].add(h)
        elif sysset is not None:
            out["표준/Windows" if (base in sysset or "." not in base) else "외부 후보"].add(h)
        elif "." not in base or h.lower() in _KNOWN_SYS or base in _KNOWN_SYS:
            out["표준/Windows"].add(h)
        else:
            out["외부 후보"].add(h)
    return {k: sorted(v) for k, v in out.items()}


def write_preflight_report(ctx, path):
    """환경 점검 보고서. 03_확인사항.md 의 4절(확인 절차)과 5.3(대체 수단)을 자동으로 채운 것이다."""
    st, t = ctx.store, ctx.tools
    hdr = classify_headers(ctx)
    st.set_meta("headers", hdr)
    projects = st.get_meta("projects", {})
    proj_files = [r["path"] for r in st.q("SELECT path FROM files WHERE kind='project' ORDER BY path")]
    uses_mfc = bool(hdr["MFC"])

    def yn(v):
        return "있음" if v else "없음"

    L = ["# 환경 점검 결과", "", "- 패키지: `%s`" % ctx.package, "- 점검 시각: %s" % time.strftime("%Y-%m-%d %H:%M:%S"),
         "- **환경 등급: %s** (%s)" % (ctx.grade, "파일 단위 컴파일 검사 가능" if ctx.grade == "나"
                                  else "컴파일 검사 불가. 텍스트/구문 수준 검증까지"), "",
         "## 1. 도구 (03_확인사항 4.1~4.4)", "", "| 항목 | 결과 | 경로/상세 |", "|---|---|---|",
         "| 4.1 VS 컴파일러(2015 이후) | %s | %s |" % (yn(t.get("cl_modern") or t.get("cl_in_path")), md_escape(t.get("cl_modern") or t.get("cl_in_path") or "-")),
         "| 4.1 VS2008 컴파일러 | %s | %s |" % (yn(t.get("cl_2008")), md_escape(t.get("cl_2008") or "-")),
         "| 4.2 Windows SDK(math.h) | %s | %s |" % (yn(t.get("sdk_math_h")), md_escape((t.get("sdk_math_h") or "-") + (
             " (직접 지정: %s, 판 %s, 헤더 폴더 %d개)" % (t.get("sdk_path_given"), t.get("sdk_version") or "표기 없음", len(t.get("sdk_include") or []))
             if t.get("sdk_include") else (" (직접 지정한 경로 %s 에서 찾지 못해 자동 탐지)" % t["sdk_path_given"] if t.get("sdk_path_given") else "")))),
         "| 4.3 MFC(afxwin.h) | %s | %s |" % (yn(t.get("mfc_afxwin_h")), md_escape(t.get("mfc_afxwin_h") or "-")),
         "| 4.4 컴파일러 동작 확인 | %s | %s |" % ("정상" if t.get("smoke_ok") else "실패", md_escape(t.get("smoke_detail", "-"))),
         "", "## 2. 프로젝트 파일 (4.5, 4.6)", ""]
    if not proj_files:
        L.append("프로젝트 파일이 없다. 제공처에 .sln 과 .vcproj 를 요청해야 한다.")
    else:
        L += ["| 파일 | 구성 | 문자셋 | 런타임 | MFC | 추가 include | 링크 .lib |", "|---|---|---|---|---|---|---|"]
        cs = {"0": "미설정", "1": "Unicode", "2": "MBCS"}
        rt = {"0": "/MT(정적)", "1": "/MTd(정적)", "2": "/MD(DLL)", "3": "/MDd(DLL)"}
        mf = {"0": "미사용", "1": "정적", "2": "공유 DLL"}
        for pf in proj_files:
            cfg = pick_config(projects.get(pf, {})) if pf in projects else None
            if cfg:
                L.append("| `%s` | %s | %s | %s | %s | %s | %s |" % (
                    pf, md_escape(cfg["name"]), cs.get(cfg["charset"], cfg["charset"] or "-"),
                    rt.get(cfg["runtime"], cfg["runtime"] or "-"), mf.get(cfg["use_mfc"], cfg["use_mfc"] or "-"),
                    md_escape("; ".join(cfg["includes"]) or "-"), md_escape(" ".join(cfg["libs"]) or "-")))
            else:
                L.append("| `%s` | - | - | - | - | - | - |" % pf)
    L += ["", "## 3. include 헤더의 출처 (4.7)", "", "| 출처 | 개수 | 목록 |", "|---|---|---|"]
    for k in ("내부", "표준/Windows", "MFC", "ATL", "외부 후보"):
        names = hdr[k]
        shown = ", ".join("`%s`" % n for n in names[:40]) + (" 외 %d개" % (len(names) - 40) if len(names) > 40 else "")
        L.append("| %s | %d | %s |" % (k, len(names), shown or "-"))
    L += ["", "'외부 후보'는 패키지 안에도 없고 표준/Windows 헤더로도 확인되지 않은 것이다. "
          "제공처에 헤더와 .lib 를 요청할 대상이다.", "",
          "## 4. 없을 때의 영향과 조치 (03_확인사항 5.3)", "", "| 항목 | 상태 | 영향 | 조치 |", "|---|---|---|---|"]
    has_cl = bool(t.get("cl_modern") or t.get("cl_in_path"))
    L.append("| VS 컴파일러 | %s | %s | %s |" % (
        yn(has_cl), "-" if has_cl else "컴파일 검사 불가", "-" if has_cl else "Visual Studio Installer 에서 'C++를 사용한 데스크톱 개발' 추가"))
    L.append("| Windows SDK | %s | %s | %s |" % (
        yn(t.get("sdk_math_h")), "-" if t.get("sdk_math_h") else "표준 헤더를 못 찾아 컴파일 검사 불가",
        "-" if t.get("sdk_math_h") else "Visual Studio Installer 에서 Windows SDK 추가"))
    if uses_mfc:
        L.append("| MFC | %s | %s | %s |" % (
            yn(t.get("mfc_afxwin_h")), "-" if t.get("mfc_afxwin_h") else "MFC 를 쓰는 파일의 컴파일 검사 불가",
            "-" if t.get("mfc_afxwin_h") else "Visual Studio Installer 에서 MFC 구성요소 추가"))
    L.append("| 프로젝트 파일 | %s | %s | %s |" % (
        yn(proj_files), "-" if proj_files else "컴파일 옵션을 추정해야 한다", "-" if proj_files else "제공처에 요청"))
    L.append("| 외부 헤더 | %s | %s | %s |" % (
        "빠진 것 없음" if not hdr["외부 후보"] else "후보 %d개" % len(hdr["외부 후보"]),
        "-" if not hdr["외부 후보"] else "해당 헤더를 쓰는 파일은 컴파일 검사 불가",
        "-" if not hdr["외부 후보"] else "제공처에 헤더와 .lib 요청, 또는 스텁 헤더"))
    L += ["", "이 도구는 환경 등급 '다'(프로젝트 변환과 전체 빌드)를 자동화하지 않는다. "
          "전체 빌드는 out/build_guide.md 의 절차로 직접 수행한다.", ""]
    write_text(path, "\n".join(L))
    LOG1.info("환경 점검 보고서 작성: %s" % path)


def s1_inventory(ctx):
    st = ctx.store
    for tbl in ("functions", "big_inits", "includes"):
        st.x("DELETE FROM %s" % tbl)
    big = ctx.cfg["limits"]["big_init_chars"]
    projects, n_src, n_bad, n_ro, n_fn, n_big, n_parse_fail, n_out = {}, 0, 0, 0, 0, 0, 0, 0
    only, exclude = ctx.opts.get("only") or [], ctx.opts.get("exclude") or []
    for r in st.q("SELECT path, kind FROM files WHERE kind IN ('source','project','text') ORDER BY path"):
        rel, kind = r["path"], r["kind"]
        data = read_bytes(ctx.snap(rel))
        if kind != "source":
            d = make_doc(rel, data, analyze=False)
            st.x("UPDATE files SET encoding=?, bom=?, eol=?, roundtrip=?, n_lines=?, status=?, note=? WHERE path=?",
                 (d.label, 1 if d.bom else 0, d.eol, int(d.roundtrip), d.n_lines if d.ok else 0, "탐지제외",
                  "이 종류의 파일은 규칙으로 탐지하지 않는다" if d.ok else d.note, rel))
            if d.ok and rel.lower().endswith((".vcproj", ".vcxproj")):
                try:
                    projects[rel] = parse_vcproj(d.text) if rel.lower().endswith(".vcproj") else parse_vcxproj(d.text)
                except Exception as e:
                    LOG1.warn("프로젝트 파일 해석 실패: %s (%s)" % (rel, e))
            continue
        d = get_doc(ctx, rel)
        n_src += 1
        if not d.ok:
            n_bad += 1
            st.x("UPDATE files SET status='제외', note=? WHERE path=?", (d.note, rel))
            LOG1.warn("인코딩을 판별하지 못해 제외합니다: %s" % rel)
            continue
        status, note = "대상", ""
        if not d.roundtrip:
            status, note = "읽기전용", "같은 바이트로 다시 쓸 수 없는 인코딩/줄끝이라 수정하지 않는다"
            n_ro += 1
        if not in_scope(rel, only, exclude):
            # 처리 범위 밖: 탐지와 수정은 하지 않는다. 스냅샷과 include 조사는 그대로 한다(다른 파일이 참조하므로)
            status, note = "범위제외", "--only/--exclude 로 정한 처리 범위 밖"
            n_out += 1
        if not d.parse_ok:
            n_parse_fail += 1
            note = (note + " / " if note else "") + "괄호 짝 분석 실패(매크로 또는 #if). 함수 경계를 쓰지 않는다"
        st.x("UPDATE files SET encoding=?, bom=?, eol=?, roundtrip=?, parse_ok=?, n_lines=?, status=?, note=? WHERE path=?",
             (d.label, 1 if d.bom else 0, d.eol, int(d.roundtrip), int(d.parse_ok), d.n_lines, status, note, rel))
        if d.parse_ok:
            for f in d.funcs:
                st.x("INSERT INTO functions(path,name,sig_start,body_start,end,start_line,end_line,est_tokens) "
                     "VALUES(?,?,?,?,?,?,?,?)",
                     (rel, f["name"], f["sig_start"], f["body_start"], f["end"], d.line_of(f["sig_start"]),
                      d.line_of(f["end"] - 1), 0))
                n_fn += 1
        for s, e in d.inits:
            if e - s >= big:
                st.x("INSERT INTO big_inits(path,start,end,length,sha256) VALUES(?,?,?,?,?)",
                     (rel, s, e, e - s, sha256_bytes(d.text[s:e].encode("utf-8"))))
                n_big += 1
                LOG1.info("큰 초기화 목록: %s %d줄, %d자 (sLLM 전송 제외 대상)" % (rel, d.line_of(s), e - s))
        for m in _INC_RE.finditer(d.code):
            st.x("INSERT INTO includes(path,header,angle) VALUES(?,?,?)",
                 (rel, d.text[m.start(2):m.end(2)], 1 if m.group(1) == "<" else 0))
    st.set_meta("projects", projects)
    notes = project_checks(projects)
    st.set_meta("project_notes", notes)
    if notes:
        LOG1.info("프로젝트 파일 점검: 확인할 설정 %d건(out/project_settings.md 4절)" % len(notes))
    st.commit()
    LOG1.info("소스 %d개: 인코딩 판별 불가 %d, 읽기전용 %d, 괄호 짝 분석 실패 %d, 처리 범위 밖 %d"
              % (n_src, n_bad, n_ro, n_parse_fail, n_out))
    LOG1.info("함수 %d개, 큰 초기화 목록 %d개, 프로젝트 파일 %d개" % (n_fn, n_big, len(projects)))
    write_preflight_report(ctx, ctx.p("out", "preflight.md"))


# ============================================================================
# [S2 탐지]  규칙 스캔
# 목적: 환경값에 맞는 규칙을 전체 소스에 적용해 이슈를 만든다. sLLM 을 쓰지 않는다.
# 산출: issues
# ============================================================================
LOG2 = Log("S2.탐지")


_SKIP_MARK_RE = re.compile(r"vupdate:skip(-next)?((?:[ \t]+R-[A-Za-z0-9-]+)*)")
# 코드 수정이 아니라 설정이나 환경으로 푸는 빌드 오류. sLLM 에 보내지 않는다
_BUILD_NO_LLM = {"C1083", "C1189", "C1010", "C1001", "C1047", "C1128", "C1003", "C4819", "C2001"}
# 메시지에 나온 이름이 그 줄에 있어야 하는 오류. 없으면 로그와 소스가 다른 것으로 본다
_BUILD_NAME_CODES = {"C2065", "C3861", "C2039", "C2061"}


def _skip_marks(d):
    """소스에 적어 둔 예외 표식을 찾는다(요구사항 C11 의 줄 단위 예외).
    '// vupdate:skip' 은 그 줄, '// vupdate:skip-next' 는 다음 줄의 탐지를 뺀다. 뒤에 규칙 ID 를 적으면 그 규칙만 뺀다.
    돌려주는 값: {줄 번호: 규칙 ID 집합('*' 는 전부)}"""
    marks = {}
    if "vupdate:skip" not in d.text:
        return marks
    for m in _SKIP_MARK_RE.finditer(d.text):
        line = d.line_of(m.start()) + (1 if m.group(1) else 0)
        marks.setdefault(line, set()).update({x.upper() for x in m.group(2).split()} or {"*"})
    return marks


def _hit_skipped(ctx, d, rule_id, line, marks):
    ids = marks.get(line)
    if ids and ("*" in ids or rule_id.upper() in ids):
        return True
    return exc_skip(ctx.exceptions, d.rel, rule_id, line)






def s2_detect(ctx):
    st = ctx.store
    st.x("DELETE FROM issues")
    counts, n_skipped = {}, 0
    files = st.q("SELECT path, status FROM files WHERE kind='source' AND status IN ('대상','읽기전용') ORDER BY path")
    LOG2.info("규칙 %d개를 소스 %d개에 적용" % (len(ctx.rules), len(files)))
    scrt_on = any(r["id"] == _SCRT_RULE for r in ctx.rules)
    _DET["ctx"], _DET["stat"] = ctx, ({"seen": 0, "why": OrderedDict(), "samples": {}} if scrt_on else None)
    for r in files:
        rel, editable = r["path"], r["status"] == "대상"
        d = get_doc(ctx, rel)
        marks = _skip_marks(d)
        for rule in ctx.rules:
            try:
                hits = rule_hits(rule, d, ctx.env)
            except Exception as e:
                LOG2.error("규칙 %s 가 %s 에서 실패. 이 규칙은 이 파일에서 건너뜁니다: %s" % (rule["id"], rel, e))
                continue
            if hits and (marks or ctx.exceptions.get("skip")):
                kept = [h for h in hits if not _hit_skipped(ctx, d, rule["id"], d.line_of(h["start"]), marks)]
                n_skipped += len(hits) - len(kept)
                hits = kept
            if not hits:
                continue
            counts[rule["id"]] = counts.get(rule["id"], 0) + len(hits)
            tier = rule["tier"]
            if rule.get("collapse"):
                h = hits[0]
                st.x("INSERT INTO issues(path,start,end,line,source,rule_id,tier,llm,title,detail,review,status,note) "
                     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (rel, h["start"], h["end"], d.line_of(h["start"]), "rule", rule["id"], tier, 0, rule["title"],
                      "%d곳(첫 위치 %d줄)" % (len(hits), d.line_of(h["start"])), 0,
                      "manual" if tier == "T3" else "open", "자동 수정 대상이 아닌 유형" if tier == "T3" else ""))
                continue
            for h in hits:
                status, note = "open", ""
                if not editable and tier != "T0":
                    status, note = "manual", "파일을 같은 바이트로 다시 쓸 수 없어 자동 수정하지 않음"
                elif tier == "T3" and not rule.get("llm"):
                    status, note = "manual", "자동 수정 대상이 아닌 유형"
                elif h.get("hold"):                            # (0.14.3) 바꿀 수 있음을 증명할 수 없는 줄: 보내지 않고 보류
                    status, note = "manual", h["hold"]
                    LOG2.trace("C46", "남은경고 보류 %s:%d %s" % (rel, d.line_of(h["start"]), _tv(h["hold"], 300)))
                st.x("INSERT INTO issues(path,start,end,line,source,rule_id,tier,llm,title,detail,after,review,status,note) "
                     "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (rel, h["start"], h["end"], d.line_of(h["start"]), "rule", rule["id"], tier,
                      1 if rule.get("llm") else 0, rule["title"], h.get("detail", ""), h.get("after"),
                      1 if rule.get("review") else 0, status, note))
    st.set_meta("scrt_stat", _DET["stat"])
    _DET["ctx"], _DET["stat"] = None, None              # 이 단계 밖의 탐지(검증의 재탐지, 규칙 시험)는 파일 하나만 보고 판정한다
    st.set_meta("skipped_hits", n_skipped)
    if n_skipped:
        LOG2.info("예외(예외 파일, 소스의 vupdate:skip 표식)로 건너뛴 탐지 지점 %d곳" % n_skipped)
    st.commit()
    for rid in sorted(counts):
        LOG2.info("  %-22s %5d곳  %s" % (rid, counts[rid], ctx.rule_by_id[rid]["title"]))
    LOG2.info("탐지 합계: %d곳 (규칙 %d종)" % (sum(counts.values()), len(counts)))


# ============================================================================
# [S3 설정흡수]  코드 변경 없이 해결할 항목 정리
# 목적: T0 이슈를 "프로젝트 설정에 추가할 항목"으로 모은다. 코드는 건드리지 않는다.
# 산출: meta(settings). 문서는 S9 에서 out/project_settings.md 로 쓴다.
# ============================================================================
LOG3 = Log("S3.설정흡수")


def s3_absorb(ctx):
    st = ctx.store
    settings = []
    for r in st.q("SELECT rule_id, COUNT(*) AS n FROM issues WHERE tier='T0' GROUP BY rule_id ORDER BY rule_id"):
        rule = ctx.rule_by_id.get(r["rule_id"], {})
        settings.append({"rule_id": r["rule_id"], "title": rule.get("title", ""),
                         "setting": rule.get("setting", ""), "files": r["n"]})
        LOG3.info("%s: 파일 %d개 -> %s" % (r["rule_id"], r["n"], rule.get("setting", "")))
    st.x("UPDATE issues SET status='absorbed' WHERE tier='T0'")
    st.set_meta("settings", settings)
    LOG3.info("설정으로 흡수할 항목 %d종" % len(settings))


# ============================================================================
# [S4 규칙적용]  T1/T2 규칙 -> 수정 레코드
# 목적: 자동 치환이 가능한 이슈를 수정 레코드로 만든다. 파일은 아직 쓰지 않는다.
# 산출: edits(origin='rule', base='snapshot')
# ============================================================================
LOG4 = Log("S4.규칙적용")


def s4_apply_rules(ctx):
    st = ctx.store
    st.x("DELETE FROM edits")
    n_ok = n_overlap = 0
    last_path, last_end = None, -1
    rows = st.q("SELECT * FROM issues WHERE tier IN ('T1','T2') AND after IS NOT NULL AND status='open' "
                "ORDER BY path, start, end")
    for r in rows:
        if r["path"] != last_path:
            last_path, last_end = r["path"], -1
        if r["start"] < last_end:
            st.x("UPDATE issues SET status='manual', note='다른 규칙 수정과 범위가 겹침' WHERE id=?", (r["id"],))
            n_overlap += 1
            continue
        d = get_doc(ctx, r["path"])
        before = d.text[r["start"]:r["end"]]
        st.x("INSERT INTO edits(path,base,start,end,before,after,origin,ref,issue_ids,review,status,note) "
             "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
             (r["path"], "snapshot", r["start"], r["end"], before, r["after"], "rule", r["rule_id"],
              str(r["id"]), r["review"], "accepted", str(ctx.rule_by_id.get(r["rule_id"], {}).get("review_note") or "")))
        last_end = r["end"]
        n_ok += 1
    st.commit()
    LOG4.info("규칙 수정 레코드 %d건 생성, 겹쳐서 수동 검토로 보낸 것 %d건" % (n_ok, n_overlap))


# ============================================================================
# [S5 영향분석]  요청문의 의미 분석, 대상 찾기, 배열·표 -> 구조체, 헤더 의존 관계
# 목적: (1) 요청문(--ask)을 sLLM 에 보내 의도별로 나누고(_analyze_asks), 의도마다 코드에서 대상 줄을 찾아 sLLM 대상 이슈로 넣는다(_user_asks).
#       (2) 배열·표 -> 구조체(요청 파일의 features 와 요청문의 배열 의도): 이름이 나온 곳을 전부 분류하고, 기계적으로 되는 곳은
#           수정 레코드로, 나머지 사용처는 sLLM 대상 이슈로 만든다(_array_request). 맡긴 곳이 실패하면 요청 전체를 되돌린다(S7).
#       (3) 구조 분석(요청 파일의 buffer_fields, record_group 과 요청문의 배열 의도): 전문 버퍼의 위치 접근을 기존 구조체의 필드 접근으로,
#           한 함수의 지역 병렬 배열을 구조체의 배열로 바꾼다. 전부 규칙이다(_sx_request).
#       (4) 헤더를 include 하는 파일 목록을 만들어 둔다(헤더가 바뀌면 재확인할 대상).
# 산출: issues(source='request'), edits(origin='request'), meta(contracts, ask_state, dependents), out/ask_plan.json, out/struct_scan.md
# 이 단계는 sLLM 을 부른다(요청문의 분석과 후보 확인). 수정 요청은 S6 에서 보낸다.
# ============================================================================
LOG5 = Log("S5.영향분석")
_NOT_TYPE_WORDS = {"return", "else", "case", "delete", "new", "sizeof", "throw", "goto"}






_INT_LIT = r"(?:0[xX][0-9a-fA-F]+|\d+)"
_MEM_CALLS = ("memset|memcpy|memmove|memcmp|ZeroMemory|CopyMemory|FillMemory|MoveMemory|fwrite|fread|WriteFile|ReadFile|"
              "send|recv|sendto|recvfrom")


def _to_int(s):
    return int(s, 16) if s.lower().startswith("0x") else int(s)


def _resolve_names(ctx, files, names):
    """매크로나 열거형 이름의 정수 값을 패키지에서 찾는다(#define 이름 값, enum 의 항목).
    돌려주는 값: {이름: 값}. 못 찾았거나 값이 둘 이상인 이름은 넣지 않는다."""
    want, found = set(names), {}
    if not want:
        return {}
    for rel in files:
        code = get_doc(ctx, rel).code
        if not any(n in code for n in want):
            continue
        for m in re.finditer(r"^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)[ \t]+\(?[ \t]*(%s)[uUlL]*[ \t]*\)?[ \t]*$" % _INT_LIT, code, re.M):
            if m.group(1) in want:
                found.setdefault(m.group(1), set()).add(_to_int(m.group(2)))
        for m in re.finditer(r"\benum\b[^{;]*\{([^{}]*)\}", code):
            val = -1
            for item in m.group(1).split(","):
                im = re.match(r"\s*([A-Za-z_]\w*)\s*(?:=\s*(%s))?\s*$" % _INT_LIT, item)
                if not im:
                    val = None if item.strip() else val           # 계산식으로 준 값: 그 뒤의 값은 알 수 없다
                    continue
                if im.group(2) is not None:
                    val = _to_int(im.group(2))
                elif val is not None:
                    val += 1
                if val is not None and im.group(1) in want:
                    found.setdefault(im.group(1), set()).add(val)
    return {k: next(iter(v)) for k, v in found.items() if len(v) == 1}


# ---------------------------------------------------------------------------
# 구조 분석 (0.10.0. 24_검토_전문버퍼_병렬배열.md, 25_추가_0.10.0.md)
# 목적: (1) 전문 버퍼의 위치 접근(숫자 인덱스, 포인터 위치, 커서 증가)을 문장 순서대로 따라가 (위치, 길이)를 뽑고,
#           기존 구조체의 필드와 위치·길이가 같은 접근만 필드 접근으로 바꾼다. 버퍼, 전문 길이, 송수신 호출은 건드리지 않는다.
#       (2) 한 함수의 지역 배열 가운데 같은 레코드 번호로 함께 쓰이는 것(병렬 배열)을 묶어 '구조체의 배열' 하나로 바꾼다.
#           전문 버퍼와는 별개의 작업이다. 버퍼를 구조체 변수로 통째로 바꾸는 일은 하지 않는다.
# 원칙: 전부 규칙이다. sLLM 을 쓰지 않는다. 확인된 것만 바꾸고, 못 바꾼 것은 사유와 파일·줄을 남긴다.
#       전문 버퍼의 수정은 문장 단위로 독립이다(일부만 바뀌어도 컴파일되고 동작이 같다).
#       병렬 배열은 묶음 단위다. 기계적으로 못 바꾸는 곳이 하나라도 있으면 그 묶음은 하나도 바꾸지 않는다.
# 요청: 요청 파일 features 의 type "buffer_fields"(전문 버퍼), "record_group"(병렬 배열). 요청문의 '배열 -> 구조체' 의도도 여기로 온다.
# 순서: _sx_structs(구조체 표) -> _sx_scan(함수별 분석: _SxFn, _sx_groups) -> _sx_request(수정 레코드와 이슈) -> _sx_write_scan(표)
# 산출: issues/edits(source/origin='request'), out/struct_scan.md, meta(sx_stat)
# 0.10.8: 묶음의 채우는 문장은 값이 상수 매크로여도, 함수 꼴 매크로로 감싸도 읽는다(매크로를 펼쳐서 본다. _sx_macro_expand).
#         같은 이름의 구조체 정의가 여러 곳에 있으면 파일마다 그 파일에서 보이는 정의를 고른다(_sx_view, _sx_resolve, _pick_by_file).
#         구조체 안에서 정의한 구조체·공용체·열거형의 배치를 계산한다(공용체의 안은 필드로 내지 않는다).
# 한계: 글자 수준의 분석이다. 매크로로 감싼 전문 버퍼의 접근, 포인터를 커서로 쓰는 꼴(p += 5), 보조 함수가 위치를 올리는 꼴,
#       지역 변수가 아닌 커서(멤버, 전역)는 읽지 못한다. 파일 범위 배열과 구조체·클래스의 멤버 배열은 묶음 대상이 아니다.
# ---------------------------------------------------------------------------
_SX_SIZES = {"char": 1, "BYTE": 1, "UCHAR": 1, "CHAR": 1, "byte": 1, "uint8_t": 1, "int8_t": 1, "bool": 1, "BOOLEAN": 1,
             "short": 2, "WORD": 2, "USHORT": 2, "SHORT": 2, "wchar_t": 2, "WCHAR": 2, "int16_t": 2, "uint16_t": 2,
             "int": 4, "long": 4, "DWORD": 4, "UINT": 4, "LONG": 4, "ULONG": 4, "float": 4, "BOOL": 4, "INT": 4, "int32_t": 4,
             "uint32_t": 4, "unsigned": 4, "signed": 4, "double": 8, "__int64": 8, "LONGLONG": 8, "ULONGLONG": 8, "int64_t": 8,
             "uint64_t": 8, "DWORD64": 8}
_SX_QUAL = ("static", "const", "volatile", "register", "mutable", "extern", "auto")
_SX_BASIC = ("unsigned", "signed", "long", "short", "int", "char", "float", "double", "__int64")
_SX_NOT_TYPE = frozenset("return delete goto case else throw new sizeof typedef using break continue if for while switch do default "
                         "namespace template operator friend public private protected class union enum".split())
_SX_INT_TYPES = ("int", "long", "short", "size_t", "DWORD", "UINT", "WORD", "ULONG", "LONG", "INT", "unsigned", "signed", "USHORT",
                 "SHORT", "SIZE_T", "int32_t", "uint32_t", "ptrdiff_t")
# 함수: (쓰는 인자 번호들, 읽는 인자 번호들, 길이 인자 번호 또는 "fmt"/"lit"/None, 끝에 NUL 을 더 쓰는가, void* 를 받는가)
_SX_CALLS = {"memcpy": ((0,), (1,), 2, False, True), "memmove": ((0,), (1,), 2, False, True), "CopyMemory": ((0,), (1,), 2, False, True),
             "MoveMemory": ((0,), (1,), 2, False, True), "memset": ((0,), (), 2, False, True), "ZeroMemory": ((0,), (), 1, False, True),
             "memcmp": ((), (0, 1), 2, False, True), "strncpy": ((0,), (1,), 2, False, False), "_mbsncpy": ((0,), (1,), 2, False, False),
             "strncmp": ((), (0, 1), 2, False, False), "_strnicmp": ((), (0, 1), 2, False, False), "strnicmp": ((), (0, 1), 2, False, False),
             "strcpy": ((0,), (1,), "lit", True, False), "lstrcpy": ((0,), (1,), "lit", True, False), "strcat": ((0,), (1,), None, True, False),
             "sprintf": ((0,), (), "fmt", True, False), "wsprintf": ((0,), (), "fmt", True, False), "wsprintfA": ((0,), (), "fmt", True, False),
             # (0.10.3) 보안 CRT 꼴: 대상, 대상의 크기, 원본, 길이
             "memcpy_s": ((0,), (2,), 3, False, True), "memmove_s": ((0,), (2,), 3, False, True), "strncpy_s": ((0,), (2,), 3, True, False)}
_SX_CALL_RX = re.compile(r"(?<![\w.>])(?:::)?(%s)\s*\(" % "|".join(sorted(_SX_CALLS)))
_SX_CHAIN = r"[A-Za-z_]\w*(?:\s*(?:->|\.)\s*[A-Za-z_]\w*)*"
_SX_KW = re.compile(r"\s*(if|else|for|while|do|switch|case|default|return|break|continue|goto)\b")
_SX_CHARLIKE = re.compile(r"\b(?:char|BYTE|UCHAR|CHAR|byte|uint8_t|int8_t|PBYTE|LPBYTE|LPSTR|LPCSTR|PCHAR|PUCHAR|void|LPVOID|PVOID)\b")
_SX_ZERO = re.compile(r"^(?:0+|0[xX]0+|NULL|'\\0'|\(\s*char\s*\)\s*0)$")
_SX_CAST = (r"(?:\(\s*(?:const\s+)?(?:struct\s+)?(?P<t1>[A-Za-z_]\w*)\s*\*\s*\)"
            r"|reinterpret_cast\s*<\s*(?:const\s+)?(?:struct\s+)?(?P<t2>[A-Za-z_]\w*)\s*\*\s*>)")
_SX_OVL_RX = re.compile(r"^\s*(?P<decl>(?:const\s+)?(?:struct\s+)?[A-Za-z_]\w*\s*\*\s*(?:const\s+)?)?(?P<var>[A-Za-z_]\w*)\s*=\s*" + _SX_CAST
                        + r"\s*(?P<expr>.+?)\s*$", re.S)
_SX_OVL2_RX = re.compile(r"^\s*(?P<decl>(?:const\s+)?[A-Za-z_]\w*\s+)?(?P<var>[A-Za-z_]\w*)\s*=\s*\(\s*(?P<pt>[A-Za-z_]\w*)\s*\)\s*(?P<expr>.+?)\s*$", re.S)
_SX_STATE = OrderedDict([("ok", "확정"), ("rel", "확정(반복 안의 상대 위치)"), ("whole", "버퍼 전체"), ("nolen", "길이 모름"), ("nopos", "위치 모름")])
_SX_MODE = OrderedDict([("existing", "기존 겹쳐 보기 포인터의 필드로"), ("offset", "숫자 위치를 offsetof(구조체 이름 기준)로"), ("local_copy", "로컬 구조체에 복사해 필드로"),
                        ("cast", "겹쳐 보기 포인터를 추가해 필드로")])


def _sx_split(s, a, b):
    """s[a:b] 를 맨 바깥 쉼표로 나눈 (시작, 끝) 목록"""
    out, depth, st = [], 0, a
    for i in range(a, b):
        c = s[i]
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == "," and depth == 0:
            out.append((st, i))
            st = i + 1
    out.append((st, b))
    return out


def _sx_trim(s, a, b):
    while a < b and s[a].isspace():
        a += 1
    while b > a and s[b - 1].isspace():
        b -= 1
    return a, b


def _sx_base_size(type_text):
    """타입 글의 크기(바이트). 포인터나 모르는 이름이면 None. Windows 기준이다(long 은 4)."""
    if "*" in type_text:
        return None
    w = [x for x in type_text.split() if x not in ("struct", "enum", "const", "volatile")]
    if not w:
        return None
    if "char" in w:
        return 1
    if "short" in w:
        return 2
    if w.count("long") >= 2 or "__int64" in w:
        return 8
    if "double" in w:
        return 8
    if "long" in w or "int" in w or "float" in w:
        return 4
    return _SX_SIZES.get(w[-1]) if len(w) == 1 or w[0] in ("unsigned", "signed") else None


def _sx_parse_decl(stmt):
    """선언 문장 하나(세미콜론 제외)를 읽는다. '타입 선언자, 선언자' 꼴만 받는다(함수 선언, 함수 포인터, 참조, 템플릿 타입은 받지 않는다).
    돌려주는 값: {"quals": [..], "type": 글, "decls": [{"name", "ptr", "dims": [..], "init", "bits", "a", "b"}]} 또는 None. a, b 는 stmt 안의 위치다."""
    m = re.match(r"\s*((?:(?:%s)\s+)*)" % "|".join(_SX_QUAL), stmt)
    quals, pos = m.group(1).split(), m.end()
    m = re.match(r"(?:struct\s+|enum\s+)?", stmt[pos:])
    tag = m.group(0).strip()
    pos += m.end()
    words = []
    while True:
        m = re.match(r"\s*(%s)\b" % "|".join(_SX_BASIC), stmt[pos:])
        if not m:
            break
        words.append(m.group(1))
        pos += m.end()
    if not words:
        m = re.match(r"\s*([A-Za-z_]\w*(?:::[A-Za-z_]\w*)*)", stmt[pos:])
        if not m or m.group(1) in _SX_NOT_TYPE:
            return None
        words.append(m.group(1))
        pos += m.end()
    m = re.match(r"(?:\s*(?:const|volatile)\b)*", stmt[pos:])
    pos += m.end()
    if not stmt[pos:].strip():
        return None
    decls = []
    for a, b in _sx_split(stmt, pos, len(stmt)):
        dm = re.match(r"^\s*(?P<ptr>(?:\*\s*(?:const\s+)?)*)(?P<name>[A-Za-z_]\w*)\s*(?P<dims>(?:\[[^\]]*\]\s*)*)"
                      r"(?:(?::\s*(?P<bits>\d+))|(?:=\s*(?P<init>.+)))?\s*$", stmt[a:b], re.S)
        if not dm or dm.group("name") in _SX_NOT_TYPE:
            return None
        decls.append({"name": dm.group("name"), "ptr": dm.group("ptr").count("*"), "bits": dm.group("bits") is not None,
                      "dims": [" ".join(x.split()) for x in re.findall(r"\[([^\]]*)\]", dm.group("dims"))],
                      "init": (dm.group("init") or "").strip() or None, "a": a + dm.start("name"), "b": a + dm.end("name")})
    return {"quals": quals, "type": ((tag + " ") if tag else "") + " ".join(words), "decls": decls}


def _sx_consts(ctx):
    """패키지의 정수 상수(#define 이름 값, enum 항목). 값이 하나로 정해지는 것만 넣는다. 한 번 만든다."""
    if getattr(ctx, "_sx_const", None) is not None:
        return ctx._sx_const
    found = {}
    for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
        try:
            code = get_doc(ctx, r["path"]).code
        except Exception:
            continue
        for m in re.finditer(r"^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)[ \t]+\(?[ \t]*(%s)[uUlL]*[ \t]*\)?[ \t]*$" % _INT_LIT, code, re.M):
            found.setdefault(m.group(1), set()).add(_to_int(m.group(2)))
        if "enum" not in code:
            continue
        for m in re.finditer(r"\benum\b[^{;]*\{([^{}]*)\}", code):
            val = -1
            for item in m.group(1).split(","):
                im = re.match(r"\s*([A-Za-z_]\w*)\s*(?:=\s*(%s))?\s*$" % _INT_LIT, item)
                if not im:
                    val = None if item.strip() else val
                    continue
                if im.group(2) is not None:
                    val = _to_int(im.group(2))
                elif val is not None:
                    val += 1
                if val is not None:
                    found.setdefault(im.group(1), set()).add(val)
    ctx._sx_const = {k: next(iter(v)) for k, v in found.items() if len(v) == 1}
    return ctx._sx_const


# ---- (0.10.8) 매크로: 채우는 값의 상수 매크로와, 채우는 호출을 감싼 함수 꼴 매크로
def _strip_comments(text):
    """주석만 공백으로 바꾼 글(문자열과 문자 상수는 그대로 둔다). 길이와 줄 위치는 같다."""
    parts, last = [], 0
    for m in _TOKEN_RE.finditer(text):
        if m.group()[0] == "/":
            parts.append(text[last:m.start()])
            parts.append(_blank(m.group()))
            last = m.end()
    parts.append(text[last:])
    return "".join(parts)


def _sx_defines(ctx):
    """패키지의 #define 표(한 번 만든다). 돌려주는 값: {"obj": {이름: [본문]}, "fn": {이름: [(인자 이름 목록, 본문)]}, "stmt": 이름 집합}
    본문은 주석을 지우고 줄 이음(역슬래시와 줄바꿈)을 이어 붙인 글이다. 같은 이름이 여러 번 정의됐으면 모두 담는다.
    stmt 는 본문이 스스로 문장을 끝내는(; 나 } 로 끝나는) 함수 꼴 매크로다. 이런 매크로는 세미콜론 없이 쓰이기도 한다."""
    if getattr(ctx, "_sx_def", None) is not None:
        return ctx._sx_def
    obj, fn = {}, {}
    rx = re.compile(r"^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)(\([^)\n]*\))?((?:[^\n\\]|\\\r?\n|\\.)*)", re.M)
    for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
        try:
            d = get_doc(ctx, r["path"])
        except Exception:
            continue
        if not d.ok or "define" not in d.code:
            continue
        for m in rx.finditer(d.code):
            body = _strip_comments(d.text[m.start(3):m.end(3)])
            body = " ".join(re.sub(r"/\*.*$", "", re.sub(r"\\\r?\n", " ", body), flags=re.S).split())
            if m.group(2) is None:
                obj.setdefault(m.group(1), []).append(body)
            else:
                fn.setdefault(m.group(1), []).append(([p.strip() for p in m.group(2)[1:-1].split(",") if p.strip()], body))
    stmt = {n for n, v in fn.items() if all(b.endswith((";", "}")) for _p, b in v)}
    ctx._sx_def = {"obj": obj, "fn": fn, "stmt": stmt}
    return ctx._sx_def


_SX_CHAR_ESC = {"0": 0, "n": 10, "r": 13, "t": 9, "a": 7, "b": 8, "f": 12, "v": 11, "\\": 92, "'": 39, '"': 34, "?": 63}
_SX_VCAST = re.compile(r"^\(\s*(?:const\s+)?(?:(?:unsigned|signed)\s+)?(?:char|int|short|long|BYTE|CHAR|UCHAR|TCHAR|WORD|DWORD|UINT|INT)\s*\)\s*(.+)$", re.S)
# 채우는 함수: (대상, 값, 길이) 인자의 번호. 값의 번호가 None 이면 0 으로 채우는 함수다
_SX_FILL_CALLS = OrderedDict((("memset", (0, 1, 2)), ("ZeroMemory", (0, None, 1)), ("RtlZeroMemory", (0, None, 1)), ("SecureZeroMemory", (0, None, 1)),
                              ("FillMemory", (0, 2, 1)), ("RtlFillMemory", (0, 2, 1))))
_SX_FILL_RX = re.compile(r"^(?:::)?\s*(%s)\s*\(" % "|".join(_SX_FILL_CALLS))
_SX_PTRCAST = re.compile(r"^\(\s*(?:const\s+)?(?:(?:unsigned|signed)\s+)?(?:void|char|BYTE|CHAR|UCHAR|TCHAR)\s*\*\s*\)\s*(.+)$"
                         r"|^\(\s*(?:LPVOID|PVOID|LPBYTE|PBYTE|LPSTR|PCHAR|LPTSTR)\s*\)\s*(.+)$", re.S)


def _sx_char_value(lit):
    """문자 상수('A', '\\n', '\\x20', '\\040')의 값. 읽지 못하면 None"""
    m = re.match(r"^L?'(.*)'$", lit.strip(), re.S)
    if not m:
        return None
    t = m.group(1)
    if len(t) == 1 and t != "\\":
        return ord(t) if ord(t) < 256 else None
    xm = re.match(r"^\\x([0-9a-fA-F]{1,2})$", t)
    if xm:
        return int(xm.group(1), 16)
    om = re.match(r"^\\([0-7]{1,3})$", t)
    if om:
        return int(om.group(1), 8) & 0xFF
    return _SX_CHAR_ESC.get(t[1]) if (len(t) == 2 and t[0] == "\\") else None


def _sx_unparen(t):
    """식 전체를 감싼 바깥 괄호를 벗긴다. 첫 괄호의 짝이 맨 끝일 때만 벗긴다((a) + (b) 는 그대로)."""
    t = t.strip()
    while t.startswith("(") and t.endswith(")"):
        if _match_fwd(mask_code(t)[0], 0, "(", ")", 20000) != len(t) - 1:
            break
        t = t[1:-1].strip()
    return t


def _sx_fill_value(ctx, text, depth=0):
    """채우는 값의 글이 상수이면 그 값(정수)을, 상수인지 확인하지 못하면 None 을 돌려준다.
    받는 것: 정수와 문자 상수, 그 앞의 값 캐스팅((char) 등)과 괄호, _T(..), 값이 하나로 정해지는 #define 이름과 enum 항목.
    매크로가 다른 매크로를 가리키면 네 단계까지 따라간다. 같은 이름이 서로 다른 값으로 정의됐으면 받지 않는다."""
    t = text.strip()
    for _ in range(8):
        t2 = _sx_unparen(t)
        m = _SX_VCAST.match(t2)
        if m:
            t2 = m.group(1).strip()
        m = re.match(r"^(?:_T|TEXT|_TEXT)\s*\(", t2)
        if m and _match_fwd(mask_code(t2)[0], m.end() - 1, "(", ")", 20000) == len(t2) - 1:
            t2 = t2[m.end():-1].strip()
        if t2 == t:
            break
        t = t2
    if re.match(r"^L?'", t):
        return _sx_char_value(t)
    if re.match(r"^(?:%s)[uUlL]*$" % _INT_LIT, t):
        return _to_int(t.rstrip("uUlL"))
    if t.startswith("-"):
        v = _sx_fill_value(ctx, t[1:], depth)
        return None if v is None else -v
    if t == "NULL":
        return 0
    if ctx is not None and re.match(r"^[A-Za-z_]\w*$", t):
        v = _sx_consts(ctx).get(t)
        if v is not None:
            return v
        bodies = _sx_defines(ctx)["obj"].get(t) or []
        if bodies and depth < 4:
            vals = {_sx_fill_value(ctx, b, depth + 1) for b in bodies}
            if len(vals) == 1:
                return next(iter(vals))
    return None


def _sx_macro_expand(ctx, text, depth=0):
    """문장 하나(세미콜론 제외)가 함수 꼴 매크로의 호출 하나이면 (매크로 이름, 펼친 글)을 돌려준다. 펼칠 수 없으면 (매크로 이름, None), 매크로 호출이 아니면 None.
    정의가 하나로 정해지고(여러 번 정의됐으면 글이 모두 같아야 한다), 본문에 # 과 ## 가 없고, 인자 수가 맞을 때만 펼친다.
    본문을 감싼 do { } while (0), 중괄호, 괄호와 끝의 세미콜론은 벗긴다. 펼친 글이 다시 매크로 호출이면 세 번까지 더 펼친다."""
    t = text.strip()
    mk = mask_code(t)[0]
    m = re.match(r"^([A-Za-z_]\w*)\s*\(", mk)
    if not m:
        return None
    defs = _sx_defines(ctx)["fn"].get(m.group(1))
    if not defs:
        return None
    name, op = m.group(1), m.end() - 1
    if _match_fwd(mk, op, "(", ")", 20000) != len(t) - 1:
        return None
    params, body = defs[0]
    bm = mask_code(body)[0]
    if any(x != defs[0] for x in defs[1:]) or "#" in bm or any(not re.match(r"^[A-Za-z_]\w*$", p) for p in params):
        return name, None
    args = [t[a:b].strip() for a, b in _sx_split(mk, op + 1, len(t) - 1)]
    if not params and args == [""]:
        args = []
    if len(args) != len(params):
        return name, None
    amap, out, last = dict(zip(params, args)), [], 0
    for im in re.finditer(r"(?<!\w)[A-Za-z_]\w*", bm):          # 전처리기와 같이 본문의 이름 토큰을 인자의 글로 바꾼다(문자열 안은 바꾸지 않는다)
        if im.group(0) in amap:
            out.append(body[last:im.start()])
            out.append(amap[im.group(0)])
            last = im.end()
    out.append(body[last:])
    exp = "".join(out).strip()
    for _ in range(6):
        e2 = exp.rstrip(" \t;").strip()
        dm = re.match(r"^do\s*\{(.*)\}\s*while\s*\(\s*(?:0|FALSE|false)\s*\)$", e2, re.S)
        if dm:
            e2 = dm.group(1).strip()
        elif e2.startswith("{") and e2.endswith("}") and _match_fwd(mask_code(e2)[0], 0, "{", "}", 400000) == len(e2) - 1:
            e2 = e2[1:-1].strip()
        else:
            e2 = _sx_unparen(e2)
        if e2 == exp:
            break
        exp = e2
    if not exp or ";" in mask_code(exp)[0]:
        return name, None                                      # 본문이 문장 하나가 아니다
    if depth < 3:
        nxt = _sx_macro_expand(ctx, exp, depth + 1)
        if nxt is not None:
            return name, nxt[1]
    return name, exp


def _sx_fill_parse(text, target):
    """text(문장 하나, 세미콜론 제외)가 target 전체를 값 하나로 채우는 호출이면 (함수 이름, 값의 글, 길이의 글)을 돌려준다. 아니면 None.
    target 은 배열 이름이나 필드 접근의 글이다. 대상 인자를 감싼 괄호, 포인터 캐스팅((void*) 등), 앞의 & 는 벗기고 비교한다."""
    t = text.strip()
    mk = mask_code(t)[0]
    m = _SX_FILL_RX.match(mk)
    if not m:
        return None
    op = m.end() - 1
    if _match_fwd(mk, op, "(", ")", 20000) != len(t) - 1:
        return None
    args = [t[a:b].strip() for a, b in _sx_split(mk, op + 1, len(t) - 1)]
    di, vi, li = _SX_FILL_CALLS[m.group(1)]
    if len(args) != (2 if vi is None else 3):
        return None
    dst = args[di]
    for _ in range(6):
        d2 = _sx_unparen(dst)
        pm = _SX_PTRCAST.match(d2)
        if pm:
            d2 = (pm.group(1) or pm.group(2)).strip()
        if d2.startswith("&"):
            d2 = d2[1:].strip()
        if d2 == dst:
            break
        dst = d2
    if "".join(dst.split()) != "".join(target.split()):
        return None
    return m.group(1), ("0" if vi is None else args[vi]), " ".join(args[li].split())


def _sx_len_whole(ln, target, total, consts, elems=()):
    """길이의 글이 대상 전체의 크기인가. sizeof(대상) 꼴이거나, 값이 대상의 바이트 수(total)와 같은 상수식이면 참이다.
    elems 는 대상의 요소 크기들(대상[0], 대상[0][0] ..의 바이트 수)이다. sizeof(대상[0]) * 개수 꼴을 풀 때 쓴다."""
    t, tg = "".join(_sx_unparen(ln).split()), "".join(target.split())
    if t in ("sizeof(%s)" % tg, "sizeof%s" % tg, "sizeof((%s))" % tg):
        return True
    if total is None:
        return False
    t2 = ln
    for k, size in enumerate(elems):
        if size is None:
            break
        t2 = re.sub(r"\bsizeof\s*\(\s*%s\s*%s\)" % (re.escape(target), r"\[\s*0\s*\]\s*" * (k + 1)), str(size), t2)
    return const_value(re.sub(r"\bsizeof\s*\(\s*(\w+)\s*\)", lambda q: str(_SX_SIZES.get(q.group(1), q.group(0))), t2), consts) == total


def _sx_macro_stmt(s, sa, sb, pos, end, stmt_macros):
    """세미콜론 없이 줄마다 쓴 매크로 호출(본문이 문장을 끝내는 매크로)을 문장 하나로 떼어 낸다.
    [sa, sb) 는 앞 문장의 끝부터 다음 세미콜론까지다. 그 앞머리에 이런 호출이 있으면 pos 가 든 호출 하나, 또는 호출들을 뺀 나머지의 (시작, 끝, 지울 끝)을 돌려준다."""
    for _ in range(60):
        m = re.match(r"([A-Za-z_]\w*)[ \t]*\(", s[sa:sb])
        if not m or m.group(1) not in stmt_macros:
            break
        cl = _match_fwd(s, sa + m.end() - 1, "(", ")", 20000)
        if cl < 0 or cl + 1 >= sb:
            break                                              # 호출이 문장의 끝까지다(보통의 문장)
        gm = re.match(r"[ \t]*\n\s*(?=[A-Za-z_])", s[cl + 1:sb])    # 닫는 괄호 뒤에서 줄이 바뀌고 다른 문장이 시작한다
        if not gm:
            break
        if pos <= cl:
            return sa, cl + 1, cl + 1
        sa = cl + 1 + gm.end()
    return sa, sb, end


def _sx_fill_text(ctx, d, x, target, ref):
    """채우는 문장 x(배열 x["name"] 을 채운다)를 target 을 채우는 문장으로 다시 쓴다. ref 는 대상의 주소를 가리키는 글이다(배열이면 target, 값 하나면 &target).
    매크로 호출이고, 이름만 바꿔도 펼친 결과가 'target 전체를 채우는 호출'이면 매크로 호출을 그대로 둔다(이름만 바꾼다).
    그렇지 않으면(길이를 숫자로 줬거나 & 가 필요하면) 펼친 호출로 쓴다. 값의 글은 원본의 것을 그대로 쓴다."""
    if x.get("macro") and ref == target:
        raw = d.text[x["a"]:x["b"]]
        mk, out, last = mask_code(raw)[0], [], 0
        for m in re.finditer(r"(?<![\w.>])%s(?!\w)" % re.escape(x["name"]), mk):
            out.append(raw[last:m.start()])
            out.append(target)
            last = m.end()
        out.append(raw[last:])
        new = "".join(out)
        ex = _sx_macro_expand(ctx, _strip_comments(new).strip().rstrip(";").strip())
        fp = _sx_fill_parse(ex[1], target) if (ex and ex[1]) else None
        if fp and "".join(_sx_unparen(fp[2]).split()) == "sizeof(%s)" % "".join(target.split()):
            return new
    call, val = x["call"], x["val"]
    if _SX_FILL_CALLS[call][1] is None:
        return "%s(%s, sizeof(%s));" % (call, ref, target)
    if call in ("FillMemory", "RtlFillMemory"):
        return "%s(%s, sizeof(%s), %s);" % (call, ref, target, val)
    return "memset(%s, %s, sizeof(%s));" % (ref, val, target)


# ---- (0.10.8) include 관계를 경로까지 맞춰 본다(같은 이름의 헤더, 같은 이름의 구조체 정의를 가리기 위한 것)
def _inc_table(ctx):
    """패키지 안의 파일과 include 글의 표(한 번 만든다)."""
    t = getattr(ctx, "_inc_tab", None)
    if t is None:
        t = ctx._inc_tab = {"files": {}, "inc": {}, "reach": {}, "res": {}}
        for r in ctx.store.q("SELECT path FROM files"):
            t["files"][norm_rel(r["path"]).lower()] = r["path"]
        for r in ctx.store.q("SELECT path, header FROM includes"):
            t["inc"].setdefault(r["path"], []).append(norm_rel(r["header"]).strip())
    return t


def _dir_near(a, b):
    """두 폴더 경로가 앞에서부터 같은 단계의 수"""
    n = 0
    for x, y in zip([p for p in a.lower().split("/") if p], [p for p in b.lower().split("/") if p]):
        if x != y:
            break
        n += 1
    return n


def _project_of(ctx):
    """패키지의 파일 -> 그 파일을 실은 프로젝트 파일. 돌려주는 값: {소문자 경로: 프로젝트 파일의 경로}. 한 번 만든다.
    프로젝트 파일에서 읽은 항목 경로는 앞의 ./ 와 ../ 가 떨어진 채 저장돼 있다(parse_vcxproj, parse_vcproj).
    그래서 프로젝트 폴더에서 위로 올라가며 패키지에 실제로 있는 파일을 찾는다(..\\Src\\A.cpp 로 적힌 항목은 한 단계 위에서 찾아진다)."""
    m = getattr(ctx, "_proj_of", None)
    if m is None:
        m = ctx._proj_of = {}
        files = _inc_table(ctx)["files"]
        try:
            projects = ctx.store.get_meta("projects", {}) or {}
        except Exception:
            projects = {}
        for pf, proj in projects.items():
            for f in proj.get("files") or []:
                d = posixpath.dirname(norm_rel(pf))
                while True:
                    key = posixpath.normpath(posixpath.join(d, norm_rel(f))).lower()
                    if key in files:
                        m.setdefault(key, pf)
                        break
                    if not d:
                        break
                    d = posixpath.dirname(d)
    return m


def _projects_all(ctx):
    """(0.13.1, 45) 패키지의 파일 -> 그 파일을 실은 프로젝트 파일 모두(실은 순서). _project_of 는 그 가운데 첫 프로젝트다.
    한 소스를 두 프로젝트가 함께 실으면(..\\Shared\\Log.cpp) 두 프로젝트에 모두 들어간다."""
    m = getattr(ctx, "_proj_all", None)
    if m is None:
        m = ctx._proj_all = {}
        files = _inc_table(ctx)["files"]
        try:
            projects = ctx.store.get_meta("projects", {}) or {}
        except Exception:
            projects = {}
        for pf, proj in projects.items():
            for f in proj.get("files") or []:
                d = posixpath.dirname(norm_rel(pf))
                while True:
                    key = posixpath.normpath(posixpath.join(d, norm_rel(f))).lower()
                    if key in files:
                        if pf not in m.setdefault(key, []):
                            m[key].append(pf)
                        break
                    if not d:
                        break
                    d = posixpath.dirname(d)
    return m


def _inc_dirs(ctx, rel):
    """rel 을 싣고 있는 프로젝트 파일의 추가 include 폴더(AdditionalIncludeDirectories)를 패키지 기준 경로의 목록으로 돌려준다.
    어느 프로젝트에도 실려 있지 않으면 빈 목록이다. 매크로($(..))가 든 경로, 절대 경로, 패키지 밖의 경로는 뺀다."""
    t = _inc_table(ctx)
    pf = _project_of(ctx).get(norm_rel(rel).lower())
    if pf is None:
        return []
    if pf not in t.setdefault("proj", {}):
        proj = (ctx.store.get_meta("projects", {}) or {}).get(pf) or {}
        pdir, dirs = posixpath.dirname(norm_rel(pf)), []
        for cfg in proj.get("configs") or []:
            for raw in cfg.get("includes") or []:
                inc = re.sub(r"\$\((?:ProjectDir|SolutionDir|InputDir)\)", "", norm_rel(raw)).strip('" ')
                if not inc or "$(" in inc or re.match(r"^(?:[A-Za-z]:|/)", inc):
                    continue
                for root in ([pdir, ""] if "$(SolutionDir)" in raw else [pdir]):   # 솔루션 폴더는 알 수 없다. 프로젝트 폴더와 패키지 루트를 둘 다 본다
                    d = posixpath.normpath(posixpath.join(root, inc))
                    d = "" if d == "." else d
                    if not d.startswith("..") and d not in dirs:
                        dirs.append(d)
        t["proj"][pf] = dirs
    return t["proj"][pf]


def _inc_resolve(ctx, rel, header, dirs=()):
    """#include 에 적힌 글을 패키지의 파일로 푼다. 돌려주는 값: 경로 목록(하나면 정해진 것, 여럿이면 어느 것인지 모름, 비면 패키지 밖)
    순서: 적은 파일의 폴더 기준 경로 -> 프로젝트의 추가 include 폴더(dirs) -> 패키지 루트 기준 경로 -> 경로의 끝이 같은 파일(여럿이면 폴더가 가장 가까운 것)"""
    t = _inc_table(ctx)
    key = (rel, header, tuple(dirs))
    if key in t["res"]:
        return t["res"][key]
    base = posixpath.dirname(norm_rel(rel))
    out, hit = [], t["files"].get(posixpath.normpath(posixpath.join(base, header)).lower())
    for d in (() if hit else dirs):
        hit = t["files"].get(posixpath.normpath(posixpath.join(d, header)).lower())
        if hit:
            break
    if hit:
        out = [hit]
    else:
        tail = "/".join(p for p in header.split("/") if p not in ("..", ".", "")).lower()
        if tail in t["files"]:
            out = [t["files"][tail]]
        elif tail:
            cand = [p for low, p in t["files"].items() if low.endswith("/" + tail)]
            if not cand and "/" in tail:                       # 적힌 폴더 경로가 패키지의 것과 다르다(include 폴더 설정). 파일 이름만으로 찾는다
                bn = tail.rsplit("/", 1)[1]
                cand = [p for low, p in t["files"].items() if low == bn or low.endswith("/" + bn)]
            if len(cand) > 1:
                best = max(_dir_near(posixpath.dirname(norm_rel(p)), base) for p in cand)
                cand = [p for p in cand if _dir_near(posixpath.dirname(norm_rel(p)), base) == best]
            out = sorted(cand)
    t["res"][key] = out
    return out


def _inc_reach(ctx, rel):
    """rel 이 직접 또는 다른 헤더를 거쳐 include 하는 패키지 안의 파일. 돌려주는 값: {경로: 깊이}(자기 자신은 0). 8 단계까지 본다.
    헤더 안의 include 도 rel 이 든 프로젝트의 추가 include 폴더로 찾는다(같은 번역 단위이므로)."""
    t = _inc_table(ctx)
    if rel in t["reach"]:
        return t["reach"][rel]
    seen, todo, dirs = {rel: 0}, [rel], _inc_dirs(ctx, rel)
    for depth in range(1, 9):
        nxt = []
        for p in todo:
            for h in t["inc"].get(p, ()):
                for q in _inc_resolve(ctx, p, h, dirs):
                    if q not in seen:
                        seen[q] = depth
                        nxt.append(q)
        todo = nxt
        if not todo:
            break
    t["reach"][rel] = seen
    return seen


def _pick_by_file(ctx, rel, rels):
    """같은 이름의 정의가 든 파일들(rels) 가운데 파일 rel 에서 보이는 것을 고른다. 돌려주는 값: (남은 번호 목록, 근거의 글)
    순서: 같은 파일 -> include 로 닿는 파일 -> 같은 폴더 -> 폴더가 가장 가까운 파일. 뒤의 둘은 include 로 확인하지 못한 추정이다. 가리지 못하면 전부를 돌려준다."""
    idx = list(range(len(rels)))
    same = [i for i in idx if rels[i] == rel]
    if same:
        return same, "같은 파일의 정의"
    reach = _inc_reach(ctx, rel)
    vis = [i for i in idx if rels[i] in reach]
    if vis:
        return vis, "이 파일이 include 하는 헤더의 정의"
    base = posixpath.dirname(norm_rel(rel))
    sd = [i for i in idx if posixpath.dirname(norm_rel(rels[i])) == base]
    if sd:
        return sd, "같은 폴더의 정의(include 로는 확인하지 못함)"
    near = [_dir_near(posixpath.dirname(norm_rel(rels[i])), base) for i in idx]
    best = max(near) if near else 0
    nd = [i for i in idx if near[i] == best]
    if best > 0 and len(nd) < len(idx):
        return nd, "폴더가 가장 가까운 정의(include 로는 확인하지 못함)"
    return idx, ""


def _sx_packs(code):
    """#pragma pack 의 흐름. 돌려주는 값: [(위치, 그 뒤의 묶음 값)]. 0 은 기본값이다."""
    out, stack, cur = [], [], 0
    for m in re.finditer(r"^[ \t]*#[ \t]*(?:pragma[ \t]+pack[ \t]*\(([^)\n]*)\)|include[ \t]*[<\"](pshpack(\d)|poppack)\.h[>\"])", code, re.M):
        if m.group(2):
            if m.group(3):
                stack.append(cur)
                cur = int(m.group(3))
            else:
                cur = stack.pop() if stack else 0
        else:
            arg = [x.strip() for x in m.group(1).split(",") if x.strip()]
            if arg and arg[0] == "push":
                stack.append(cur)
                nums = [x for x in arg[1:] if x.isdigit()]
                cur = int(nums[-1]) if nums else cur
            elif arg and arg[0] == "pop":
                cur = stack.pop() if stack else 0
            elif arg and arg[0].isdigit():
                cur = int(arg[0])
            elif not arg:
                cur = 0
        out.append((m.start(), cur))
    return out


_SX_INNER_HEAD = re.compile(r"^(?:\s*(?:public|private|protected)\s*:)*\s*((?:(?:typedef|const|volatile|static|mutable)\s+)*)(struct|union|class|enum)\b\s*([A-Za-z_]\w*)?\s*$")


def _sx_members(d, b):
    """구조체·클래스 본문의 멤버 선언을 읽는다. 돌려주는 값: (멤버 목록, 읽지 못한 까닭 목록)
    (0.10.8) 본문 안에서 정의한 구조체·공용체·열거형(struct { ... } 이름;)은 그 멤버의 "inner" 에 {"kind", "mem", "bad", "tag"} 로 담는다.
    선언자 없이 끝나는 이름 없는 구조체·공용체(struct { ... };)는 이름이 빈 멤버로 담는다(그 안의 멤버가 바깥의 멤버처럼 쓰인다).
    함수 본문이 든 구조체는 지금도 읽지 않는다(가상 함수, 생성자가 배치와 초기화에 주는 영향을 글자 수준에서 확인할 수 없다)."""
    s, a, e = d.struct, b["open"] + 1, b["close"] - 1
    mem, bad = [], []

    def note(why):
        if why not in bad:
            bad.append(why)

    if re.search(r"^[ \t]*#[ \t]*(?:if|ifdef|ifndef|else|elif)\b", d.code[a:e], re.M):
        note("조건부 컴파일(#if)이 들어 있음")
    i = st = a
    while i < e:
        c = s[i]
        if c == "(":
            cl = _match_fwd(s, i, "(", ")", 20000)
            i = cl + 1 if 0 < cl < e else i + 1
        elif c == "{":
            cl = _match_fwd(s, i, "{", "}", 400000)
            if cl < 0 or cl >= e:
                note("괄호 짝이 맞지 않음")
                break
            hm = _SX_INNER_HEAD.match(s[st:i])
            semi = s.find(";", cl + 1, e)
            tail = s[cl + 1:semi] if semi >= 0 else None
            if hm is None or tail is None or re.search(r"[{}()=]", tail):
                note("안에 블록(함수 본문)이 있음")
                i = st = cl + 1
                continue
            quals, kind, tag = hm.group(1).split(), hm.group(2), hm.group(3)
            if kind == "enum":
                inner = {"kind": "enum", "mem": [], "bad": [], "tag": tag}
            else:
                im, ib = _sx_members(d, {"open": i, "close": cl + 1})
                inner = {"kind": "union" if kind == "union" else "struct", "mem": im, "bad": ib, "tag": tag}
            if "typedef" in quals:
                pass                                           # 본문 안의 typedef: 타입 이름만 만든다(멤버가 아니다)
            elif tail.strip():
                p = _sx_parse_decl("int " + tail)
                if p is None:
                    note("읽지 못한 멤버 선언이 있음")
                for x in (p["decls"] if p else []):
                    mem.append({"name": x["name"], "type": "", "ptr": x["ptr"], "dims": x["dims"], "bits": x["bits"],
                                "static": "static" in quals, "inner": inner})
            elif not tag and kind != "enum":
                mem.append({"name": "", "type": "", "ptr": 0, "dims": [], "bits": False, "static": False, "inner": inner})
            i = st = semi + 1
        elif c == ";":
            stmt = re.sub(r"^\s*(?:(?:public|private|protected)\s*:\s*)+", "", s[st:i])
            st = i = i + 1
            if not stmt.strip():
                continue
            p = _sx_parse_decl(stmt)
            if p is None:
                note("읽지 못한 멤버 선언이 있음")
                continue
            for x in p["decls"]:
                mem.append({"name": x["name"], "type": p["type"], "ptr": x["ptr"], "dims": x["dims"], "bits": x["bits"],
                            "static": "static" in p["quals"]})
        else:
            i += 1
    return mem, bad


def _sx_layout_mem(ctx, sx, mem, kind, rel, consts, depth):
    """멤버 목록의 배치를 계산한다. kind 가 union 이면 모든 멤버가 위치 0 에 놓이고 크기는 가장 큰 멤버의 것이다.
    돌려주는 값: (크기, 노드 목록, 모든 멤버가 1바이트 타입인가, 확정하지 못한 까닭). 까닭이 비어 있지 않으면 앞의 셋은 쓰지 않는다."""
    off, size, nodes, charonly = 0, 0, [], True
    for m in mem:
        if m["static"]:
            continue
        label = m["name"] or "(이름 없는 안쪽 %s)" % ("공용체" if (m.get("inner") or {}).get("kind") == "union" else "구조체")
        if m["bits"] or m["ptr"]:
            return 0, [], False, "멤버 %s 가 %s 여서 위치를 정할 수 없음" % (label, "비트 필드" if m["bits"] else "포인터")
        sub_nodes, inn = None, m.get("inner")
        if inn is not None:
            if inn["kind"] == "enum":
                base, charonly = 4, False
            else:
                if inn["bad"]:
                    return 0, [], False, "멤버 %s 의 안쪽 정의를 읽지 못함(%s)" % (label, inn["bad"][0])
                if depth > 6:
                    return 0, [], False, "안쪽 정의가 너무 깊음"
                base, sn, co, why = _sx_layout_mem(ctx, sx, inn["mem"], inn["kind"], rel, consts, depth + 1)
                if why:
                    return 0, [], False, "멤버 %s 의 안쪽 정의: %s" % (label, why)
                if not base:
                    return 0, [], False, "멤버 %s 의 안쪽 정의에 멤버가 없음" % label
                charonly = charonly and co
                sub_nodes = sn if inn["kind"] == "struct" else []      # 공용체의 안은 필드로 내지 않는다(같은 자리를 여러 뜻으로 읽는다)
        else:
            base = _sx_base_size(m["type"])
            if base is None:
                tname = m["type"].replace("struct ", "").strip()
                se, via = _sx_resolve(ctx, sx, tname, rel)
                if se is None or depth > 4:
                    return 0, [], False, "멤버 %s 의 타입 %s 의 크기를 모름%s" % (label, m["type"], ("(%s)" % via) if (se is None and tname in sx["multi"]) else "")
                if se["kind"] == "union" and not se["bad"]:    # 이름으로 쓴 공용체 타입: 크기만 구하고 안은 필드로 내지 않는다
                    base, _sn, co, why = _sx_layout_mem(ctx, sx, se["mem"], "union", se["rel"], consts, depth + 1)
                    if why or not base or (not co and se["pack"] != 1):
                        return 0, [], False, "멤버 %s 의 타입 %s(공용체)의 크기를 확정하지 못함" % (label, m["type"])
                    charonly, sub_nodes = charonly and co, []
                else:
                    _sx_layout(se, ctx, sx, consts, depth + 1)
                    if not se["ok"]:
                        return 0, [], False, "멤버 %s 의 타입 %s 의 배치를 확정하지 못함" % (label, m["type"])
                    base, charonly, sub_nodes = se["size"], charonly and se["charonly"], se["nodes"]
            elif base != 1:
                charonly = False
        n = 1
        for dim in m["dims"]:
            v = const_value(dim, consts)
            if v is None or v <= 0:
                return 0, [], False, "멤버 %s 의 배열 크기(%s)를 숫자로 확인하지 못함" % (label, dim)
            n *= v
        at = 0 if kind == "union" else off
        if m["name"]:
            nodes.append({"path": m["name"], "off": at, "size": base * n, "array": bool(m["dims"]), "ndims": len(m["dims"]),
                          "char": sub_nodes is None and base == 1, "leaf": sub_nodes is None or bool(m["dims"]) or not sub_nodes})
            if sub_nodes and not m["dims"]:
                nodes += [dict(x, path=m["name"] + "." + x["path"], off=at + x["off"]) for x in sub_nodes]
        elif sub_nodes:
            nodes += [dict(x, off=at + x["off"]) for x in sub_nodes]
        if kind == "union":
            size = max(size, base * n)
        else:
            off += base * n
    return (size if kind == "union" else off), nodes, charonly, ""


def _sx_layout(e, ctx, sx, consts, depth=0):
    """구조체 하나의 멤버 위치를 계산한다. 채움(padding)이 없다고 확인되는 것만 ok 로 둔다:
    모든 멤버가 1바이트 타입(char 계열)이거나, #pragma pack(1) 안에서 정의됐고 모든 멤버의 크기를 안다.
    멤버의 타입이 다른 구조체면 이 정의가 든 파일에서 보이는 정의로 계산한다(_sx_resolve)."""
    if "ok" in e:
        return
    e.update(ok=False, why="", size=None, nodes=[], charonly=True)
    if e["kind"] != "struct":
        e["why"] = "struct 가 아님(%s)" % e["kind"]
        return
    if e["bad"]:
        e["why"] = e["bad"][0]
        return
    size, nodes, charonly, why = _sx_layout_mem(ctx, sx, e["mem"], "struct", e["rel"], consts, depth)
    if why:
        e["why"] = why
        return
    if not nodes:
        e["why"] = "멤버가 없음"
        return
    if not charonly and e["pack"] != 1:
        e["why"] = "char 가 아닌 멤버가 있고 #pragma pack(1) 안이 아니어서 채움(padding)이 있을 수 있음"
        return
    e.update(ok=True, size=size, nodes=nodes, charonly=charonly)


def _sx_sig(e):
    """배치의 지문(크기와 필드의 위치·길이). 두 정의의 배치가 같은지 볼 때 쓴다."""
    return (e.get("size"), tuple((x["path"], x["off"], x["size"]) for x in e.get("nodes") or ()))


def _sx_resolve(ctx, sx, name, rel):
    """파일 rel 에서 이름 name 이 가리키는 구조체 정의를 고른다. 돌려주는 값: (항목 또는 None, 고른 근거 또는 고르지 못한 까닭)
    정의가 하나면 그것이다. 여러 곳이면 같은 파일 -> include 로 닿는 헤더 -> 같은 폴더 -> 가장 가까운 폴더의 순서로 가린다(_pick_by_file).
    그래도 여럿이 남으면, 남은 정의의 배치가 모두 같을 때만 그 가운데 하나를 쓴다."""
    cands = sx["defs"].get(name) or []
    if not cands:
        return None, "정의를 찾지 못함"
    if len(cands) == 1:
        return cands[0], ""
    key = (name, rel)
    if key in sx["_res"]:
        return sx["_res"][key]
    idx, basis = _pick_by_file(ctx, rel, [c["rel"] for c in cands])
    pool = [cands[i] for i in idx]
    if len(pool) == 1:
        out = (pool[0], "같은 이름의 정의 %d곳 가운데 %s" % (len(cands), basis))
    else:
        consts = _sx_consts(ctx)
        for c in pool:
            _sx_layout(c, ctx, sx, consts, 1)
        same_text = len({c["text"] for c in pool}) == 1
        if all(c["ok"] for c in pool) and len({_sx_sig(c) for c in pool}) == 1:
            out = (pool[0], "같은 이름의 정의 %d곳의 배치가 같음%s" % (len(pool), (", " + basis) if basis else ""))
        elif same_text and not any(c["ok"] for c in pool):
            out = (pool[0], "같은 이름의 정의 %d곳의 글이 같음" % len(pool))
        else:
            out = (None, "같은 이름의 정의가 여러 곳에 있고 이 파일에서 보이는 것을 하나로 정하지 못함(%s)"
                   % ", ".join("%s:%d" % (c["rel"], c["line"]) for c in pool[:4]))
    sx["_res"][key] = out
    return out


def _sx_view(ctx, sx, rel):
    """파일 rel 에서 본 구조체 표(파일마다 한 번 만든다). 모양은 _sx_structs 의 것과 같다.
    같은 이름의 정의가 여러 곳에 있으면 이 파일에서 보이는 정의 하나를 by_name 에 넣고, 나머지 정의는 list 에서 뺀다.
    고르지 못한 이름은 amb 에 까닭과 함께 담는다. how 는 고른 근거다."""
    if not rel or not sx.get("multi"):
        return sx
    if rel in sx["_views"]:
        return sx["_views"][rel]
    by, amb, how = dict(sx["by_name"]), {}, {}
    for n in sx["multi"]:
        e, via = _sx_resolve(ctx, sx, n, rel)
        if e is None:
            amb[n] = via
        else:
            by[n], how[n] = e, via
    # 글을 쓸 때 쓰는 이름(names 의 마지막)이 이 파일에서 그 정의를 가리킬 때만 넣는다
    lst = [e for e in sx["all"] if id(e) not in sx["_multi_ids"] or (e["names"] and by.get(e["names"][-1]) is e)]
    ptrs = {}
    for e in sx["all"]:
        for n in e["ptr_names"]:
            if e["names"] and by.get(e["names"][-1]) is e:
                ptrs[n] = e["names"][-1]
    for alias, name in sx["ptr_pairs"]:
        if name in by:
            ptrs.setdefault(alias, name)
    v = dict(sx, by_name=by, list=lst, ptrs=ptrs, amb=amb, how=how, rel=rel)
    sx["_views"][rel] = v
    return v


def _sx_structs(ctx):
    """패키지의 구조체 표(한 번 만든다). 돌려주는 값: {"by_name": {이름: 항목}, "list": [항목], "msizes": {멤버 이름: {크기}}, "defs", "multi", ...}
    항목: {"names", "rel", "line", "pos", "kind", "ok", "why", "size", "nodes": [{"path", "off", "size", "array", "ndims", "char", "leaf"}]}
    by_name 에는 정의가 한 곳뿐인 이름만 넣는다. 같은 이름이 여러 곳에 정의됐으면(multi) 파일마다 보이는 정의가 다르므로
    _sx_view(ctx, sx, 파일)로 그 파일에서 본 표를 만들어 쓴다(0.10.8. 그 전에는 이런 이름을 아예 쓰지 않았다).
    msizes 는 sizeof(x.멤버) 를 풀 때 쓴다(클래스의 멤버 배열도 넣는다)."""
    if getattr(ctx, "_sx_st", None) is not None:
        return ctx._sx_st
    consts, items, defs, msizes = _sx_consts(ctx), [], OrderedDict(), {}
    for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
        try:
            d = get_doc(ctx, r["path"])
        except Exception:
            continue
        if not d.ok or not ("struct" in d.code or "class" in d.code):
            continue
        packs = _sx_packs(d.code)
        blocks, item_of = d.get_blocks(), {}
        for bi, b in enumerate(blocks):
            if b["kind"] != "container":
                continue
            head = d.struct[b["head"]:b["open"]]
            hm = re.search(r"\b(struct|class|union)\b", head)
            if not hm:
                continue
            names, ptr_names = ([b["name"]] if b["name"] else []), []
            tail = re.match(r"([^;{}()]*);", d.struct[b["close"]:b["close"] + 200])
            if re.match(r"\s*typedef\b", head):
                for part in (tail.group(1).split(",") if tail else []):
                    pm = re.match(r"^\s*(\*?)\s*(?:(?:FAR|NEAR|far|near)\s+)?([A-Za-z_]\w*)\s*$", part)
                    if pm and pm.group(1):
                        ptr_names.append(pm.group(2))            # typedef struct {..} NAME, *LPNAME; 의 포인터 별명
                    elif pm and pm.group(2) not in names:
                        names.append(pm.group(2))
            mem, bad = _sx_members(d, b)
            if re.search(r"\b(?:struct|class)\b[^:{]*(?<!:):(?!:)", head):
                bad.insert(0, "상속이 있음(기반 클래스의 멤버가 앞에 놓인다)")
            before = [v for p, v in packs if p < b["open"]]
            e = {"names": names, "rel": r["path"], "line": d.line_of(b["head"]), "pos": b["head"], "end": b["close"], "kind": hm.group(1),
                 "mem": mem, "bad": bad, "pack": before[-1] if before else 0, "ptr_names": ptr_names,
                 "text": " ".join(d.struct[b["open"]:b["close"]].split()),
                 "outer": item_of.get(b["parent"])}             # 이 정의를 품은 구조체(본문 안에서 정의된 것일 때)
            items.append(e)
            item_of[bi] = e
            for n in names:
                defs.setdefault(n, []).append(e)
    multi = OrderedDict((n, v) for n, v in defs.items() if len(v) > 1)
    by_name = {n: v[0] for n, v in defs.items() if len(v) == 1}
    multi_ids = {id(c) for v in multi.values() for c in v}
    # list 는 파일을 정하지 않고 쓰는 목록이다: 같은 이름이 여러 곳에 있는 정의는 넣지 않는다(어느 것이 보이는지 모른다). all 은 전부다
    sx = {"by_name": by_name, "list": [e for e in items if id(e) not in multi_ids], "all": items, "_multi_ids": multi_ids, "msizes": msizes, "dup": set(multi), "ptrs": {}, "macros": set(), "defs": defs, "multi": multi,
          "ptr_pairs": [], "_res": {}, "_views": {}, "_anon_logged": set()}
    for e in items:
        _sx_layout(e, ctx, sx, consts)
    for e in items:
        for m in e["mem"]:
            if m["static"] or m["ptr"] or m["bits"] or m.get("inner") is not None:
                continue
            base = _sx_base_size(m["type"])
            if base is None:
                sub = _sx_resolve(ctx, sx, m["type"].replace("struct ", "").strip(), e["rel"])[0]
                base = sub["size"] if sub is not None and sub.get("ok") else None
            n = 1
            for dim in m["dims"]:
                v = const_value(dim, consts)
                n = None if (n is None or v is None or v <= 0) else n * v
            if base is not None and n is not None:
                msizes.setdefault(m["name"], set()).add(base * n)
    ptrs = sx["ptrs"]
    for e in items:                                            # 포인터 별명 -> 구조체 이름. 따로 적은 typedef NAME* LPNAME; 도 읽는다
        for n in e["ptr_names"]:
            if e["names"] and by_name.get(e["names"][-1]) is e:
                ptrs[n] = e["names"][-1]
    for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
        try:
            code = get_doc(ctx, r["path"]).struct
        except Exception:
            continue
        if "typedef" not in code:
            continue
        for m in re.finditer(r"\btypedef\s+(?:struct\s+)?([A-Za-z_]\w*)\s*\*\s*(?:(?:FAR|NEAR|far|near)\s+)?([A-Za-z_]\w*)\s*;", code):
            sx["ptr_pairs"].append((m.group(2), m.group(1)))
            if m.group(1) in by_name:
                ptrs.setdefault(m.group(2), m.group(1))
    for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
        try:
            sx["macros"].update(re.findall(r"^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)\(", get_doc(ctx, r["path"]).code, re.M))
        except Exception:
            continue
    if multi:
        LOG5.info("구조체 표: 같은 이름의 정의가 여러 곳에 있는 이름 %d개(%s%s). 파일마다 그 파일에서 보이는 정의를 골라 쓴다"
                  % (len(multi), ", ".join("%s %d곳" % (n, len(v)) for n, v in list(multi.items())[:6]), " 외" if len(multi) > 6 else ""))
    ctx._sx_st = sx
    return ctx._sx_st


def _sx_macro_words(ctx):
    """매크로 본문에 나오는 이름들(그 매크로의 인자 이름은 뺀다). 한 번 만든다.
    지역 배열의 이름이 여기에 있으면, 매크로가 그 배열을 이름으로 가리킬 수 있어 이름을 바꾸는 변환을 하지 않는다."""
    if getattr(ctx, "_sx_mw", None) is not None:
        return ctx._sx_mw
    words = set()
    for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
        try:
            code = get_doc(ctx, r["path"]).code
        except Exception:
            continue
        if "define" not in code:
            continue
        for m in re.finditer(r"^[ \t]*#[ \t]*define[ \t]+[A-Za-z_]\w*(\([^)\n]*\))?((?:[^\n\\]|\\\n|\\.)*)", code, re.M):
            params = set(re.findall(r"[A-Za-z_]\w*", m.group(1) or ""))
            words.update(w for w in re.findall(r"(?<!\w)[A-Za-z_]\w*", m.group(2)) if w not in params)
    ctx._sx_mw = words
    return ctx._sx_mw


_SX_PCAST = re.compile(r"\(\s*(?:const\s+)?(?:unsigned\s+|signed\s+)?(?:struct\s+)?[A-Za-z_]\w*\s*\*+\s*\)\s*")
_SX_READERS = frozenset(("atoi", "atol", "atof", "strlen", "strtol", "strtoul", "lstrlen", "_atoi64"))
_SX_SAFE_CALLS = frozenset(_SX_CALLS) | _SX_READERS | frozenset(
    "printf fprintf snprintf _snprintf strcmp strncmp strstr strchr memchr abs labs min max htons htonl ntohs ntohl assert ASSERT VERIFY TRACE "
    "malloc calloc free send recv sendto recvfrom fwrite fread WriteFile ReadFile toupper tolower isdigit isalpha isspace".split())
_SX_ANYCALL_RX = re.compile(r"(?<!\w)([A-Za-z_]\w*)\s*\(")


def _case36(fn, pos, call, body):
    """(0.13.0, 36) 인자 있는 매크로를 펼쳐 커서 값을 센 자리를 확인 사례로 남긴다. S8 이 그 파일의 배치 검사 결과를 덧붙이도록 meta 에도 적는다"""
    rel, line = fn.d.rel, fn.d.line_of(pos)
    seen = fn.ctx.__dict__.setdefault("_case36_seen", set())
    if (rel, line, call) in seen:
        return
    seen.add((rel, line, call))
    LOG5.case(36, "%s:%d 함수 %s: 매크로 호출 '%s' 를 '%s' 로 펼쳐 커서 값을 셈. 매크로 정의와 같은 뜻인지, 이 커서로 만든 offsetof 치환이 맞는지 확인"
              % (rel, line, fn.blk.get("name") or "?", call[:120], body[:120]))
    try:
        cur = fn.ctx.store.get_meta("case36", {}) or {}
        cur.setdefault(rel, []).append("%d줄 %s" % (line, call[:60]))
        fn.ctx.store.set_meta("case36", cur)
    except Exception as ex:                                    # 사례 기록은 보조다. 실패해도 분석은 계속한다
        LOG5.debug("확인 사례를 적지 못함(%s)" % ex)


class _SxFn:
    """함수 하나를 문장 순서대로 따라가며 전문 버퍼의 접근과 겹쳐 보기 포인터를 모은다.
    커서 값: None(모름) 또는 (기준, 정수). 기준 "" 은 버퍼의 처음, "L줄" 은 그 줄에서 시작하는 반복 한 바퀴의 처음이다.
    따라가는 커서는 이 함수의 지역 정수 변수뿐이다(멤버나 전역은 다른 함수가 바꿀 수 있어 따라가지 않는다)."""

    def __init__(self, ctx, d, blk, sx):
        self.ctx, self.d, self.blk, self.sx = ctx, d, blk, sx
        self.macro_hit, self.cur_consts, self.macro_exp = {}, {}, set()                # (0.11.1) 매크로가 바꾼 변수, 커서에 더한 상수식(배치 검사에 쓴다)
        self.log_cases = False                                 # (0.13.0) S5 의 첫 분석만 확인 사례([36])를 남긴다(수정 뒤 다시 읽는 분석은 남기지 않는다)
        self.s, self.consts = d.struct, _sx_consts(ctx)
        self.rows, self.why, self.overlays, self.stride, self.bufs = [], {}, [], {}, {}
        self.ints, self.assigned, self._decls, self.dead = set(), {}, {}, set()
        self.is_c = d.rel.lower().endswith(".c")              # C 파일에는 참조 인자가 없다(함수가 인자를 바꾸지 못한다. 매크로는 바꿀 수 있다)
        head = self.s[blk["head"]:blk["open"]]
        op = head.find("(")
        cl = _match_fwd(head, op, "(", ")", 20000) if op >= 0 else -1
        if cl > op:
            for a, b in _sx_split(head, op + 1, cl):           # 정수 인자도 커서가 될 수 있다(값은 대입된 뒤부터 안다)
                m = re.match(r"^\s*(?:const\s+)?(?:(?:unsigned|signed)\s+)?(?:%s)\s+([A-Za-z_]\w*)\s*(?:=.*)?$" % "|".join(_SX_INT_TYPES),
                             head[a:b], re.S)
                if m:
                    self.ints.add(m.group(1))

    # ---- 선언과 크기
    def decl_of(self, name):
        """이름의 선언(지역 변수와 인자). 돌려주는 값: {"kind", "type", "ptr", "dims", "const"} 또는 None(이 함수에 선언이 없다)"""
        if name in self._decls:
            return self._decls[name]
        info, out = find_decl(self.s, self.blk["close"] - 1, name), None
        if info and info["kind"] in ("local", "param"):
            out = {"kind": info["kind"], "type": info["text"], "ptr": int(info["is_pointer"]), "dims": [],
                   "const": "const" in _decl_before(info["text"], name).split()}   # (0.13.0, 37)
            p = _sx_parse_decl(info["text"])
            for x in (p["decls"] if p else []):
                if x["name"] == name:
                    out.update(type=p["type"], ptr=x["ptr"], dims=x["dims"])
        self._decls[name] = out
        return out

    def local_size(self, name):
        """지역 배열의 바이트 수. 배열이 아니거나 크기를 모르면 None"""
        dc = self.decl_of(name)
        if not dc or dc["ptr"] or not dc["dims"]:
            return None
        n = _sx_base_size(dc["type"])
        for dim in dc["dims"]:
            v = const_value(dim, self.consts)
            n = None if (n is None or v is None or v <= 0) else n * v
        return n

    def decl_struct(self, var):
        """변수(지역 변수, 인자)의 선언에 나온 구조체 항목. 없으면 None"""
        dc = self.decl_of(var)
        for name in re.findall(r"[A-Za-z_]\w*", (dc or {}).get("type", "")):
            if name in self.sx["by_name"]:
                return self.sx["by_name"][name]
        return self.outer_struct(var)[0] if dc is None else None

    def outer_struct(self, var):
        """지역 변수가 아닌 이름(메서드가 속한 클래스의 멤버, 파일 범위 변수)의 (구조체 항목, 선언 정보). 찾지 못하면 (None, None) (0.10.3)"""
        cache = self.__dict__.setdefault("_outer", {})
        if var not in cache:
            e, r = None, None
            try:
                r = lookup_decl(self.ctx, self.d.rel, self.s, self.blk["open"] + 1, var)
            except Exception:
                r = None
            if r and r.get("kind") in ("member", "global"):
                for name in re.findall(r"[A-Za-z_]\w*", str(r.get("text") or "").split("(")[0]):
                    if name in self.sx["by_name"]:
                        e = self.sx["by_name"][name]
                        break
            cache[var] = (e, r)
        return cache[var]

    def sizeof(self, inner):
        t = " ".join(inner.split())
        m = re.match(r"^(?:struct\s+)?([A-Za-z_]\w*)$", t)
        if m:
            name = m.group(1)
            e = self.sx["by_name"].get(name)
            if e is not None:
                return e["size"] if e["ok"] else None
            if name in _SX_SIZES:
                return _SX_SIZES[name]
            v = self.local_size(name)
            if v is not None:
                return v
            dc = self.decl_of(name)
            if dc is not None:                                 # 지역 구조체 변수: sizeof(변수) 는 구조체의 크기다(포인터는 아니다)
                e = self.decl_struct(name)
                return e["size"] if (e is not None and e["ok"] and not dc["ptr"] and not dc["dims"]) else None
            e, r = self.outer_struct(name)                     # 클래스의 멤버나 파일 범위의 구조체 변수: sizeof(변수) 는 구조체의 크기다
            if e is not None and e["ok"] and r and not r.get("is_array") and not r.get("is_pointer"):
                return e["size"]
            sizes = self.sx["msizes"].get(name)                # 클래스의 멤버 배열로 본다. 이름이 같은 멤버의 크기가 모두 같을 때만 쓴다
            return next(iter(sizes)) if sizes and len(sizes) == 1 else None
        if re.match(r"^[A-Za-z_ ]+$", t) and _sx_base_size(t) is not None:
            return _sx_base_size(t)
        t = re.sub(r"^([A-Za-z_]\w*)\s*(?:\[[^\[\]]*\]\s*)+(?=(?:->|\.))", r"\1", t)     # 구조체 배열의 요소: arr[i].필드 -> arr.필드
        m = re.match(r"^([A-Za-z_]\w*)\s*(?:->|\.)\s*([A-Za-z_][\w.\s>-]*)$", t)
        if m:
            path = re.sub(r"\s*(?:->|\.)\s*", ".", m.group(2).strip())
            e = self.decl_struct(m.group(1))
            if e is not None and e["ok"]:
                for x in e["nodes"]:
                    if x["path"] == path:
                        return x["size"]
            sizes = self.sx["msizes"].get(path.split(".")[-1])
            return next(iter(sizes)) if sizes and len(sizes) == 1 else None
        return None

    def ev(self, expr, env):
        """정수 식의 값. None(모름) 또는 (기준, 정수)"""
        t = expr
        if "offsetof" in t or "->" in t:                       # (0.11.0) offsetof(T, 필드), sizeof(((T*)0)->필드): 배치 값으로
            t = _sx_ev_fields(self.sx, t)
            if t is None:
                return None
        for _ in range(6):
            m = re.search(r"\bsizeof\s*\(([^()]*)\)", t)
            if not m:
                break
            v = self.sizeof(m.group(1))
            if v is None:
                return None
            t = t[:m.start()] + str(v) + t[m.end():]
        t = re.sub(r"\(\s*(?:unsigned\s+)?(?:%s)\s*\)" % "|".join(_SX_INT_TYPES), "", t)
        names, tag = {}, ""
        for n in set(re.findall(r"(?<!\w)[A-Za-z_]\w*", t)):
            if n in env:
                v = env[n]
                if v is None:
                    return None
                if v[0]:
                    if tag or re.search(r"[*/]", t) or re.search(r"-\s*%s\b" % re.escape(n), t):
                        return None
                    tag = v[0]
                names[n] = v[1]
            elif n in self.consts:
                names[n] = self.consts[n]
            else:
                return None
        val = const_value(t, names)
        return None if val is None else (tag, val)

    # ---- 버퍼의 위치를 가리키는 꼴
    def base_at(self, a, b):
        """s[a:b] 가 (캐스트와 괄호를 벗기면) 이름 하나인가. 그 이름 또는 None"""
        s = self.s
        a, b = _sx_trim(s, a, b)
        for _ in range(4):
            if a < b and s[a] == "(":
                if _match_fwd(s, a, "(", ")", 4000) == b - 1:
                    a, b = _sx_trim(s, a + 1, b - 1)
                    continue
                cm = _SX_PCAST.match(s, a, b)
                if cm:
                    a, b = _sx_trim(s, cm.end(), b)
                    continue
            break
        return "".join(s[a:b].split()) if re.match(r"^%s$" % _SX_CHAIN, s[a:b]) else None

    def pos_form(self, a, b):
        """s[a:b] 가 버퍼의 위치를 가리키는 꼴인가. 돌려주는 값: (버퍼 이름, 위치 식 또는 None, 꼴) 또는 None
        꼴: index(&buf[식]), offset(buf + 식), whole(buf)"""
        s = self.s
        a, b = _sx_trim(s, a, b)
        while a < b and s[a] == "(" and _match_fwd(s, a, "(", ")", 4000) == b - 1:
            a, b = _sx_trim(s, a + 1, b - 1)
        if a >= b:
            return None
        if s[a] == "&":
            m = re.match(r"&\s*(%s)\s*\[" % _SX_CHAIN, s[a:b])
            if m:
                op = a + m.end() - 1
                if _match_fwd(s, op, "[", "]", 4000) == b - 1:
                    return "".join(m.group(1).split()), s[op + 1:b - 1], "index"
            return None
        depth = 0
        for i in range(a, b):
            ch = s[i]
            if ch in "([":
                depth += 1
            elif ch in ")]":
                depth -= 1
            elif depth:
                continue
            elif ch == "+" and s[i + 1:i + 2] != "+" and s[i - 1:i] != "+":
                name = self.base_at(a, i)
                return (name, s[i + 1:b], "offset") if name else None
            elif (ch == "-" and s[i + 1:i + 2] == ">") or (ch == ">" and s[i - 1:i] == "-"):
                continue
            elif ch in "-*/%<>=!&|?:,+":
                return None
        name = self.base_at(a, b)
        return (name, None, "whole") if name else None

    def add_row(self, pos, a, b, direction, buf, off, form, length, peer, call, tags, note="", nul=False, voidp=False, lspan=None):
        self.rows.append({"pos": pos, "line": self.d.line_of(pos), "a": a, "b": b, "dir": direction, "buf": buf, "off": off, "form": form,
                          "len": length, "peer": " ".join(peer.split())[:60], "call": call, "tags": list(tags), "note": note,
                          "nul": nul, "voidp": voidp, "lspan": lspan})

    def reason(self, expr, env):
        for n in re.findall(r"(?<!\w)[A-Za-z_]\w*", expr or ""):
            if n in env and env[n] is None:
                return "커서 %s 의 값을 모름(%s)" % (n, self.why.get(n, "값 모름"))
        rest = re.sub(r"\bsizeof\s*\([^()]*\)", "", expr or "")
        if re.search(r"[A-Za-z_]\w*\s*\(", rest):
            return "위치 식에 함수 호출이 있음(실행 중에 정해지는 값)"
        for n in re.findall(r"(?<!\w)[A-Za-z_]\w*", rest):
            if n not in env and n not in self.consts and n not in _SX_INT_TYPES:
                if n in self.ints:
                    return "커서 %s 의 값을 모름(값이 정해지기 전에 쓰임)" % n
                return "위치 식의 %s 이(가) 이 함수의 지역 정수 변수나 상수가 아님" % n
        return "위치 식을 계산하지 못함(%s)" % " ".join((expr or "").split())[:40]

    def assign(self, name, val, env, why):
        if name not in self.ints:
            return
        if name in self.dead:                                 # 주소를 넘긴 변수는 다른 곳에서 바뀔 수 있다. 다시 따라가지 않는다
            env[name] = None
            return
        env[name] = val
        if val is None:
            self.why[name] = why

    # ---- 문장 하나
    def stmt(self, a, b, env, tags, access_only=False):
        """문장 하나(s[a:b], 세미콜론 제외): 접근과 겹쳐 보기 포인터를 모으고 커서 값을 갱신한다.
        access_only: 조건식(if, switch, while 의 괄호 안). 접근만 모으고 커서 값은 바꾸지 않는다(0.11.0)"""
        s = self.s
        t = s[a:b]
        n0 = len(self.rows)
        handled = set()                                        # 이 문장에서 값의 변화를 읽어 낸 변수
        for v in re.findall(r"(?<![\w+])\+\+\s*([A-Za-z_]\w*)", t):
            handled.add(v)
            if env.get(v) is not None:
                env[v] = (env[v][0], env[v][1] + 1)
        om = _SX_OVL_RX.match(t)                              # 겹쳐 보기: T* p = (T*)버퍼위치;
        tname = (om.group("t1") or om.group("t2")) if om else None
        if om is None or tname not in self.sx["by_name"]:
            om = _SX_OVL2_RX.match(t)                         # 포인터 별명으로 겹쳐 보기: LPT p = (LPT)버퍼위치;
            tname = self.sx["ptrs"].get(om.group("pt")) if om else None
        if om:
            if tname in self.sx["by_name"]:
                pf = self.pos_form(a + om.start("expr"), a + om.end("expr"))
                if pf:
                    off = ("", 0) if pf[1] is None else self.ev(pf[1], env)
                    k = block_at(self.blocks, a)
                    self.overlays.append({"var": om.group("var"), "type": tname, "buf": pf[0], "off": off, "pos": a, "line": self.d.line_of(a),
                                          "end": self.blocks[k]["close"] if k >= 0 else self.blk["close"],
                                          "const": bool(re.search(r"\bconst\b", om.group("decl") or "")), "uses": 0})
        am = re.match(r"\s*(?:(?:const\s+)?(?:struct\s+)?[A-Za-z_]\w*\s*\*\s*(?:const\s+)?)?([A-Za-z_]\w*)\s*=(?!=)", t)
        if am:
            self.assigned.setdefault(am.group(1), []).append(a)
        seen = set()
        for m in _SX_CALL_RX.finditer(t):                     # 접근: 메모리·문자열 함수의 인자
            op = a + m.end() - 1
            cl = _match_fwd(s, op, "(", ")", 20000)
            if cl < 0 or cl > b:
                continue
            seen.add(a + m.start(1))
            args = _sx_split(s, op + 1, cl)
            wr, rd, ln, nul, voidp = _SX_CALLS[m.group(1)]
            length, note = None, ""
            if isinstance(ln, int) and ln < len(args):
                v = self.ev(s[args[ln][0]:args[ln][1]], env)
                length = v[1] if v is not None and not v[0] else None
            elif ln == "fmt" and len(args) > 1:
                lit = _c_literals(self.d.text[args[1][0]:args[1][1]])
                length = _lit_min_len(lit, self.d.codec, True) if lit else None
                note = "형식의 최소 길이"
            elif ln == "lit" and len(args) > 1:
                lit = _c_literals(self.d.text[args[1][0]:args[1][1]])
                length = _lit_min_len(lit, self.d.codec, False) if lit else None
            for k in wr + rd:
                if k >= len(args):
                    continue
                pf = self.pos_form(args[k][0], args[k][1])
                if pf is None:
                    continue
                buf, expr, form = pf
                others = [s[x:y] for x, y in args[2:]] if ln == "fmt" else [s[args[j][0]:args[j][1]] for j in (wr + rd) if j != k and j < len(args)]
                off = ("", 0) if expr is None else self.ev(expr, env)
                sa, sb = _sx_trim(s, args[k][0], args[k][1])
                self.add_row(a + m.start(1), sa, sb, "W" if k in wr else "R", buf, off, form, length, ", ".join(others), m.group(1), tags,
                             note if off is not None else self.reason(expr, env), nul and k in wr, voidp,
                             lspan=_sx_trim(s, args[ln][0], args[ln][1]) if isinstance(ln, int) and ln < len(args) else None)
        for m in _SX_ANYCALL_RX.finditer(t):                  # 접근: 그 밖의 함수에 위치를 넘김(길이를 모른다)
            name = m.group(1)
            if a + m.start(1) in seen or name in _SX_CALLS or name in _CALL_SKIP or name in _CPP_WORDS:
                continue
            op = a + m.end() - 1
            cl = _match_fwd(s, op, "(", ")", 20000)
            if cl < 0 or cl > b:
                continue
            risky = name not in _SX_SAFE_CALLS and (not self.is_c or name in self.sx["macros"])
            whole = not t[:m.start(1)].strip() and s[cl + 1:b].strip() in ("", ";")
            if risky and whole and self.macro_simple(name, True, [s[x:y].strip() for x, y in _sx_split(s, op + 1, cl)]):
                risky = False                                  # (0.12.3, D-15) 문장 전체가 펼치면 '변수 += 상수' 꼴인 매크로: 아래 커서 갱신이 펼쳐서 센다
                                                               # (0.13.0) 문장의 일부(x = STEP(n, 5) 등)면 아래에서 펼치지 않으므로 지금처럼 값 모름
            for x, y in _sx_split(s, op + 1, cl):
                bare = s[x:y].strip()
                if risky and bare in self.ints and bare in env:    # 변수를 그대로 넘긴다: 참조 인자나 매크로가 값을 바꿀 수 있다
                    self.assign(bare, None, env, "함수 %s 에 넘긴 뒤(참조 인자나 매크로가 값을 바꿀 수 있음)" % name)
                    handled.add(bare)
                pf = self.pos_form(x, y)
                if pf is None or pf[2] == "whole":
                    continue
                off = self.ev(pf[1], env)
                sa, sb = _sx_trim(s, x, y)
                self.add_row(a + m.start(1), sa, sb, "R" if name in _SX_READERS else "?", pf[0], off, pf[2], None, "", name, tags,
                             ("함수 %s 에 넘김(길이를 모름)" % name) if off is not None else self.reason(pf[1], env))
        m = re.match(r"\s*(%s)\s*\[(.*?)\]\s*(?:[-+*/%%&|^]|<<|>>)?=(?!=)(.*)$" % _SX_CHAIN, t, re.S)   # 접근: 요소 하나에 직접 쓰기(복합 대입 포함, 0.11.0)
        if m and "[" not in m.group(1):
            expr = m.group(2)
            clean = re.sub(r"\+\+|--", "", expr)
            off = self.ev(clean, env)
            sa = a + m.start(1)
            self.add_row(sa, sa, a + m.end(2) + 1, "W", "".join(m.group(1).split()), off, "elem" + ("(증감)" if clean != expr else ""), 1,
                         m.group(3), "=", tags, "" if off is not None else self.reason(clean, env))
        taken = [(r["a"], r["b"]) for r in self.rows[n0:]]
        is_decl = bool(re.match(r"\s*(?:(?:static|const|volatile|register|unsigned|signed|struct|union)\s+)*[A-Za-z_]\w*(?:\s*\*)*\s+[A-Za-z_]\w*\s*[\[=,;(]", t)) \
            and not re.match(r"\s*(?:return|case|goto|else|delete|throw)\b", t)
        szs = []
        for sm in re.finditer(r"\bsizeof\s*\(", t):              # sizeof 안의 이름은 실행되지 않는다(sizeof(buf[0]) 은 접근이 아니다)
            cz = _match_fwd(s, a + sm.end() - 1, "(", ")", 4000)
            if cz > 0:
                szs.append((a + sm.end() - 1, cz))
        for em in re.finditer(r"(?<![\w.>])(%s)\s*\[" % _SX_CHAIN, t):   # (0.11.0) 접근: 요소 하나를 읽기(buf[N] == 'Q' 등). 위치를 아는 것만
            sa = a + em.start(1)
            if any(x < sa < y for x, y in szs):
                continue
            op = a + em.end() - 1
            cl = _match_fwd(s, op, "[", "]", 4000)
            if cl < 0 or cl >= b or any(x <= sa < y or sa <= x <= cl for x, y in taken):
                continue
            if s[max(a, sa - 2):sa].rstrip().endswith("&") or re.search(r"(?:\+\+|--)\s*$", s[a:sa]):
                continue                                       # 주소(&buf[N])나 증감의 대상은 읽기가 아니다
            if is_decl and re.search(r"(?:^|[\w*&,])\s*$", s[a:sa]):
                continue                                       # 선언의 이름(char buf[256];, char a[4], b[8];)
            if re.match(r"\s*(?:(?:[-+*/%&|^]|<<|>>)?=(?!=)|\+\+|--|\[)", s[cl + 1:b]):
                continue                                       # 쓰기, 증감, 다차원 첨자
            expr = s[op + 1:cl]
            if re.search(r"\+\+|--|=", expr):
                continue
            off = self.ev(expr, env)
            if off is None:
                continue                                       # 위치를 모르는 요소 읽기(검사합 반복 등)는 행으로 두지 않는다(sLLM 에 보내지 않게)
            self.add_row(sa, sa, cl + 1, "R", "".join(em.group(1).split()), off, "elem", 1, "", "[]", tags, "")
            taken.append((sa, cl + 1))
        if access_only:
            return
        # ---- 커서 갱신
        u = " ".join(t.split())
        xm = re.fullmatch(r"([A-Za-z_]\w*)\s*(\(\s*\))?\s*;?", u)
        xa = None if xm else re.fullmatch(r"([A-Za-z_]\w*)\s*\((.*)\)\s*;?", u)
        if xa and _match_fwd(u, xa.start(2) - 1, "(", ")", 20000) != xa.end(2):
            xa = None                                          # (0.13.0) F(a) + G(b) 처럼 첫 괄호가 끝까지 가지 않으면 매크로 하나가 아니다
        if xa:                                                 # (0.12.3, D-15) 인자 있는 매크로 하나: 인자를 넣어 펼친 본문이 정해진 꼴이면
            inner = xa.group(2)
            body = self.macro_simple(xa.group(1), True, [inner[x:y].strip() for x, y in _sx_split(inner, 0, len(inner))])
            if body:
                if self.log_cases:
                    _case36(self, a, u, body)
                u = t = body
                self.macro_exp.add(xa.group(1))
        if xm:                                                 # (0.11.4) 문장이 인자 없는 매크로 하나다: 본문이 커서를 상수만큼 바꾸는 꼴이면 펼친다
            body = self.macro_simple(xm.group(1), bool(xm.group(2)))
            if body:
                u = t = body
                self.macro_exp.add(xm.group(1))
        dm = re.match(r"^(?:(?:static|const|register)\s+)*(?:(?:unsigned|signed)\s+)?(?:%s)\s+(.+)$" % "|".join(_SX_INT_TYPES), u)
        if dm and "(" not in dm.group(1).split("=")[0]:
            for x, y in _sx_split(dm.group(1), 0, len(dm.group(1))):
                pm = re.match(r"^\s*([A-Za-z_]\w*)\s*(?:=\s*(.+))?$", dm.group(1)[x:y])
                if pm:
                    self.ints.add(pm.group(1))
                    self.assign(pm.group(1), self.ev(pm.group(2), env) if pm.group(2) else None, env,
                                "초기값 없음" if not pm.group(2) else "계산식이나 함수의 결과")
            return
        am = re.match(r"^([A-Za-z_]\w*)\s*=(?!=)\s*(.+)$", u)
        if am:
            handled.add(am.group(1))
            v0 = self.ev(am.group(2), env)
            if v0 is not None and not v0[0] and not _SX_LIT.match(am.group(2)):
                self.cur_consts.setdefault(am.group(1), []).append((am.group(2).strip(), v0[1]))
            self.assign(am.group(1), v0, env, "계산식이나 함수의 결과")
        am = re.match(r"^([A-Za-z_]\w*)\s*([+-])=\s*(.+)$", u)
        if am:
            handled.add(am.group(1))
            v, cur = self.ev(am.group(3), env), env.get(am.group(1))
            if v is not None and not v[0] and not _SX_LIT.match(am.group(3)):
                self.cur_consts.setdefault(am.group(1), []).append((am.group(3).strip(), v[1]))
            ok = v is not None and not v[0] and cur is not None
            self.assign(am.group(1), (cur[0], cur[1] + (v[1] if am.group(2) == "+" else -v[1])) if ok else None, env,
                        "증가량이 상수가 아님(실행 중에 정해지는 길이)" if cur is not None else self.why.get(am.group(1), "값 모름"))
        for v in re.findall(r"\b([A-Za-z_]\w*)\s*\+\+", t):
            handled.add(v)
            if env.get(v) is not None:
                env[v] = (env[v][0], env[v][1] + 1)
        for v in re.findall(r"\b([A-Za-z_]\w*)\s*--|--\s*([A-Za-z_]\w*)", t):
            n = v[0] or v[1]
            handled.add(n)
            if env.get(n) is not None:
                env[n] = (env[n][0], env[n][1] - 1)
        for v in re.findall(r"&\s*([A-Za-z_]\w*)\s*(?:[,);]|$)", t):
            if v in self.ints:                                 # 주소를 넘겼거나 포인터에 담았다: 그 뒤로는 따라가지 않는다
                self.assign(v, None, env, "주소를 다른 곳에 넘긴 뒤")
                self.dead.add(v)
                self.why[v] = "주소를 다른 곳에 넘긴 뒤"
        for v in self.modified(a, b):                          # 위에서 읽어 내지 못한 꼴로 값이 바뀌었다(매크로 뒤에 붙은 문장, 쉼표 식 등)
            if v in self.ints and v not in handled:
                self.assign(v, None, env, ("매크로 %s 가 값을 바꿈" % self.macro_hit[v]) if v in self.macro_hit else "읽지 못한 꼴의 대입")

    # ---- 문장을 순서대로
    def modified(self, a, b):
        t = self.s[a:b]
        out = set(re.findall(r"\b([A-Za-z_]\w*)\s*(?:\+\+|--|[-+*/|&]?=(?!=))", t))
        out.update(re.findall(r"(?:\+\+|--)\s*([A-Za-z_]\w*)", t))
        mm = self.macro_mods(t)                                # (0.11.1) 인자로 받지 않고 본문에서 이름으로 바꾸는 매크로(#define NEXT4 nPos += 4)
        for v, mac in mm.items():
            self.macro_hit[v] = mac
        out.update(mm)
        return out

    def macro_simple(self, name, call, args=None):
        """(0.11.4) 인자 없는 매크로 name 의 본문이 '변수 += 식', '변수 -= 식', '변수++', '++변수' 하나뿐이면 그 글, 아니면 None.
        정의가 여럿이고 본문이 다르면 펼치지 않는다. 본문이 또 그런 매크로 하나면 세 단계까지 따라간다.
        (0.12.3, D-15) args 를 주면 인자 있는 매크로도 본다: 인자 이름을 넘긴 글로 바꾼 본문이 위 꼴이고, 바뀌는 쪽이 맨 이름일 때만"""
        defs = _sx_defines(self.ctx)
        for _k in range(3):
            if call and args:
                cands = []
                for ps, b in defs["fn"].get(name, []):
                    if len(ps) != len(args) or any(p == "..." for p in ps):
                        return None
                    for p, a in zip(ps, args):
                        b = re.sub(r"(?<![\w$])%s(?![\w$])" % re.escape(p), "(%s)" % a, b)
                    for _j in range(4):                        # 맨 이름·수를 둘러싼 괄호를 벗긴다((nPos) += (7) -> nPos += 7)
                        b = re.sub(r"\(\s*([A-Za-z_]\w*|\d+)\s*\)", r"\1", b)
                    cands.append(b)
                args = None
            elif call:
                cands = [b for ps, b in defs["fn"].get(name, []) if not ps]
                if len(cands) != len(defs["fn"].get(name, [])):
                    return None
            else:
                cands = list(defs["obj"].get(name, []))
            if not cands or len({" ".join(b.split()) for b in cands}) != 1:
                return None
            b = " ".join(mask_code(cands[0])[0].split()).strip().rstrip(";").strip()
            while b.startswith("(") and b.endswith(")") and _match_fwd(b, 0, "(", ")", 4000) == len(b) - 1:
                b = b[1:-1].strip()
            if ";" in b or "," in b:
                return None
            if re.fullmatch(r"[A-Za-z_]\w*\s*[+-]=\s*[^=].*|[A-Za-z_]\w*\s*(?:\+\+|--)|(?:\+\+|--)\s*[A-Za-z_]\w*", b):
                return b
            xm = re.fullmatch(r"([A-Za-z_]\w*)\s*(\(\s*\))?", b)
            if not xm:
                return None
            name, call = xm.group(1), bool(xm.group(2))
        return None

    def macro_mods(self, t):
        """(0.11.1) 문장에 쓰인 매크로의 본문이 바꾸는 변수 {변수: 매크로 이름}. 본문 안의 매크로도 세 단계까지 펼쳐 본다.
        매크로의 인자로 받은 이름은 여기서 보지 않는다(호출에 넘긴 커서는 따로 값을 모름으로 둔다)."""
        defs = _sx_defines(self.ctx)
        names = set(re.findall(r"[A-Za-z_]\w*", t))
        todo = [(n, n) for n in names if n in defs["obj"] or n in defs["fn"]]
        out, seen, depth = {}, set(), 0
        while todo and depth < 4:
            nxt = []
            for n, root in todo:
                if n in seen:
                    continue
                seen.add(n)
                params = {p for ps, _b in defs["fn"].get(n, []) for p in ps}
                for body in list(defs["obj"].get(n, [])) + [b for _p, b in defs["fn"].get(n, [])]:
                    bm = mask_code(body)[0]
                    for v in set(re.findall(r"\b([A-Za-z_]\w*)\s*(?:\+\+|--|[-+*/|&]?=(?!=))", bm)) | set(re.findall(r"(?:\+\+|--)\s*([A-Za-z_]\w*)", bm)):
                        if v not in params:
                            out.setdefault(v, root)
                    nxt += [(x, root) for x in set(re.findall(r"[A-Za-z_]\w*", bm)) if x in defs["obj"] or x in defs["fn"]]
            todo, depth = nxt, depth + 1
        return out

    def skip_stmt(self, i, end):
        """i 에서 시작하는 문장 하나(제어문이면 그 본문까지)가 끝난 다음 위치"""
        s, depth = self.s, 0
        while i < end:
            c = s[i]
            if c in "([":
                depth += 1
            elif c in ")]":
                depth -= 1
            elif c == "{" and depth == 0:
                c2 = _match_fwd(s, i, "{", "}", 400000)
                return (c2 + 1) if c2 > 0 else end
            elif c == ";" and depth == 0:
                return i + 1
            i += 1
        return end

    def body_span(self, i, end):
        """i 뒤에 오는 본문(블록 또는 문장 하나)의 (시작, 끝, 다음 위치)"""
        s = self.s
        while i < end and s[i].isspace():
            i += 1
        if i < end and s[i] == "{":
            c = _match_fwd(s, i, "{", "}", 400000)
            c = end - 1 if c < 0 else c
            return i + 1, c, c + 1
        nxt = self.skip_stmt(i, end)
        return i, nxt, nxt

    def join(self, env, branches, why):
        for n in set().union(*[set(e) for e in branches]) | set(env):
            vals = {e.get(n, env.get(n)) for e in branches}
            if len(vals) == 1:
                env[n] = vals.pop()
            else:
                self.assign(n, None, env, why)

    def walk(self, i, end, env, tags, single=False, sw=None):
        """s[i:end] 의 문장을 순서대로 처리한다. 돌려주는 값: (다음 위치, 이 구간이 건너뛰기(return 등)로 끝났는가)
        sw 는 이 구간이 switch 의 본문일 때 switch 에 들어올 때의 커서 값이다(case 마다 그 값에서 다시 시작한다)."""
        s, jumped = self.s, False
        while i < end:
            while i < end and (s[i].isspace() or s[i] == ";"):
                i += 1
            if i >= end:
                break
            if s[i] == "{":
                c = _match_fwd(s, i, "{", "}", 400000)
                c = end - 1 if c < 0 else c
                _x, jumped = self.walk(i + 1, c, env, tags)
                i = c + 1
            else:
                km = _SX_KW.match(s, i)
                kw = km.group(1) if km else ""
                if kw in ("if", "while", "for", "switch"):
                    op = s.find("(", km.end(), end)
                    cl = _match_fwd(s, op, "(", ")", 20000) if op >= 0 else -1
                    if cl < 0 or cl > end:
                        i = self.skip_stmt(i, end)
                        continue
                    line = self.d.line_of(i)
                    if kw in ("if", "switch"):                 # (0.11.0) 조건식 안의 접근(if (memcmp(buf, ..)), buf[N] == ..)도 모은다
                        self.stmt(op + 1, cl, dict(env), tags, access_only=True)
                    if kw != "for":
                        for n in self.modified(op + 1, cl):
                            if n in env:
                                self.assign(n, None, env, "조건식 안의 대입")
                    if kw == "if":
                        e1 = dict(env)
                        nxt, j1 = self.walk(cl + 1, end, e1, tags + ["if"], single=True)
                        branches, k = ([] if j1 else [e1]), nxt
                        em = re.match(r"\s*else\b", s[nxt:end])
                        if em:
                            e2 = dict(env)
                            k, j2 = self.walk(nxt + em.end(), end, e2, tags + ["else"], single=True)
                            if not j2:
                                branches.append(e2)
                        else:
                            branches.append(dict(env))
                        if branches:
                            self.join(env, branches, "분기에 따라 값이 다름(%d번째 줄의 if)" % line)
                        jumped = not branches
                        i = k
                    else:
                        a0, b0, nxt0 = self.body_span(cl + 1, end)
                        head_mods = set()
                        if kw == "for":
                            semi, depth = -1, 0
                            for q in range(op + 1, cl):
                                if s[q] in "([":
                                    depth += 1
                                elif s[q] in ")]":
                                    depth -= 1
                                elif s[q] == ";" and depth == 0:
                                    semi = q
                                    break
                            if semi > 0:
                                self.stmt(op + 1, semi, env, tags)
                                head_mods = self.modified(semi + 1, cl)
                        mods = self.modified(a0, b0) | head_mods
                        tag = "L%d" % line
                        if kw != "switch":
                            for n in mods:
                                if n in env:
                                    env[n] = (tag, 0)
                        e1 = dict(env)
                        if kw == "while":                      # (0.11.0) 반복 조건식 안의 접근(반복마다 읽는다)
                            self.stmt(op + 1, cl, dict(e1), tags + ["loop:%d" % line], access_only=True)
                        self.walk(a0, b0, e1, tags + [("loop:%d" % line) if kw != "switch" else "switch"], sw=dict(env) if kw == "switch" else None)
                        steady = not re.search(r"\b(?:continue|break|goto|return)\b", s[a0:b0])
                        for n in mods:
                            if n not in env:
                                continue
                            if kw != "switch" and n not in head_mods:
                                self.stride[(tag, n)] = e1[n][1] if (steady and e1.get(n) is not None and e1[n][0] == tag) else None
                            self.assign(n, None, env, ("반복 뒤(%d번째 줄)" if kw != "switch" else "switch 뒤(%d번째 줄)") % line)
                        i, jumped = nxt0, False
                elif kw == "do":
                    a0, b0, nxt0 = self.body_span(km.end(), end)
                    for n in self.modified(a0, b0):
                        if n in env:
                            self.assign(n, None, env, "반복 안(do)")
                    self.walk(a0, b0, env, tags + ["loop:do"])
                    q = s.find(";", nxt0, end)
                    i = (q + 1) if q >= 0 else end
                elif kw in ("case", "default"):
                    q = s.find(":", i, end)
                    i = (q + 1) if q >= 0 else end
                    if sw is not None and jumped:              # 앞 갈래가 break 로 끝났다: switch 에 들어올 때의 값에서 다시 시작한다
                        env.clear()
                        env.update(sw)
                    elif sw is not None:                       # 앞 갈래에서 이어져 내려올 수도 있다: 값이 다르면 모른다
                        self.join(env, [dict(env), dict(sw)], "switch 의 갈래가 이어짐(%d번째 줄)" % self.d.line_of(i))
                    else:                                      # switch 본문의 맨 바깥이 아닌 곳의 case: 따라가지 않는다
                        for n in list(env):
                            self.assign(n, None, env, "case 뒤(들어오는 길을 모름)")
                    jumped = False
                elif kw == "else":                             # 짝을 못 찾은 else: 낱말만 건너뛴다
                    i = km.end()
                else:
                    lm = re.match(r"[A-Za-z_]\w*\s*:(?!:)", s[i:i + 80]) if not kw else None
                    if lm:                                     # 레이블: goto 로 들어올 수 있으므로 여기서부터는 커서 값을 모른다
                        for n in list(env):
                            self.assign(n, None, env, "레이블 뒤(goto 로 들어올 수 있음, %d번째 줄)" % self.d.line_of(i))
                        i += lm.end()
                        continue
                    tm = re.match(r"(?:try|__try|TRY)\s*\{", s[i:i + 12])
                    if tm:                                     # try 블록: 안은 순서대로 읽고, 끝난 뒤에는 안에서 바뀐 값을 모른다(중간에 빠져나올 수 있다)
                        op2 = i + tm.end() - 1
                        c2 = _match_fwd(s, op2, "{", "}", 400000)
                        c2 = end - 1 if c2 < 0 else c2
                        mods2 = self.modified(op2, c2)
                        self.walk(op2 + 1, c2, env, tags + ["try"])
                        for n in mods2:
                            if n in env:
                                self.assign(n, None, env, "try 블록 뒤(%d번째 줄)" % self.d.line_of(i))
                        i, jumped = c2 + 1, False
                        continue
                    nxt0 = self.skip_stmt(i, end)
                    b0 = nxt0 - 1 if (nxt0 <= end and s[nxt0 - 1:nxt0] == ";") else nxt0
                    if "{" in s[i:b0]:                         # 블록이 낀 문장(catch, 지역 구조체 정의, 람다 등)은 읽지 않는다. 안에서 바뀐 값은 모른다
                        for n in self.modified(i, nxt0):
                            if n in env:
                                self.assign(n, None, env, "읽지 않은 블록 안에서 바뀜(%d번째 줄)" % self.d.line_of(i))
                        i, jumped = nxt0, False
                        continue
                    self.stmt(i, b0, env, tags)
                    jumped = kw in ("return", "break", "continue", "goto")
                    i = nxt0
            if single:
                break
        return i, jumped

    def top_stmt(self, pos):
        """pos 를 품은 함수 본문 맨 바깥 문장의 시작 위치. else, catch, while 로 이어지는 덩어리는 한 문장으로 본다."""
        s, i, end = self.s, self.blk["open"] + 1, self.blk["close"] - 1
        start = None
        while i < end:
            while i < end and (s[i].isspace() or s[i] == ";"):
                i += 1
            if i >= end:
                break
            nxt = self.skip_stmt(i, end)
            if start is None or not re.match(r"(?:else|catch|while)\b", s[i:i + 6]):
                start = i
            if pos < nxt:
                return start
            i = nxt
        return start

    def run(self, blocks):
        self.blocks = blocks
        self.walk(self.blk["open"] + 1, self.blk["close"] - 1, {}, [])
        n_off, n_call, n_strong = {}, {}, {}
        for r in self.rows:
            if r["form"] != "whole":
                n_off[r["buf"]] = n_off.get(r["buf"], 0) + 1
                if r["call"] != "[]":
                    n_strong[r["buf"]] = n_strong.get(r["buf"], 0) + 1
            if r["form"] in ("index", "offset") and r["call"] in _SX_CALLS:
                n_call[r["buf"]] = n_call.get(r["buf"], 0) + 1
        over = {o["buf"] for o in self.overlays}
        keep = {}
        for buf, n in n_off.items():
            if not ((n >= 2 and n_call.get(buf)) or buf in over):   # 위치를 준 접근이 2곳 이상이고 그 가운데 메모리·문자열 함수가 있거나, 이미 겹쳐 보는 버퍼
                continue
            base = re.split(r"->|\.", buf)[-1]
            dc = self.decl_of(buf) if base == buf else None
            if dc is not None:
                is_ptr = (dc["ptr"] == 1 and not dc["dims"]) or (not dc["ptr"] and len(dc["dims"]) == 1) or \
                         (not dc["ptr"] and not dc["dims"] and re.search(r"\b(?:LPSTR|LPCSTR|PBYTE|LPBYTE|PCHAR|PUCHAR|LPVOID|PVOID)\b", dc["type"]))
                if _SX_CHARLIKE.search(dc["type"]) and is_ptr:
                    keep[buf] = {"kind": dc["kind"], "const": dc["const"] or "LPCSTR" in dc["type"], "size": self.local_size(buf)}
                continue
            g = _global_index(self.ctx).get(base) if base == buf else None
            if g:
                p = _sx_parse_decl(g[0][1])
                x = next((y for y in (p["decls"] if p else []) if y["name"] == base), None)
                if x and _SX_CHARLIKE.search(p["type"]) and (x["ptr"] + len(x["dims"])) == 1:
                    keep[buf] = {"kind": "global", "const": "const" in p["quals"], "size": None}
                continue
            keep[buf] = {"kind": "member", "const": False, "size": None}   # 멤버로 보인다. 타입은 확인하지 못했다
        for buf in keep:                                       # (0.11.0) 요소 읽기를 빼면 기준(위치를 준 접근 2곳)에 못 미치는 버퍼: 텍스트 버퍼일 수 있다
            keep[buf]["weak"] = not ((n_strong.get(buf, 0) >= 2 and n_call.get(buf)) or buf in over)
        self.bufs = keep
        rows = [r for r in self.rows if r["buf"] in keep]
        for r in rows:                                         # 이름만 준 인자: 길이가 버퍼 크기보다 작으면 위치 0 의 필드다
            size = keep[r["buf"]]["size"]
            if r["form"] == "whole" and r["len"] is not None and (size is None or r["len"] < size) and r["call"] != "memset":
                r["form"] = "head"
        def char_buf(name):
            dc = self.decl_of(name) if re.match(r"^[A-Za-z_]\w*$", name) else None
            return dc is not None and bool(_SX_CHARLIKE.search(dc["type"])) and (dc["ptr"] + len(dc["dims"]) == 1 or
                                                                               bool(re.search(r"\b(?:LP|P)[A-Z]*(?:STR|BYTE|CHAR|VOID)\b", dc["type"])))

        self.overlays = [o for o in self.overlays if o["buf"] in keep or char_buf(o["buf"])]
        for o in self.overlays:                                # 이미 필드로 접근하는 곳의 수(유지 대상)
            o["uses"] = len(re.findall(r"(?<![\w.>])%s\s*->" % re.escape(o["var"]), self.s[o["pos"]:o["end"]]))
            o["multi"] = len([p for p in self.assigned.get(o["var"], []) if o["pos"] <= p < o["end"]]) > 1
        self.rows = rows
        return rows


def _sx_state(r):
    """접근 하나의 상태 키: ok(확정) / rel(반복 안의 상대 위치) / whole(버퍼 전체) / nolen(길이 모름) / nopos(위치 모름)"""
    if r["form"] == "whole":
        return "whole"
    if r["off"] is None:
        return "nopos"
    if r["len"] is None:
        return "nolen"
    return "rel" if r["off"][0] else "ok"


# ---- 지역 병렬 배열의 묶음
_SX_PUNCT = re.compile(r"[;{}()]")
_SX_ZERO_INIT = re.compile(r'^(?:\{\s*(?:0+|0[xX]0+|NULL|"\s*")?\s*,?\s*\}|"\s*")$')


def _sx_local_arrays(d, blk, blocks):
    """함수 안에서 선언된 지역 배열. 돌려주는 값: [{"name", "type", "dims", "init", "static", "const", "a", "b", "names", "blk", "pos"}]
    a, b 는 선언 문장의 범위(세미콜론 포함), names 는 그 문장이 선언한 이름 전부, blk 는 선언을 품은 가장 안쪽 블록의 번호다."""
    s, out = d.struct, []
    lo, hi = blk["open"] + 1, blk["close"] - 1
    paren, start, skip_to = 0, lo, -1
    for m in _SX_PUNCT.finditer(s, lo, hi):
        c, i = m.group(0), m.start()
        if i < skip_to:
            continue
        if c == "(":
            paren += 1
        elif c == ")":
            paren -= 1
        elif paren > 0:
            continue
        elif c == "{" and re.search(r"=\s*$", s[start:i]):      # 초기화 목록: 문장은 그 뒤의 세미콜론에서 끝난다
            c2 = _match_fwd(s, i, "{", "}", 400000)
            skip_to = (c2 + 1) if c2 > 0 else hi
        elif c == ";":
            a, b = _sx_trim(s, start, i)
            start = i + 1
            if "[" not in s[a:b] or "(" in s[a:b].split("=")[0]:
                continue
            p = _sx_parse_decl(s[a:b])
            if p is None or "extern" in p["quals"] or not any(x["dims"] for x in p["decls"]):
                continue
            k = block_at(blocks, a)
            for x in p["decls"]:
                if x["dims"]:
                    out.append({"name": x["name"], "type": p["type"] + "*" * x["ptr"], "dims": x["dims"], "init": x["init"],
                                "static": "static" in p["quals"], "const": "const" in p["quals"], "a": a, "b": i + 1,
                                "names": [y["name"] for y in p["decls"]], "blk": k, "pos": a + x["a"], "line": d.line_of(a)})
        else:
            start = i + 1
    return out


def _sx_sites(d, arrs, a, b, consts, ctx=None):
    """s[a:b] 에서 배열 이름이 나온 곳을 전부 분류한다. 돌려주는 값: {이름: [사용처]}
    분류: sub(첨자 접근) / sizeof(sizeof(이름)) / zero(배열 전체를 0 으로 지우는 문장) / fill(값으로 채우는 문장) / bare(이름을 통째로 사용)
    (0.10.8) ctx 를 주면 채우는 값의 상수 매크로를 풀고, 채우는 호출을 감싼 함수 꼴 매크로를 펼쳐서 본다."""
    s, by = d.struct, {x["name"]: x for x in arrs}
    defs = _sx_defines(ctx) if ctx is not None else None
    out = {n: [] for n in by}
    decl = [(x["a"], x["b"]) for x in arrs]
    rx = re.compile(r"(?<!\w)(%s)(?!\w)" % "|".join(re.escape(n) for n in sorted(by, key=len, reverse=True)))
    for m in rx.finditer(s, a, b):
        n, pos, ne = m.group(1), m.start(), m.end()
        if any(x <= pos < y for x, y in decl):
            continue
        p = pos - 1
        while p >= 0 and s[p] in " \t":
            p -= 1
        if p >= 0 and (s[p] == "." or s[p - 1:p + 1] in ("->", "::")):
            continue                                           # 다른 것의 멤버나 다른 범위의 이름
        j = ne
        while j < len(s) and s[j] in " \t":
            j += 1
        x = {"name": n, "a": pos, "b": ne, "line": d.line_of(pos), "cls": "bare", "idx": None}
        st0 = max(s.rfind(";", 0, pos), s.rfind("{", 0, pos), s.rfind("}", 0, pos)) + 1
        st1 = s.find(";", pos)
        st1 = b if st1 < 0 else st1
        sa, sb = _sx_trim(s, st0, st1)
        end = st1 + 1
        if defs is not None and defs["stmt"]:                 # 세미콜론 없이 쓴 매크로 호출을 문장 하나로 떼어 낸다
            sa, sb, end = _sx_macro_stmt(s, sa, sb, pos, end, defs["stmt"])
        x["sa"], x["sb"] = sa, sb
        raw = _strip_comments(d.text[sa:sb])
        fp, via = _sx_fill_parse(raw, n), ""
        if fp is None and defs is not None:                    # (0.10.8) 채우는 호출을 감싼 매크로: 펼쳐서 본다
            ex = _sx_macro_expand(ctx, raw)
            if ex is not None:
                via = ex[0]
                fp = _sx_fill_parse(ex[1], n) if ex[1] else None
                if fp is None:
                    x["why"] = ("매크로 %s 의 본문이 이 배열 전체를 채우는 호출 하나가 아님" % via) if ex[1] else \
                        ("매크로 %s 를 문장 하나로 펼치지 못함(정의가 여러 곳에서 다르거나, 본문이 문장 하나가 아니거나, # 을 씀)" % via)
        if fp:
            call, val, ln = fp
            total = _sx_base_size(by[n]["type"])
            for dim in by[n]["dims"]:
                v = const_value(dim, consts)
                total = None if (total is None or v is None) else total * v
            elems, cur = [], total                            # 요소의 크기: 이름[0], 이름[0][0] ..
            for dim in by[n]["dims"]:
                v = const_value(dim, consts)
                cur = None if (cur is None or not v) else cur // v
                elems.append(cur)
            ok_len = _sx_len_whole(ln, n, total, consts, elems)
            num = 0 if _SX_ZERO.match(val) else _sx_fill_value(ctx, val)   # (0.10.8) 값이 상수 매크로여도 받는다(SPACE, (char)0x20 등)
            for w in (re.findall(r"(?<![\w'])[A-Za-z_]\w*", mask_code(val)[0]) if num is not None else ()):
                dc = find_decl(s, pos, w)                      # 값에 쓰인 이름이 이 함수의 지역 변수나 인자면 상수가 아니다(같은 이름의 enum 항목이 패키지에 있어도)
                if dc and dc.get("kind") in ("local", "param"):
                    num = None
            if ok_len and num is not None:
                x.update(cls="fill" if (num & 0xFF) else "zero", a=sa, b=end, call=call, val=val, num=num & 0xFF, macro=via)
            else:
                x["stmt"] = " ".join(s[sa:sb].split())[:80]
                x["why"] = ("채우는 값(%s)이 상수인지 확인하지 못함" % " ".join(val.split())[:30]) if ok_len else \
                    ("길이(%s)가 배열 전체의 크기인지 확인하지 못함" % ln[:30])
        elif j < len(s) and s[j] == "[":
            c = _match_fwd(s, j, "[", "]", 4000)
            if c > 0:
                x.update(cls="sub", idx=" ".join(s[j + 1:c].split()), b=c + 1, ia=j + 1, ib=c)
            else:
                x["stmt"] = " ".join(s[sa:sb].split())[:80]
        elif re.search(r"\bsizeof\s*\(\s*$", s[max(0, pos - 24):pos]) and j < len(s) and s[j] == ")":
            sm = re.search(r"\bsizeof\s*\(\s*$", s[max(0, pos - 24):pos])
            x.update(cls="sizeof", a=max(0, pos - 24) + sm.start(), b=j + 1)
            cm = re.match(r"\s*/\s*sizeof\s*\(\s*%s\s*\[\s*0\s*\]\s*\)" % re.escape(n), s[j + 1:j + 80])
            if cm:                                             # sizeof(이름) / sizeof(이름[0]): 요소 수(레코드 수)
                x.update(cls="count", b=j + 1 + cm.end())
        else:
            x["stmt"] = " ".join(s[sa:sb].split())[:80]
        out[n].append(x)
    for n in out:                                              # 0 으로 지우는 문장 하나에 이름이 두 번 나온다(인자, sizeof). 한 건으로 친다
        seen, uniq = set(), []
        wide = [(x["a"], x["b"]) for x in out[n] if x["cls"] == "count"]
        for x in out[n]:
            key = (x["cls"], x["a"], x["b"])
            if x["cls"] in ("zero", "fill") and key in seen:
                continue
            if x["cls"] == "sub" and any(a <= x["a"] < b for a, b in wide):
                continue                                       # 요소 수 식 안의 이름[0] 은 그 식에 포함된다
            seen.add(key)
            uniq.append(x)
        out[n] = uniq
    return out


def _sx_line_comment(d, b):
    """문장 끝(b) 뒤, 같은 줄에 있는 주석의 글. 그 줄에서 끝나는 주석 하나일 때만 돌려준다(여러 줄 주석의 첫 줄이면 빈 글)."""
    le = d.text.find("\n", b)
    le = len(d.text) if le < 0 else le
    t = d.text[b:le].strip()
    if not t or d.code[b:le].strip():
        return ""
    if t.startswith("//") or (t.startswith("/*") and t.endswith("*/") and t.count("/*") == 1):
        return t
    return ""


def _sx_del_span(d, a, b, eat_comment=False):
    """문장 [a, b) 를 지울 범위. 그 줄에 다른 코드가 없으면 줄 전체(줄바꿈 포함)를 지운다. eat_comment 면 줄 끝의 주석도 함께 지운다."""
    ls = d.text.rfind("\n", 0, a) + 1
    le = d.text.find("\n", b)
    le = len(d.text) if le < 0 else le
    tail_ok = not d.code[b:le].strip() and (eat_comment or not d.text[b:le].strip())
    if not d.text[ls:a].strip() and tail_ok:
        return ls, min(len(d.text), le + 1)
    return a, b


def _sx_plan_group(ctx, d, blk, blocks, arrs, sites, dup_names, opts):
    """묶음 하나를 '구조체의 배열'로 바꾸는 계획. 기계적으로 못 바꾸는 곳이 하나라도 있으면 blocked 에 사유를 적고 edits 를 비운다."""
    consts, s = _sx_consts(ctx), d.struct
    arrs = sorted(arrs, key=lambda x: x["pos"])
    names = [x["name"] for x in arrs]
    fname = blk["name"].split("::")[-1]
    g = {"rel": d.rel, "func": blk["name"], "line": arrs[0]["line"], "arrays": arrs, "rows": arrs[0]["dims"][0], "sites": sites,
         "blocked": [], "edits": [], "var": "", "tag": "", "definition": "", "counts": OrderedDict()}
    blocked = g["blocked"]
    for x in arrs:
        if dup_names.get(x["name"], 0) > 1:
            blocked.append((x["line"], "같은 이름(%s)이 이 함수에서 두 번 선언됨" % x["name"]))
        if [n for n in x["names"] if n not in names]:
            blocked.append((x["line"], "묶음에 들지 않는 변수와 한 문장에 선언됨(%s)" % ", ".join(n for n in x["names"] if n not in names)))
        if x["const"]:
            blocked.append((x["line"], "const 배열(%s). 초기화 목록을 레코드 순서로 다시 짜야 한다" % x["name"]))
        elif x["init"] and not _SX_ZERO_INIT.match(" ".join(x["init"].split())):
            blocked.append((x["line"], "초기화 목록이 있는 선언(%s). 목록을 레코드 순서로 다시 짜야 한다" % x["name"]))
    if len({x["static"] for x in arrs}) > 1:
        blocked.append((arrs[0]["line"], "static 인 배열과 아닌 배열이 섞여 있음"))
    zero = []
    for n in names:
        for x in sites[n]:
            g["counts"][x["cls"]] = g["counts"].get(x["cls"], 0) + 1
            if x["cls"] == "bare":
                blocked.append((x["line"], "이름을 통째로 사용(%s): %s%s" % (n, x.get("stmt", ""), (" — " + x["why"]) if x.get("why") else "")))
            elif x["cls"] in ("zero", "fill"):
                zero.append(x)
    mw = _sx_macro_words(ctx)
    for x in arrs:
        if x["name"] in mw:
            blocked.append((x["line"], "이름 %s 이(가) 매크로의 본문에 나옴. 매크로가 이 배열을 이름으로 가리킬 수 있다" % x["name"]))
    by_name = {x["name"]: x for x in arrs}
    for n in names:                                            # 행 하나를 가리키는 인자에 행보다 긴 길이를 주는 문장: 배열 전체를 이어진 메모리로 다룬다
        row = _sx_base_size(by_name[n]["type"])
        for dim in by_name[n]["dims"][1:]:
            v = const_value(dim, consts)
            row = None if (row is None or v is None) else row * v
        for x in sites[n]:
            if x["cls"] != "sub":
                continue
            cm = re.search(r"(?<!\w)(memset|memcpy|memmove|strncpy|ZeroMemory|CopyMemory|FillMemory|RtlZeroMemory)\s*\(", s[x["sa"]:x["sb"]])
            if not cm:
                continue
            op = x["sa"] + cm.end() - 1
            cl = _match_fwd(s, op, "(", ")", 20000)
            args = _sx_split(s, op + 1, cl) if cl > 0 else []
            for a0, b0 in args[:2]:
                ta, tb = _sx_trim(s, a0, b0)
                if not (ta <= x["a"] and x["b"] == tb and re.match(r"^[\s&()\w\*]*$", s[ta:x["a"]])):
                    continue                                   # 이 인자가 '이름[번호]' 하나로 끝나는 꼴(행을 가리킨다)일 때만 본다
                ln = s[args[-1][0]:args[-1][1]] if len(args) >= 2 else ""
                whole = re.search(r"\bsizeof\s*\(\s*%s\s*\)" % re.escape(n), ln) is not None
                val = const_value(re.sub(r"\bsizeof\s*\(\s*(\w+)\s*\)", lambda q: str(_SX_SIZES.get(q.group(1), q.group(0))), ln), consts)
                if whole or (val is not None and row is not None and val > row):
                    blocked.append((x["line"], "행 하나(%s)에 행보다 긴 길이를 줌. 배열 전체를 이어진 메모리로 다루는 문장이라 묶으면 동작이 달라진다" % n))
    zero.sort(key=lambda x: x["a"])
    clusters = []
    name_rx = re.compile(r"(?<!\w)(?:%s)(?!\w)" % "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)))
    for x in zero:
        # '0 으로 지우는 문장'의 덩어리: 같은 블록에 있고, 사이의 문장이 묶음의 배열을 건드리지 않으며 건너뛰기(return 등)도 없다.
        # 그러면 첫 문장의 자리에서 한꺼번에 지워도 결과가 같다
        between = d.code[clusters[-1][-1]["b"]:x["a"]] if clusters else ""
        if clusters and block_at(blocks, clusters[-1][-1]["a"]) == block_at(blocks, x["a"]) and not name_rx.search(between) \
                and not re.search(r"\b(?:return|break|continue|goto)\b", between) and x["name"] not in [y["name"] for y in clusters[-1]]:
            clusters[-1].append(x)
        else:
            clusters.append([x])
    # (0.10.3) 덩어리가 묶음의 모든 배열을 같은 값으로 채우면 문장 하나로, 아니면(일부만 채우거나 값이 다르면) 레코드마다 도는 반복문으로 바꾼다
    for cl in clusters:
        cl_vals = {x.get("num", 0) for x in cl}              # (0.10.8) 값의 글이 아니라 값으로 견준다(' ' 와 0x20 과 SPACE 는 같다)
        cl[0]["_whole"] = sorted(x["name"] for x in cl) == sorted(names) and len(cl_vals) == 1
    blocked[:] = list(OrderedDict.fromkeys(blocked))
    used = set(re.findall(r"(?<!\w)[A-Za-z_]\w*", s[blk["head"]:blk["close"]])) | set(opts.get("_taken") or ())   # 같은 함수의 다른 묶음이 쓴 이름도 피한다
    hung = any(re.match(r"^(?:sz|str|n|l|dw|b|c|by|f|d|p|w)[A-Z]", n) for n in names)
    var = str(opts.get("var_name") or ("stRec" if hung else "rec"))
    tag = str(opts.get("struct_name") or (re.sub(r"\W", "", fname) or "Local") + "Rec")
    k = 2
    while var in used or var in names:
        var, k = "%s%d" % (str(opts.get("var_name") or ("stRec" if hung else "rec")), k), k + 1
    k = 2
    while tag in used or tag in _code_names(ctx):
        tag, k = "%s%d" % (str(opts.get("struct_name") or (re.sub(r"\W", "", fname) or "Local") + "Rec"), k), k + 1
    g["var"], g["tag"] = var, tag
    ind = d.text[d.text.rfind("\n", 0, arrs[0]["a"]) + 1:arrs[0]["a"]]
    ind = ind if not ind.strip() else ""
    step = "\t" if ind.startswith("\t") else "    "
    fields = []
    cmts = {}
    for x in arrs:
        cmt = _sx_line_comment(d, x["b"]) if (x["a"], x["b"]) not in cmts else ""
        cmts.setdefault((x["a"], x["b"]), cmt)
        fields.append("%s%s%s %s%s;%s" % (ind, step, x["type"], x["name"], "".join("[%s]" % q for q in x["dims"][1:]), ("  " + cmt) if cmt else ""))
    zinit = any(x["init"] and _SX_ZERO_INIT.match(" ".join(x["init"].split())) for x in arrs)
    head = ("static " if arrs[0]["static"] else "") + "struct " + tag
    text = "%s\n%s{\n%s\n%s} %s[%s]%s;" % (head, ind, "\n".join(fields), ind, var, g["rows"], " = {0}" if zinit else "")
    g["definition"] = "\n".join(x[len(ind):] if x.startswith(ind) else x for x in text.split("\n"))
    if blocked:
        return g
    edits, stmts = [], []
    for x in arrs:
        if (x["a"], x["b"]) not in stmts:
            stmts.append((x["a"], x["b"]))
    for i, (a, b) in enumerate(stmts):
        if i == 0:
            le = d.text.find("\n", b)
            le = len(d.text) if le < 0 else le
            edits.append((a, le if cmts.get((a, b)) else b, text, "선언 교체(구조체 정의)"))   # 줄 끝의 주석은 필드 줄로 옮겼다
        else:
            da, db = _sx_del_span(d, a, b, eat_comment=bool(cmts.get((a, b))))
            edits.append((da, db, "", "선언 삭제"))
    for n in names:
        for x in sites[n]:
            if x["cls"] == "sub":
                edits.append((x["a"], x["b"], "%s[%s].%s" % (var, d.text[x["ia"]:x["ib"]], n), "첨자 접근"))
            elif x["cls"] == "sizeof":
                edits.append((x["a"], x["b"], "(sizeof(%s[0].%s) * (%s))" % (var, n, g["rows"]), "sizeof"))
            elif x["cls"] == "count":
                edits.append((x["a"], x["b"], "sizeof(%s) / sizeof(%s[0])" % (var, var), "요소 수(sizeof 나눗셈)"))
    for cl in clusters:
        whole = cl[0].get("_whole")
        what = "0 으로 지우는 문장을 하나로" if (whole and cl[0]["cls"] == "zero") else ("값으로 채우는 문장을 하나로" if whole else "채우는 문장을 레코드별 반복문으로")
        for i, x in enumerate(cl):
            if i > 0:
                da, db = _sx_del_span(d, x["a"], x["b"])
                edits.append((da, db, "", what))
                continue
            if whole:
                new = _sx_fill_text(ctx, d, x, var, var)
            else:
                # 배열마다 채우던 것을 레코드마다 그 필드를 채우는 것으로 바꾼다. 채워지는 바이트는 원본과 같다
                iv, k2 = "iRec", 2
                while iv in used or iv in names or iv == var:
                    iv, k2 = "iRec%d" % k2, k2 + 1
                used.add(iv)
                ind2 = d.text[d.text.rfind("\n", 0, x["a"]) + 1:x["a"]]
                ind2 = ind2 if not ind2.strip() else ind
                body = []
                for y in cl:
                    fld = "%s[%s].%s" % (var, iv, y["name"])
                    ref = fld if len(by_name[y["name"]]["dims"]) > 1 else "&" + fld
                    body.append(_sx_fill_text(ctx, d, y, fld, ref))
                is_c = d.rel.lower().endswith(".c")
                loop = ["for (%s%s = 0; %s < (%s); %s++)" % ("" if is_c else "int ", iv, iv, g["rows"], iv), "{"] + [step + b2 for b2 in body] + ["}"]
                if is_c:                                       # C 파일: 반복 변수를 블록의 처음에 선언한다(C89 에서도 된다)
                    loop = ["{", step + "int %s;" % iv] + [step + z for z in loop] + ["}"]
                new = ("\n" + ind2).join(loop)
            edits.append((x["a"], x["b"], new, what))
    edits.sort(key=lambda e: (e[0], e[1]))
    for p, q in zip(edits, edits[1:]):
        if q[0] < p[1]:
            blocked.append((d.line_of(q[0]), "수정 범위가 서로 겹침(한 줄에 여러 문장이 있는 꼴)"))
            return g
    # 자체 확인: 바꾼 뒤에 옛 이름이 남지 않아야 한다(구조체 정의 안의 필드 이름은 빼고 센다)
    lo, hi = stmts[0][0], (blocks[arrs[0]["blk"]]["close"] if arrs[0]["blk"] >= 0 else blk["close"]) - 1
    out, last = [], lo
    for a, b, new, _w in edits:
        out.append(d.text[last:a])
        out.append(new)
        last = b
    out.append(d.text[last:hi])
    after = mask_code("".join(out))[0]
    left = 0
    for m in re.finditer(r"(?<!\w)(%s)(?!\w)" % "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)), after):
        p = m.start() - 1
        while p >= 0 and after[p] in " \t":
            p -= 1
        if not (p >= 0 and (after[p] == "." or after[p - 1:p + 1] in ("->", "::"))):
            left += 1
    if left != len(names) or after.count("{") != after.count("}") or after.count("(") != after.count(")"):
        blocked.append((arrs[0]["line"], "바꾼 뒤에 옛 이름이 %d곳 남거나 괄호가 맞지 않음(분석이 놓친 사용처가 있다)" % max(0, left - len(names))))
        return g
    g["edits"] = edits
    return g


def _sx_groups(ctx, d, blk, blocks, opts=None):
    """함수 하나의 지역 병렬 배열 묶음. 같은 블록에서 선언됐고 첫 차원의 크기가 같으며, 같은 번호 식으로 쓰이는 배열을 묶는다."""
    arrs = _sx_local_arrays(d, blk, blocks)
    if len(arrs) < 2:
        return []
    consts, by_key, dup = _sx_consts(ctx), OrderedDict(), {}
    for x in arrs:
        dup[x["name"]] = dup.get(x["name"], 0) + 1
        if not x["dims"][0]:
            continue                                           # 크기를 초기화 목록에서 정하는 배열(이름[])은 레코드 수를 알 수 없다
        v = const_value(x["dims"][0], consts)
        by_key.setdefault((x["blk"], v if v is not None else x["dims"][0]), []).append(x)
    out = []
    for (bk, _dim), cand in by_key.items():
        if len(cand) < 2:
            continue
        end = (blocks[bk]["close"] if bk >= 0 else blk["close"]) - 1
        sites = _sx_sites(d, cand, min(x["a"] for x in cand), end, consts, ctx)
        idx = {x["name"]: {y["idx"] for y in sites[x["name"]] if y["cls"] == "sub" and not re.match(r"^(?:%s)$" % _INT_LIT, y["idx"])} for x in cand}
        parent = {x["name"]: x["name"] for x in cand}

        def find(n):
            while parent[n] != n:
                parent[n] = parent[parent[n]]
                n = parent[n]
            return n

        names = [x["name"] for x in cand]
        for i, p in enumerate(names):
            for q in names[i + 1:]:
                if idx[p] & idx[q]:
                    parent[find(p)] = find(q)
        comp = OrderedDict()
        for x in cand:
            comp.setdefault(find(x["name"]), []).append(x)
        for members in comp.values():
            if all(len(x["dims"]) == 1 and _sx_base_size(x["type"]) == 1 for x in members):
                continue                                       # 1차원 글자 배열끼리: 글자 번호로 함께 쓰는 문자열들이지 레코드의 묶음이 아니다
            if len(members) >= 2:
                g = _sx_plan_group(ctx, d, blk, blocks, members, {x["name"]: sites[x["name"]] for x in members}, dup,
                                   dict(opts or {}, _taken=[y for x in out for y in (x["var"], x["tag"])]))
                g["_ctx"] = (d, blk, blocks, dup)
                out.append(g)
    return out


# ---- 패키지 전체의 분석(한 번 해 두고 요청마다 쓴다)
def _sx_scan(ctx, files):
    """처리 대상 파일의 함수를 분석한다. 돌려주는 값: {"fns": [함수별 결과], "groups": [묶음], "unreadable": 읽지 못한 함수 수, "functions": 본 함수 수}
    함수별 결과: {"rel", "func", "line", "fn": _SxFn}. 전문 버퍼의 접근이나 겹쳐 보기 포인터가 있는 함수만 넣는다."""
    if getattr(ctx, "_sx_res", None) is not None:
        return ctx._sx_res
    sx = _sx_structs(ctx)
    res = {"fns": [], "groups": [], "unreadable": 0, "functions": 0, "errors": []}
    for rel in files:
        try:
            d = get_doc(ctx, rel)
        except Exception:
            continue
        if not d.ok:
            continue
        blocks = d.get_blocks()
        for blk in blocks:
            if blk["kind"] != "func":
                continue
            res["functions"] += 1
            body = d.struct[blk["open"]:blk["close"]]
            try:
                if _SX_CALL_RX.search(body) or re.search(r"\*\s*\)|_cast\s*<", body):
                    fn = _SxFn(ctx, d, blk, _sx_view(ctx, sx, rel))
                    fn.log_cases = True                        # (0.13.0) 첫 분석만 확인 사례를 남긴다
                    if fn.run(blocks) or fn.overlays:
                        res["fns"].append({"rel": rel, "func": blk["name"], "line": d.line_of(blk["head"]), "fn": fn})
                if body.count("][") or body.count("[") >= 4:
                    res["groups"] += _sx_groups(ctx, d, blk, blocks)
            except Exception as e:                            # 읽지 못한 함수는 건너뛰고 센다(분석이 멈추지 않게)
                res["unreadable"] += 1
                if len(res["errors"]) < 20:
                    res["errors"].append("%s %s(): %s: %s" % (rel, blk["name"], type(e).__name__, e))
    LOG5.info("구조 분석: 함수 %d개를 봄. 전문 버퍼의 위치 접근 %d곳(함수 %d개), 지역 병렬 배열 묶음 %d개%s"
              % (res["functions"], sum(len(f["fn"].rows) for f in res["fns"]), sum(1 for f in res["fns"] if f["fn"].rows),
                 len(res["groups"]), (", 읽지 못한 함수 %d개" % res["unreadable"]) if res["unreadable"] else ""))
    ctx._sx_res = res
    return res


# ---- 전문 버퍼: 확정된 접근을 기존 구조체의 필드에 대응시킨다
def _sx_node_for(e, shift, r):
    """확정 행 r(위치, 길이)에 대응하는 구조체 e 의 필드. 돌려주는 값: (필드, 요소 번호 또는 None) 또는 (None, 사유)
    shift 는 구조체가 놓인 버퍼 안의 위치다. 길이까지 같은 필드만 대응으로 본다. 요소 하나에 쓰는 문장은 그 글자를 품은 char 필드에 대응시킨다."""
    off, ln = r["off"][1] - shift, r["len"]
    if off < 0 or off >= e["size"]:
        return None, "구조체의 범위(%d바이트) 밖" % e["size"]
    if r["form"].startswith("elem"):
        for x in e["nodes"]:
            if x["leaf"] and x["char"] and x["ndims"] <= 1 and x["off"] <= off < x["off"] + x["size"]:
                return x, (off - x["off"]) if x["array"] else None
        return None, "위치 %d 를 품은 char 필드가 없음" % off
    exact = [x for x in e["nodes"] if x["off"] == off and x["size"] == ln]
    if exact:
        return ([x for x in exact if x["leaf"]] or exact)[0], None
    near = [x for x in e["nodes"] if x["leaf"] and x["off"] <= off < x["off"] + x["size"]]
    return None, "필드의 경계와 다름(위치 %d, 길이 %d%s)" % (off, ln, (". 그 자리의 필드는 %s[%d..%d)" % (near[0]["path"], near[0]["off"], near[0]["off"] + near[0]["size"])) if near else "")


def _sx_field_expr(prefix, node, r, idx):
    """필드 접근의 글. 타입이 맞지 않아 바꿀 수 없으면 None"""
    if r["form"].startswith("elem"):
        return prefix + node["path"] + ("[%d]" % idx if node["array"] else "")
    if node["array"]:
        return (prefix + node["path"]) if ((node["char"] and node["ndims"] == 1) or r["voidp"]) else None
    return ("&" + prefix + node["path"]) if (r["voidp"] or (node["char"] and node["leaf"])) else None


def _sx_match(spans, sx, forced=None, where="", see=None, extra=()):
    """확정된 (위치, 길이)들과 배치가 맞는 기존 구조체를 고른다. 돌려주는 값: (구조체 항목 또는 None, 후보 이름 목록, 사유)
    조건: 위치와 길이가 필드와 같은 것이 2곳 이상이고, 구조체의 범위 안에서 필드의 경계와 어긋나는 접근이 없다. 후보가 여럿이면 고르지 않는다."""
    if forced:
        e = sx["by_name"].get(forced)
        if e is None or not e["ok"]:
            return None, [], "요청의 구조체 %s 을(를) 쓸 수 없음(%s)" % (forced, (sx.get("amb") or {}).get(forced, "정의를 찾지 못함") if e is None else e["why"])
        return e, [forced], ""                               # 요청이 정한 구조체: 맞는 접근만 바꾸고 어긋나는 접근은 사유와 함께 남긴다
    cands, anon = [], []
    for e in sx["list"]:
        if not e.get("ok"):
            continue
        keys = {(x["off"], x["size"]) for x in e["nodes"]}
        hit = [sp for sp in spans if sp in keys]
        hit_e = [sp for sp in extra if sp in keys and sp not in hit]   # (0.11.0) 요소 하나의 접근(buf[10])이 1바이트 필드와 꼭 맞으면 근거로 센다
        if hit and len(hit) + len(hit_e) >= 2 and not [sp for sp in spans if sp[0] < e["size"] and sp not in keys]:
            if not e["names"]:                               # 배치는 맞지만 이름이 없다. 필드 접근의 글(변수 선언, 캐스팅)을 쓸 수 없어 뺀다(0.10.5: 적어 둔다)
                if not (e.get("outer") or {}).get("ok"):       # (0.10.8) 바깥 구조체의 필드로 이미 들어 있는 안쪽 구조체는 적지 않는다
                    anon.append(e)
                continue
            cands.append((len(hit), sum(sp[1] for sp in hit) / float(e["size"]), e))
    for e in anon:
        _sx_anon_log(sx, where or ("전문 버퍼의 접근(위치·길이 %s)" % ", ".join("%d+%d" % sp for sp in sorted(spans)[:4])), e, "대응시킬 구조체 후보")
    if not cands:
        if anon:
            return None, [], ("위치와 길이가 맞는 기존 구조체가 없음(배치가 맞는 구조체는 있으나 이름이 없어 쓰지 못함: %s. 이름을 붙이면 대상이 된다)"
                              % ", ".join(_sx_anon_text(e) for e in anon[:2]))
        return None, [], "위치와 길이가 맞는 기존 구조체가 없음"
    cands.sort(key=lambda c: (-c[0], -c[1], c[2]["names"][-1]))
    top = [c for c in cands if c[0] == cands[0][0] and abs(c[1] - cands[0][1]) < 1e-9]
    names = [c[2]["names"][-1] for c in cands[:6]]
    if len(top) > 1 and see is not None:                     # (0.10.8) 배치가 같은 후보가 여럿이면 이 파일이 include 하는 것 하나를 고른다
        vis = [c for c in top if see(c[2])]
        if len(vis) == 1:
            return vis[0][2], names, ""
    if len(top) > 1:
        return None, names, "배치가 맞는 구조체가 여럿(%s). 요청의 struct 로 정한다" % ", ".join(c[2]["names"][-1] for c in top[:4])
    return cands[0][2], names, ""


def _sx_sees(ctx, rel, e, d, before):
    """파일 rel 의 before 위치에서 구조체 e 가 보이는가. 같은 파일의 앞쪽에 정의가 있거나, 그 이름을 이미 쓰고 있거나,
    정의가 든 헤더를 직접 또는 다른 헤더를 거쳐 include 한다(패키지 안의 헤더만 따라간다. 0.10.8: 이름이 같은 헤더는 경로로 가린다. _inc_reach)."""
    if e["rel"] == rel and e["end"] <= before:
        return True
    if any(re.search(r"(?<!\w)%s(?!\w)" % re.escape(n), d.code[:before]) for n in e["names"]):
        return True
    return e["rel"] in _inc_reach(ctx, rel)


def _sx_recordish(mem):
    """멤버 목록이 고정 길이 전문의 구조체로 보이는가: 글자 배열 멤버가 둘 이상이다(안쪽 정의의 것도 센다)"""
    n = 0
    for m in mem or ():
        if m.get("inner") is not None:
            n += 2 if _sx_recordish(m["inner"]["mem"]) else 0
        elif m["dims"] and not m["ptr"] and _sx_base_size(m["type"]) == 1:
            n += 1
    return n >= 2


def _sx_miss_hint(ctx, sx, rel):
    """이 파일이 include 하는 구조체 가운데 배치를 확정하지 못해 후보가 되지 못한 것을 알리는 글(없으면 빈 글). (0.10.8)
    '맞는 구조체가 없음'만 적으면, 있는 구조체가 왜 후보가 아니었는지 알 수 없다. 전문의 구조체로 보이는 것(글자 배열 멤버가 둘 이상)만 적는다."""
    reach = _inc_reach(ctx, rel)
    miss = [e for e in sx["list"] if e["names"] and e["kind"] == "struct" and not e.get("ok") and e["rel"] in reach and _sx_recordish(e["mem"])]
    try:
        code = get_doc(ctx, rel).code
    except Exception:
        code = ""
    amb = OrderedDict()                                        # 까닭 -> 이름(태그와 typedef 이름은 까닭이 같다. 하나만 적는다)
    for n, why in sorted((sx.get("amb") or {}).items(), key=lambda kv: (kv[0].startswith("_"), kv[0])):
        if any(c["rel"] in reach for c in sx["multi"].get(n, ())) or re.search(r"(?<!\w)%s(?!\w)" % re.escape(n), code):
            amb.setdefault(why, n)
    part = ["%s(%s)" % (e["names"][-1], e["why"]) for e in miss[:3]] + ["%s(%s)" % (n, why) for why, n in list(amb.items())[:2]]
    if not part:
        return ""
    return ". 이 파일이 include 하거나 이름을 쓰는 구조체 가운데 배치를 확정하지 못해 후보에서 빠진 것: %s%s" % ("; ".join(part), " 외" if len(miss) + len(amb) > len(part) else "")


def _sx_body_top(d, blk):
    """함수 본문의 첫 줄에 선언을 넣을 (위치, 들여쓰기)"""
    t, p = d.text, blk["open"] + 1
    le = t.find("\n", p)
    le = len(t) if le < 0 else le
    if t[p:le].strip():
        return p, None                                         # 여는 중괄호와 같은 줄에 코드가 있다. 줄을 나눠 넣는다
    q = le + 1
    while q < blk["close"]:
        e2 = t.find("\n", q)
        e2 = len(t) if e2 < 0 else e2
        if t[q:e2].strip():
            return le + 1, t[q:e2][:len(t[q:e2]) - len(t[q:e2].lstrip())]
        q = e2 + 1
    return le + 1, "    "


_SX_LIT = re.compile(r"^\s*(0[xX][0-9a-fA-F]+|\d+)[uUlL]*\s*$")
_SX_OFFSETOF_RX = re.compile(r"\boffsetof\s*\(\s*(?:struct\s+|union\s+|class\s+)?([A-Za-z_]\w*)\s*,\s*([A-Za-z_]\w*(?:\s*\.\s*[A-Za-z_]\w*)*)\s*\)")
_SX_FSIZE_RX = re.compile(r"\bsizeof\s*\(\s*\(\s*\(\s*(?:struct\s+|union\s+|class\s+)?([A-Za-z_]\w*)\s*\*\s*\)\s*0\s*\)\s*->\s*"
                          r"([A-Za-z_]\w*(?:\s*\.\s*[A-Za-z_]\w*)*)\s*\)")


def _sx_ev_fields(sx, t):
    """식 t 안의 offsetof(T, 필드)와 sizeof(((T*)0)->필드)를 구조 분석의 배치 값(숫자)으로 바꾼다. 모르는 구조체나 필드가 있으면 None"""
    def node(m):
        e = sx["by_name"].get(m.group(1))
        if e is None or not e.get("ok"):
            return None
        path = "".join(m.group(2).split())
        return next((x for x in e["nodes"] if x["path"] == path), None)
    for rx, key in ((_SX_OFFSETOF_RX, "off"), (_SX_FSIZE_RX, "size")):
        while True:
            m = rx.search(t)
            if not m:
                break
            n = node(m)
            if n is None:
                return None
            t = t[:m.start()] + str(n[key]) + t[m.end():]
    return t


def _sx_type_text(ctx, e, d):
    """offsetof 에 쓸 구조체 타입의 글. C 파일에서 typedef 이름이 아닌 태그는 'struct 태그'로 쓴다. 쓸 수 없으면 None"""
    if e.get("outer"):
        return None                                            # 다른 구조체 안에 정의된 구조체(범위 이름이 필요하다)
    name = e["names"][-1]
    if not d.rel.lower().endswith(".c"):
        return name
    if len(e["names"]) >= 2:
        return name                                            # typedef struct TAG {..} NAME;
    dd = get_doc(ctx, e["rel"])
    head = dd.struct[e["pos"]:dd.struct.find("{", e["pos"])]
    return name if re.search(r"\btypedef\b", head) else "%s %s" % (e.get("kind") or "struct", name)


_STD_HDR_NAMES = {"stddef.h": ("size_t", "ptrdiff_t", "max_align_t", "nullptr_t")}   # (0.12.1) 자동으로 넣는 표준 헤더가 정의하는 이름(겹침 검사)


def _std_name_clash(ctx, rel, header):
    """(0.12.2) 함수 정의도 본다(패키지가 같은 이름의 함수를 직접 정의했으면 겹친다)"""
    out = _std_name_clash0(ctx, rel, header)
    reach = list(_inc_reach(ctx, rel))
    for n in _STD_HDR_NAMES.get(header) or ():
        if n not in out and reach and ctx.store.one("SELECT COUNT(*) FROM functions WHERE name=? AND path IN (%s)" % ",".join("?" * len(reach)), (n,) + tuple(reach)):
            out.append(n)
    return out


def _std_name_clash0(ctx, rel, header):
    """(0.12.1) 표준 헤더 header 를 rel 에 넣으면 rel(과 include 로 닿는 패키지 헤더)이 직접 정의한 같은 이름과 겹치는가. 돌려주는 값: 겹치는 이름 목록
    직접 정의: #define 이름, typedef ... 이름;, struct/union/enum 이름"""
    names = _STD_HDR_NAMES.get(header) or ()
    out = []
    for p in _inc_reach(ctx, rel):
        try:
            code = get_doc(ctx, p).code
        except Exception:
            continue
        for n in names:
            if n not in out and re.search(r"(?m)^\s*#\s*define\s+%s\b|\btypedef\b[^;{}]*\b%s\s*;|\b(?:struct|union|enum)\s+%s\b" % (n, n, n), code):
                out.append(n)
    return out


def _sx_stddef_seen(ctx, rel):
    """rel 에서 offsetof 를 쓸 수 있는가(stddef.h 나 cstddef 가 이 파일 또는 include 로 닿는 패키지 헤더에 있다)"""
    rx = re.compile(r"(?m)^\s*#\s*include\s*[<\"](?:stddef\.h|cstddef)[>\"]|^\s*#\s*define\s+offsetof\b")   # 패키지가 offsetof 를 직접 정의했으면 그것을 쓴다
    for p in _inc_reach(ctx, rel):
        try:
            if rx.search(get_doc(ctx, p).text):
                return True
        except Exception:
            continue
    return False


def _sx_include_at(d, before):
    """#include <stddef.h> 를 넣을 자리: before 앞에서, #if 안이 아닌 마지막 #include 줄의 다음 줄 처음. 못 찾으면 None"""
    depth, last = 0, None
    for m in re.finditer(r"(?m)^[ \t]*#[ \t]*(if|ifdef|ifndef|endif|include)\b[^\n]*\n", d.text[:before]):
        k = m.group(1)
        if k in ("if", "ifdef", "ifndef"):
            depth += 1
        elif k == "endif":
            depth -= 1
        elif depth == 0 and not d.code[m.start():m.end()].strip() == "":
            last = m.end()
    return last


def _sx_plan_offset(ctx, f, buf, plan, e, mapped, opts=None):
    """(0.11.0) 숫자 위치를 구조체 이름 기준의 식으로 바꾼다. 버퍼, 길이, 송수신 호출은 그대로 둔다.
      위치 숫자 N   -> offsetof(T, 필드)          (요소 하나: offsetof(T, 필드) + k)
      길이 숫자 N   -> sizeof(((T*)0)->필드)      (필드 크기와 같을 때만)
    숫자를 같은 값의 식으로 바꾸므로 주소와 길이가 바뀌지 않는다(값이 같은지는 검증 단계가 컴파일로 확인한다).
    위치가 숫자가 아닌 식(커서 변수, 매크로)은 바꾸지 않는다. 요청에 cursor: replace 를 주면 구조 분석이 값을 확정한 커서 위치도
    offsetof 로 바꾼다(커서 변수의 계산은 그대로 둔다. 바이트가 같은지는 구조 분석의 커서 계산에 기댄다)."""
    cur_ok = str((opts or {}).get("cursor") or "keep").lower() == "replace"
    sxv = f["fn"].sx

    def cur_safe(r, txt):
        """(0.11.1) 커서 위치를 바꿔도 되는가: 지역 정수 커서이고, switch 안이 아니며, 커서에 더한 상수식은 파일 범위에서 컴파일로 확인할 수 있는 것.
        돌려주는 값: (가능, 배치 검사에 넣을 [식, 값] 목록 또는 사유)"""
        ids = [x for x in re.findall(r"[A-Za-z_]\w*", txt) if x in fn.ints]
        if not ids or any(x in fn.dead for x in ids):
            return False, "커서의 주소를 넘긴 적이 있음"
        if any(str(tg).startswith("switch") for tg in r["tags"]):
            return False, "switch 안(갈래를 건너뛸 수 있음)"
        out = []
        for v in ids:
            for ex, val in fn.cur_consts.get(v, []):
                bad = [w for w in re.findall(r"[A-Za-z_]\w*", re.sub(r"\bsizeof\s*\(\s*(?:struct\s+|unsigned\s+|signed\s+)?[A-Za-z_]\w*\s*\*?\s*\)", "", ex))
                       if w not in fn.consts]
                szs = re.findall(r"\bsizeof\s*\(\s*(?:struct\s+|unsigned\s+|signed\s+)?([A-Za-z_]\w*)", ex)
                if bad or any(z not in sxv["by_name"] and z not in _SX_INT_TYPES and z not in ("char", "float", "double", "BYTE", "WORD", "DWORD", "BOOL")
                              for z in szs):
                    return False, "커서에 더한 식 %s 을(를) 컴파일로 확인할 수 없음(변수의 크기나 함수의 결과)" % ex[:30]
                out.append(["=expr", ex, val, None, None, None])
        return True, out

    def const_expr(txt):
        """(0.11.0) 상수식인가: 숫자, 또는 패키지에서 값이 하나로 정해진 상수(#define, enum)와 + - * ( ) 로만 된 식. 돌려주는 값: 'lit' / 'const' / ''"""
        t = txt.strip()
        if _SX_LIT.match(t):
            return "lit"
        ids = re.findall(r"[A-Za-z_]\w*", t)
        if ids and re.match(r"^[\w\s()+\-*]+$", t) and all(x in fn.consts and x not in fn.ints for x in ids):
            return "const"
        return ""

    def why_not(txt, r=None, node=None):
        t = " ".join(txt.split())[:30]
        ids = re.findall(r"[A-Za-z_]\w*", txt)
        if ids and any(x in fn.ints for x in ids):
            return "위치가 커서 변수(%s). 커서 위치는 바꾸지 않는다(요청의 cursor: replace 로 바꿀 수 있음)" % t
        if r is not None and node is not None and r["off"] is not None and not r["off"][0]:   # (0.11.0) 대응은 확인했다: 정해 준 꼴로 sLLM 에 맡긴다
            r["llm_fix"] = {"tname": tname, "path": node["path"], "size": node["size"] if (r["len"] == node["size"] and not r["form"].startswith("elem")) else None,
                            "idx": (r["off"][1] - node["off"]) if r["form"].startswith("elem") else 0, "names": e["names"][-1]}
        return "위치가 숫자나 상수가 아닌 식(%s). 바꾸지 않는다" % t
    fn, d = f["fn"], f["fn"].d
    tname = _sx_type_text(ctx, e, d)
    if tname is None:
        plan["why"] = "구조체 %s 가 다른 구조체 안에 정의돼 있어 offsetof 에 쓸 이름을 정하지 못함" % e["names"][-1]
        for r, _n, _i in mapped:
            r["out"] = plan["why"]
        return plan
    edits, checks = [], []
    for r, node, idx in mapped:
        s0 = d.text
        a, b = r["a"], r["b"]
        new_pos, cur_used, pos_macro, len_macro, cur_checks = None, False, None, None, []
        if r["form"].startswith("elem") or r["form"] == "index":
            op = s0.find("[", a, b)
            cl = _match_fwd(d.struct, op, "[", "]", 4000) if op >= 0 else -1
            if op < 0 or cl < 0 or cl >= b + 1:
                r["out"] = "첨자의 범위를 찾지 못함"
                continue
            ck = const_expr(s0[op + 1:cl])
            lit = ck == "lit"
            cs = cur_safe(r, s0[op + 1:cl]) if (not ck and cur_ok and r["off"][0] == "") else (False, "")
            if not ck and not cs[0]:
                r["out"] = (why_not(s0[op + 1:cl], r, node).replace(" 커서 위치는 바꾸지 않는다(요청의 cursor: replace 로 바꿀 수 있음)", " cursor: replace 를 줬지만 바꾸지 않음: " + cs[1])
                            if cs[1] else why_not(s0[op + 1:cl], r, node))
                continue
            cur_checks = cs[1] if cs[0] else []
            pos_macro = " ".join(s0[op + 1:cl].split()) if ck == "const" else None
            k = (r["off"][1] - node["off"]) if r["form"].startswith("elem") else 0
            q0, q1 = _sx_trim(s0, op + 1, cl)
            new_pos = (q0, q1, "offsetof(%s, %s)%s" % (tname, node["path"], (" + %d" % k) if k else ""))
            cur_used = not ck
        elif r["form"] == "offset":
            depth, plus = 0, -1
            for i in range(a, b):                              # 맨 바깥의 + (pos_form 과 같은 규칙)
                ch = d.struct[i]
                if ch in "([":
                    depth += 1
                elif ch in ")]":
                    depth -= 1
                elif depth == 0 and ch == "+" and d.struct[i + 1:i + 2] != "+" and d.struct[i - 1:i] != "+":
                    plus = i
                    break
            ck = const_expr(s0[plus + 1:b]) if plus >= 0 else ""
            lit = ck == "lit"
            cs = cur_safe(r, s0[plus + 1:b]) if (plus >= 0 and not ck and cur_ok and r["off"][0] == "") else (False, "")
            if plus < 0 or (not ck and not cs[0]):
                r["out"] = ((why_not(s0[plus + 1:b], r, node).replace(" 커서 위치는 바꾸지 않는다(요청의 cursor: replace 로 바꿀 수 있음)", " cursor: replace 를 줬지만 바꾸지 않음: " + cs[1])
                             if cs[1] else why_not(s0[plus + 1:b], r, node))) \
                    if plus >= 0 else "위치 식을 나누지 못함"
                continue
            cur_checks = cs[1] if cs[0] else []
            pos_macro = " ".join(s0[plus + 1:b].split()) if ck == "const" else None
            p0, p1 = _sx_trim(s0, plus + 1, b)
            new_pos = (p0, p1, "offsetof(%s, %s)" % (tname, node["path"]))
            cur_used = not ck
        elif r["form"] != "head":
            r["out"] = "이 꼴(%s)은 바꾸지 않음" % r["form"]
            continue
        new_len = None
        ls = r.get("lspan")
        lk = const_expr(s0[ls[0]:ls[1]]) if ls else ""
        if ls and lk and not r["form"].startswith("elem") and not r.get("pos_only") and \
                const_value(s0[ls[0]:ls[1]].strip().rstrip("uUlL") if lk == "lit" else s0[ls[0]:ls[1]], fn.consts) == node["size"]:
            new_len = (ls[0], ls[1], "sizeof(((%s*)0)->%s)" % (tname, node["path"]))
            len_macro = " ".join(s0[ls[0]:ls[1]].split()) if lk == "const" else None
        if new_pos is None and new_len is None:
            r["out"] = r.get("out_was") or "바꿀 숫자가 없음(위치 0 이고 길이가 숫자가 아님)"
            continue
        memo = "offsetof 치환: 버퍼 %s 의 위치 %d, 길이 %d = %s.%s%s%s" % (buf, r["off"][1], r["len"], e["names"][-1], node["path"],
                                                                   ("[%d]" % (r["off"][1] - node["off"])) if (r["form"].startswith("elem") and node["array"]) else "",
                                                                   (". 커서 위치를 바꿈(지역 커서를 직선 코드에서 확정. 커서에 더한 상수식 %d개는 배치 검사로 확인)" % len(cur_checks)) if cur_used else "")
        for part in (new_pos, new_len):
            if part:
                edits.append((part[0], part[1], part[2], "offset", memo))
                plan.setdefault("edit_row", {})[(part[0], part[1])] = r
        if r.get("pos_only"):
            memo += ". 끝의 NUL 은 원래처럼 다음 바이트에 쓴다"
        checks.append([tname, node["path"], node["off"] if new_pos else None, node["size"] if new_len else None, pos_macro, len_macro])
        checks += [c for c in cur_checks if c not in checks]
        r["out"], r["mode"] = "변환", "offset"
    if edits:
        plan.update(mode="offset", edits=sorted(edits, key=lambda x: x[0]), atomic=False, checks=checks, tname=tname)
    return plan


def _sx_offset_verify(ctx, f, buf, plan):
    """(0.11.0) 바꾼 결과를 같은 분석기로 다시 읽어, 이 버퍼의 접근표(순서, 위치, 길이, 읽기·쓰기, 호출)가 원래와 같은지 본다.
    돌려주는 값: 다르면 사유, 같으면 빈 글"""
    fn, d = f["fn"], f["fn"].d
    text, last = [], 0
    for a, b, new, _w, _m in sorted([x for x in plan["edits"] if x[3] == "offset"], key=lambda x: x[0]):   # 기존 포인터로 바꾼 것은 넣지 않고 본다(그 행은 그대로 남는다)
        if a < last:
            return "바꾼 범위가 겹침"
        text.append(d.text[last:a])
        text.append(new)
        last = b
    text.append(d.text[last:])
    d2 = make_doc(d.rel, encode_work(d, "".join(text)))
    if not d2.ok:
        return "바꾼 결과를 다시 읽지 못함"
    blocks2 = d2.get_blocks()
    same = [b for b in fn.d.get_blocks() if b["kind"] == "func" and b["name"] == fn.blk["name"]]
    k = next((i for i, b in enumerate(same) if b["head"] == fn.blk["head"]), 0)
    same2 = [b for b in blocks2 if b["kind"] == "func" and b["name"] == fn.blk["name"]]
    if len(same2) != len(same):
        return "바꾼 결과에서 함수를 다시 찾지 못함"
    fn2 = _SxFn(ctx, d2, same2[k], fn.sx)
    fn2.run(blocks2)
    old = [r for r in fn.rows if r["buf"] == buf]
    new = [r for r in fn2.rows if r["buf"] == buf]
    sig = lambda r: (r["dir"], r["off"], r["len"], r["call"])
    if len(old) != len(new):
        return "다시 읽은 접근 수가 다름(%d -> %d)" % (len(old), len(new))
    for r0, r1 in zip(old, new):
        if sig(r0) != sig(r1):
            return "%d번째 줄의 접근이 다름(위치 %s 길이 %s -> 위치 %s 길이 %s)" % (r0["line"], r0["off"], r0["len"], r1["off"], r1["len"])
    return ""


def _layout_probe(ctx, rel, text, checks):
    """(0.11.0) 배치 검사: 병합 결과 뒤에 offsetof·sizeof 가 분석 값과 같은지 보는 줄을 붙여 컴파일만 한다(work/merged 에 임시 파일).
    배열 크기가 음수가 되면 오류가 나는 꼴이라 VS2008 에서도 된다. 돌려주는 값: (True/False/None, 설명)"""
    lines, owners = [], []                                     # (0.12.3) owners: 검사 줄마다 그 구조체(커서 상수는 None)
    ctx.__dict__.setdefault("_layout_fail", {})[rel] = None
    for k, c in enumerate(checks):
        t, path, off, size = c[:4]
        pm, lm = (list(c[4:6]) + [None, None])[:2]
        if t == "=expr":                                       # (0.11.1) 커서에 더한 상수식이 분석 값과 같은가
            lines.append("typedef char vupdate_layout_check_%d[((%s) == %d) ? 1 : -1];  /* 커서 상수 */" % (k, path, off))
            owners.append((None, path))
            continue
        conds = []
        if off is not None:
            conds.append("offsetof(%s, %s) == %d" % (t, path, off))
            if pm:
                conds.append("(%s) == %d" % (pm, off))     # 위치에 쓴 상수 매크로가 이 파일의 컴파일 옵션에서도 같은 값인가
        if size is not None:
            conds.append("sizeof(((%s*)0)->%s) == %d" % (t, path, size))
            if lm:
                conds.append("(%s) == %d" % (lm, size))
        if conds:
            lines.append("typedef char vupdate_layout_check_%d[(%s) ? 1 : -1];  /* %s.%s */" % (k, " && ".join(conds), t, path))
            owners.append((t, path))
    if not lines:
        return True, "확인할 값 없음"
    body = text if text.endswith("\n") else text + "\n"
    base_n = body.count("\n")                                   # 본문의 줄 수. 그다음 줄이 #include, 그 뒤가 검사 줄(검사 k 는 base_n + 2 + k 번째 줄)
    probe_text = body + "#include <stddef.h>\n" + "\n".join(lines) + "\n"
    plan = _compile_plan(ctx, rel)
    root = ctx.p("work", "merged")
    pdir, cfg = plan["pdir"], plan["cfg"]
    dname, bname = os.path.split(os.path.join(root, *rel.split("/")))
    src = os.path.join(dname, "vupdate_probe_" + bname)
    d = get_doc(ctx, rel)
    write_bytes(src, encode_work(d, probe_text))
    try:
        orig_proj = os.path.join(ctx.package, *pdir.split("/")) if pdir else ctx.package
        orig_src = os.path.dirname(os.path.join(ctx.package, *rel.split("/")))
        flags = cl_flags_for(ctx.env, cfg, os.path.join(root, *pdir.split("/")) if pdir else root, orig_proj, (orig_src,))
        key = _cc_key(ctx, root, rel, flags, plan["arch"])     # (0.14.1) 배치 검사도 같은 입력(검사 파일의 글 포함)이면 기록을 다시 쓴다
        if key:
            key = sha256_bytes(("layout\n%s\n%s" % (key, sha256_bytes(probe_text.encode("utf-8")))).encode("utf-8"))
        hit = _cc_get(ctx, key)
        t0 = time.time()
        if hit is not None:
            ran, diags, raw = hit["ran"], _cc_abs_diags(hit["diags"], root), "(같은 입력의 컴파일 결과를 다시 씀)\n" + hit["raw"]
        else:
            ran, diags, raw = run_cl_syntax(ctx.tools, src, dname, flags, ctx.cfg["limits"]["compile_timeout_sec"], plan["arch"])
            if ran:
                _cc_put(ctx, key, ran, _cc_rel_diags(diags, root, src), raw)
        _trace_cl(ctx, "배치검사", rel, "merged", pdir, "", hit is not None, key, ran, diags, time.time() - t0, flags)
        write_text(ctx.p("logs", "compile", "layout", rel.replace("/", "__") + ".log"), raw)
    except Exception as ex:
        return None, "배치 검사를 하지 못함(%s: %s)" % (type(ex).__name__, ex)
    finally:
        try:
            os.remove(src)
        except OSError:
            pass
    if not ran:
        return None, "컴파일러를 실행하지 못함"
    mine = [x for x in diags if x["kind"] != "warning" and os.path.basename(norm_rel(x.get("file") or "")).lower() == os.path.basename(src).lower()]
    bad = [x for x in mine if x["line"] > base_n + 1]
    if bad:
        idx = sorted({x["line"] - base_n - 2 for x in bad})
        what = ["%s.%s" % owners[i] if owners[i][0] else "커서 상수 %s" % owners[i][1] for i in idx if 0 <= i < len(owners)]
        hit = [owners[i] for i in idx if 0 <= i < len(owners)]
        if hit and len(hit) == len(idx) and all(o[0] for o in hit):   # 모두 구조체의 검사: 그 구조체만 빼면 된다(H-28). 커서 상수나 알 수 없는 줄이 섞이면 파일 전체
            ctx._layout_fail[rel] = sorted({o[0] for o in hit})
        return False, "컴파일러가 본 배치가 분석과 다름: %s" % (", ".join(what) or " | ".join(x["msg"][:80] for x in bad[:2]))
    if any(x["kind"] == "fatal error" for x in diags):
        return None, "파일이 치명적 오류로 중단돼 배치 검사 줄까지 가지 못함"
    return True, "배치 검사 통과(%d곳: offsetof·필드 크기가 분석 값과 같음)" % len(lines)


def _sx_mark_payload(rows, e, name):
    """(0.11.4) 길이를 모르는(실행 중에 정해지는) 접근 가운데 시작 위치가 상수이고 헤더(구조체 e) 밖인 것은 페이로드다. 바꿀 대상이 아니다"""
    for r in rows:
        if r.get("st") == "nolen" and r.get("off") is not None and not r["off"][0] and r["off"][1] >= e["size"]:
            r["outside"] = True
            r["out"] = "헤더(%s, %d바이트) 밖의 접근(페이로드. 길이는 실행 중에 정해짐). 그대로 둠" % (name, e["size"])


def _sx_plan_buffer(ctx, f, buf, opts, sx):
    """함수 하나, 버퍼 하나의 처리 계획. 돌려주는 값: {"buf", "mode", "struct", "edits": [(a, b, 새 글, 종류, 메모)], "why", "cands", "rows"}
    행마다 r["out"] 에 결과를 적는다("변환" 또는 바꾸지 않은 사유)."""
    fn, d = f["fn"], f["fn"].d
    rows = [r for r in fn.rows if r["buf"] == buf]
    info = fn.bufs[buf]
    plan = {"buf": buf, "mode": "", "struct": "", "edits": [], "why": "", "cands": [], "rows": rows, "atomic": False}
    fixed = []
    for r in rows:
        st_ = _sx_state(r)
        r["st"], r["mode"] = st_, ""
        if st_ == "whole":
            r["out"] = "버퍼 전체를 다루는 문장(그대로 둠)"
        elif st_ == "nopos":
            r["out"] = "위치 모름: " + (r["note"] or "위치 식을 계산하지 못함")
        elif st_ == "nolen":
            r["out"] = "길이 모름" + ((": " + r["note"]) if r["note"] and "길이" in r["note"] else "(길이 식을 숫자로 확인하지 못함)")
        elif st_ == "rel":
            r["out"] = "반복 안의 상대 위치(+%d). 반복마다 위치가 달라 필드 하나에 대응시키지 않음" % r["off"][1]
        elif r["nul"]:
            r["out"] = "%s 는 끝에 NUL 을 더 써서 필드 밖으로 나감. 위치 접근 그대로 둠" % r["call"]
            r["nul_cand"] = r["off"] is not None and not r["off"][0]   # (0.11.0) offsetof 치환이면 위치만 바꿀 수 있다(바이트는 같다)
        elif "증감" in r["form"]:
            r["out"] = "첨자에 증감(++)이 있어 그대로 둠"
        else:
            r["out"] = ""
            fixed.append(r)
    if not fixed:
        return plan

    def note_of(r, e, node, idx):
        return "버퍼 %s 의 위치 %d, 길이 %d = %s.%s%s" % (buf, r["off"][1], r["len"], e["names"][-1], node["path"], ("[%d]" % idx) if idx is not None else "")

    ovs = [o for o in fn.overlays if o["buf"] == buf]
    if ovs:                                                    # 1) 이미 겹쳐 보는 포인터가 있다: 그 포인터의 필드로
        plan["mode"] = "existing"
        fb = []
        for r in fixed:
            cand = [o for o in ovs if o["pos"] < r["pos"] < o["end"]]
            if not cand:
                r["out"] = "겹쳐 보는 포인터(%s)가 보이는 범위 밖" % ", ".join(sorted({o["var"] for o in ovs}))
                fb.append(r)
                continue
            o = max(cand, key=lambda x: x["pos"])
            e = sx["by_name"].get(o["type"])
            plan["struct"] = o["type"]
            if o["multi"] or o["off"] is None or o["off"][0]:
                r["out"] = "겹쳐 보는 포인터 %s 가 여러 번 대입되거나 놓인 위치를 모름" % o["var"]
            elif e is None or not e["ok"]:
                r["out"] = "겹쳐 보는 구조체 %s 의 배치를 확정하지 못함(%s)" % (o["type"], (sx.get("amb") or {}).get(o["type"], "정의를 찾지 못함") if e is None else e["why"])
            elif o["const"] and r["dir"] != "R":
                r["out"] = "겹쳐 보는 포인터 %s 가 const 여서 쓰는 문장에는 쓸 수 없음" % o["var"]
                fb.append(r)
            else:
                node, idx = _sx_node_for(e, o["off"][1], r)
                expr = _sx_field_expr(o["var"] + "->", node, r, idx) if node else None
                if node is None:
                    r["out"] = "%s 의 %s" % (o["type"], idx)
                elif expr is None:
                    r["out"] = "필드 %s.%s 의 타입이 이 함수의 인자와 맞지 않음(char 배열이 아님)" % (o["type"], node["path"])
                else:
                    plan["edits"].append((r["a"], r["b"], expr, "existing", note_of(r, e, node, idx)))
                    r["out"], r["mode"] = "변환", "existing"
        types = {o["type"] for o in ovs}
        e = sx["by_name"].get(next(iter(types))) if len(types) == 1 else None
        if e is not None and e.get("ok") and all(o["off"] == ("", 0) and not o["multi"] for o in ovs):
            _sx_mark_payload(rows, e, e["names"][-1])          # (0.11.4) 길이를 모르는 헤더 밖 접근
        if fb and e is not None and e.get("ok") and str(opts.get("method") or "offset").lower() != "local_copy" \
                and all(o["off"] == ("", 0) and not o["multi"] for o in ovs):
            mapped_fb = []                                     # (0.11.0) 포인터를 쓸 수 없는 접근: 같은 구조체 기준의 offsetof 로(버퍼는 그대로)
            for r in fb:
                node, idx = _sx_node_for(e, 0, r)
                if node is not None:
                    mapped_fb.append((r, node, idx))
            if mapped_fb:
                tmp = {"edits": [], "rows": rows, "why": ""}
                _sx_plan_offset(ctx, f, buf, tmp, e, mapped_fb, opts)
                plan["edits"] += tmp.get("edits") or []
                plan["edits"].sort(key=lambda x: x[0])
                for k in ("checks", "edit_row", "tname"):
                    if tmp.get(k):
                        plan[k] = tmp[k]
        return plan
    spans = {(r["off"][1], r["len"]) for r in fixed if not r["form"].startswith("elem")}
    elem_spans = {(r["off"][1], 1) for r in fixed if r["form"].startswith("elem")}
    forced = opts.get("struct")
    if isinstance(forced, dict):
        forced = forced.get(f["func"].split("::")[-1]) or forced.get(f["func"]) or forced.get(buf)
    e, plan["cands"], why = _sx_match(spans, sx, forced, "%s:%d %s() 버퍼 %s" % (f["rel"], fixed[0]["line"], f["func"], buf),
                                      see=lambda c: c["rel"] in _inc_reach(ctx, f["rel"]), extra=elem_spans)
    if e is None:                                              # 2) 대응하는 구조체가 없거나 정하지 못했다
        if not plan["cands"] and not forced:
            plan["hint"] = _sx_miss_hint(ctx, sx, f["rel"])       # 표의 줄마다 되풀이하지 않고 버퍼의 사유에만 붙인다
        plan["why"] = why
        for r in fixed:
            r["out"] = why
        return plan
    name = e["names"][-1]
    plan["struct"] = name
    if not _sx_sees(ctx, f["rel"], e, d, fn.blk["head"]):
        plan["why"] = "구조체 %s 의 정의(%s)가 이 파일에서 보이는지 확인하지 못함(include 를 찾지 못함)" % (name, e["rel"])
        for r in fixed:
            r["out"] = plan["why"]
        return plan
    _sx_mark_payload(rows, e, name)                            # (0.11.4) 길이를 모르는 헤더 밖 접근
    used = set(re.findall(r"(?<!\w)[A-Za-z_]\w*", fn.s[fn.blk["head"]:fn.blk["close"]]))
    safe = re.sub(r"\W+", "_", buf).strip("_")

    def fresh(base):
        n, k = base, 2
        while n in used:
            n, k = "%s%d" % (base, k), k + 1
        used.add(n)
        return n

    mapped = []
    for r in fixed:
        node, idx = _sx_node_for(e, 0, r)
        if node is None:
            r["out"] = "%s 의 %s" % (name, idx)
            if r["off"][1] >= e["size"]:                       # (0.11.0) 헤더 뒤의 페이로드: 바꿀 대상이 아니다(수동 검토에 올리지 않는다)
                r["outside"] = True
                r["out"] = "헤더(%s, %d바이트) 밖의 접근(페이로드). 그대로 둠" % (name, e["size"])
        else:
            mapped.append((r, node, idx))
    if str(opts.get("cast") or "existing") != "add" and str(opts.get("method") or "offset").lower() != "local_copy":
        for r in rows:                                         # (0.11.0) NUL 을 더 쓰는 호출: 시작 위치가 필드의 시작과 같으면 위치만 바꾼다
            if r.get("nul_cand") and r["st"] == "ok":
                node = next((x for x in e["nodes"] if x["leaf"] and x["off"] == r["off"][1] - 0), None)
                if node is not None and r["off"][1] < e["size"]:
                    r["pos_only"] = True
                    r["out_was"] = r["out"]
                    mapped.append((r, node, None))
    if not mapped:
        return plan
    method = str(opts.get("method") or "offset").lower()
    if str(opts.get("cast") or "existing") != "add" and method != "local_copy":
        return _sx_plan_offset(ctx, f, buf, plan, e, mapped, opts)  # (0.11.0) 기본: 숫자 위치·길이를 구조체 이름 기준의 같은 값으로
    # 3) 읽기만 하는 버퍼이고 구조체의 끝까지 읽는다: 로컬 구조체에 한 번 복사해 필드로 읽는다(캐스팅을 넣지 않는다)
    first = min((x[0] for x in mapped), key=lambda r: r["pos"])
    ins = fn.top_stmt(first["pos"])
    ls = d.text.rfind("\n", 0, ins) + 1 if ins is not None else -1
    read_only = all(r["dir"] == "R" for r in rows)
    covered = max(r["off"][1] + r["len"] for r, _n, _i in mapped if not r["form"].startswith("elem")) == e["size"] if \
        [1 for r, _n, _i in mapped if not r["form"].startswith("elem")] else False
    others_ok = info["const"]
    if not others_ok and ins is not None:
        occ = [m.start() for m in re.finditer(r"(?<![\w.>])%s(?!\w)" % re.escape(buf), fn.s[ins:fn.blk["close"]])]
        others_ok = all(any(r["a"] <= ins + p < r["b"] for r in rows) for p in occ)
    can_copy = (method == "local_copy" and read_only and covered and others_ok and info["kind"] in ("param", "local") and ins is not None
                and not d.text[ls:ins].strip() and "memcpy" in d.code)
    if can_copy:
        var = fresh("msg_" + safe)
        top, ind = _sx_body_top(d, fn.blk)
        ind2 = d.text[ls:ins]
        edits = [(top, top, ("%s%s %s;\n" % (ind, name, var)) if ind is not None else ("\n    %s %s;" % (name, var)), "local_copy",
                  "로컬 구조체 %s 선언" % name),
                 (ls, ls, "%smemcpy(&%s, %s, sizeof(%s));\n" % (ind2, var, buf, var), "local_copy", "버퍼의 처음 %d바이트를 로컬 구조체에 복사" % e["size"])]
        for r, node, idx in mapped:
            expr = _sx_field_expr(var + ".", node, r, idx)
            if expr is None:
                r["out"] = "필드 %s.%s 의 타입이 이 함수의 인자와 맞지 않음(char 배열이 아님)" % (name, node["path"])
                continue
            edits.append((r["a"], r["b"], expr, "local_copy", note_of(r, e, node, idx)))
            r["out"], r["mode"] = "변환", "local_copy"
        if len(edits) > 2:
            plan.update(mode="local_copy", edits=edits, atomic=True)
        return plan
    if str(opts.get("cast") or "existing") != "add":           # 4) 대응은 확인했지만 겹쳐 보는 포인터가 없다. 요청이 허락할 때만 넣는다
        why = []
        if not read_only:
            why.append("쓰는 문장이 있음")
        elif not covered:
            why.append("구조체의 끝까지 읽지 않음")
        elif not others_ok:
            why.append("버퍼가 다른 곳에서도 쓰임")
        for r, node, _idx in mapped:
            r["out"] = "대응 확인: %s.%s. 겹쳐 보는 포인터가 없어 바꾸지 않음(요청에 cast: add 를 주면 포인터를 추가해 바꾼다%s)" \
                       % (name, node["path"], (". 로컬 복사는 하지 않음: " + why[0]) if why else "")
        plan["why"] = "대응은 확인했으나 겹쳐 보는 포인터가 없음"
        return plan
    cst = "const " if info["const"] else ""
    var = fresh("pmsg_" + safe)
    if info["kind"] == "local":
        dm = re.search(r"(?<!\w)%s\s*\[[^\]\n]*\]\s*(?:=[^;]*)?;[^\n]*\n" % re.escape(buf), fn.s[fn.blk["open"]:fn.blk["close"]])
        if not dm:
            plan["why"] = "버퍼의 선언 줄을 찾지 못해 포인터를 넣을 자리를 정하지 못함"
            for r, _n, _i in mapped:
                r["out"] = plan["why"]
            return plan
        top = fn.blk["open"] + dm.end()
        ls2 = d.text.rfind("\n", 0, fn.blk["open"] + dm.start()) + 1
        ind = d.text[ls2:fn.blk["open"] + dm.start()]
        ind = ind if not ind.strip() else "    "
    else:
        top, ind = _sx_body_top(d, fn.blk)
    edits = [(top, top, ("%s%s%s* %s = (%s%s*)%s;\n" % (ind, cst, name, var, cst, name, buf)) if ind is not None
              else ("\n    %s%s* %s = (%s%s*)%s;" % (cst, name, var, cst, name, buf)), "cast", "겹쳐 보는 포인터 추가(%s)" % name)]
    for r, node, idx in mapped:
        expr = _sx_field_expr(var + "->", node, r, idx)
        if expr is None:
            r["out"] = "필드 %s.%s 의 타입이 이 함수의 인자와 맞지 않음(char 배열이 아님)" % (name, node["path"])
        elif top > r["a"]:
            r["out"] = "버퍼의 선언보다 앞에 있는 접근"
        else:
            edits.append((r["a"], r["b"], expr, "cast", note_of(r, e, node, idx)))
            r["out"], r["mode"] = "변환", "cast"
    if len(edits) > 1:
        plan.update(mode="cast", edits=edits, atomic=True)
    return plan


def _sx_plan_buffer_safe(ctx, f, buf, opts, sx):
    """_sx_plan_buffer 를 부른다. 오류가 나면 그 버퍼의 접근을 모두 '분석 중 오류로 바꾸지 않음'으로 둔 계획을 돌려준다(0.10.6).
    함수 하나를 분석하다 난 오류로 실행 전체가 멈추지 않게 하는 것이다. 이 접근들은 sLLM 에도 보내지 않는다."""
    try:
        return _sx_plan_buffer(ctx, f, buf, opts, sx)
    except Exception as e:
        LOG5.warn("%s %s() 버퍼 %s: 처리 계획을 세우다 실패했습니다(%s: %s). 이 버퍼의 접근은 바꾸지 않습니다"
                  % (f["rel"], f["func"], buf, type(e).__name__, e))
        rows = [r for r in f["fn"].rows if r["buf"] == buf]
        for r in rows:
            r["st"], r["mode"] = ("whole" if r["form"] == "whole" else "err"), ""
            r["out"] = "버퍼 전체를 다루는 문장(그대로 둠)" if r["form"] == "whole" else "분석 중 오류로 바꾸지 않음(%s)" % type(e).__name__
        return {"buf": buf, "mode": "", "struct": "", "edits": [], "why": "분석 중 오류(%s)" % type(e).__name__, "cands": [], "rows": rows, "atomic": False}


def _sx_field_table(rows):
    """확정 행으로 만든 필드 표의 글(대응하는 구조체가 없을 때 사람이 구조체를 만들 근거로 쓴다)."""
    spans = sorted({(r["off"][1], r["len"]) for r in rows if _sx_state(r) == "ok" and not r["nul"]})
    return ", ".join("[%d..%d)" % (o, o + l) for o, l in spans[:40])


# ---- 요청 하나를 처리한다
def _sx_hit(targets, rel, func, names):
    """요청의 targets 에 해당하는가. targets 가 비면 전부다. 파일 패턴(Src/Net/*), 함수 이름, 버퍼·배열·구조체 이름을 받는다."""
    if not targets:
        return True
    last = func.split("::")[-1]
    for t in targets:
        t2 = str(t).replace("\\", "/")
        if ("/" in t2 or "*" in t2 or "." in t2) and (fnmatch.fnmatch(rel.lower(), t2.lower()) or os.path.basename(rel).lower() == t2.lower()):
            return True
        if t2 in (func, last) or t2 in names:
            return True
    return False


def _sx_request(ctx, ft, files):
    """구조 분석 요청 하나(buffer_fields 또는 record_group)를 처리한다. 돌려주는 값: 변경 계약 dict(보고서에 실린다)
    확인된 것은 수정 레코드(검토 표시)로, 바꾸지 못한 것은 사유와 위치를 적은 수동 검토 이슈로 남긴다."""
    st, kind = ctx.store, ft["type"]
    res, sx = _sx_scan(ctx, files), _sx_structs(ctx)
    apply_on = ft.get("apply", True) is not False
    # (0.10.3) 규칙이 위치나 길이를 확정하지 못한 자리는 sLLM 에 맡긴다. 요청에 "llm": "off" 를 주거나 --no-llm 이면 맡기지 않는다
    llm_on = apply_on and str(ft.get("llm", "on")).lower() not in ("off", "false", "0", "no") and \
        (not ctx.opts.get("no_llm")) and bool(ctx.cfg["llm"].get("endpoint"))
    targets = [str(x) for x in (ft.get("targets") or [])]
    sql_i = ("INSERT INTO issues(path,start,end,line,source,rule_id,tier,llm,title,detail,after,review,status,note) "
             "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)")
    sql_e = ("INSERT INTO edits(path,base,start,end,before,after,origin,ref,issue_ids,review,status,note) "
             "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)")
    taken = {}

    def spans_of(rel):
        return taken.setdefault(rel, [(e["start"], e["end"]) for e in st.q("SELECT start, end FROM edits WHERE path=? AND status='accepted'", (rel,))])

    def free(rel, a, b):
        for x, y in spans_of(rel):
            if max(a, x) < min(b, y) or (a == b and x < a < y) or (x == y and a < x < b):
                return False
        return True

    def put(rel, d, a, b, after, title, note):
        cur = st.x(sql_i, (rel, a, b, d.line_of(a), "request", ft["id"], "T1", 0, title, d.text[a:b][:160], after[:4000], 0, "open", note[:300]))
        st.x(sql_e, (rel, "snapshot", a, b, d.text[a:b], after, "request", ft["id"], str(cur.lastrowid), 1, "accepted", note[:300]))
        spans_of(rel).append((a, b))

    def manual(rel, a, line, title, detail, note):
        st.x(sql_i, (rel, a, a, line, "request", ft["id"], "T3", 0, title, detail[:300], None, 0, "manual", note[:600]))

    stat = {"kind": kind, "apply": apply_on, "base": OrderedDict(), "target": OrderedDict(), "done": OrderedDict(), "left": OrderedDict(), "where": [],
            "llm": 0}

    def bump(box, key, n=1):
        stat[box][key] = stat[box].get(key, 0) + n

    if kind == "buffer_fields":
        opts = {"cast": ft.get("cast"), "struct": ft.get("struct"), "method": ft.get("method"), "cursor": ft.get("cursor")}
        inc_done, layout = {}, st.get_meta("sx_layout_checks", {}) or {}
        llm_meta = st.get_meta("sx_llm_fix", {}) or {}
        for f in res["fns"]:
            fn = f["fn"]
            for r in fn.rows:
                bump("base", _SX_STATE[_sx_state(r)])
            for o in fn.overlays:
                bump("base", "이미 구조체 필드로 접근(유지)", o["uses"])
            f["plans"] = f.get("plans") or {}
            for buf in sorted(fn.bufs):
                if not _sx_hit(targets, f["rel"], f["func"], [buf] + [o["type"] for o in fn.overlays]):
                    continue
                plan = _sx_plan_buffer_safe(ctx, f, buf, opts, _sx_view(ctx, sx, f["rel"]))
                f["plans"][buf] = plan
                d = fn.d
                bump("target", "문장", len(plan["rows"]))
                edits = plan["edits"]
                if any(x[3] == "offset" for x in edits) and apply_on:   # (0.11.0) 바꾼 결과를 다시 읽어 접근표가 같은지 보고, offsetof 에 쓸 stddef.h 를 챙긴다
                    try:
                        bad_v = _sx_offset_verify(ctx, f, buf, plan)
                    except Exception as ex:
                        bad_v = "다시 읽다 오류(%s)" % type(ex).__name__
                    if not bad_v and any("offsetof" in x[2] for x in edits) and not inc_done.get(f["rel"]):
                        if _sx_stddef_seen(ctx, f["rel"]):
                            inc_done[f["rel"]] = "seen"
                        else:
                            ip = _sx_include_at(d, fn.blk["head"])
                            clash = _std_name_clash(ctx, f["rel"], "stddef.h")
                            if clash:
                                bad_v = "offsetof 를 쓰려면 stddef.h 가 필요한데, 이 파일(또는 include 하는 패키지 헤더)이 직접 정의한 %s 와 겹칠 수 있어 넣지 않음" % ", ".join(clash)
                            elif ip is None or not free(f["rel"], ip, ip):
                                bad_v = "offsetof 를 쓰려면 stddef.h 가 필요한데 include 를 넣을 자리를 찾지 못함(#if 밖의 #include 줄이 없음)"
                            else:
                                put(f["rel"], d, ip, ip, "#include <stddef.h>\n", "요청사항: offsetof 를 쓰려고 stddef.h 를 include",
                                    "offsetof 치환: stddef.h 를 include(offsetof 가 정의된 표준 헤더)")
                                inc_done[f["rel"]] = "added"
                    if bad_v:
                        for r in plan["rows"]:
                            if r["out"] == "변환" and r["mode"] == "offset":
                                r["out"], r["mode"] = "바꾼 결과를 다시 읽은 검사에서 걸려 바꾸지 않음: " + bad_v, ""
                        edits = [x for x in edits if x[3] != "offset"]
                    else:
                        lc = layout.setdefault(f["rel"], [])
                        for c in plan.get("checks") or []:
                            if c not in lc:
                                lc.append(c)
                if apply_on and edits and plan["atomic"] and not all(free(f["rel"], a, b) for a, b, _n, _w, _m in edits[:2 if plan["mode"] == "local_copy" else 1]):
                    for r in plan["rows"]:
                        if r["out"] == "변환":
                            r["out"], r["mode"] = "다른 수정과 범위가 겹쳐 선언을 넣지 못함", ""
                    edits = []
                title = "요청사항: 전문 버퍼 %s 의 위치 접근을 필드 접근으로(%s)" % (buf, _SX_MODE.get(plan["mode"], ""))
                by_span = {(r["a"], r["b"]): r for r in plan["rows"]}
                by_span.update(plan.get("edit_row") or {})    # offsetof 치환은 행의 일부(숫자)만 바꾼다
                counted = set()
                for a, b, new, _w, memo in edits:
                    r = by_span.get((a, b)) if a != b else None
                    if not apply_on:
                        if r is not None:
                            r["out"], r["mode"] = "대응 확인(요청의 apply 가 꺼져 있어 바꾸지 않음)", ""
                        continue
                    if not free(f["rel"], a, b):
                        if r is not None:
                            r["out"], r["mode"] = "다른 수정과 범위가 겹쳐 바꾸지 못함", ""
                        continue
                    put(f["rel"], d, a, b, new, title, memo)
                    if r is not None and id(r) not in counted:
                        counted.add(id(r))
                        bump("done", _SX_MODE[r.get("mode") or plan["mode"]])
                left = [r for r in plan["rows"] if r["out"] != "변환" and r["st"] != "whole" and not r.get("outside")]
                for r in plan["rows"]:
                    if r["st"] == "whole":
                        bump("left", "버퍼 전체를 다루는 문장(그대로 둠)")
                    elif r.get("outside") and r["out"] != "변환":
                        bump("left", "헤더 밖(페이로드)의 접근(그대로 둠)")
                weak = fn.bufs.get(buf, {}).get("weak") and not plan["struct"]
                for r in left:
                    bump("left", re.sub(r"\d+", "N", re.split(r"[:(.]", r["out"])[0].strip()) or "그 밖")
                fixed_llm = [r for r in left if r.get("llm_fix")] if llm_on else []
                for r in fixed_llm:                            # (0.11.0) 대응 확인, 규칙이 식의 꼴을 고쳐 쓰지 못함: 정해 준 offsetof 꼴로 sLLM 에 맡긴다
                    la, lb = d.line_span(r["line"])
                    x = dict(r["llm_fix"], kind="fix", rid=ft["id"] + "-FIX", buf=buf, func=fn.blk["name"], line=r["line"],
                             off=r["off"][1], len=r["len"], text=" ".join(d.text[la:lb].split()))
                    cur = st.x(sql_i, (f["rel"], r["a"], r["b"], r["line"], "request", x["rid"], "T3", 1, _SX_LLM_FIX_TITLE, d.text[la:lb].strip()[:160], None, 1,
                                       "open", ("대응 확인: %s.%s(위치 %d, 길이 %s). 규칙이 식의 꼴을 고쳐 쓰지 못해 정해 준 offsetof 꼴로 sLLM 에 맡김(줄 제한·접근표 대조·배치 검사)"
                                                % (x["names"], x["path"], x["off"], x["len"]))[:300]))
                    x["iid"] = cur.lastrowid
                    llm_meta.setdefault(f["rel"], []).append(x)
                    r["out"] += " -> 정해 준 꼴로 sLLM 에 수정 요청"
                if fixed_llm:
                    stat["llm"] += len(fixed_llm)
                    stat["where"].append("%s:%d %s() 버퍼 %s: 대응 확인한 접근 %d곳을 정해 준 offsetof 꼴로 sLLM 에 수정 요청(줄 %s)" % (
                        f["rel"], fixed_llm[0]["line"], f["func"], buf, len(fixed_llm), ", ".join(str(r["line"]) for r in fixed_llm[:12])))
                    left = [r for r in left if r not in fixed_llm]
                sent = [r for r in left if r["st"] in ("nopos", "nolen")] if llm_on else []
                if sent:
                    anon = []
                    try:
                        cands = _sx_llm_cands(ctx, ft, d.struct[fn.blk["head"]:fn.blk["close"]], _sx_view(ctx, sx, f["rel"]), anon)
                    except Exception as e:
                        LOG5.warn("%s %s(): sLLM 에 줄 구조체 후보를 고르다 실패했습니다(%s: %s). 이 함수의 남은 자리는 보내지 않습니다"
                                  % (f["rel"], f["func"], type(e).__name__, e))
                        cands = []
                    for e in anon:
                        _sx_anon_log(sx, "%s:%d %s() 버퍼 %s" % (f["rel"], sent[0]["line"], f["func"], buf), e, "sLLM 에 줄 구조체 후보")
                    if anon:
                        stat["where"].append("%s:%d %s() 버퍼 %s: 이름 없는 구조체 %s 를 sLLM 에 줄 구조체 후보에서 뺌(이름으로 가리킬 수 없음)" % (
                            f["rel"], sent[0]["line"], f["func"], buf, ", ".join(_sx_anon_text(e) for e in anon[:3]) + (" 외" if len(anon) > 3 else "")))
                    if not cands:
                        tail = (" 필드 이름이 맞는 구조체는 있으나 이름이 없다: %s. 이름을 붙이면 대상이 된다" % ", ".join(_sx_anon_text(e) for e in anon[:2])) if anon \
                            else " 요청 파일의 struct 로 지정한다"
                        for r in sent:
                            r["out"] += " (필드 표를 줄 기존 구조체 후보가 없어 sLLM 에 보내지 않음.%s)" % tail
                        sent = []
                    else:
                        ft["_llm_structs"] = [n for n in OrderedDict.fromkeys((ft.get("_llm_structs") or []) + [e["names"][-1] for e in cands])][:12]
                        by_file = ft.setdefault("_llm_by_file", {})      # (0.10.8) 파일마다 따로 적어 둔다(같은 이름의 정의가 파일마다 다를 수 있다)
                        by_file[f["rel"]] = [n for n in OrderedDict.fromkeys(by_file.get(f["rel"], []) + [e["names"][-1] for e in cands])][:12]
                for r in sent:
                    la, lb = d.line_span(r["line"])
                    cur = st.x(sql_i, (f["rel"], r["a"], r["b"], r["line"], "request", ft["id"], "T3", 1, _SX_LLM_TITLE, d.text[la:lb].strip()[:160], None, 1,
                                       "open", ("규칙이 확정하지 못해 sLLM 의 판단에 맡김(검토 필요): " + r["out"])[:300]))
                    llm_meta.setdefault(f["rel"], []).append({"kind": "gen", "iid": cur.lastrowid, "buf": buf, "func": fn.blk["name"], "line": r["line"]})
                    r["out"] += " -> sLLM 에 수정 요청"
                if sent:
                    stat["llm"] += len(sent)
                    stat["where"].append("%s:%d %s() 버퍼 %s: sLLM 에 수정 요청 %d곳(줄 %s)" % (
                        f["rel"], sent[0]["line"], f["func"], buf, len(sent), ", ".join(str(r["line"]) for r in sent[:12]) + (" 외" if len(sent) > 12 else "")))
                    left = [r for r in left if r not in sent]
                if left and weak:                              # (0.11.0) 요소 읽기로만 대상이 된 버퍼에 맞는 구조체가 없다: 텍스트 버퍼일 수 있어 수동 검토에 올리지 않는다(struct_scan.md 에는 남는다)
                    bump("left", "맞는 구조체가 없는 약한 후보(텍스트 버퍼일 수 있음. 수동 검토에 올리지 않음)", 0)
                    left = []
                if left:
                    why = OrderedDict()
                    for r in left:
                        why.setdefault(re.split(r"[:(.]", r["out"])[0].strip(), []).append(r["line"])
                    summary = "; ".join("%s %d곳(줄 %s)" % (k, len(v), ", ".join(str(x) for x in v[:12]) + (" 외" if len(v) > 12 else "")) for k, v in why.items())
                    manual(f["rel"], left[0]["a"], left[0]["line"], "요청사항: 전문 버퍼 %s 의 위치 접근 %d곳을 바꾸지 않음(%s 함수)" % (buf, len(left), f["func"]),
                           left[0]["out"], summary + (plan.get("hint") or ""))
                    stat["where"].append("%s:%d %s() 버퍼 %s: %s" % (f["rel"], left[0]["line"], f["func"], buf, summary))
        st.set_meta("sx_layout_checks", layout)               # 검증 단계가 컴파일로 배치를 확인한다(_layout_probe)
        st.set_meta("sx_llm_fix", llm_meta)                   # sLLM 에 맡긴 접근: 지침(_sx_fix_guidance)과 답의 검사(_sx_llm_check)가 쓴다
    else:
        opts, renamed = {"var_name": ft.get("var_name"), "struct_name": ft.get("struct_name")}, {}
        for g in res["groups"]:
            names = [x["name"] for x in g["arrays"]]
            bump("base", "묶음")
            bump("base", "배열", len(names))
            bump("base", "사용처", sum(g["counts"].values()))
            if not _sx_hit(targets, g["rel"], g["func"], names):
                continue
            if opts["var_name"] or opts["struct_name"]:
                d0, blk0, blocks0, dup0 = g["_ctx"]
                key0 = (g["rel"], blk0["head"])
                try:
                    g2 = _sx_plan_group(ctx, d0, blk0, blocks0, g["arrays"], g["sites"], dup0, dict(opts, _taken=renamed.get(key0, [])))
                    g2["_ctx"] = g["_ctx"]
                    g.update(g2)
                    renamed.setdefault(key0, []).extend([g["var"], g["tag"]])
                except Exception as e:                        # (0.10.6) 이 묶음만 바꾸지 않는다
                    LOG5.warn("%s %s(): 묶음(%s)의 계획을 다시 세우다 실패했습니다(%s: %s). 이 묶음은 바꾸지 않습니다"
                              % (g["rel"], g["func"], ", ".join(names), type(e).__name__, e))
                    g["blocked"] = list(g.get("blocked") or []) + [(g["line"], "분석 중 오류로 바꾸지 않음(%s)" % type(e).__name__)]
                    g["edits"] = []
            d = g["_ctx"][0]
            bump("target", "묶음")
            bump("target", "사용처", sum(g["counts"].values()))
            blocked = list(g["blocked"])
            if not blocked and not all(free(g["rel"], a, b) for a, b, _n, _w in g["edits"]):
                blocked.append((g["line"], "다른 수정(규칙 수정 등)과 범위가 겹침. 묶음은 전부 바꾸거나 하나도 바꾸지 않는다"))
            g["result"] = ""
            if blocked:
                g["result"] = "바꾸지 않음"
                bump("left", "묶음")
                for _line, why in blocked:
                    bump("left", "  사유: " + re.split(r"[(:.]", why)[0].strip())
                note = "; ".join("%d번째 줄: %s" % x for x in blocked[:12])
                manual(g["rel"], g["arrays"][0]["a"], g["line"], "요청사항: 병렬 배열 묶음(%s)을 바꾸지 않음(%s 함수)" % (", ".join(names), g["func"]),
                       "기계적으로 바꾸지 못하는 곳 %d곳" % len(blocked), note)
                stat["where"].append("%s:%d %s() 묶음 %s: %s" % (g["rel"], g["line"], g["func"], ", ".join(names), note))
                g["blocked_all"] = blocked
                continue
            if not apply_on:
                g["result"] = "바꿀 수 있음(요청의 apply 가 꺼져 있어 바꾸지 않음)"
                continue
            title = "요청사항: 병렬 배열 %d개(%s)를 구조체의 배열 %s 로" % (len(names), ", ".join(names), g["var"])
            for a, b, new, what in g["edits"]:
                put(g["rel"], d, a, b, new, "%s(%s)" % (title, what), "레코드 번호는 그대로이고 배열 이름이 필드가 된다. 메모리 배치는 달라진다(배열별 -> 레코드별)")
                bump("done", what)
            bump("done", "묶음")
            g["result"] = "바꿈"
    st.commit()
    LOG5.info("요청 %s (%s): 기준 %s / 대상 %s / 규칙으로 바꿈 %s / 바꾸지 않음 %s"
              % (ft["id"], "전문 버퍼의 필드 접근" if kind == "buffer_fields" else "병렬 배열의 레코드 묶음",
                 ", ".join("%s %d" % kv for kv in stat["base"].items()) or "없음", ", ".join("%s %d" % kv for kv in stat["target"].items()) or "없음",
                 ", ".join("%s %d" % kv for kv in stat["done"].items()) or "없음",
                 ", ".join("%s %d" % (k.strip(), v) for k, v in stat["left"].items()) or "없음"))
    note = [("확정한 것은 규칙으로 바꿨다. 규칙이 위치나 길이를 확정하지 못한 %d곳은 sLLM 에 수정을 요청했다(검토 필요)." % stat["llm"]) if stat["llm"]
            else ("전부 규칙으로 처리했다(sLLM 에 보낸 것 없음)." if apply_on else "탐지와 보고만 했다."), "문장별 표: out/struct_scan.md"]
    if kind == "buffer_fields":
        note.insert(1, "버퍼와 전문 길이, 송수신 호출은 건드리지 않았다. 위치와 길이가 기존 구조체의 필드와 같은 접근만 바꿨다. "
                       "기본은 숫자 위치·길이를 같은 값의 offsetof·필드 크기 식으로 바꾸는 것이다(주소와 길이가 그대로다. 값이 같은지는 검증 단계가 컴파일로 확인한다).")
    else:
        note.insert(1, "한 함수의 지역 배열만 본다. 묶음은 전부 바꾸거나 하나도 바꾸지 않는다.")
    return {"id": ft["id"], "type": kind, "target": ", ".join(targets) or "(탐지된 전체)", "rename": {}, "counts": stat["done"],
            "note": " ".join(note), "sx": stat, "reasons": ["요청에서 apply 를 껐다(탐지와 보고만)"] if not apply_on else [],
            "applied": True if apply_on else False}


def _request_safe(ctx, ft, fn, *args):
    """요청 하나를 처리하는 함수 fn(*args) 를 부른다. 오류가 나면 이 요청이 넣은 수정과 이슈를 모두 되돌리고(일부만 바뀐 결과를 내지 않게),
    사유를 수동 검토 목록과 보고서에 남긴 뒤 계속한다(0.10.6). 돌려주는 값: 변경 계약 dict"""
    st = ctx.store

    def sp(sql):
        try:                                      # 안에서 commit 했으면 저장 지점은 이미 없다. 그때는 할 일이 없다
            st.x(sql)
        except sqlite3.Error:
            pass

    st.commit()
    sp("SAVEPOINT sx_request")
    try:
        out = fn(*args)
        sp("RELEASE sx_request")
        return out
    except Exception as e:
        sp("ROLLBACK TO sx_request")
        sp("RELEASE sx_request")
        why = "%s을 처리하다 오류가 나서 이 요청은 적용하지 않음(%s: %s)" % ("구조 분석 요청" if ft["type"] != "array_to_struct" else "배열 요청", type(e).__name__, str(e)[:200])
        LOG5.error("요청 %s (%s): %s" % (ft["id"], ft["type"], why))
        LOG5.error("  " + " | ".join(x.strip() for x in traceback.format_exc().strip().split("\n")[-6:])[:900])
        st.x("INSERT INTO issues(path,start,end,line,source,rule_id,tier,llm,title,detail,review,status,note) "
             "VALUES('',0,0,0,'request',?,'T3',0,?,?,0,'manual',?)",
             (ft["id"], "요청사항 %s 을(를) 처리하지 못함(도구의 오류)" % ft["type"], json.dumps({k: v for k, v in ft.items() if not k.startswith("_")},
                                                                                  ensure_ascii=False)[:300], why[:600]))
        st.commit()
        return {"id": ft["id"], "type": ft["type"], "target": str(ft.get("target") or ", ".join(str(x) for x in (ft.get("targets") or [])) or "(탐지된 전체)"), "rename": {}, "counts": {},
                "note": why, "sx": {"kind": ft["type"], "apply": False, "base": {}, "target": {}, "done": {}, "left": {"도구의 오류": 1}, "where": [why], "llm": 0},
                "reasons": [why], "applied": False}


def _sx_write_scan(ctx):
    """구조 분석의 결과를 out/struct_scan.md 에 쓴다. 전문 버퍼는 문장마다, 병렬 배열은 묶음마다 처리 결과와 사유를 적는다."""
    res = getattr(ctx, "_sx_res", None)
    if res is None:
        return
    sx = _sx_structs(ctx)
    L = ["# 구조 분석 결과(전문 버퍼의 필드 접근, 지역 병렬 배열의 묶음)", "",
         "- 본 함수 %d개. 읽지 못한 함수 %d개" % (res["functions"], res["unreadable"]),
         "- 글자 수준의 분석이다. 매크로로 감싼 접근, 포인터를 커서로 쓰는 꼴, 보조 함수가 위치를 올리는 꼴, 지역 변수가 아닌 커서는 읽지 못한다.",
         "- 위치는 버퍼의 처음을 0 으로 센 바이트다. `+10` 은 반복 한 바퀴 안의 상대 위치다.", ""]
    for x in res["errors"]:
        L.append("- 읽지 못함: " + x)
    L += ["", "## 1. 전문 버퍼", ""]
    n = 0
    for f in res["fns"]:
        fn = f["fn"]
        vw = _sx_view(ctx, sx, f["rel"])
        for o in fn.overlays:
            e = vw["by_name"].get(o["type"])
            L.append("- `%s:%d` %s(): 버퍼 `%s`%s 를 `%s* %s` 로 겹쳐 본다. 필드 접근 %d곳(유지)%s"
                     % (f["rel"], o["line"], f["func"], o["buf"], (" + %d" % o["off"][1]) if o["off"] and o["off"][1] else "", o["type"], o["var"], o["uses"],
                        "" if (e and e["ok"]) else (" — 이 구조체의 배치는 확정하지 못함: %s" % (e["why"] if e else (vw.get("amb") or {}).get(o["type"], "정의를 찾지 못함")))))
        for buf in sorted(fn.bufs):
            rows = [r for r in fn.rows if r["buf"] == buf]
            if not rows:
                continue
            n += 1
            plan = (f.get("plans") or {}).get(buf)
            L += ["", "### %s:%d %s() 의 버퍼 `%s` (%s)" % (f["rel"], f["line"], f["func"], buf, {"param": "함수 인자", "local": "지역 배열", "global": "전역",
                                                                                          "member": "멤버로 보임"}[fn.bufs[buf]["kind"]]), ""]
            if plan is not None:
                L.append("- 처리: %s%s" % (_SX_MODE.get(plan["mode"], "바꾸지 않음"), (" / 구조체 `%s`" % plan["struct"]) if plan["struct"] else ""))
                if plan["why"]:
                    L.append("- 사유: %s%s" % (plan["why"], plan.get("hint") or ""))
                if plan["cands"] and not plan["mode"]:
                    L.append("- 배치가 맞는 구조체 후보: %s" % ", ".join("`%s`" % c for c in plan["cands"]))
            ft_ = _sx_field_table(rows)
            if ft_:
                L.append("- 확정된 구간(위치): %s" % ft_)
            for (tag, v), k in fn.stride.items():
                if any(r["off"] is not None and r["off"][0] == tag for r in rows):
                    L.append("- 반복 한 바퀴의 간격(커서 %s): %s" % (v, ("%d바이트" % k) if k is not None else "일정하지 않음(증가량이 상수가 아니거나 분기에 따라 다름)"))
            L.append("")
            L += _table(["줄", "방향", "위치", "길이", "접근", "상대편", "상태", "결과"],
                        [(r["line"], {"W": "쓰기", "R": "읽기", "?": "모름"}[r["dir"]],
                          "?" if r["off"] is None else ("%s%d" % ("+" if r["off"][0] else "", r["off"][1])), "?" if r["len"] is None else r["len"],
                          "%s / %s" % (r["call"], r["form"]), "`%s`" % r["peer"].replace("|", "\\|")[:40] if r["peer"] else "",
                          _SX_STATE[_sx_state(r)], (r.get("out") or "(요청 대상이 아님)").replace("|", "\\|")) for r in rows])
    if not n:
        L.append("- 위치로 접근하는 전문 버퍼를 찾지 못했다.")
    L += ["", "## 2. 지역 병렬 배열의 묶음", ""]
    for g in res["groups"]:
        lab = {"sub": "첨자 접근", "sizeof": "sizeof(이름)", "count": "요소 수(sizeof 나눗셈)", "zero": "0 으로 지우는 문장", "fill": "값으로 채우는 문장", "bare": "이름을 통째로 사용"}
        L += ["### %s:%d %s()" % (g["rel"], g["line"], g["func"]), "",
              "- 배열: %s" % ", ".join("`%s %s%s`" % (x["type"], x["name"], "".join("[%s]" % q for q in x["dims"])) for x in g["arrays"]),
              "- 레코드 수: `%s` / 사용처: %s" % (g["rows"], ", ".join("%s %d" % (lab[k], v) for k, v in g["counts"].items()) or "없음"),
              "- 결과: %s" % (g.get("result") or ("바꿀 수 있음(요청 대상이 아님)" if not g["blocked"] else "바꿀 수 없음(요청 대상이 아님)"))]
        for line, why in (g.get("blocked_all") or g["blocked"]):
            L.append("  - %d번째 줄: %s" % (line, why))
        L += ["", "```cpp", g["definition"], "```", ""]
    if not res["groups"]:
        L.append("- 같은 레코드 번호로 함께 쓰이는 지역 배열을 찾지 못했다(파일 범위 배열과 멤버 배열은 보지 않는다).")
    used = OrderedDict()                                       # 이름 -> 그 이름을 쓴 파일들(같은 이름의 정의가 파일마다 다를 수 있다)
    for f in res["fns"]:
        plans = list((f.get("plans") or {}).values())
        for nm in [o["type"] for o in f["fn"].overlays] + [p["struct"] for p in plans if p["struct"]] + [c for p in plans for c in p["cands"]]:
            if f["rel"] not in used.setdefault(nm, []):
                used[nm].append(f["rel"])
    L += ["", "## 3. 구조체(위에 나온 것)", ""]
    rows = []
    for name in sorted(used):
        seen = []
        for rel in used[name]:
            vw = _sx_view(ctx, sx, rel)
            e = vw["by_name"].get(name)
            key = id(e) if e is not None else (vw.get("amb") or {}).get(name, "")
            if key in seen:
                continue
            seen.append(key)
            if e is None:
                rows.append((name, "-", "-", ((vw.get("amb") or {}).get(name) or "정의를 찾지 못함") + ((" — 쓰는 파일 %s" % rel) if name in sx["dup"] else "")))
                continue
            how = (vw.get("how") or {}).get(name, "")
            rows.append((name, "%s:%d" % (e["rel"], e["line"]), e["size"] if e["ok"] else "-",
                         ("확정: " + ", ".join("%s[%d..%d)" % (x["path"], x["off"], x["off"] + x["size"]) for x in e["nodes"][:30]) if e["ok"]
                          else "확정하지 못함: " + e["why"]) + ((" — %s(쓰는 파일 %s)" % (how, rel)) if how else "")))
    L += _table(["구조체", "정의", "크기", "배치"], rows) if rows else ["- 없음"]
    os.makedirs(ctx.p("out"), exist_ok=True)
    write_text(ctx.p("out", "struct_scan.md"), "\n".join(L) + "\n")
    LOG5.info("구조 분석 결과: %s" % ctx.p("out", "struct_scan.md"))


def _sx_names(res):
    """구조 분석이 찾은 것의 이름(버퍼, 겹쳐 보는 구조체, 병렬 배열, 그것이 든 함수). 요청문의 이름이 여기에 있으면 대상을 그것으로 좁힌다."""
    out = set()
    for f in res["fns"]:
        if f["fn"].rows:
            out.add(f["func"].split("::")[-1])
            out.update(f["fn"].bufs)
            out.update(o["type"] for o in f["fn"].overlays)
    for g in res["groups"]:
        out.add(g["func"].split("::")[-1])
        out.update(x["name"] for x in g["arrays"])
    return out


def _name_where(ctx, files, name):
    """이름이 코드에 처음 나온 곳과 나온 횟수. 돌려주는 값: (파일, 줄, 횟수). 없으면 ("", 0, 0)"""
    first, n = ("", 0), 0
    rx = re.compile(r"(?<!\w)%s(?!\w)" % re.escape(name))
    for rel in files:
        d = get_doc(ctx, rel)
        if name not in d.code:
            continue
        hits = [m.start() for m in rx.finditer(d.code)]
        if hits and not first[0]:
            first = (rel, d.line_of(hits[0]))
        n += len(hits)
    return first[0], first[1], n


# ---------------------------------------------------------------------------
# 배열·표 -> 구조체 (0.8.0 에서 다시 씀. 15_구분별_검토현황과_구현명세 4절, 6.2 의 D2, 7.2 의 E5)
# 순서: _array_scan(선언 찾기, 기호 구분, 사용처 전수 분류) -> _array_gate(적용할지 판정) -> _array_apply(수정 레코드)
# 원칙: (1) 같은 이름이라도 다른 기호(구조체 멤버, 같은 이름의 지역 변수)는 건드리지 않는다
#       (2) 이름이 나온 곳을 전부 세고 하나도 남기지 않고 분류한다. 처리 범위 밖 파일도 센다
#       (3) 기계적으로 못 바꾸는 곳이 있고 정책이 stop 이면 아무것도 적용하지 않는다(선언과 사용처가 어긋나면 컴파일되지 않는다)
#       (4) 초기화 목록(데이터)은 수정 범위에 넣지 않는다. 선언의 '타입 이름[크기]' 부분만 바꾼다
# ---------------------------------------------------------------------------
_COUNTOF_RE = re.compile(r"\b(?:_countof|ARRAYSIZE|_ARRAYSIZE|ARRAY_SIZE|RTL_NUMBER_OF|NELEM|countof|dimof)\s*\(\s*$")
_ARR_CLASS_LABEL = OrderedDict([
    ("decl", "선언"), ("const_index", "상수 인덱스"), ("var_index", "변수 인덱스"), ("col_const", "열 상수"), ("col_var", "열 변수"),
    ("row_bare", "행을 통째로 사용"), ("bare", "이름을 통째로 사용"), ("mem_arg", "메모리·입출력 함수의 인자"), ("addr_name", "이름의 주소(&이름)"),
    ("decl_odd", "선언(지원하지 않는 꼴)"), ("countof", "요소 수 매크로(_countof 등)"), ("sizeof_name", "sizeof(이름)"), ("sizeof_row", "sizeof(행)"), ("sizeof_elem", "sizeof 안의 요소"),
    ("other_symbol", "다른 기호(같은 이름)"), ("out_of_scope", "처리 범위 밖 파일")])


_ARR_OLD_KEYS = ("variable_index", "bare_use", "on_unresolved", "llm_variable_index", "llm_other_uses", "convert_declaration")


def _array_policy(ft):
    """배열 요청의 처리 방식. 0.9.0 부터 한 가지다(정책 키는 뺐다).
    기계적으로 바꿀 수 있는 곳(선언, 상수 인덱스 등)은 규칙으로, 그 밖의 사용처(변수 인덱스, 통째 사용)는 sLLM 에 맡기고,
    맡긴 곳이 하나라도 실패하면 그 요청의 수정을 전부 되돌린다(일부만 바뀐 결과는 컴파일되지 않는다)."""
    return {"var": "llm", "bare": "llm", "on_unresolved": "stop", "legacy": False, "convert": True}


def _site_sub(code, ne, shape):
    """이름 뒤가 옛 접근 꼴인가. 1차원은 이름[..], 2차원은 이름[..][..] 이다. 구조체로 바뀐 뒤에 남으면 컴파일되지 않는 꼴이다."""
    a = ne
    while a < len(code) and code[a] in " \t":
        a += 1
    if a >= len(code) or code[a] != "[":
        return False
    if shape != "2d":
        return True
    e1 = _match_fwd(code, a, "[", "]", 4000)
    if e1 < 0:
        return False
    b = e1 + 1
    while b < len(code) and code[b] in " \t":
        b += 1
    return b < len(code) and code[b] == "["


def _count_sub(code, target, shape):
    """본문에서 옛 접근 꼴의 수를 센다(잔여 재탐지용)."""
    return sum(1 for m in re.finditer(r"\b%s\b" % re.escape(target), code) if _site_sub(code, m.end(), shape))


def _bracket_end(code, pos):
    """pos 의 '[' 와 짝이 되는 ']' 의 위치(없으면 -1)."""
    return _match_fwd(code, pos, "[", "]", 4000)


def _array_decl_rx(target):
    """'타입 이름[크기]' 또는 '타입 이름[행][열]' 로 시작하는 선언(줄의 처음). 초기화 목록은 잡지 않는다."""
    return re.compile(r"(?m)^(?P<indent>[ \t]*)(?P<pre>(?:(?:extern|static|const|volatile)\s+)*)(?P<type>[A-Za-z_][\w \t]*?[\w\*])\s*"
                      r"\b%s\s*\[\s*(?P<d1>[^\]\n]*)\]\s*(?:\[\s*(?P<d2>[^\]\n]*)\]\s*)?(?==|;)" % re.escape(target))


def _array_scan(ctx, ft):
    """배열(표)의 선언을 정하고, 이름이 나온 곳을 전부 분류한다. 돌려주는 값: 계획 dict
      ok, why          선언과 구조체 정의를 정했는가, 못 정한 이유
      shape            "1d" 또는 "2d"
      elem, n, rows    요소 타입, 필드 수(1차원은 요소 수, 2차원은 열 수), 2차원의 행 크기 글자
      struct, definition, fields   구조체 이름, 정의 본문, {인덱스: 필드 이름}
      decls            바꿀 선언 목록 [{rel, start, end, indent, pre, d1, in_func, primary}]
      sites            사용처 목록 [{rel, start, end, line, cls, ...}]. decl 과 other_symbol, out_of_scope 도 들어 있다
      counts, total    분류별 건수, 이름이 나온 전체 건수(둘의 합이 같아야 한다)
      warnings         사람이 알아야 할 것(## 매크로, 모양 등)"""
    st, target = ctx.store, ft["target"]
    plan = {"ok": False, "why": "", "shape": "1d", "sites": [], "decls": [], "counts": OrderedDict(), "total": 0, "warnings": [],
            "definition": "", "struct": "", "fields": {}, "elem": "", "n": 0, "rows": "", "const": False}
    files = [(r["path"], r["status"]) for r in st.q("SELECT path, status FROM files WHERE kind='source' ORDER BY path")]
    name_rx = re.compile(r"\b%s\b" % re.escape(target))
    decl_rx = _array_decl_rx(target)
    # ---- 1) 선언 후보를 모으고 종류를 가른다: 파일 범위 / 함수 안 / 구조체 멤버
    cands = []
    for rel, status in files:
        d = get_doc(ctx, rel)
        if not d.ok or target not in d.code:
            continue
        blocks = d.get_blocks()
        for m in decl_rx.finditer(d.code):
            if m.group("type").split()[-1] in _NOT_TYPE_WORDS:
                continue
            k = block_at(blocks, m.start("type"))
            while k >= 0 and blocks[k]["kind"] == "container" and re.search(r"\bnamespace\b|\bextern\b", d.struct[blocks[k]["head"]:blocks[k]["open"]]):
                k = blocks[k]["parent"]                      # namespace, extern "C" 안은 파일 범위로 본다
            where = "file" if k < 0 else ("member" if blocks[k]["kind"] == "container" else "func")
            fk = block_at(blocks, m.start("type"), ("func",))
            dims_end = (m.end("d2") if m.group("d2") is not None else m.end("d1")) + 1
            cands.append({"rel": rel, "status": status, "start": m.start("pre") if m.group("pre") else m.start("type"), "end": dims_end,
                          "tail": m.end(),
                          "line_start": m.start(), "indent": m.group("indent"), "pre": m.group("pre") or "",
                          "type": " ".join(m.group("type").split()), "d1": m.group("d1").strip(), "d2": m.group("d2"),
                          "where": where, "extern": "extern" in (m.group("pre") or ""), "static": "static" in (m.group("pre") or ""),
                          "func": (blocks[fk]["open"], blocks[fk]["close"], blocks[fk]["name"]) if fk >= 0 else None,
                          "has_init": d.code[m.end():m.end() + 1] == "="})
    file_decls = [c for c in cands if c["where"] == "file"]
    func_decls = [c for c in cands if c["where"] == "func"]
    scope, chosen = "", []
    if file_decls:
        defs = [c for c in file_decls if not c["extern"]]
        if ft.get("defined_in"):
            want = norm_rel(ft["defined_in"]).lower()
            defs = [c for c in defs if c["rel"].lower() == want]
        def_files = sorted({c["rel"] for c in defs})
        if len(def_files) > 1:
            plan["why"] = "같은 이름의 정의가 여러 파일에 있음(%s). 요청에 defined_in 을 준다" % ", ".join(def_files[:4])
            return _array_fill_other(ctx, ft, plan, files, name_rx, cands, [])
        if defs and all(c["static"] for c in defs):
            scope, chosen = "file", [c for c in file_decls if c["rel"] == defs[0]["rel"]]
        else:
            scope, chosen = "global", file_decls
    elif func_decls:
        if ft.get("function"):
            func_decls = [c for c in func_decls if c["func"] and c["func"][2].split("::")[-1] == ft["function"].split("::")[-1]]
        if len(func_decls) != 1:
            plan["why"] = ("함수 안의 선언이 %d곳 있음. 요청에 function(함수 이름)을 준다" % len(func_decls)) if func_decls else "요청의 function 에 그 선언이 없음"
            return _array_fill_other(ctx, ft, plan, files, name_rx, cands, [])
        scope, chosen = "function", func_decls
    else:
        plan["why"] = "배열의 선언을 패키지에서 찾지 못함"
        return _array_fill_other(ctx, ft, plan, files, name_rx, cands, [])
    plan["scope"] = scope
    # ---- 2) 선언끼리 타입과 크기가 같은지, 1차원인지 2차원인지
    src_files = [rel for rel, _s in files]
    types = {c["type"] for c in chosen}
    is2d = {c["d2"] is not None for c in chosen}
    why = ""
    if len(types) != 1:
        why = "선언마다 요소 타입이 다름(%s)" % ", ".join(sorted(types))
    elif len(is2d) != 1:
        why = "선언마다 차원이 다름(1차원과 2차원이 섞여 있음)"
    elif ft.get("stride"):
        why = "평면 배열을 레코드 간격으로 나누는 변환(stride)은 이 판에서 지원하지 않음"
    shape = "2d" if True in is2d else "1d"
    plan["shape"], plan["elem"] = shape, (sorted(types)[0] if types else "")
    plan["const"] = any("const" in c["pre"] or re.search(r"\bconst\b", c["type"]) for c in chosen)
    size_texts = sorted({(c["d2"] if shape == "2d" else c["d1"]).strip() for c in chosen if (c["d2"] if shape == "2d" else c["d1"]).strip()})
    is_int = lambda x: re.match(r"^%s$" % _INT_LIT, x) is not None
    mapping = ft["mapping"]
    need_names = set(k for k in mapping if not is_int(k))
    for t in size_texts:
        need_names.update(re.findall(r"[A-Za-z_]\w*", t))
    vals = _resolve_names(ctx, src_files, sorted(need_names))
    n = None
    if not why:
        sv = {const_value(t, vals) for t in size_texts}
        if len(sv) != 1 or None in sv:
            why = "배열 크기를 정할 수 없음(%s)" % (", ".join(size_texts) or "크기를 적은 선언이 없음")
        else:
            n = sv.pop()
            if not 0 < n <= 1024:
                why = "%s(%d)가 구조체의 필드 수로 맞지 않음(1~1024)" % ("열 수" if shape == "2d" else "배열 크기", n)
    idx = {}
    if not why:
        for k, field in mapping.items():
            v = _to_int(k) if is_int(k) else vals.get(k)
            if v is None:
                why = "인덱스 이름 %s 의 값을 패키지에서 찾지 못함(#define 이나 enum 이 없음)" % k
                break
            if v in idx or not 0 <= v < n:
                why = "인덱스 %s(%d)가 다른 것과 겹치거나 크기(%d)를 벗어남" % (k, v, n)
                break
            idx[v] = field
    if not why:
        elem = plan["elem"]
        sname = ft.get("struct_name") or (target.upper() + ("_ROW_T" if shape == "2d" else "_T"))
        ftypes = ft.get("types") or {}
        body = []
        for i in range(n):
            if i in idx:
                body.append("%s %s;" % (ftypes.get(idx[i], elem), idx[i]))
            elif ft.get("unmapped", "reserved") != "drop":
                idx.setdefault(i, None)
                body.append("%s reserved_%d;" % (elem, i))
        lines = ["typedef struct %s" % sname, "{"] + ["    " + b for b in body] + ["} %s;" % sname]
        plan.update(ok=True, n=n, struct=sname, definition="\n".join(lines),
                    fields={i: (idx[i] if idx.get(i) else "reserved_%d" % i) for i in range(n) if i in idx},
                    rows=sorted({c["d1"] for c in chosen if c["d1"]})[0] if shape == "2d" and any(c["d1"] for c in chosen) else "")
        heads = [c for c in chosen if os.path.splitext(c["rel"])[1].lower() in (".h", ".hh", ".hpp", ".hxx")]
        prim = (heads or [c for c in chosen if not c["extern"]] or chosen)[0]
        prim_base = os.path.basename(prim["rel"]).lower()
        seen_files = set()
        for c in chosen:
            c["primary"] = c is prim
            # 이 파일이 정의가 든 파일을 직접 include 하지 않으면, 이 파일의 첫 선언 앞에도 정의를 넣어야 타입이 보인다
            if c is prim:
                c["need_def"] = True
                seen_files.add(c["rel"])
            elif c["rel"] not in seen_files:
                seen_files.add(c["rel"])
                incs = {os.path.basename(norm_rel(r["header"])).lower() for r in st.q("SELECT header FROM includes WHERE path=?", (c["rel"],))}
                c["need_def"] = c["rel"] != prim["rel"] and prim_base not in incs
            else:
                c["need_def"] = False
        if sum(1 for c in chosen if c.get("need_def")) > 1:  # 정의가 여러 파일에 들어가면 같은 번역 단위에서 두 번 보일 수 있다. 가드로 막는다
            guard = re.sub(r"\W", "_", sname).upper() + "_DEFINED"
            plan["definition_guarded"] = "#ifndef %s\n#define %s\n%s\n#endif" % (guard, guard, plan["definition"])
            plan["warnings"].append("구조체 정의를 %d개 파일에 넣었다(정의가 든 파일을 include 하지 않는 선언이 있음). 중복을 막는 가드(%s)로 감쌌다. 공용 헤더로 모으는 것을 검토한다"
                                    % (sum(1 for c in chosen if c.get("need_def")), guard))
        plan["decls"] = chosen
        # 초기화 목록의 모양(보고용). 데이터는 바꾸지 않으므로 모양이 달라도 변환은 유효하다
        for c in chosen:
            if c["has_init"]:
                d = get_doc(ctx, c["rel"])
                op = d.struct.find("{", c["tail"])
                if op >= 0 and not d.struct[c["tail"] + 1:op].strip():
                    sh = init_shape(d.struct, op)
                    plan["init"] = {"rel": c["rel"], "chars": (sh["end"] - op) if sh["ok"] else 0, "rows": sh["rows"],
                                    "row_counts": sh["row_counts"], "flat": sh["flat"], "macro_rows": sh["macro_rows"]}
                    if shape == "2d" and sh["rows"] == 0 and sh["flat"]:
                        plan["warnings"].append("초기화 목록에 안쪽 중괄호가 없다(평면으로 적은 표). 구조체 배열에서도 유효하지만 검토한다")
                    if sh["macro_rows"]:
                        plan["warnings"].append("초기화 목록의 행이 매크로 호출로 보인다. 요소 수를 확인하지 못했다")
                    over = [k for k in sh["row_counts"] if shape == "2d" and k > n]
                    if over:
                        plan["warnings"].append("요소가 열 수(%d)보다 많은 행이 있다(%s개짜리)" % (n, ", ".join(str(k) for k in over)))
    plan["why"] = why
    return _array_fill_other(ctx, ft, plan, files, name_rx, cands, chosen, vals)


def _array_fill_other(ctx, ft, plan, files, name_rx, cands, chosen, vals=None):
    """이름이 나온 곳을 전부 분류해 plan["sites"] 에 채운다(선언을 못 정했어도 건수를 보고하기 위해 항상 한다)."""
    target, shape, n = ft["target"], plan["shape"], plan["n"]
    vals = dict(vals or {})
    scope = plan.get("scope", "")
    chosen_spans = {(c["rel"], c["start"]): c for c in chosen}
    cand_spans = [(c["rel"], c["line_start"], c["end"], c) for c in cands]
    def_func = chosen[0]["func"] if scope == "function" and chosen else None
    def_file = chosen[0]["rel"] if scope in ("function", "file") and chosen else None
    decl_rx_any = decl_regex(target)
    shadow_rx = re.compile(r"[\w\*&\]>]\s*[\s\*&]\s*%s\s*(?:\[|=|;|,|\))" % re.escape(target))
    sites, pending_idx = [], []
    for rel, status in files:
        d = get_doc(ctx, rel)
        if not d.ok or target not in d.code:
            continue
        code, blocks = d.code, None
        shadow_cache = {}
        for m in name_rx.finditer(code):
            pos, ne = m.start(), m.end()
            plan["total"] += 1
            before = code[max(0, pos - 240):pos]
            ls = code.rfind("\n", 0, pos) + 1
            le = code.find("\n", pos)
            le = len(code) if le < 0 else le
            s = {"rel": rel, "start": pos, "end": ne, "name_end": ne, "line": d.line_of(pos), "cls": "", "note": "",
                 "in_macro": code[ls:le].lstrip().startswith("#"), "text": " ".join(d.text[ls:le].split())[:160],
                 "sub": _site_sub(code, ne, shape)}
            sites.append(s)
            # (가) 선언 후보의 범위 안인가
            cand = next((c for r0, a, b, c in cand_spans if r0 == rel and a <= pos < b), None)
            if cand is not None:
                if (rel, cand["start"]) in chosen_spans:
                    s.update(cls="decl", end=cand["end"], decl=cand)
                else:
                    s.update(cls="other_symbol", note={"member": "구조체 멤버의 선언", "func": "같은 이름의 지역 변수 선언"}.get(cand["where"], "다른 파일의 같은 이름"))
                continue
            # (가2) 줄의 처음이 아닌 자리의 선언인가(예: void f() { int g[4]; }). 문장의 처음부터 이름 뒤 [..] 까지를 선언 꼴에 대 본다
            if blocks is None:
                blocks = d.get_blocks()
            bk = block_at(blocks, pos)
            while bk >= 0 and blocks[bk]["kind"] == "container" and re.search(r"\bnamespace\b|\bextern\b", d.struct[blocks[bk]["head"]:blocks[bk]["open"]]):
                bk = blocks[bk]["parent"]
            if bk >= 0 and blocks[bk]["kind"] == "container":
                s.update(cls="other_symbol", note="구조체나 클래스의 멤버")
                continue
            if not s["in_macro"]:
                q = ne
                while q < len(code) and code[q] in " \t":
                    q += 1
                while q < len(code) and code[q] == "[":
                    qe = _bracket_end(code, q)
                    if qe < 0:
                        break
                    q = qe + 1
                if decl_rx_any.match(d.struct[stmt_start_of(d.struct, pos):q]):
                    if bk >= 0:
                        s.update(cls="other_symbol", note="같은 이름의 지역 변수 선언")
                    else:
                        s.update(cls="decl_odd", note="지원하지 않는 꼴의 선언(한 문장에 여러 변수를 선언했거나 줄의 처음이 아님)")
                    continue
            # (나) 범위(scope) 밖이면 다른 기호다
            if scope == "function" and not (rel == def_file and def_func[0] < pos < def_func[1]):
                s.update(cls="other_symbol", note="대상 배열이 선언된 함수 밖")
                continue
            if scope == "file" and rel != def_file:
                s.update(cls="other_symbol", note="대상 배열은 다른 파일의 static 이다")
                continue
            # (다) 멤버 접근, 이름 공간 지정
            if re.search(r"(?:\.|->)\s*$", before):
                s.update(cls="other_symbol", note="다른 것의 멤버(. 또는 ->)")
                continue
            if re.search(r"\w\s*::\s*$", before):
                s.update(cls="other_symbol", note="이름 앞에 범위 지정(::)이 있음")
                continue
            # (라) 같은 이름의 지역 변수나 인자가 있는 함수 안인가
            if scope != "function":
                fk = block_at(blocks, pos, ("func",))
                if fk >= 0:
                    if fk not in shadow_cache:                # 함수마다 한 번: 선언처럼 보이는 꼴이 있는지 먼저 본다(빠른 길)
                        shadow_cache[fk] = bool(shadow_rx.search(d.struct, blocks[fk]["head"], blocks[fk]["close"]))
                    if shadow_cache[fk]:
                        dc = find_decl(d.struct, pos, target, d.inits)
                        if dc and dc["kind"] in ("local", "param"):
                            s.update(cls="other_symbol", note="같은 이름의 지역 변수나 인자")
                            continue
            # (마) 처리 범위 밖 파일
            if status != "대상":
                s.update(cls="out_of_scope", note="이 파일은 처리 범위 밖이다(%s)" % status)
                continue
            # (바) 쓰인 꼴
            in_sizeof = bool(re.search(r"\bsizeof\s*\(?\s*$", before))
            a = ne
            while a < len(code) and code[a] in " \t":
                a += 1
            if a < len(code) and code[a] == "[":
                e1 = _bracket_end(code, a)
                if e1 < 0:
                    s.update(cls="bare", note="인덱스 괄호의 짝을 찾지 못함")
                    continue
                s.update(i1=(a, e1 + 1), end=e1 + 1)
                if shape == "2d":
                    b2 = e1 + 1
                    while b2 < len(code) and code[b2] in " \t":
                        b2 += 1
                    if b2 < len(code) and code[b2] == "[":
                        e2 = _bracket_end(code, b2)
                        if e2 > 0:
                            s.update(i2=(b2, e2 + 1), end=e2 + 1, cls="sizeof_elem" if in_sizeof else "col?")
                            pending_idx.append((s, code[b2 + 1:e2]))
                            continue
                    s["cls"] = "sizeof_row" if in_sizeof else "row_bare"
                else:
                    s["cls"] = "sizeof_elem" if in_sizeof else "idx?"
                    if not in_sizeof:
                        pending_idx.append((s, code[a + 1:e1]))
                continue
            cm = _COUNTOF_RE.search(before)
            close = code.find(")", ne) if cm else -1
            if cm and close >= 0 and not code[ne:close].strip():
                # _countof(이름): 1차원 배열이 구조체가 되면 배열이 아니다. 호출 전체를 sizeof 식으로 바꾼다. 2차원 표는 여전히 배열이라 그대로 둔다
                s.update(cls="countof", call=(pos - (len(before) - cm.start()), close + 1))
            elif in_sizeof:
                s["cls"] = "sizeof_name"
            elif before.rstrip().endswith("&") and not before.rstrip().endswith("&&"):
                s["cls"] = "addr_name"
            elif re.search(r"\b(?:%s)\s*\((?:[^;()]|\([^()]*\))*$" % _MEM_CALLS, before) and re.search(r"[(,]\s*$", before):
                s["cls"] = "mem_arg"
            else:
                s["cls"] = "bare"
    # 인덱스 식의 값: 식에 나온 이름을 한 번에 찾는다
    need = set()
    for _s, expr in pending_idx:
        need.update(x for x in re.findall(r"[A-Za-z_]\w*", expr) if x not in vals)
    if need and len(need) <= 4000:
        vals.update(_resolve_names(ctx, [rel for rel, _st in files], sorted(need)))
    for s, expr in pending_idx:
        v = const_value(expr, vals)
        in_range = v is not None and (n == 0 or 0 <= v < n)
        if s["cls"] == "idx?":
            s["cls"] = "const_index" if in_range else "var_index"
        elif s["cls"] == "col?":
            s["cls"] = "col_const" if in_range else "col_var"
        if in_range:
            s["value"] = v
        elif v is not None:
            s["note"] = "인덱스 값 %d 이(가) 크기를 벗어남" % v
    if ft.get("unmapped", "reserved") == "drop" and plan["ok"]:
        for s in sites:
            if s["cls"] in ("const_index", "col_const") and s.get("value") not in plan["fields"]:
                s.update(cls="var_index" if s["cls"] == "const_index" else "col_var", note="매핑에 없는 인덱스(unmapped: drop)")
    for s in sites:
        plan["counts"][s["cls"]] = plan["counts"].get(s["cls"], 0) + 1
    plan["sites"] = sites
    # 이름을 만들어 내는 매크로(##)는 글자 검색으로 사용처를 찾지 못한다. 그런 매크로가 있으면 알린다
    for rel, _status in files:
        d = get_doc(ctx, rel)
        if d.ok and "##" in d.code:
            for mm in re.finditer(r"(?m)^[ \t]*#[ \t]*define[^\n]*?(\w*)[ \t]*##[ \t]*(\w*)[^\n]*$", d.code):
                a, b = mm.group(1), mm.group(2)
                if (len(a) >= 2 and target.startswith(a) and a != target) or (len(b) >= 2 and target.endswith(b) and b != target):
                    plan["warnings"].append("이름을 만들어 내는 매크로가 있다(%s %d줄: %s). 이 매크로로 만든 접근은 찾지 못한다"
                                            % (rel, d.line_of(mm.start()), " ".join(mm.group(0).split())[:90]))
    return plan


def _array_gate(ft, plan, policy):
    """요청을 적용할지 판정한다(원자성). 돌려주는 값: (적용 여부, 적용하지 않는 사유 목록)
    하나라도 걸리면 선언도 사용처도 바꾸지 않는다. 일부만 바꾼 결과는 컴파일되지 않기 때문이다."""
    c, why = plan["counts"], []
    if not plan["ok"] and policy["convert"]:
        why.append("선언을 구조체로 바꿀 수 없음: %s" % plan["why"])
    if c.get("out_of_scope") and not ft.get("allow_out_of_scope"):
        why.append("처리 범위 밖 파일에 사용처 %d곳이 있음(범위를 넓히거나 요청에 allow_out_of_scope 를 준다)" % c["out_of_scope"])
    if c.get("decl_odd"):
        why.append("지원하지 않는 꼴의 선언 %d곳이 있음(사용처 목록의 '선언(지원하지 않는 꼴)'을 본다)" % c["decl_odd"])
    return (not why), why


def _array_apply(ctx, ft, plan, policy):
    """분류 결과대로 이슈와 수정 레코드를 만든다. 돌려주는 값: {처리 이름: 건수}
    기계적으로 바꾸는 것은 수정 레코드(검토 표시), sLLM 에 맡길 것은 llm=1 이슈, 사람이 볼 것은 수동 이슈로 남긴다."""
    st, target, shape = ctx.store, ft["target"], plan["shape"]
    sql_i = ("INSERT INTO issues(path,start,end,line,source,rule_id,tier,llm,title,detail,after,review,status,note) "
             "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)")
    sql_e = ("INSERT INTO edits(path,base,start,end,before,after,origin,ref,issue_ids,review,status,note) "
             "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)")
    title = "요청사항: 배열 %s 를 구조체 필드로" % target
    elem = plan["elem"]
    done = OrderedDict()
    taken = {}

    def bump(k):
        done[k] = done.get(k, 0) + 1

    def manual(s, d, what, note):
        cur = st.x(sql_i, (s["rel"], s["start"], s["end"], s["line"], "request", ft["id"], "T3", 0, "%s(%s)" % (title, what),
                           d.text[s["start"]:s["end"]][:160], None, 0, "manual", note))
        s["issue_id"] = cur.lastrowid
        bump(what + "(수동)")

    def to_llm(s, d, what, note):
        cur = st.x(sql_i, (s["rel"], s["start"], s["end"], s["line"], "request", ft["id"], "T3", 1, "%s(%s)" % (title, what),
                           s["text"], None, 0, "open", note))
        s["issue_id"] = cur.lastrowid
        bump(what + "(sLLM)")

    def put(s, d, a, b, after, what):
        """a~b 를 after 로 바꾸는 수정 레코드. 다른 수정과 겹치면 수동으로 남긴다."""
        tk = taken.setdefault(s["rel"], [(e["start"], e["end"]) for e in st.q(
            "SELECT start, end FROM edits WHERE path=? AND status='accepted'", (s["rel"],))])
        if any(x < b and a < y for x, y in tk):
            manual(s, d, what, "다른 수정과 범위가 겹쳐 바꾸지 못함")
            return
        cur = st.x(sql_i, (s["rel"], a, b, s["line"], "request", ft["id"], "T1", 0, "%s(%s)" % (title, what), d.text[a:b][:160],
                           after[:4000], 0, "open", "매크로 본문" if s.get("in_macro") else ""))
        st.x(sql_e, (s["rel"], "snapshot", a, b, d.text[a:b], after, "request", ft["id"], str(cur.lastrowid), 1, "accepted", ""))
        s["issue_id"] = cur.lastrowid
        tk.append((a, b))
        bump(what)

    for s in plan["sites"]:
        cls = s["cls"]
        if cls in ("other_symbol", "sizeof_name", "sizeof_row", "addr_name", "decl_odd"):
            continue                                           # 건드리지 않는다(건수만 보고)
        d = get_doc(ctx, s["rel"])
        if cls == "out_of_scope":
            manual(s, d, "범위 밖 파일의 사용처", s["note"] + ". 이 파일은 고치지 않았다")
            continue
        a0, ne = s["start"], s["name_end"]
        if cls == "decl":
            c = s["decl"]
            if not (plan["ok"] and policy["convert"]):
                manual(s, d, "배열 선언", "배열 선언. 구조체 정의로 교체 필요(변경 계약): %s" % (plan["why"] or "요청에서 선언 교체를 끔"))
                continue
            new = "%s%s %s%s" % (c["pre"], plan["struct"], target, ("[%s]" % c["d1"]) if shape == "2d" else "")
            if c.get("need_def"):                              # 구조체 정의는 첫 선언(헤더가 있으면 헤더) 앞에 넣는다. 정의가 안 보이는 다른 파일에도 넣는다
                if plan.get("definition_guarded"):
                    new = plan["definition_guarded"] + "\n" + c["indent"] + new
                else:
                    new = plan["definition"].replace("\n", "\n" + c["indent"]) + "\n" + c["indent"] + new
            put(s, d, c["start"], c["end"], new, "선언 교체")
        elif cls == "const_index":
            put(s, d, a0, s["end"], "%s.%s" % (target, plan["fields"].get(s["value"], "reserved_%d" % s["value"])), "필드 치환")
        elif cls == "col_const":
            put(s, d, s["i2"][0], s["i2"][1], ".%s" % plan["fields"].get(s["value"], "reserved_%d" % s["value"]), "필드 치환")
        elif cls == "sizeof_elem":
            put(s, d, a0, s["end"], elem, "sizeof 안의 요소 -> 타입")
        elif cls == "mem_arg":
            if shape == "1d":
                put(s, d, a0, ne, "&" + target, "주소 연산자")
        elif cls == "countof":
            if shape == "1d":
                put(s, d, s["call"][0], s["call"][1], "(sizeof(%s) / sizeof(%s))" % (target, elem), "요소 수 매크로 -> sizeof 식")
        elif cls == "var_index":
            to_llm(s, d, "변수 인덱스", "변수 인덱스 접근. sLLM 에 맡김(검토 필요)")
        elif cls == "col_var":
            to_llm(s, d, "열 변수", "열이 변수인 접근. sLLM 에 맡김(검토 필요)")
        elif cls == "row_bare":
            to_llm(s, d, "배열 전체 사용", "행을 통째로 쓰는 곳. sLLM 에 맡김(검토 필요)")
        elif cls == "bare":
            to_llm(s, d, "배열 전체 사용", "배열 이름을 통째로 쓰는 곳. sLLM 에 맡김(검토 필요)")
    return done


def _array_sites_report(ctx, ft, plan, applied, reasons):
    """요청 하나의 사용처 전수 목록을 out/request_<id>_sites.md 로 쓴다(적용했든 안 했든 쓴다)."""
    L = ["# 요청 %s: 배열 `%s` 의 사용처 목록" % (ft["id"], ft["target"]), "",
         "- 이름이 나온 곳 %d곳, 분류한 곳 %d곳" % (plan["total"], sum(plan["counts"].values())),
         "- 적용: %s" % ("함" if applied else "하지 않음"), ""]
    if reasons:
        L += ["## 적용하지 않은 이유", ""] + ["- " + r for r in reasons] + [""]
    if plan["warnings"]:
        L += ["## 알아 둘 것", ""] + ["- " + w for w in plan["warnings"]] + [""]
    L += ["## 분류별 건수", ""] + _table(["분류", "건수"], [(_ARR_CLASS_LABEL.get(k, k), v) for k, v in plan["counts"].items()]) + [""]
    for cls, label in _ARR_CLASS_LABEL.items():
        rows = [s for s in plan["sites"] if s["cls"] == cls]
        if not rows:
            continue
        L += ["## %s (%d곳)" % (label, len(rows)), ""]
        L += _table(["파일", "줄", "내용", "비고"], [(s["rel"], s["line"], "`%s`" % s["text"][:110].replace("|", "\\|"),
                                                (s["note"] + (" [매크로 본문]" if s.get("in_macro") else "")).strip()) for s in rows[:2000]])
        if len(rows) > 2000:
            L.append("- 그 밖 %d곳은 생략" % (len(rows) - 2000))
        L.append("")
    os.makedirs(ctx.p("out"), exist_ok=True)
    write_text(ctx.p("out", "request_%s_sites.md" % re.sub(r"[^\w\-]", "_", ft["id"])), "\n".join(L))


def _array_request(ctx, ft):
    """배열(표) -> 구조체 요청 하나를 처리한다. 돌려주는 값: 변경 계약 dict(보고서에 실린다)."""
    policy = _array_policy(ft)
    plan = _array_scan(ctx, ft)
    total, classified = plan["total"], sum(plan["counts"].values())
    labels = ", ".join("%s %d" % (_ARR_CLASS_LABEL.get(k, k), v) for k, v in plan["counts"].items())
    LOG5.info("요청 %s (배열 %s): 이름이 나온 곳 %d곳을 분류함(%s)" % (ft["id"], ft["target"], total, labels or "없음"))
    apply_ok, reasons = _array_gate(ft, plan, policy)
    if total != classified:                                    # 일어나면 안 되는 일. 어긋나면 적용하지 않는다
        apply_ok, reasons = False, reasons + ["분류한 수(%d)가 이름이 나온 수(%d)와 다름" % (classified, total)]
    for w in plan["warnings"]:
        LOG5.warn("요청 %s: %s" % (ft["id"], w))
    done = OrderedDict()
    if apply_ok:
        if plan["ok"] and policy["convert"]:
            ft["_const"] = bool(plan.get("const"))
            ft["_definition"], ft["_fields"], ft["_n"], ft["_elem"], ft["_shape"] = plan["definition"], plan["fields"], plan["n"], plan["elem"], plan["shape"]
        done = _array_apply(ctx, ft, plan, policy)
        LOG5.info("요청 %s: 적용함(%s)" % (ft["id"], ", ".join("%s %d곳" % kv for kv in done.items()) or "바꿀 곳 없음"))
        if plan.get("init"):
            LOG5.info("요청 %s: 초기화 목록 %d자는 그대로 둠(행 %d개, 행마다 요소 수 %s)"
                      % (ft["id"], plan["init"]["chars"], plan["init"]["rows"], plan["init"]["row_counts"] or plan["init"]["flat"]))
    else:
        for r in reasons:
            LOG5.warn("요청 %s 을(를) 적용하지 않습니다: %s" % (ft["id"], r))
        ctx.store.x("INSERT INTO issues(path,start,end,line,source,rule_id,tier,llm,title,detail,review,status,note) "
                    "VALUES('',0,0,0,'request',?,'T3',0,?,?,0,'manual',?)",
                    (ft["id"], "요청사항: 배열 %s 를 구조체로(적용하지 않음)" % ft["target"], labels[:300],
                     "적용하지 않은 이유: " + " / ".join(reasons)[:600]))
    _array_sites_report(ctx, ft, plan, apply_ok, reasons)
    note = []
    if apply_ok and plan["ok"] and policy["convert"]:
        prim = next((c for c in plan["decls"] if c.get("primary")), None)
        note.append("구조체 정의를 %s 의 선언 앞에 넣었다." % (prim["rel"] if prim else "첫 선언"))
        note.append("빈 자리는 reserved_번호 로 채워 크기와 배치를 배열과 같게 두었다." if any(v.startswith("reserved_") for v in plan["fields"].values()) else "필드의 타입과 순서는 배열과 같다.")
        if plan.get("init"):
            note.append("초기화 목록 %d자는 바꾸지 않았다." % plan["init"]["chars"])
    elif apply_ok:
        note.append("배열 선언은 바꾸지 않았다(%s). 선언과 구조체 정의는 사람이 한다." % (plan["why"] or "요청에서 선언 교체를 끔"))
    note.append("사용처 전체 목록: out/request_%s_sites.md" % re.sub(r"[^\w\-]", "_", ft["id"]))
    counts = OrderedDict((_ARR_CLASS_LABEL.get(k, k), v) for k, v in plan["counts"].items())
    subs = {}                                               # 파일별: 옛 접근 꼴로 남아도 되는 수(다른 기호)와, 고쳐져야 하는 이슈 번호
    for x in plan["sites"]:
        if x.get("sub"):
            e = subs.setdefault(x["rel"], {"other": 0, "issues": []})
            if apply_ok and x.get("issue_id"):
                e["issues"].append(x["issue_id"])
            else:
                e["other"] += 1
    return {"id": ft["id"], "type": "array_to_struct", "subs": subs, "target": ft["target"], "rename": {}, "counts": counts,
            "definition_after": plan["definition"] if (apply_ok and plan["ok"] and policy["convert"]) else "",
            "note": " ".join(note), "applied": apply_ok, "reasons": reasons, "done": done, "warnings": plan["warnings"],
            "on_unresolved": policy["on_unresolved"], "shape": plan["shape"],
            "expect_left": sum(v for k, v in done.items() if k.endswith("(수동)") or k.endswith("(sLLM)"))}


def _contract_excerpt(ft, near_text):
    """배열 -> 구조체 계약 가운데 이 조각에 필요한 부분만 지침 글로 만든다(요구사항 B6, E3).
    구조체 정의 전체를 넣지 않는다. 조각에 나온 인덱스 이름과 필드만 넣고 나머지는 한 줄로 줄인다."""
    if not ft.get("_definition"):
        return ""
    names = set(re.findall(r"[A-Za-z_]\w*", near_text or ""))
    pairs = []
    for k, field in list(ft["mapping"].items()):
        if k in names or field in names:
            pairs.append("%s -> .%s" % (k, field))
    shown = ", ".join(pairs[:24]) if pairs else "(이 조각에 나온 인덱스 이름 없음)"
    kind = "행 구조체의 배열" if ft.get("_shape") == "2d" else "구조체"
    return (" 배열의 선언은 %s(으)로 바뀌었다(필드 %d개, 순서는 인덱스와 같음, 필드 타입 %s). 이 조각에 관련된 대응: %s. "
            "이름을 통째로 쓰던 곳은 주소(&)나 필드별 접근으로 고친다." % (kind, ft.get("_n", 0), ft.get("_elem", ""), shown))


# ---- 요청문(--ask)의 의미 분석 (0.9.0) ----------------------------------------------------------------
# 목적: 사용자가 --ask 로 준 글을 그대로 sLLM 에 보내 "의도별 묶음"(JSON)으로 받고, 그 JSON 으로 로컬에서 대상 코드를 찾는다.
# 흐름: (1) 요청 원문 + 원문에 나온 이름 가운데 코드에 실제로 있는 것 -> sLLM -> {"intents": [...]}
#       (2) 도구가 JSON 을 검증하고, 의도마다 이름·낱말·구문·파일 범위로 대상 줄을 찾는다(모델은 코드를 보지 못한다)
#       (3) 찾은 줄을 조각으로 잘라 "그 의도의 요청문 + 조각"을 sLLM 에 보내 수정 블록을 받는다(S6. 형식은 수정 블록 하나뿐이다)
# 원칙: 판단(요청을 어떻게 나누고 무엇을 찾을지)은 모델에 맡긴다. 도구는 모델이 낸 이름이 코드에 있는지만 확인한다.
#       없는 이름은 버리므로 없는 코드가 대상이 되지는 않는다. 못 찾은 의도는 이유와 함께 보고한다(조용히 0건으로 끝내지 않는다).
# 의도의 종류: modify(찾아서 고침) / find(찾아서 목록만) / array_to_struct(배열을 구조체로. 선언은 도구가 바꾼다)
#              compat(환경 호환성. 요청문으로는 처리하지 않고 규칙과 --compat-llm 이 맡는다) / constraint(모든 수정에 붙는 조건)
# 산출: out/ask_plan.json (요청별 분석 결과와 찾은 곳의 수), logs/llm/ask_*.txt (분석 요청과 응답 원문. 캐시에서 답한 것도 적는다),
#       logs/run.log 의 "답|" 줄(답 원문), out/ask_trace.md (요청문 -> 답 -> 의도 -> 대상·수정 요청·미수정)
# 한계: 분석 프롬프트는 모의 모델로만 시험했다. 실제 sLLM 이 의도를 쓸 만하게 나누는지는 확인하지 못했다.
#       여기가 흔들리면 ANALYZE_USER 의 설명과 예를 고친다. 의도의 종류를 늘리려면 _ASK_TYPES 와 _analyze_asks 의 갈래를 더한다.
_ASK_TYPES = ("modify", "find", "array_to_struct", "compat", "constraint")
_ASK_CONSTRUCTS = ("any", "call", "if", "for", "while", "loop", "switch", "string", "comment")
_ASK_CTRL = ("if", "for", "while", "loop", "switch")
_WHERE_KO = {"any": "", "call": "함수 호출", "if": "if 문 안", "for": "for 문 안", "while": "while 문 안", "loop": "반복문 안",
             "switch": "switch 문 안", "string": "문자열 안", "comment": "주석 안"}
_CALL_SKIP = frozenset("if for while switch return sizeof catch defined else do case new delete throw operator typeid "
                       "static_cast dynamic_cast const_cast reinterpret_cast alignof decltype".split())
ANALYZE_SYSTEM = ("너는 C/C++ 코드 수정 도구의 요청 분석기다. 사용자의 요청을 의도별로 나눠 JSON 하나로만 답한다. "
                  "코드는 볼 수 없다. 설명, 머리말, 코드 블록 표시는 쓰지 않는다.")
ANALYZE_USER = """[환경]
{env}

[요청 원문]
{text}

[코드에서 확인된 이름] 요청 원문에 나온 영문 이름 가운데 패키지의 코드에 실제로 있는 것이다.
{hints}

[할 일] 요청을 의도별로 나눈다. 요청 하나에 여러 가지 일이 섞여 있으면 의도를 여러 개로 나눈다.
도구는 이 JSON 을 읽어 코드에서 대상을 찾은 뒤, 의도별로 그 코드 조각과 함께 수정 요청을 다시 보낸다.

[출력 형식] 아래 꼴의 JSON 하나만 쓴다.
{{"intents": [{{"type": "modify", "instruction": "", "names": [], "words": [], "construct": "any", "files": []}}]}}

- type: 아래 중 하나.
  modify  코드의 특정 대상을 찾아 고친다(가장 흔한 경우)
  find  고치지 않고 찾아서 목록만 낸다
  array_to_struct  배열(표)이나 전문 버퍼를 구조체로 바꾸거나, 구조체의 필드로 접근하게 고친다. names 에는 요청 원문에 적힌 배열·버퍼·함수의 이름을 넣는다(적힌 이름이 없으면 비운다)
  compat  컴파일러나 OS 의 판이 바뀌어 필요한 일반적인 호환성 수정(특정 대상을 가리키지 않는 것)
  constraint  모든 수정에 적용할 조건이나 금지 사항(예: 주석은 바꾸지 않는다)
- instruction: 이 의도만 떼어 낸 요청문 한두 문장. 무엇을 어떻게 고칠지 원문의 뜻을 빠짐없이 담는다.
- names: 코드에서 찾을 정확한 이름(함수, 변수, 타입, 매크로). 요청 원문에 적힌 이름만 넣는다. 바꾼 뒤의 새 이름은 넣지 않는다. 지어내지 않는다.
- words: 정확한 이름을 모를 때만 쓴다. 찾을 함수의 이름에 들어갈 만한 영어 낱말(3글자 이상, 8개까지). names 가 있으면 비운다.
- construct: 대상을 특정 구문으로 한정할 때만 쓴다. any, call(함수 호출), if, for, while, loop(반복문), switch, string(문자열 안), comment(주석 안) 중 하나.
- files: 요청이 특정 폴더나 파일을 가리킬 때의 경로 패턴(예: "Src/Net/*"). 없으면 비운다.

[예]
요청: WriteLog 호출에 줄 번호 인자를 추가하고, if 문 안에서 로그를 남기는 함수를 찾아 줘. 주석은 건드리지 마.
답: {{"intents": [{{"type": "modify", "instruction": "WriteLog 호출에 줄 번호 인자를 추가한다", "names": ["WriteLog"], "words": [], "construct": "call", "files": []}}, {{"type": "find", "instruction": "if 문 안에서 로그를 남기는 함수 호출을 찾는다", "names": [], "words": ["log", "trace", "debug", "print"], "construct": "if", "files": []}}, {{"type": "constraint", "instruction": "주석은 바꾸지 않는다", "names": [], "words": [], "construct": "any", "files": []}}]}}
{feedback}"""
CHECK_SYSTEM = "너는 C/C++ 코드 수정 도구의 후보 선별기다. 의도에 해당하는 후보의 번호만 JSON 으로 답한다. 설명은 쓰지 않는다."
CHECK_USER = """[의도]
{text}

[후보] 번호. 이름 (쓰인 횟수) 예: 쓰인 줄
{cands}

[출력 형식] 의도에 해당하는 후보의 번호를 아래 꼴의 JSON 하나로만 쓴다. 해당하는 것이 없으면 빈 목록을 쓴다.
{{"keep": [1, 4, 7]}}
{feedback}"""


def _call_index(ctx):
    """패키지에서 호출 꼴(이름 뒤에 여는 괄호)로 쓰인 이름의 색인. {이름: [횟수, 예로 쓸 줄]}. 처음 필요할 때 한 번 만든다."""
    if ctx._calls is None:
        idx = {}
        for r in ctx.store.q("SELECT path FROM files WHERE kind='source' AND status IN ('대상','읽기전용') ORDER BY path"):
            d = get_doc(ctx, r["path"])
            for m in re.finditer(r"(?<![\w#])([A-Za-z_]\w*)\s*\(", d.struct):
                n = m.group(1)
                if n in _CALL_SKIP or n in _CPP_WORDS:
                    continue
                e = idx.get(n)
                if e is None:
                    la, lb = d.line_span(d.line_of(m.start()))
                    idx[n] = [1, " ".join(d.text[la:lb].split())[:70]]
                else:
                    e[0] += 1
        ctx._calls = idx
    return ctx._calls


def _ask_model(ctx, system, user, tag):
    """분석용 호출 한 번. 같은 물음은 캐시에서 답한다. 요청과 응답은 logs/llm/<tag>.txt 에 남긴다(캐시에서 답한 것도 남긴다).
    호출 정보는 ctx._ask_calls 의 끝에 붙인다. 돌려주는 값: (성공, 본문)"""
    st, llm = ctx.store, ctx.cfg["llm"]
    key = sha256_bytes((llm["model"] + "\0" + system + "\0" + user).encode("utf-8"))
    hit = st.one("SELECT response FROM llm_cache WHERE key=?", (key,))
    if hit is not None:
        ok, content, ms, source = True, hit, 0, "캐시(같은 물음의 앞선 답)"
    else:
        ok, content, ms, _info = llm_chat(llm, system, user)
        ctx.llm_calls += 1
        source = "호출"
    if isinstance(content, str):                            # 짝 없는 대리 문자처럼 파일에 쓸 수 없는 글자는 ? 로 바꾼다(로그를 쓰다 멈추지 않게)
        content = content.encode("utf-8", "replace").decode("utf-8")
    write_text(ctx.p("logs", "llm", "%s.txt" % tag),
               "[SYSTEM]\n%s\n\n[USER]\n%s\n\n[RESPONSE ok=%s %dms %s]\n%s\n" % (system, user, ok, ms, source, content))
    ctx._ask_calls.append({"tag": tag, "ok": bool(ok), "ms": int(ms or 0), "source": source})
    if ok and hit is None:
        st.x("INSERT OR REPLACE INTO llm_cache(key,response) VALUES(?,?)", (key, content))
        st.commit()
    return ok, content


def _json_from(content, key):
    """모델의 답에서 key 를 가진 JSON 객체 하나를 꺼낸다. 앞뒤의 설명이나 코드 블록 표시는 무시한다. 없으면 None."""
    dec = json.JSONDecoder()
    for m in re.finditer(r"\{", content or ""):
        try:
            obj, _end = dec.raw_decode(content[m.start():])
        except ValueError:
            continue
        if isinstance(obj, dict) and key in obj:
            return obj
    return None


def _str_list(v):
    if isinstance(v, str):
        return [v]
    return [str(x) for x in v if isinstance(x, (str, int))] if isinstance(v, list) else []


def _uniq(items):
    out = []
    for x in items:
        if x not in out:
            out.append(x)
    return out


def _ask_hints(ctx, text):
    """요청 원문의 영문 이름 가운데 패키지에 실제로 있는 것과 그 종류. 돌려주는 값: [(이름, 설명)]
    \\w 는 한글도 받으므로 쓰지 않는다("WriteLog를"이 한 낱말이 된다)."""
    known, calls, gdecl, classes = _code_names(ctx), _call_index(ctx), _global_index(ctx), _class_index(ctx)
    out, seen = [], set()
    for n in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text):
        if n in seen or n in _CPP_WORDS or n not in known:
            continue
        seen.add(n)
        kind = []
        if n in calls:
            kind.append("함수 호출 %d곳" % calls[n][0])
        if n in gdecl:
            kind.append("전역 배열" if any(x[2] for x in gdecl[n]) else "전역 변수")
        if n in classes:
            kind.append("타입")
        out.append((n, ", ".join(kind) or "코드에 있는 이름"))
    return out


def _check_intents(obj, text, notes=None):
    """모델이 낸 JSON 을 검증해 의도 목록으로 만든다. 돌려주는 값: (의도 목록 또는 None, 어긋난 이유)
    모르는 종류는 modify 로, 모르는 구문은 any 로 본다. 이름과 낱말은 영문 식별자 꼴만 받는다.
    notes(목록)를 주면 답을 그대로 쓰지 않고 바꾸거나 버린 것을 거기에 적는다(로그와 out/ask_trace.md 에 나온다)."""
    notes = notes if notes is not None else []
    if not isinstance(obj, dict) or not isinstance(obj.get("intents"), list) or not obj["intents"]:
        return None, "intents 목록이 든 JSON 이 아님"
    if len(obj["intents"]) > 12:
        notes.append("의도가 %d개여서 앞의 12개만 씀" % len(obj["intents"]))
    out = []
    for k, it in enumerate(obj["intents"][:12], 1):
        if not isinstance(it, dict):
            notes.append("%d번째 의도: JSON 객체가 아니어서 버림" % k)
            continue
        typ = str(it.get("type") or "modify").strip().lower()
        con = str(it.get("construct") or "any").strip().lower()
        raw_names, raw_words = _str_list(it.get("names")), _str_list(it.get("words"))
        names = _uniq([n for n in raw_names if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", n)])
        words = _uniq([w.lower() for w in raw_words if re.match(r"^[A-Za-z]{3,}$", w)])
        if typ not in _ASK_TYPES:
            notes.append("%d번째 의도: 종류 '%s' 은(는) 모르는 값이어서 modify 로 봄" % (k, typ[:40]))
        if con not in _ASK_CONSTRUCTS:
            notes.append("%d번째 의도: 구문 '%s' 은(는) 모르는 값이어서 any 로 봄" % (k, con[:40]))
        if [n for n in raw_names if n not in names]:
            notes.append("%d번째 의도: 이름 %s 은(는) 영문 식별자 꼴이 아니어서 버림" % (k, ", ".join("'%s'" % n[:40] for n in raw_names if n not in names)))
        if [w for w in raw_words if w.lower() not in words]:
            notes.append("%d번째 의도: 낱말 %s 은(는) 영문 3글자 이상이 아니어서 버림" % (k, ", ".join("'%s'" % w[:40] for w in raw_words if w.lower() not in words)))
        if len(names) > 30 or len(words) > 8:
            notes.append("%d번째 의도: 이름은 30개, 낱말은 8개까지만 씀(이름 %d개, 낱말 %d개를 받음)" % (k, len(names), len(words)))
        if not " ".join(str(it.get("instruction") or "").split()):
            notes.append("%d번째 의도: instruction 이 비어 있어 요청 원문을 지시로 씀" % k)
        out.append({
            "type": typ if typ in _ASK_TYPES else "modify",
            "instruction": " ".join(str(it.get("instruction") or "").split())[:600] or " ".join(text.split())[:600],
            "names": names[:30],
            "words": words[:8],
            "construct": con if con in _ASK_CONSTRUCTS else "any",
            "files": _uniq([f.replace("\\", "/").strip("/").lower() for f in _str_list(it.get("files")) if f.strip()])[:5]})
    if not out:
        return None, "쓸 수 있는 의도가 없음"
    return out, ""


def analyze_ask(ctx, ask):
    """요청 원문 하나를 모델에 보내 의도별 묶음을 받는다. 형식이 어긋나면 사유를 붙여 한 번 다시 묻는다.
    돌려주는 값: (의도 목록 또는 None, 실패 사유)"""
    hints = _ask_hints(ctx, ask["text"])
    hint_txt = "\n".join("- %s (%s)" % h for h in hints[:40]) or "(없음)"
    env_txt = "\n".join(env_summary_lines(ctx.env))
    feedback, why = "", ""
    trace = {"hints": ["%s (%s)" % h for h in hints[:40]], "attempts": []}
    ctx._ask_trace[ask["id"]] = trace
    LOG5.info("요청 %s 의미 분석 물음: 요청문 %d자, 모델에 알려 준 이름 %d개%s" % (
        ask["id"], len(ask["text"]), len(hints[:40]), (" (" + ", ".join(h[0] for h in hints[:20]) + ")") if hints else ""))
    for attempt in (1, 2):
        tag = "ask_%s_analyze_%d" % (ask["id"], attempt)
        ok, content = _ask_model(ctx, ANALYZE_SYSTEM, ANALYZE_USER.format(env=env_txt, text=ask["text"], hints=hint_txt, feedback=feedback), tag)
        call = ctx._ask_calls[-1]
        att = {"n": attempt, "file": "logs/llm/%s.txt" % tag, "source": call["source"], "ms": call["ms"], "ok": bool(ok),
               "raw": str(content or "")[:20000], "notes": [], "usable": False, "why": ""}
        trace["attempts"].append(att)
        if not ok:
            att["why"] = "호출 실패: %s" % str(content)[:160]
            LOG5.warn("요청 %s 의미 분석 호출 실패(%d차): %s" % (ask["id"], attempt, str(content)[:300]))
            return None, "의미 분석 호출 실패: %s" % str(content)[:160]
        LOG5.info("요청 %s 의미 분석 답(%d차, %s, %dms, %d자). 원문 파일: logs/llm/%s.txt" % (
            ask["id"], attempt, call["source"], call["ms"], len(str(content or "")), tag))
        _ask_log_answer(ctx, "요청 %s" % ask["id"], tag, content)
        intents, why = _check_intents(_json_from(content, "intents"), ask["text"], att["notes"])
        for n in att["notes"]:
            LOG5.warn("요청 %s 의미 분석 답을 해석하면서 바꾼 것: %s" % (ask["id"], n))
        if intents:
            att["usable"] = True
            return intents, ""
        att["why"] = why
        LOG5.warn("요청 %s 의미 분석 답(%d차)을 쓸 수 없음: %s%s" % (ask["id"], attempt, why, ". 한 번 다시 묻는다" if attempt == 1 else ""))
        feedback = "\n[다시] 앞의 답은 쓸 수 없었다(%s). [출력 형식]의 JSON 하나만 쓴다.\n" % why
    return None, "모델의 답을 해석하지 못함(%s)" % why


_ASK_MATCH = OrderedDict(((1, "정확히 같은 이름만"), (2, "대소문자만 다른 이름까지"), (3, "그 낱말이 든 모든 이름까지"), (4, "그 글자가 들어 있는 모든 이름까지")))


def force_fix_on(ctx):
    """--force-fix 의 값. 명령줄(또는 처음 실행의 값)이 있으면 그 값, 없으면 설정 limits.force_fix, 그것도 없으면 False"""
    v = (ctx.opts or {}).get("force_fix")
    if v is None:
        v = ctx.cfg["limits"].get("force_fix", False)
    return bool(v) and str(v).lower() not in ("false", "0", "no", "")


def ask_match_level(ctx):
    """요청문의 이름을 찾는 범위(1~4). --ask-match 가 있으면 그 값, 없으면 설정 limits.ask_match_level, 그것도 없으면 1"""
    try:
        return min(4, max(1, int(ctx.opts.get("ask_match") or ctx.cfg["limits"].get("ask_match_level", 1) or 1)))
    except (TypeError, ValueError):
        return 1


def _name_index(ctx):
    """코드에 나오는 이름마다 [쓰인 횟수, 처음 나온 파일, 처음 나온 위치]. 넓혀 찾기(--ask-match 2 이상)에서 처음 필요할 때 한 번 만든다.
    함께 만드는 것: ctx._name_low {소문자: [이름]}, ctx._name_words {낱말: [그 낱말이 든 이름]}"""
    if getattr(ctx, "_name_idx", None) is None:
        idx = {}
        for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
            try:
                d = get_doc(ctx, r["path"])
            except Exception:
                continue
            for m in re.finditer(r"[A-Za-z_][A-Za-z0-9_]*", d.code):
                e = idx.get(m.group())
                if e is None:
                    idx[m.group()] = [1, r["path"], m.start()]
                else:
                    e[0] += 1
        low, words = {}, {}
        for n in idx:
            if n in _CPP_WORDS:
                continue
            low.setdefault(n.lower(), []).append(n)
            for w in set(word_parts(n)):
                if len(w) >= 2:
                    words.setdefault(w, []).append(n)
        ctx._name_idx, ctx._name_low, ctx._name_words = idx, low, words
    return ctx._name_idx


def _name_sample(ctx, name):
    """이름이 처음 나온 줄(후보 목록에 예로 보여 준다)."""
    e = _name_index(ctx).get(name)
    if not e:
        return ""
    try:
        d = get_doc(ctx, e[1])
        la, lb = d.line_span(d.line_of(e[2]))
        return " ".join(d.text[la:lb].split())[:140]
    except Exception:
        return ""


def widen_name(ctx, name, level, cap):
    """코드에 없는 이름을 단계(level)만큼 넓혀 찾는다. 돌려주는 값: ([(찾은 이름, 맞춘 방식, 쓰인 횟수)], 자르기 전의 수)
    2: 대소문자만 다른 이름 / 3: 그 낱말(들)이 모두 든 이름 / 4: 그 글자가 들어 있는 이름(3글자 이상일 때).
    좁은 단계에서 찾은 것이 앞에 오고, 같은 단계 안에서는 많이 쓰인 이름이 앞에 온다. cap 개까지만 돌려준다."""
    idx = _name_index(ctx)
    out, seen = [], {name}

    def add(names, how):
        for n in sorted(names, key=lambda x: (-idx[x][0], x)):
            if n not in seen and n not in _CPP_WORDS:
                seen.add(n)
                out.append((n, how, idx[n][0]))

    if level >= 2:
        add(ctx._name_low.get(name.lower(), []), "대소문자만 다름")
    if level >= 3:
        parts = [w for w in word_parts(name) if len(w) >= 2]
        if parts:
            add(set.intersection(*[set(ctx._name_words.get(w, [])) for w in parts]), "낱말이 같음")
    if level >= 4 and len(name) >= 3:
        low = name.lower()
        add([n for n in idx if low in n.lower()], "글자가 들어 있음")
    return out[:max(1, cap)], len(out)


def expand_words(ctx, words, level=1):
    """낱말이 '낱말 단위로' 든 이름을 고른다. 돌려주는 값: [(이름, 횟수, 예로 쓸 줄)] (횟수가 많은 순서)
    level 1, 2: 호출 이름(함수)만 본다(글자 포함으로 맞추지 않는다. log 로 Dialog 를 잡지 않기 위한 것이다).
    level 3: 모든 이름(변수, 필드, 타입, 매크로 포함)을 본다.  level 4: 거기에 그 글자가 들어 있는 이름을 더한다(3글자 이상의 낱말)."""
    suf = [str(x) for x in (ctx.cfg["limits"].get("word_suffixes") or ["s", "er", "ger", "ing", "ging", "ed", "ged"])]
    forms = set()
    for w in words:
        forms.add(w)
        forms.update(w + s for s in suf)
    calls = _call_index(ctx)
    if level >= 3:
        idx = _name_index(ctx)
        names = set()
        for f in forms:
            names.update(ctx._name_words.get(f, []))
        if level >= 4:
            lows = [w.lower() for w in words if len(w) >= 3]
            names.update(n for n in idx if n not in _CPP_WORDS and any(w in n.lower() for w in lows))
        out = [(n, idx[n][0], calls[n][1] if n in calls else _name_sample(ctx, n)) for n in names]
    else:
        out = [(n, e[0], e[1]) for n, e in calls.items() if forms & set(word_parts(n))]
    return sorted(out, key=lambda x: (-x[1], x[0]))


def check_candidates(ctx, tag, text, cands):
    """낱말로 고른 후보 이름을 번호 목록으로 보내 의도에 맞는 번호를 받는다(150개씩 나눠 묻는다).
    돌려주는 값: (남긴 이름 목록, 알아 둘 것 목록). 범위 밖 번호는 버린다. 두 번 물어도 형식이 어긋난 묶음은 하나도 남기지 않는다."""
    keep, warns, size = [], [], 150
    chunks = [cands[i:i + size] for i in range(0, len(cands), size)]
    for ci, chunk in enumerate(chunks, 1):
        listing = "\n".join("%d. %s (%d) 예: %s" % (i, n, c, ex) for i, (n, c, ex) in enumerate(chunk, 1))
        feedback, state = "", "형식"
        for attempt in (1, 2):
            ctag = "ask_%s_check_%d_%d" % (tag, ci, attempt)
            ok, content = _ask_model(ctx, CHECK_SYSTEM, CHECK_USER.format(text=text, cands=listing, feedback=feedback), ctag)
            source = ctx._ask_calls[-1]["source"]
            if ok:
                LOG5.info("요청 %s 후보 확인 답(묶음 %d/%d, %d차, %s). 원문 파일: logs/llm/%s.txt" % (tag, ci, len(chunks), attempt, source, ctag))
                _ask_log_answer(ctx, "요청 %s 후보 확인" % tag, ctag, content)
            if not ok:
                state = "호출"
                warns.append("후보 확인 호출 실패(묶음 %d/%d): %s" % (ci, len(chunks), str(content)[:120]))
                break
            obj = _json_from(content, "keep")
            if obj is not None and isinstance(obj["keep"], list):
                nums = sorted({int(x) for x in obj["keep"] if isinstance(x, int) or (isinstance(x, str) and x.isdigit())})
                kept = [chunk[i - 1][0] for i in nums if 1 <= i <= len(chunk)]
                keep += kept
                state = ""
                ctx._ask_checks.setdefault(tag, []).append({"chunk": ci, "chunks": len(chunks), "cands": len(chunk), "kept": kept,
                                                            "source": source, "state": ""})
                LOG5.info("요청 %s 후보 확인(묶음 %d/%d): 후보 %d개 가운데 %d개를 남김%s" % (
                    tag, ci, len(chunks), len(chunk), len(kept), (" (" + ", ".join(kept[:30]) + ")") if kept else ""))
                break
            feedback = "\n[다시] 앞의 답은 쓸 수 없었다. {\"keep\": [번호, 번호]} 꼴의 JSON 하나만 쓴다.\n"
        if state:
            ctx._ask_checks.setdefault(tag, []).append({"chunk": ci, "chunks": len(chunks), "cands": len(chunk), "kept": [], "source": "-",
                                                        "state": "호출 실패" if state == "호출" else "답이 형식에 맞지 않음"})
        if state == "형식":
            warns.append("후보 확인의 답이 형식에 맞지 않음(묶음 %d/%d). 이 묶음의 후보는 대상에 넣지 않음" % (ci, len(chunks)))
    return keep, warns


def _field_names(consts):
    """인덱스 상수의 이름에서 필드 이름을 만든다. 공통 앞머리(IDX_, COL_ 등)를 떼고 소문자로 쓴다. 돌려주는 값: {상수: 필드}"""
    parts = [c.split("_") for c in consts]
    k = 0
    while len(consts) > 1 and all(len(p) > k + 1 for p in parts) and len({p[k] for p in parts}) == 1:
        k += 1
    if len(consts) == 1 and len(parts[0]) > 1:
        k = 1
    out, used = OrderedDict(), set()
    for c, p in zip(consts, parts):
        f = re.sub(r"[^a-z0-9_]", "", "_".join(p[k:]).lower()) or c.lower()
        if not re.match(r"[a-z_]", f) or f in _CPP_WORDS:
            f = "f_" + f
        while f in used:
            f += "_"
        used.add(f)
        out[c] = f
    return out


def _auto_array_feature(ctx, fid, text, name, files):
    """요청문에서 온 '배열 -> 구조체' 의도를 정형 요청(array_to_struct)으로 만든다. 돌려주는 값: (요청 dict 또는 None, 못 만든 이유)
    필드 이름은 그 배열의 인덱스로 쓰인 상수(enum, #define)의 이름에서 만든다. 상수가 하나도 없고 숫자만 쓰였으면 f0, f1 ... 로 한다.
    필드 이름을 정확히 정하려면 --request 파일의 mapping 으로 준다."""
    two_d, decl_rx, etype = False, _array_decl_rx(name), None
    for rel in files:
        for m in decl_rx.finditer(get_doc(ctx, rel).struct):
            if m.group("type").split()[-1] in _NOT_TYPE_WORDS:
                continue
            etype = etype or " ".join(m.group("type").split())
            two_d = two_d or m.group("d2") is not None
    if etype is None:
        return None, "이름 %s 의 배열 선언(타입 이름[크기])을 찾지 못함" % name
    use_rx = re.compile((r"(?<![\w.>])%s\s*\[[^\]\n]*\]\s*\[\s*([A-Za-z_]\w*|\d+)\s*\]" if two_d
                         else r"(?<![\w.>])%s\s*\[\s*([A-Za-z_]\w*|\d+)\s*\]") % re.escape(name))
    idents, nums = [], set()
    for rel in files:
        st_ = get_doc(ctx, rel).struct
        if name not in st_:
            continue
        decl_spans = [m.span() for m in decl_rx.finditer(st_)]
        for m in use_rx.finditer(st_):
            if any(a <= m.start() < b for a, b in decl_spans):
                continue                                   # 선언의 크기(IDX_MAX 등)는 인덱스가 아니다
            g = m.group(1)
            if g.isdigit():
                nums.add(int(g))
            elif g not in idents:
                idents.append(g)
    vals = _resolve_names(ctx, files, sorted(idents))
    consts = sorted([c for c in idents if c in vals], key=lambda c: (vals[c], c))
    if not consts and nums and two_d and _sx_base_size(etype) == 1:
        # 문자열의 배열(char [행][길이])이다. 이름[i][0] 같은 접근을 근거로 글자 위치를 필드로 쪼개면 뜻이 틀린 구조체가 된다
        return None, ("배열 %s 은(는) 문자열의 배열로 보임(%s [행][길이]). 글자 위치를 필드로 쪼개지 않는다"
                      "(열을 필드로 삼으려면 --request 파일의 mapping 으로 준다)" % (name, etype))
    if not consts and not two_d and _sx_base_size(etype) == 1:
        # 글자 버퍼(char [길이])다. buf[5] = 0 같은 접근을 근거로 글자 위치를 필드로 쪼개면 뜻이 틀린 구조체가 된다(0.10.3)
        return None, ("배열 %s 은(는) 글자 버퍼로 보임(%s [길이]). 글자 위치를 필드로 쪼개지 않는다"
                      "(필드로 삼으려면 --request 파일의 mapping 으로 준다)" % (name, etype))
    if not consts and nums and not two_d and [c for c in idents if c not in vals]:
        # 숫자 인덱스와 변수 인덱스가 같이 쓰인다. 인덱스가 레코드 번호라는 뜻이므로 숫자를 필드 번호로 삼지 않는다
        return None, ("배열 %s 의 인덱스가 변수(%s)로도 쓰여 레코드 번호로 보임. 숫자 인덱스를 필드로 삼지 않는다"
                      "(필드로 삼으려면 --request 파일의 mapping 으로 준다)" % (name, ", ".join([c for c in idents if c not in vals][:3])))
    if consts:
        mapping = _field_names(consts)
    elif nums:
        mapping = OrderedDict((str(i), "f%d" % i) for i in sorted(nums))
    else:
        return None, "배열 %s 의 인덱스로 쓰인 상수나 숫자를 찾지 못해 필드 이름을 정할 수 없음(--request 파일의 mapping 으로 준다)" % name
    return {"id": fid, "type": "array_to_struct", "target": name, "mapping": dict(mapping), "_auto": True, "_text": text}, ""


def _ask_unresolved(ctx, rid, title, text, why, path="", line=0):
    """분석하지 못했거나 대상을 찾지 못한 요청을 수동 검토 목록에 올린다. 요청문의 이름이 코드에 있으면 그 위치(path, line)를 함께 남긴다."""
    ctx.store.x("INSERT INTO issues(path,start,end,line,source,rule_id,tier,llm,title,detail,review,status,note) "
                "VALUES(?,0,0,?,'request',?,'T3',0,?,?,0,'manual',?)", (path or "", int(line or 0), rid, title, text[:300], why[:600]))


def _analyze_asks(ctx, files):
    """요청문(--ask, --ask-file, 요청 파일의 asks)을 분석해 ctx.request 의 asks(대상을 찾을 의도), features(배열 요청),
    common(조건)에 넣는다. S5 의 처음에 부른다. 돌려주는 값: (변경 계약 요약 목록, 계획 기록 목록)"""
    st, req, lim = ctx.store, ctx.request, ctx.cfg["limits"]
    req["features"] = [f for f in req.get("features") or [] if not f.get("_auto")]
    req["common"] = list(req["common_base"] if req.get("common_base") is not None else (req.get("common") or []))
    req["asks"] = []
    raws, plan, contracts, auto_feats, auto_common = req.get("asks_raw") or [], [], [], [], []
    if not raws:
        st.set_meta("ask_state", {"asks": [], "features": [], "common": []})
        return contracts, plan
    can_llm = (not ctx.opts.get("no_llm")) and bool(ctx.cfg["llm"].get("endpoint"))
    max_c, over = int(lim.get("ask_max_candidates", 600) or 600), int(lim.get("ask_check_over", 8) or 0)
    known = _code_names(ctx)
    match_lv, widen_cap = ask_match_level(ctx), int(lim.get("ask_widen_max", 30) or 30)
    if match_lv > 1:
        LOG5.info("요청문의 이름을 찾는 범위: %d(%s). 코드에 없는 이름은 이 범위까지 넓혀 찾습니다" % (match_lv, _ASK_MATCH[match_lv]))

    def note(iid, kind, text):
        contracts.append({"id": iid, "type": kind, "target": "-", "rename": {}, "counts": {}, "note": text})

    for ask in raws:
        rec = {"id": ask["id"], "text": ask["text"], "intents": []}
        plan.append(rec)
        if can_llm:
            intents, why = analyze_ask(ctx, ask)
            rec["analysis"] = ctx._ask_trace.get(ask["id"])
        else:
            intents, why = None, "sLLM 을 쓸 수 없어 요청을 분석하지 못함(--no-llm 이거나 주소 미설정)"
        if not intents:
            rec["failed"] = why
            LOG5.warn("요청 %s 을(를) 분석하지 못했습니다: %s" % (ask["id"], why))
            _ask_unresolved(ctx, ask["id"], "요청을 분석하지 못함", ask["text"], why)
            note(ask["id"], "요청문", "요청문: %s / 분석하지 못함: %s" % (ask["text"][:200], why))
            continue
        LOG5.info("요청 %s: 의도 %d개로 나눔(%s)" % (ask["id"], len(intents), ", ".join(i["type"] for i in intents)))
        for k, it in enumerate(intents, 1):
            iid, typ = "%s-%d" % (ask["id"], k), it["type"]
            ok_names = [n for n in it["names"] if n in known]
            lost, widened, wide_set = [n for n in it["names"] if n not in known], OrderedDict(), set()
            if lost and match_lv >= 2:                     # (0.10.7) 코드에 없는 이름을 단계만큼 넓혀 찾는다
                for n in lost:
                    got, total = widen_name(ctx, n, match_lv, widen_cap)
                    if not got:
                        continue
                    widened[n] = ", ".join("%s(%s, %d곳)" % g for g in got[:12]) + ((" 외 %d개" % (len(got) - 12)) if len(got) > 12 else "") + \
                        ((" [찾은 이름 %d개 가운데 많이 쓰인 %d개만 대상]" % (total, len(got))) if total > len(got) else "")
                    wide_set.update(g[0] for g in got)
                    ok_names += [g[0] for g in got if g[0] not in ok_names]
                    LOG5.info("요청 %s: 이름 %s 은(는) 코드에 없어 넓혀 찾음(--ask-match %d): %s" % (iid, n, match_lv, widened[n]))
                lost = [n for n in lost if n not in widened]
            r = dict(it, id=iid, names=ok_names, names_dropped=lost, names_widened=dict(widened), match_level=match_lv, targets=list(ok_names),
                     candidates=0, result="")
            rec["intents"].append(r)
            LOG5.info("요청 %s [%s] 지시: %s" % (iid, typ, it["instruction"]))
            LOG5.info("요청 %s [%s] 이름: %s / 낱말: %s / 구문: %s / 파일: %s" % (
                iid, typ, ", ".join(it["names"]) or "-", ", ".join(it["words"]) or "-", it["construct"], ", ".join(it["files"]) or "-"))
            if r["names_dropped"]:
                LOG5.warn("요청 %s: 모델이 낸 이름 %s 은(는) 코드에 없어 버립니다" % (iid, ", ".join(r["names_dropped"])))
            if typ == "constraint":
                if it["instruction"] not in req["common"]:
                    req["common"].append(it["instruction"])
                    auto_common.append(it["instruction"])
                r["result"] = "모든 수정 요청에 조건으로 붙임"
                LOG5.info("요청 %s [조건]: %s" % (iid, it["instruction"]))
                continue
            if typ == "compat":
                r["result"] = ("환경 호환성 변경은 요청문으로 처리하지 않는다. --from-vs, --to-vs 의 차이에 따라 규칙이 자동으로 수행하고, "
                               "sLLM 에 보내는 것은 --compat-llm 3 에서 한다(지금 %d)" % compat_level(ctx))
                LOG5.info("요청 %s [환경 호환성]: %s" % (iid, r["result"]))
                note(iid, "요청문(환경 호환성)", "요청문: %s / %s" % (it["instruction"], r["result"]))
                continue
            if typ == "array_to_struct":
                # 순서: (1) 이름이 구조 분석의 대상(전문 버퍼, 지역 병렬 배열, 그 함수)이면 구조 분석으로 (2) 배열 선언이 있고 열·요소를
                #       필드로 삼을 수 있으면 옛 변환기로 (3) 어느 쪽도 아닌 이름은 코드의 위치와 함께 적는다.
                #       이름으로 대상을 하나도 정하지 못하면(일반 명칭만 받았으면) 구조 분석이 탐지한 전체를 대상으로 한다.
                res = _sx_scan(ctx, files)
                sx_known = _sx_names(res)
                made, sx_names, failed = [], [], []
                for j, n in enumerate(ok_names):
                    if n in sx_known:
                        sx_names.append(n)
                        continue
                    if n in wide_set:                          # 넓혀 찾은 이름은 구조 분석의 대상을 좁히는 데만 쓴다. 표 변환(옛 변환기)의 대상으로 삼지 않는다
                        continue
                    ft, why2 = _auto_array_feature(ctx, iid if j == 0 else "%s_%d" % (iid, j + 1), it["instruction"], n, files)
                    if ft is None:
                        failed.append((n, why2) + _name_where(ctx, files, n))
                        continue
                    req["features"].append(ft)
                    auto_feats.append(ft)
                    made.append("%s(필드 %s)" % (n, ", ".join(list(ft["mapping"].values())[:12])))
                if made:
                    r["result"] += "배열 요청으로 처리: " + "; ".join(made) + ". "
                has_sx = bool(res["groups"]) or any(f["fn"].rows for f in res["fns"])
                where = "; ".join("%s: %s. 코드에 %d곳(처음 %s:%d)" % (n, w, c, p or "-", l) for n, w, p, l, c in failed)
                real = [x for x in failed if not x[1].startswith("이름 ")]      # 배열 선언은 있는데 필드로 삼지 못한 이름
                # (0.10.3) 그 가운데 표로 쓰이는 배열(문자열의 배열, 레코드 번호로 쓰는 배열)만 사용자가 가리킨 실제 대상으로 본다. 그때는 다른 대상으로 넓히지 않는다.
                # 글자 버퍼나 인덱스로 쓰이지 않는 배열은 일반 낱말(TC 등)이 우연히 지역 배열의 이름과 같은 것일 수 있어 구조 분석으로 넘어간다
                tables = [x for x in real if "문자열의 배열로 보임" in x[1] or "레코드 번호로 보임" in x[1]]
                if sx_names or (not made and not tables and has_sx):
                    for suffix, t in (("-buf", "buffer_fields"), ("-rec", "record_group")):
                        ft = {"id": iid + suffix, "type": t, "targets": list(sx_names), "_auto": True, "_text": it["instruction"]}
                        req["features"].append(ft)
                        auto_feats.append(ft)
                    r["result"] += ("구조 분석으로 처리(전문 버퍼의 필드 접근 %s-buf, 지역 병렬 배열의 묶음 %s-rec). 대상: %s. "
                                    % (iid, iid, ", ".join(sx_names) or "코드에서 탐지된 전체(요청문의 이름으로는 대상을 좁히지 못함)"))
                    if failed:
                        r["result"] += "요청문의 이름 가운데 대상이 아닌 것: " + where
                    LOG5.info("요청 %s [배열 -> 구조체]: %s" % (iid, r["result"]))
                    note(iid, "요청문(배열 -> 구조체)", "요청문: %s / %s" % (it["instruction"], r["result"]))
                elif not made and can_llm and [n for n in ok_names if n not in {x[0] for x in real}]:
                    # 구조 분석의 대상도 표 변환의 대상도 없다. 요청문의 이름이 쓰인 줄을 일반 수정 요청으로 sLLM 에 맡긴다(0.10.3).
                    # 배열 선언이 있는데 표 변환이 뜻에 맞지 않는 이름(문자열 배열, 레코드 번호)은 맡기지 않는다: 선언과 사용처를 함께 바꿔야 하는 일이다
                    free_names = [n for n in ok_names if n not in {x[0] for x in real}]
                    r["result"] = ("구조 분석과 표 변환의 대상을 찾지 못해, 이름(%s)이 쓰인 줄을 일반 수정 요청으로 sLLM 에 맡김. " % ", ".join(free_names)) + \
                        (("참고: " + where) if where else "")
                    LOG5.info("요청 %s [배열 -> 구조체]: %s" % (iid, r["result"]))
                    req["asks"].append({"id": iid, "ask": ask["id"], "type": "modify", "targets": free_names, "text": it["instruction"],
                                        "orig": ask["text"], "files": it["files"], "where": it["construct"], "action": "modify"})
                    for n, w, p, l, c in real:
                        _ask_unresolved(ctx, iid, "요청의 대상을 찾지 못함", it["instruction"], "%s. 코드에 %d곳(처음 %s:%d)" % (w, c, p or "-", l), p, l)
                elif not made:
                    why3 = ("배열 이름을 받지 못함. 요청문에 배열 이름을 적거나 --request 파일로 준다. " if not ok_names else "") + \
                        "배열 선언, 전문 버퍼의 위치 접근, 지역 병렬 배열의 묶음을 찾지 못함" + ((". " + where) if where else "")
                    r["result"] = why3
                    LOG5.warn("요청 %s [배열 -> 구조체]: %s" % (iid, why3))
                    for n, w, p, l, c in failed:                # 이름마다 코드의 위치와 함께 남긴다
                        _ask_unresolved(ctx, iid, "요청의 대상을 찾지 못함", it["instruction"], "%s. 코드에 %d곳(처음 %s:%d)" % (w, c, p or "-", l), p, l)
                    if not failed:
                        _ask_unresolved(ctx, iid, "요청의 대상을 찾지 못함", it["instruction"], why3)
                    note(iid, "요청문(배열 -> 구조체)", "요청문: %s / %s" % (it["instruction"], why3))
                else:
                    for n, w, p, l, c in failed:
                        LOG5.warn("요청 %s [배열 -> 구조체]: %s" % (iid, w))
                        _ask_unresolved(ctx, iid, "요청의 대상을 찾지 못함", it["instruction"], "%s. 코드에 %d곳(처음 %s:%d)" % (w, c, p or "-", l), p, l)
                        r["result"] += w + " "
                    LOG5.info("요청 %s [배열 -> 구조체]: %s" % (iid, r["result"]))
                continue
            warns = []
            if it["words"] and not ok_names:               # 정확한 이름이 없다: 낱말이 든 호출 이름을 후보로 고른다
                cands = expand_words(ctx, it["words"], match_lv)
                r["candidates"] = len(cands)
                if len(cands) > max_c:
                    warns.append("후보가 %d개여서 많이 쓰인 %d개만 봄" % (len(cands), max_c))
                    cands = cands[:max_c]
                if over and len(cands) > over:
                    r["targets"], w2 = check_candidates(ctx, iid, it["instruction"], cands)
                    r["check"] = ctx._ask_checks.get(iid) or []
                    warns += w2
                else:
                    r["targets"] = [c[0] for c in cands]
            if not r["targets"] and it["construct"] not in _ASK_CTRL:
                if r["names_dropped"]:
                    why = "모델이 낸 이름(%s)이 코드에 없음" % ", ".join(r["names_dropped"])
                elif it["words"]:
                    why = ("낱말(%s)이 든 호출 이름이 코드에 없음" % ", ".join(it["words"])) if not r["candidates"] \
                        else "후보 %d개 가운데 의도에 맞는 이름을 고르지 못함" % r["candidates"]
                else:
                    why = "찾을 이름도 낱말도 받지 못함(요청문에 함수나 변수의 이름을 적으면 찾을 수 있다)"
                r["result"] = "대상을 찾지 못함: " + why
                LOG5.warn("요청 %s: %s" % (iid, r["result"]))
                _ask_unresolved(ctx, iid, "요청의 대상을 찾지 못함", it["instruction"], why)
                note(iid, "요청문", "요청문: %s / %s" % (it["instruction"], r["result"]))
                continue
            if warns:
                r["warnings"] = warns
            req["asks"].append({"id": iid, "ask": ask["id"], "type": typ, "targets": r["targets"], "text": it["instruction"],
                                "orig": ask["text"], "files": it["files"], "where": it["construct"],
                                "action": "find" if typ == "find" else "modify"})
    st.set_meta("ask_state", {"asks": req["asks"], "features": auto_feats, "common": auto_common})
    return contracts, plan


def _is_decl_head_at(code, a, b):
    """(0.12.2) code 의 a~b(이름) 가 함수 선언·정의의 머리인가: 앞에 타입이 있고, 괄호 뒤가 ; { : 이다(const, throw 는 건너뜀)"""
    pre = code[max(0, a - 60):a].rstrip()
    if not re.search(r"(?:[A-Za-z_]\w*|[*&>])$", pre) or re.search(r"(?:\breturn|\belse|\bcase|[=,(!?:]|\bnew|\bdelete)\s*$", pre):
        return False
    op = code.find("(", b)
    if op < 0 or code[b:op].strip():
        return False
    cl = _match_fwd(code, op, "(", ")", 20000)
    if cl < 0:
        return False
    rest = re.sub(r"^\s*(?:const\b\s*)?(?:throw\s*\([^)]*\)\s*)?", "", code[cl + 1:cl + 200])
    return rest[:1] in (";", "{", ":")


def _where_filter(d, where):
    """위치 조건에 맞는 구간을 합쳐서 돌려준다. 돌려주는 값: (시작 목록, 끝 목록) 또는 None(조건 없음)"""
    if where in ("", "any", "call", None):
        return None
    if where == "string":
        spans = [tuple(x) for x in mask_code(d.text)[1]]
    elif where == "comment":
        spans = comment_spans(d.text)
    else:
        spans = [(r["start"], r["end"]) for r in ctrl_ranges(d.struct, kinds=(where,))[0]]
    merged = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return [m[0] for m in merged], [m[1] for m in merged]


def _in_spans(flt, pos):
    if flt is None:
        return True
    i = bisect.bisect_right(flt[0], pos) - 1
    return i >= 0 and pos < flt[1][i]


def _user_asks(ctx, files):
    """분석이 끝난 의도(ctx.request['asks'])마다 대상 줄을 찾아 sLLM 대상 이슈로 넣는다. find 의도는 목록 파일만 낸다.
    대상 줄: 이름이 쓰인 줄(구문 조건이 있으면 그 안의 것만). 이름 없이 구문만 받은 의도는 그 구문의 머리 줄.
    고치는 방법은 의도의 요청문을 지침으로 준다(_request_guidance). 그래서 결과는 모두 검토 대상이다.
    돌려주는 값: 변경 계약 요약 목록(보고서의 "변경 계약"에 실린다)."""
    st, out = ctx.store, []
    cap = max(0, int(ctx.cfg["limits"].get("ask_max_sites", 0) or 0))   # 0 이면 상한 없음
    sql = ("INSERT INTO issues(path,start,end,line,source,rule_id,tier,llm,title,detail,after,review,status,note) "
           "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)")
    for a in ctx.request.get("asks") or []:
        where, find_only, found = a.get("where") or "any", a.get("action") == "find", []
        tail = r"(?=\s*\()" if where == "call" else ""
        rxs = [re.compile(r"(?<!\w)%s\b%s" % (re.escape(t), tail)) for t in a["targets"]]
        pats = [p for p in (a.get("files") or []) if p]

        def in_scope(rel):
            r = rel.lower()
            return any(fnmatch.fnmatch(r, p) or r.startswith(p.rstrip("*").rstrip("/") + "/") for p in pats)

        if pats and not any(in_scope(rel) for rel in files):
            LOG5.warn("요청 %s: 파일 범위 %s 에 맞는 파일이 없어 범위를 두지 않습니다" % (a["id"], ", ".join(pats)))
            pats = []
        n_llm = n_over = n_files = 0
        for rel in files:
            if pats and not in_scope(rel):
                continue
            d = get_doc(ctx, rel)
            hits = []
            if rxs:
                flt = _where_filter(d, where)             # 구문 조건(if 문 안 등)에 맞는 구간. 조건이 없으면 None
                body = d.text if where in ("string", "comment") else d.code   # 문자열·주석 안은 가리지 않은 본문에서 찾는다
                for rx in rxs:
                    hits += [(m.start(), m.end(), m.group()) for m in rx.finditer(body) if m.end() > m.start() and _in_spans(flt, m.start())
                             and not (where == "call" and _is_decl_head_at(d.code, m.start(), m.end()))]   # (0.12.2, E-16) call 이면 선언·정의의 머리는 대상이 아니다
            elif where in _ASK_CTRL:                      # 이름 없이 구문만 받았다: 그 구문의 머리가 대상이다
                hits = [(r["start"], max(r["start"] + 1, r.get("cond_end") or r["start"] + 1), where)
                        for r in ctrl_ranges(d.struct, kinds=(where,))[0]]
            lines_done = set()
            for pos, end, name in sorted(hits):
                line = d.line_of(pos)
                if line in lines_done:
                    continue
                lines_done.add(line)
                la, lb = d.line_span(line)
                if find_only:                             # 찾기 전용: 이슈로 올리지 않고 목록에만 넣는다
                    found.append((rel, line, name[:40], " ".join(d.text[la:lb].split())[:140]))
                    n_llm += 1
                    continue
                over = bool(cap) and n_llm >= cap
                st.x(sql, (rel, pos, end, line, "request", a["id"], "T3", 0 if over else 1,
                           "사용자 요청: %s" % a["text"][:140], d.text[la:lb].strip()[:160], None, 0, "manual" if over else "open",
                           ("한 요청이 다루는 줄의 상한(%d)을 넘음. --only 로 범위를 좁힌다" % cap) if over
                           else "사용자 요청문을 sLLM 에 맡김(검토 필요)"))
                n_over += 1 if over else 0
                n_llm += 0 if over else 1
            n_files += 1 if lines_done else 0
        a["_sites"], a["_files"], a["_over"] = n_llm, n_files, n_over
        tg_txt = (", ".join(a["targets"][:12]) + (" 외 %d개" % (len(a["targets"]) - 12) if len(a["targets"]) > 12 else "")) or "(구문만)"
        cond = (" [%s]" % _WHERE_KO.get(where, where)) if where != "any" else ""
        if find_only:
            L = ["# 요청 %s: 찾은 곳" % a["id"], "", "- 요청문: %s" % a["text"], "- 대상: %s" % (", ".join(a["targets"]) or "(구문만)"),
                 "- 구문 조건: %s" % (_WHERE_KO.get(where) or "없음"), "- 찾은 곳: %d곳(파일 %d개)" % (len(found), n_files),
                 "- 이 의도는 찾기 전용이다. 코드를 고치지 않았고 수정 요청을 보내지 않았다.", ""]
            L += _table(["파일", "줄", "이름", "코드"], found[:5000]) if found else ["찾은 곳이 없다."]
            if len(found) > 5000:
                L += ["", "(5,000곳까지만 실었다. 전체 %d곳)" % len(found)]
            write_text(ctx.p("out", "found_%s.md" % a["id"]), "\n".join(L) + "\n")
            LOG5.info("요청 %s (%s)%s: 찾기 전용. %d곳(파일 %d개)을 out/found_%s.md 에 적음" % (a["id"], tg_txt, cond, len(found), n_files, a["id"]))
            out.append({"id": a["id"], "type": "요청문(찾기)", "target": tg_txt + cond, "rename": {},
                        "counts": {"찾은 곳": len(found)}, "note": "요청문: %s / 목록: found_%s.md" % (a["text"], a["id"])})
            continue
        LOG5.info("요청 %s (%s)%s: 대상 줄 %d곳(파일 %d개)을 sLLM 에 맡김%s"
                  % (a["id"], tg_txt, cond, n_llm, n_files, (", 상한을 넘어 수동 검토로 보낸 곳 %d곳" % n_over) if n_over else ""))
        if not n_llm:
            why = "대상 %s 이(가) 처리 범위의 코드에서 쓰인 곳이 없음%s" % (tg_txt, "(구문 조건 %s)" % _WHERE_KO.get(where) if where != "any" else "")
            LOG5.warn("요청 %s: %s" % (a["id"], why))
            _ask_unresolved(ctx, a["id"], "요청의 대상을 찾지 못함", a["text"], why)
        out.append({"id": a["id"], "type": "요청문", "target": tg_txt + cond, "rename": {},
                    "counts": {"sLLM 대상": n_llm, "상한 초과(수동)": n_over}, "note": "요청문: " + a["text"]})
    return out


# ---- 요청 추적과 집계(0.10.2)
# 목적: 요청문 하나가 의미 분석(sLLM)에서 어떤 의도로 나뉘었고 의도마다 어떤 대상과 수정 요청으로 이어졌는지,
#       환경 호환성 규칙은 처리 단계(--compat-llm 1·2·3)마다 몇 건이 대상이었고 몇 건이 남았는지를 로그와 보고서에 남긴다.
# 산출: logs/run.log 의 "답|" 줄과 집계 줄, out/ask_trace.md, 보고서의 "요청문 처리 추적"과 "처리 단계별 집계", meta(ask_plan)
_ASK_UNRESOLVED_TITLES = ("요청을 분석하지 못함", "요청의 대상을 찾지 못함")
_STAGE_NAMES = OrderedDict((("설정", "설정 처리(코드는 그대로 두고 프로젝트 설정으로 해결)"), ("1", "1단계 기계적 변경(규칙)"),
                            ("2", "2단계 선언을 읽어 판정하는 기계적 변환(규칙)"), ("3", "3단계 sLLM 수정"),
                            ("수동", "규칙도 sLLM 도 고치지 않는 것(수동 검토 전용)")))


def _safe_lines(ctx, what, fn, *args):
    """기록용 함수를 부른다. 오류가 나면 경고만 남기고 빈 목록을 돌려준다(기록 때문에 실행이나 보고서가 멈추지 않게. 0.10.4)."""
    try:
        return fn(*args) or []
    except Exception as e:
        try:
            LOG9.warn("%s을(를) 만들지 못했습니다(%s: %s). 나머지 결과에는 영향이 없습니다" % (what, type(e).__name__, e))
        except Exception:
            pass
        return []


def _ask_log_answer(ctx, label, tag, content):
    """모델의 답 원문을 실행 로그에 줄마다 남긴다. limits.ask_log_chars 보다 길면 거기서 자르고 원문 파일을 알려 준다(0 이면 적지 않는다)."""
    cap, text = int(ctx.cfg["limits"].get("ask_log_chars", 6000) or 0), str(content or "")
    if cap <= 0:
        return
    for line in (text[:cap].splitlines() or [""]):
        LOG5.info("%s 답| %s" % (label, line))
    if len(text) > cap:
        LOG5.info("%s 답| ...(전체 %d자 가운데 %d자만 적음. 원문: logs/llm/%s.txt)" % (label, len(text), cap, tag))


def _ids_of(text):
    return {int(x) for x in str(text or "").split(",") if x.strip().isdigit()}


def _tally_rows(ctx, rows, by_rule=False):
    """이슈 행들을 세어 집계 하나로 만든다. 돌려주는 값의 키:
    targets 대상 / rule_fixed 규칙이 고침 / llm_req sLLM 에 맡기기로 한 것 / llm_sent 그 가운데 실제로 작업에 넣어 보낸 것 /
    llm_fixed sLLM 이 고침 / llm_keep sLLM 이 고칠 필요가 없다고 본 것 / merged 다른 수정에 포함된 것 / absorbed 설정으로 처리 /
    left 미수정 / unresolved 대상을 찾지 못한 요청·이름 / tasks 작업 수 / calls 호출 수 /
    notes [(구분, 건수, 규칙, 비고, 처음 파일, 줄)] / task_rows [(작업, 파일, 줄, 상태, 시도, 비고)]"""
    st = ctx.store
    t = {"targets": 0, "rule_fixed": 0, "llm_req": 0, "llm_sent": 0, "llm_fixed": 0, "llm_keep": 0, "merged": 0, "absorbed": 0,
         "left": 0, "unresolved": 0, "tasks": 0, "calls": 0, "notes": [], "task_rows": []}
    ids, groups = set(), OrderedDict()
    for r in rows:
        note, rid = (r["note"] or "").strip(), (r["rule_id"] if by_rule else "")
        if r["title"] in _ASK_UNRESOLVED_TITLES:
            t["unresolved"] += 1
            key = ("대상 없음", rid, note or "(비고 없음)")
        else:
            t["targets"] += 1
            ids.add(r["id"])
            llm, status = int(r["llm"] or 0), r["status"]
            t["llm_req"] += 1 if llm else 0
            if status == "fixed":
                t["llm_fixed" if llm else "rule_fixed"] += 1
                continue
            if status == "absorbed":
                t["absorbed"] += 1
                continue
            if status == "skipped" and not note.startswith("보내지 않음"):
                t["llm_keep" if note.startswith("sLLM 이 고치지 않음") else "merged"] += 1
                continue
            t["left"] += 1
            key = ("대기" if status == "pending" else "미수정", rid, note or "(비고 없음)")
        g = groups.setdefault(key, [0, r["path"] or "", int(r["line"] or 0)])
        g[0] += 1
    t["notes"] = [(k[0], g[0], k[1], k[2], g[1], g[2]) for k, g in groups.items()]
    if ids:
        sent, task_ids = set(), []
        for task in st.q("SELECT id, path, start_line, end_line, issue_ids, status, attempts, note FROM tasks ORDER BY id"):
            hit = ids & _ids_of(task["issue_ids"])
            if not hit:
                continue
            sent |= hit
            task_ids.append(int(task["id"]))
            t["task_rows"].append((task["id"], task["path"], "%s~%s" % (task["start_line"], task["end_line"]), task["status"],
                                   task["attempts"] or 0, (task["note"] or "")[:200]))
        t["tasks"], t["llm_sent"] = len(task_ids), len(sent)
        for k in range(0, len(task_ids), 500):               # 작업이 아주 많아도 문장이 길어지지 않게 500개씩 센다
            t["calls"] += st.one("SELECT COUNT(*) FROM llm_calls WHERE task_id IN (%s)" % ",".join(str(x) for x in task_ids[k:k + 500])) or 0
    return t


def _first_at(note, path, line):
    """비고 뒤에 붙이는 처음 위치. 비고에 이미 같은 위치가 적혀 있거나 위치가 없으면 붙이지 않는다."""
    where = "%s:%d" % (path, line) if path else ""
    return (" (처음 %s)" % where) if where and where not in note else ""


def _tally_text(t, ask=True):
    """집계 한 줄. ask 가 참이면 요청문의 의도, 거짓이면 규칙의 처리 단계에 쓰는 꼴이다."""
    s = "대상 %d / 규칙 수정 %d / sLLM 수정 요청 %d(보낸 것 %d, 작업 %d, 호출 %d) / sLLM 수정 %d / 미수정 %d" % (
        t["targets"], t["rule_fixed"], t["llm_req"], t["llm_sent"], t["tasks"], t["calls"], t["llm_fixed"], t["left"])
    if t["llm_keep"]:
        s += " / sLLM 이 고칠 필요가 없다고 본 곳 %d" % t["llm_keep"]
    if t["merged"]:
        s += " / 다른 수정에 포함 %d" % t["merged"]
    if t["absorbed"]:
        s += " / 설정으로 처리 %d" % t["absorbed"]
    if ask and t["unresolved"]:
        s += " / 대상을 찾지 못한 이름·요청 %d" % t["unresolved"]
    return s


def _ask_tally(ctx, iid):
    """요청문의 의도 하나(iid)에서 나온 이슈를 센다. 배열 요청이 만든 ID(iid_2, iid-buf, iid-rec)도 같은 의도로 센다."""
    rows = ctx.store.q("SELECT id, path, line, rule_id, llm, status, title, note FROM issues WHERE source='request' AND "
                       "(rule_id=? OR rule_id=? OR rule_id=? OR rule_id LIKE ? ESCAPE '!') ORDER BY path, line, id",
                       (iid, iid + "-buf", iid + "-rec", iid.replace("!", "!!").replace("%", "!%").replace("_", "!_") + "!_%"))
    return _tally_rows(ctx, rows)


def _stage_tally(ctx):
    """환경 호환성 규칙의 이슈를 처리 단계별로 센다. 돌려주는 값: [(단계 키, 단계 이름, 집계)] (이슈가 없는 단계는 뺀다)
    단계: 설정(T0) / 1(글자 꼴만 보는 규칙) / 2(when.compat 이 2 인 규칙) / 3(T3 가운데 sLLM 에 맡기는 것) / 수동(T3 가운데 맡기지 않는 것)"""
    buckets = OrderedDict((k, []) for k in _STAGE_NAMES)
    for r in ctx.store.q("SELECT id, path, line, rule_id, tier, llm, status, title, note FROM issues WHERE source<>'request' ORDER BY path, line, id"):
        rule = ctx.rule_by_id.get(r["rule_id"]) or {}
        if r["tier"] == "T0":
            k = "설정"
        elif r["tier"] == "T3":
            k = "3" if int(r["llm"] or 0) else "수동"
        else:
            k = "2" if int((rule.get("when") or {}).get("compat", 0) or 0) == 2 else "1"
        buckets[k].append(r)
    return [(k, _STAGE_NAMES[k], _tally_rows(ctx, rows, by_rule=True)) for k, rows in buckets.items() if rows]


def _stage_extra(ctx):
    """단계 집계에 붙이는 설명 줄: 지금 단계, 보안 CRT 경고 줄 가운데 코드가 그대로 남은 줄 수(설정으로 경고만 끈 것)."""
    lvl, out = compat_level(ctx), []
    out.append("지금 단계는 --compat-llm %d 이다(1 기계적 변경만 / 2 선언을 읽는 기계적 변환까지 / 3 sLLM 수정까지)" % lvl)
    cf = ctx.store.get_meta("scrt_stat", None) or {}
    if cf.get("seen"):
        n_no = sum((cf.get("why") or {}).values())
        out.append("보안 CRT 경고에 걸린 줄 %d곳 가운데 2단계의 조건에 맞는 것은 %d곳이다. 나머지 %d곳은 %s" % (
            cf["seen"], cf["seen"] - n_no, n_no,
            "3단계의 sLLM 대상이다(규칙 R-T3-CRT-SECURE-REST. 보낸 수와 결과는 3단계의 집계에 있다. 고치지 않은 줄의 경고는 설정 _CRT_SECURE_NO_WARNINGS 로 꺼진다)" if lvl >= 3
            else "코드를 바꾸지 않았다(설정 _CRT_SECURE_NO_WARNINGS 로 경고만 끈다. --compat-llm 3 이면 sLLM 에 보낸다)"))
    ren = ctx.store.q("SELECT after, COUNT(*) AS n FROM edits WHERE origin='rule' AND ref='R-T1-CRT-NONSTDC' AND status IN (?,?,?,?) GROUP BY after", _LIVE)
    n_all, n_sec = sum(r["n"] for r in ren), sum(r["n"] for r in ren if r["after"] in ("_itoa", "_ltoa", "_ultoa", "_strlwr", "_strupr"))
    if n_all:
        out.append("POSIX 이름을 밑줄 이름으로 바꾼 %d곳 가운데 %d곳(_itoa, _ltoa, _ultoa, _strlwr, _strupr)은 이름의 경고만 없어지고 "
                   "보안 CRT 경고(C4996)는 남는다. %s" % (n_all, n_sec, "이 줄들도 3단계의 sLLM 대상이다" if lvl >= 3
                                                   else "설정으로 경고만 끈다(--compat-llm 3 이면 sLLM 에 보낸다)"))
    return out


def _log_tallies(ctx):
    """처리 단계별 집계와 요청문의 의도별 집계를 실행 로그에 적는다(S9). 미수정과 오류의 비고는 건수가 많은 것부터 몇 개만 적는다."""
    cap = int(ctx.cfg["limits"].get("tally_log_notes", 8) or 0)
    stages = _stage_tally(ctx)
    if stages:
        LOG9.info("처리 단계별 집계(환경 호환성 규칙). " + " ".join(_stage_extra(ctx)[:1]))
        for k, name, t in stages:
            LOG9.info("  %s: %s" % (name, _tally_text(t, ask=False)))
            for kind, n, rid, note, path, line in sorted(t["notes"], key=lambda x: -x[1])[:cap]:
                LOG9.info("    %s 비고(%d건) %s: %s%s" % (kind, n, rid, note[:300], _first_at(note, path, line)))
        for x in _stage_extra(ctx)[1:]:
            LOG9.info("  " + x)
    for rec in ctx.store.get_meta("ask_plan", []) or []:
        if rec.get("failed"):
            LOG9.info("요청 %s 집계: 분석하지 못함(%s)" % (rec["id"], rec["failed"]))
        for r in rec.get("intents") or []:
            t = _ask_tally(ctx, r["id"])
            if not (t["targets"] or t["unresolved"]):       # 조건, 환경 호환성, 찾기처럼 이슈를 만들지 않는 의도
                LOG9.info("요청 %s [%s] 결과: %s" % (r["id"], r["type"], (r.get("result") or "대상 없음")[:300]))
                continue
            LOG9.info("요청 %s [%s] 집계: %s" % (r["id"], r["type"], _tally_text(t)))
            for kind, n, _rid, note, path, line in sorted(t["notes"], key=lambda x: -x[1])[:cap]:
                LOG9.info("  요청 %s %s 비고(%d건): %s%s" % (r["id"], kind, n, note[:300], _first_at(note, path, line)))


def _stage_report_lines(ctx):
    """보고서 4절에 붙이는 처리 단계별 집계."""
    stages = _stage_tally(ctx)
    if not stages:
        return []
    L = ["", "### 처리 단계별 집계(--compat-llm)", ""] + ["- " + x for x in _stage_extra(ctx)] + [""]
    L += _table(["처리 단계", "대상", "규칙 수정", "sLLM 수정 요청", "보낸 것(작업/호출)", "sLLM 수정", "설정으로 처리", "미수정"], [
        (name, t["targets"], t["rule_fixed"], t["llm_req"], "%d(%d/%d)" % (t["llm_sent"], t["tasks"], t["calls"]), t["llm_fixed"], t["absorbed"],
         t["left"]) for _k, name, t in stages])
    notes = [(name.split(" ")[0], kind, n, rid, note, "%s:%d" % (path or "-", line))
             for _k, name, t in stages for kind, n, rid, note, path, line in sorted(t["notes"], key=lambda x: -x[1])]
    if notes:
        L += ["", "미수정과 오류의 비고(건수가 많은 것부터 %d개):" % min(len(notes), 30), ""]
        L += _table(["처리 단계", "구분", "건수", "규칙", "비고", "처음 위치"], notes[:30])
    return L


def _ask_trace_report_lines(ctx):
    """보고서에 붙이는 요청문 처리 추적: 요청문 -> 의도 -> 대상과 수정 요청의 건수. 원문과 전체 목록은 out/ask_trace.md 에 있다."""
    plan = ctx.store.get_meta("ask_plan", []) or []
    if not plan:
        return []
    L = ["", "### 요청문 처리 추적", "", "요청문 하나가 sLLM 의 의미 분석에서 어떤 의도로 나뉘었고 의도마다 몇 건이 대상이 되어 몇 건이 고쳐졌는지다. "
         "모델의 답 원문과 미수정 비고의 전체 목록은 `out/ask_trace.md` 에 있다.", ""]
    rows, notes = [], []
    for rec in plan:
        if rec.get("failed"):
            rows.append((rec["id"], "-", "분석하지 못함", "-", "-", "-", "-", "-", "-", rec["failed"][:200]))
        for r in rec.get("intents") or []:
            t = _ask_tally(ctx, r["id"])
            names = ", ".join(r.get("names") or [])
            if r.get("names_widened"):
                names += " (넓혀 찾음: %s)" % ", ".join(r["names_widened"])
            if r.get("names_dropped"):
                names += ("; " if names else "") + "코드에 없어 버림: " + ", ".join(r["names_dropped"])
            if r.get("words"):
                names += ("; " if names else "") + "낱말: " + ", ".join(r["words"])
            extra = "".join(" / %s %d" % (lab, t[k]) for k, lab in (("llm_keep", "sLLM 이 고칠 필요가 없다고 본 곳"), ("merged", "다른 수정에 포함")) if t[k])
            rows.append((rec["id"], r["id"], r["type"], names or "-",
                         t["targets"], t["rule_fixed"], "%d(%d/%d)" % (t["llm_req"], t["tasks"], t["calls"]), t["llm_fixed"],
                         t["left"] + t["unresolved"], (r.get("result") or "-")[:300] + extra))
            notes += [(r["id"], kind, n, note, "%s:%d" % (path or "-", line)) for kind, n, _rid, note, path, line in sorted(t["notes"], key=lambda x: -x[1])[:6]]
    L += _table(["요청", "의도", "종류", "이름", "대상", "규칙 수정", "sLLM 수정 요청(작업/호출)", "sLLM 수정", "미수정", "처리 경로와 결과"], rows)
    if notes:
        L += ["", "미수정과 오류의 비고(의도마다 건수가 많은 것부터 6개):", ""] + _table(["의도", "구분", "건수", "비고", "처음 위치"], notes[:60])
    return L


def _write_ask_trace(ctx, final=False):
    """out/ask_trace.md: 요청 원문, 의미 분석의 답 원문, 해석된 의도, 의도별 처리 경로와 건수, 미수정 비고, sLLM 작업 목록.
    S5 에서 한 번(분석까지), S9 에서 한 번(최종 건수) 쓴다. 자료는 meta(ask_plan)에서 읽으므로 이어서 실행해도 남는다."""
    plan = ctx.store.get_meta("ask_plan", []) or []
    if not plan:
        return
    L = ["# 요청문 처리 추적", "",
         "요청문 하나가 sLLM 의 의미 분석에서 어떤 의도로 나뉘었고, 의도마다 어떤 대상과 수정 요청으로 이어졌는지 적은 것이다.", "",
         "- 상태: %s" % ("최종(수정과 검증이 끝난 뒤의 건수)" if final else "분석 직후(S5). 수정 결과의 건수는 실행이 끝나면 다시 쓴다"),
         "- 물음과 답의 전체 원문: `logs/llm/ask_*.txt`",
         "- 이름을 찾는 범위(--ask-match): %d(%s)" % (ask_match_level(ctx), _ASK_MATCH[ask_match_level(ctx)]),
         "- 건수의 뜻: 대상(의도가 가리킨 코드의 자리) / 규칙 수정(sLLM 없이 고친 것) / sLLM 수정 요청(sLLM 에 맡기기로 한 자리. 괄호 안은 실제로 보낸 자리, 작업 수, 호출 수) / "
         "sLLM 수정(받아들인 것) / 미수정(수동 검토로 남은 것)"]
    for rec in plan:
        L += ["", "## %s" % rec["id"], "", "**요청 원문**", ""] + ["> " + x for x in (rec["text"].splitlines() or [""])]
        an = rec.get("analysis")
        L += ["", "**의미 분석(sLLM)**", ""]
        if not an:
            L.append("- 호출하지 않음: %s" % (rec.get("failed") or "-"))
        else:
            L.append("- 모델에 알려 준 이름(요청 원문의 영문 이름 가운데 코드에 실제로 있는 것) %d개: %s" % (len(an["hints"]), ", ".join(an["hints"]) or "없음"))
            for a in an["attempts"]:
                L.append("- %d차 답: %s, %dms, %d자, %s. 원문 `%s`" % (
                    a["n"], a["source"], a["ms"], len(a["raw"]),
                    "쓸 수 있음" if a["usable"] else ("쓸 수 없음(%s)" % (a["why"] or "-")), a["file"]))
                L += ["", "~~~~text"] + [x.replace("~~~~", "~~~ ~") for x in (a["raw"].splitlines() or ["(빈 답)"])] + ["~~~~", ""]
                L += ["  - 해석하면서 바꾼 것: " + n for n in a["notes"]]
        if rec.get("failed"):
            L += ["", "- **분석하지 못함**: %s" % rec["failed"]]
        its = rec.get("intents") or []
        if not its:
            continue
        L += ["", "**해석된 의도 %d개**(요청문 1건 -> 의도 %d개)" % (len(its), len(its)), ""]
        L += _table(["의도", "종류", "지시", "이름", "버린 이름(코드에 없음)", "낱말", "구문", "파일"], [
            (r["id"], r["type"], r["instruction"], ", ".join(r.get("names") or []) or "-", ", ".join(r.get("names_dropped") or []) or "-",
             ", ".join(r.get("words") or []) or "-", r.get("construct") or "any", ", ".join(r.get("files") or []) or "-") for r in its])
        for r in its:
            t = _ask_tally(ctx, r["id"])
            L += ["", "### %s [%s]" % (r["id"], r["type"]), "", "- 지시: %s" % r["instruction"], "- 처리 경로와 결과: %s" % (r.get("result") or "-")]
            L += ["- 넓혀 찾은 이름(--ask-match %s): %s -> %s" % (r.get("match_level", "?"), k, v) for k, v in (r.get("names_widened") or {}).items()]
            L += ["- 알아 둘 것: " + w for w in r.get("warnings") or []]
            for c in r.get("check") or []:
                L.append("- 후보 확인(sLLM, 묶음 %d/%d, %s): 후보 %d개 가운데 %d개를 남김%s" % (
                    c["chunk"], c["chunks"], c["source"], c["cands"], len(c["kept"]),
                    (": " + ", ".join(c["kept"][:40])) if c["kept"] else (" (%s)" % c["state"] if c["state"] else "")))
            L.append("- 집계: " + _tally_text(t))
            if t["notes"]:
                L += ["", "미수정과 오류의 비고:", ""] + _table(["구분", "건수", "비고", "처음 위치"], [
                    (kind, n, note, "%s:%d" % (path or "-", line)) for kind, n, _rid, note, path, line in sorted(t["notes"], key=lambda x: -x[1])[:60]])
            if t["task_rows"]:
                L += ["", "수정 요청(sLLM 작업). 물음과 답은 `logs/llm/task번호_*` 에 있다:", ""]
                L += _table(["작업", "파일", "줄", "상태", "시도", "비고"], t["task_rows"][:80])
    write_text(ctx.p("out", "ask_trace.md"), "\n".join(L) + "\n")


def _write_ask_plan(ctx, plan, contracts):
    """요청문 분석의 결과를 out/ask_plan.json 에 적는다. 무엇으로 이해했고 어디를 찾았는지 사람이 확인하는 파일이다.
    같은 내용을 meta(ask_plan)에 넣고 out/ask_trace.md(읽기 쉬운 꼴)를 쓴다."""
    if not plan:
        ctx.store.set_meta("ask_plan", [])
        return
    by_id = {a["id"]: a for a in ctx.request.get("asks") or []}
    by_con = {c["id"]: c for c in contracts}
    for rec in plan:
        for r in rec["intents"]:
            a, c = by_id.get(r["id"]), by_con.get(r["id"])
            if a is not None:
                r["sites"], r["files_hit"] = a.get("_sites", 0), a.get("_files", 0)
                r["result"] = (r["result"] + " / " if r["result"] else "") + ("%s %d곳(파일 %d개)" % ("찾은 곳" if a["action"] == "find" else "sLLM 대상", r["sites"], r["files_hit"]))
            elif c is not None and c.get("type") == "array_to_struct":
                r["result"] += " / " + ("적용함" if c.get("applied") else "적용하지 않음: " + " / ".join(c.get("reasons") or []))
            for c2 in [by_con[k] for k in (r["id"] + "-buf", r["id"] + "-rec") if k in by_con]:
                sx_ = c2.get("sx") or {}
                r["result"] += " / %s: 규칙으로 바꿈 %s, 바꾸지 않음 %s" % (
                    c2["id"], ", ".join("%s %d" % kv for kv in (sx_.get("done") or {}).items()) or "없음",
                    ", ".join("%s %d" % (k.strip(), v) for k, v in (sx_.get("left") or {}).items()) or "없음")
    write_text(ctx.p("out", "ask_plan.json"), json.dumps(
        {"_설명": "요청문(--ask)을 sLLM 이 의도별로 나눈 결과와, 도구가 그 의도로 코드에서 찾은 곳의 수다. "
                  "분석 요청과 응답의 원문은 logs/llm/ask_*.txt 에 있고, 각 요청의 analysis 에도 답 원문(raw)이 있다. "
                  "의도별 건수는 out/ask_trace.md 에 있다.", "asks": plan}, ensure_ascii=False, indent=2))
    ctx.store.set_meta("ask_plan", plan)
    _safe_lines(ctx, "요청문 처리 추적 파일", _write_ask_trace, ctx, False)
    LOG5.info("요청문 분석 결과: %s (읽기 쉬운 꼴: %s)" % (ctx.p("out", "ask_plan.json"), ctx.p("out", "ask_trace.md")))


# ---- 환경 호환성 항목의 처리 깊이(--compat-llm 1|2|3) --------------------------------------------------------
# 단계가 올라갈수록 처리가 깊어진다. 위 단계는 아래 단계의 일을 모두 한다.
#   1(기본): 기계적 변경만. 규칙의 수정(T1, T2)과 설정 처리(T0). 규칙이 고치지 못한 것은 수동 검토로 둔다.
#   2      : 1 + 선언을 읽어 판정하는 기계적 변환. 지역 char 배열에 쓰는 strcpy/strcat/sprintf 를 보안 CRT 함수로 바꾼다
#            (규칙 R-T2-CRT-SECURE-LOCAL. sLLM 을 쓰지 않는다. 판정과 변환은 _det_scrt_local).
#   3      : 2 + 기계적 변경 뒤에 남은 것 가운데 규칙이 sLLM 대상으로 분류한 것(고치지 않으면 컴파일되지 않는 것)을 sLLM 에 보낸다.
# 어느 단계에서도 하지 않는 것: 조건에 맞지 않는 보안 CRT 줄(strncpy, 구조체 멤버 등)과 Winsock 함수의 변환. 동작이 같은 꼴이 없어
# 누가 바꿔도 결함이 된다(21_실코드시험_결함분석.md). 설정으로만 해결한다.
_COMPAT_HELP = ("--compat-llm 에는 단계 1, 2, 3 가운데 하나를 준다. 1: 기계적 변경만 한다(기본). "
                "2: 1 에 더해, 선언을 읽어 판정하는 기계적 변환(지역 배열에 쓰는 보안 CRT 호출)까지 한다. "
                "3: 2 에 더해, 기계적 변경 뒤에 남은 항목(고치지 않으면 컴파일되지 않는 것과, 남은 사용 중단 경고 줄)을 sLLM 의 판단에 맡긴다")


def compat_level_of(v, default=1):
    """--compat-llm 의 값을 단계(1, 2, 3)로 만든다. 주지 않았으면 default.
    참/거짓은 0.9.1 까지의 실행 기록과 시험 코드가 쓰던 값이다(참은 3, 거짓은 1로 본다)."""
    if v is None or v == "":
        return default
    if v is True:
        return 3
    if v is False:
        return 1
    s = str(v).strip()
    if s in ("1", "2", "3"):
        return int(s)
    raise UserInputError("%s (받은 값: %s)" % (_COMPAT_HELP, v))


def compat_level(ctx):
    return compat_level_of(ctx.opts.get("compat_llm"))


SOFT_SETTING = {"R-T3-CRT-SECURE-REST": "_CRT_SECURE_NO_WARNINGS", "R-T3-WINSOCK-REST": "_WINSOCK_DEPRECATED_NO_WARNINGS"}   # (0.11.4) 규칙의 줄의 경고를 끄는 설정


def _soft_issue(ctx, issue):
    """고치지 않아도 되는 대상인가(모델이 판단해 그대로 둘 수 있다). 요청문의 의도로 찾은 줄과,
    설정으로도 해결되는 규칙(soft: 3단계의 남은 사용 중단 경고 줄)이 그렇다."""
    if issue["source"] == "request":
        return any(a["id"] == issue["rule_id"] for a in ctx.request.get("asks") or [])
    return bool((ctx.rule_by_id.get(issue["rule_id"]) or {}).get("soft"))


def _mark_unchanged(ctx, issue_ids, note, failed=False):
    """sLLM 이 고치지 않았거나(failed=False) 고치려다 실패한(failed=True) 지점의 처리.
      요청문의 의도로 찾은 줄: 모델이 고칠 필요가 없다고 본 것은 '건너뜀', 고치려다 실패한 것은 수동 검토
      그 밖(규칙의 sLLM 대상, 배열 요청의 사용처): 수동 검토"""
    st = ctx.store
    for iid in issue_ids:
        row = st.q("SELECT source, rule_id, note FROM issues WHERE id=?", (iid,))
        if row and not failed and _soft_issue(ctx, row[0]):
            st.x("UPDATE issues SET status='skipped', note=? WHERE id=?", ("sLLM 이 고치지 않음(수정 불필요로 판단)", iid))
        else:
            old = (row[0]["note"] or "") if row else ""
            keep = (" (규칙이 남긴 사유: %s)" % old.split("): ", 1)[1]) if old.startswith("규칙이 확정하지 못해 sLLM 의 판단에 맡김") and "): " in old else ""
            st.x("UPDATE issues SET status='manual', note=? WHERE id=?", ((note + keep)[:600], iid))


def s5_impact(ctx):
    st = ctx.store
    if getattr(ctx, "retry", None):                         # (0.14.0) 재처리: 기준 실행의 분석을 다시 싣고, 고른 F5 요청만 다시 분석한다
        return _retry_s5(ctx)
    ctx._sx_res = None                                      # 구조 분석은 이 단계에 들어올 때마다 다시 한다
    st.x("DELETE FROM issues WHERE source='request'")
    st.x("DELETE FROM edits WHERE origin='request'")
    st.set_meta("sx_layout_checks", {})
    st.set_meta("sx_llm_fix", {})
    files = [r["path"] for r in st.q("SELECT path FROM files WHERE kind='source' AND status='대상' ORDER BY path")]
    ask_notes, plan = _analyze_asks(ctx, files)            # 요청문을 의도별로 나눈다. 배열 의도는 features 에, 조건은 common 에 들어간다
    contracts = []
    for ft in ctx.request.get("features", []):
        if ft["type"] in ("buffer_fields", "record_group"):
            contracts.append(_request_safe(ctx, ft, _sx_request, ctx, ft, files))
            continue
        if ft["type"] != "array_to_struct":
            LOG5.warn("요청 %s: 유형 %s 은(는) 이 판에서 처리하지 않습니다. 수동 검토 목록에 올립니다"
                      % (ft["id"], ft["type"]))
            st.x("INSERT INTO issues(path,start,end,line,source,rule_id,tier,llm,title,detail,review,status,note) "
                 "VALUES('',0,0,0,'request',?,'T3',0,?,?,0,'manual','이 판에서 지원하지 않는 요청 유형')",
                 (ft["id"], "요청사항 %s" % ft["type"], json.dumps(ft, ensure_ascii=False)[:300]))
            continue
        contracts.append(_request_safe(ctx, ft, _array_request, ctx, ft))
    _safe_lines(ctx, "구조 분석 결과 문서(struct_scan.md)", _sx_write_scan, ctx)     # 구조 분석을 했으면 문장별 표를 낸다
    contracts += ask_notes
    try:
        contracts += _user_asks(ctx, files)
    except Exception as e:                                 # (0.10.6) 요청문의 대상을 찾다 난 오류: 남은 요청문은 수동 검토로 올리고 계속한다
        LOG5.error("요청문의 대상을 찾다 오류가 났습니다(%s: %s). 처리하지 못한 요청문은 수동 검토 목록에 올립니다" % (type(e).__name__, e))
        LOG5.error("  " + " | ".join(x.strip() for x in traceback.format_exc().strip().split("\n")[-6:])[:900])
        for a in ctx.request.get("asks") or []:
            if "_sites" not in a:
                _ask_unresolved(ctx, a["id"], "요청을 처리하지 못함(도구의 오류)", a.get("text") or "", "대상을 찾다 오류가 남(%s)" % type(e).__name__)
    _safe_lines(ctx, "요청문 분석 결과(ask_plan.json)", _write_ask_plan, ctx, plan, contracts)
    st.set_meta("contracts", contracts)
    deps = {}
    for r in st.q("SELECT path, header FROM includes"):
        deps.setdefault(os.path.basename(norm_rel(r["header"])).lower(), []).append(r["path"])
    st.set_meta("dependents", {k: sorted(set(v)) for k, v in deps.items()})
    st.commit()
    LOG5.info("헤더 의존 관계: 헤더 %d종" % len(deps))


# ============================================================================
# [수정 레코드 공용 함수]  S6, S7, S8 이 같이 쓴다
# 좌표: 규칙/요청사항 수정은 스냅샷 본문 기준(base='snapshot'),
#       sLLM 수정은 규칙 수정을 반영한 본문 기준(base='post_rule')이다.
# ============================================================================
_LIVE = ("accepted", "applied", "verified", "static_ok")   # (0.14.3) static_ok: 정적 검사만 통과(컴파일 검사 미수행)


def live_edits(ctx, rel, base):
    return ctx.store.q("SELECT * FROM edits WHERE path=? AND base=? AND status IN (?,?,?,?) ORDER BY start, end, id",
                       (rel, base) + _LIVE)


def apply_edits(text, edits):
    """겹치지 않는 수정 레코드를 본문에 적용한다. 돌려주는 값: (새 본문, 적용 못 한 (id, 사유) 목록)"""
    out, last, bad = [], 0, []
    for e in edits:
        if e["start"] < last:
            bad.append((e["id"], "다른 수정과 범위가 겹침"))
            continue
        if text[e["start"]:e["end"]] != e["before"]:
            bad.append((e["id"], "적용 위치의 원문이 기록과 다름"))
            continue
        out.append(text[last:e["start"]])
        out.append(e["after"])
        last = e["end"]
    out.append(text[last:])
    return "".join(out), bad


def shift_pos(pos, edits):
    """스냅샷 본문의 위치를 규칙 수정 반영 후 본문의 위치로 옮긴다. 수정된 범위 안이면 None."""
    delta = 0
    for e in edits:
        if e["end"] <= pos:
            delta += len(e["after"]) - (e["end"] - e["start"])
        elif e["start"] < pos:
            return None
        else:
            break
    return pos + delta


def reject_edits(ctx, ids_reasons):
    """수정 레코드를 기각하고, 연결된 이슈를 수동 검토로 돌린다."""
    st = ctx.store
    ids_reasons = list(ids_reasons)
    who = sys._getframe(1).f_code.co_name
    for eid, reason in ids_reasons:                            # (0.14.2) C25: 누가 왜 뺐나
        LOG6.trace("C25", "뺌 수정=%s 부른곳=%s 사유=%s" % (eid, who, _tv(reason, 400)))
        _TRACE.add("reject", (who, reason or ""))
    try:
        _reject_edits_body(ctx, st, ids_reasons)
    finally:
        _retry_restore(ctx, [eid for eid, _r in ids_reasons])  # (0.14.2) 재처리: 기준 수정을 덮은 수정이 빠지면 기준 수정을 되살린다


def _reject_edits_body(ctx, st, ids_reasons):
    for eid, reason in ids_reasons:
        row = st.q("SELECT issue_ids, path, before FROM edits WHERE id=?", (eid,))
        st.x("UPDATE edits SET status='rejected', note=? WHERE id=?", (reason, eid))
        if row and row[0]["issue_ids"]:
            iids = [int(x) for x in row[0]["issue_ids"].split(",") if x.strip().isdigit()]
            if len(iids) > 1:                                  # (0.11.3) 작업의 이슈가 여럿이면 이 수정이 덮은 줄의 이슈만(찾지 못하면 모두)
                try:
                    lines = get_doc(ctx, row[0]["path"]).text.split("\n")
                    bef = " ".join((row[0]["before"] or "").split())
                    hit = [r["id"] for r in st.q("SELECT id, line FROM issues WHERE id IN (%s)" % ",".join(str(x) for x in iids))
                           if 0 < (r["line"] or 0) <= len(lines) and lines[r["line"] - 1].strip() and " ".join(lines[r["line"] - 1].split()) in bef]
                    iids = hit or iids
                except Exception:
                    pass
            for iid in iids:
                st.x("UPDATE issues SET status='manual', note=? WHERE id=?", ("수정 기각: " + reason, iid))


# ---------------------------------------------------------------------------
# 계약 요청(배열 -> 구조체)의 마무리. 선언과 사용처가 같이 바뀌어야 하므로 요청 단위로 본다(15_구분별... 7.2 의 E5, E7)
# ---------------------------------------------------------------------------
def _request_rollback(ctx, c, why):
    """요청 하나에서 나온 수정(규칙 적용분과 sLLM 수정분)을 전부 기각한다. 돌려주는 값: 기각한 수정 수"""
    st = ctx.store
    ids = {r["id"] for r in st.q("SELECT id FROM issues WHERE source='request' AND rule_id=?", (c["id"],))}
    rej = [(e["id"], why) for e in st.q("SELECT id FROM edits WHERE origin='request' AND ref=? AND status IN (?,?,?,?)", (c["id"],) + _LIVE)]
    for e in st.q("SELECT id, issue_ids FROM edits WHERE origin='llm' AND status IN (?,?,?,?)", _LIVE):
        if ids & {int(x) for x in str(e["issue_ids"] or "").split(",") if x.strip().isdigit()}:
            rej.append((e["id"], why))
    reject_edits(ctx, rej)
    st.x("UPDATE issues SET status='manual', note=? WHERE source='request' AND rule_id=? AND status IN ('open','pending','fixed')",
         ("요청을 되돌림: " + why, c["id"]))
    c["applied"] = False
    c["definition_after"] = ""
    c.setdefault("reasons", []).append(why)
    return len(rej)


def _requests_finalize(ctx):
    """병합(S7) 앞에서 부른다. sLLM 에 맡긴 사용처 가운데 못 고친 것이 있으면 요청의 on_unresolved 대로 처리한다.
    stop(기본): 그 요청의 수정을 전부 되돌린다(일부만 바뀐 결과는 컴파일되지 않는다).  keep: 남기고 '미완료'로 표시한다."""
    st = ctx.store
    cons = st.get_meta("contracts", []) or []
    touched = False
    for c in cons:
        if c.get("type") != "array_to_struct" or not c.get("applied"):
            continue
        if c.pop("held", None) is not None:
            touched = True
        left = st.one("SELECT COUNT(*) FROM issues WHERE source='request' AND rule_id=? AND tier='T3' AND llm=1 "
                      "AND status IN ('manual','pending')", (c["id"],)) or 0
        if not left:
            continue
        touched = True
        n_fail = st.one("SELECT COUNT(*) FROM issues WHERE source='request' AND rule_id=? AND tier='T3' AND llm=1 "
                        "AND status='manual'", (c["id"],)) or 0
        if not n_fail:
            # 실패한 곳은 없고 아직 보내지 못한 곳만 있다. 되돌리지 않는다. 일부만 바뀐 결과가 나가지 않게
            # 이 요청의 수정을 이번 결과에서만 빼 두고(held), 재처리(--retry)에서 이 주제를 고르면 다시 넣는다
            ids = {r["id"] for r in st.q("SELECT id FROM issues WHERE source='request' AND rule_id=?", (c["id"],))}
            st.x("UPDATE edits SET status='held' WHERE origin='request' AND ref=? AND status IN (?,?,?,?)", (c["id"],) + _LIVE)
            for e in st.q("SELECT id, issue_ids FROM edits WHERE origin='llm' AND status IN (?,?,?,?)", _LIVE):
                if ids & {int(x) for x in str(e["issue_ids"] or "").split(",") if x.strip().isdigit()}:
                    st.x("UPDATE edits SET status='held' WHERE id=?", (e["id"],))
            st.x("UPDATE issues SET status='pending', note='같은 요청의 다른 사용처가 sLLM 대기 중' "
                 "WHERE source='request' AND rule_id=? AND status IN ('open','fixed')", (c["id"],))
            c["held"] = left
            LOG7.warn("요청 %s: sLLM 에 보내지 못한 사용처 %d곳이 대기 중입니다. 일부만 바뀐 결과를 내지 않도록 "
                      "이 요청의 수정은 이번 결과에 넣지 않습니다(retry_list.md 에서 골라 --retry 로 다시 넣습니다)" % (c["id"], left))
            continue
        if c.get("on_unresolved", "stop") == "stop":
            n = _request_rollback(ctx, c, "sLLM 에 맡긴 사용처 %d곳을 고치지 못함(on_unresolved: stop)" % left)
            LOG7.warn("요청 %s: sLLM 에 맡긴 사용처 %d곳을 고치지 못해 이 요청의 수정 %d건을 모두 되돌립니다" % (c["id"], left, n))
        else:
            c["incomplete"] = left
            LOG7.warn("요청 %s: 못 고친 사용처 %d곳이 남았습니다. 이 상태로는 컴파일되지 않습니다(on_unresolved: keep)" % (c["id"], left))
    if touched:
        st.set_meta("contracts", cons)
        st.commit()


def _requests_check(ctx):
    """검증(S8) 끝에서 부른다. 적용한 계약 요청마다 두 가지를 본다(요구사항 E4).
      (1) 병합이나 검증에서 빠진 수정이 있는가  (2) 옛 접근 꼴(이름[..])이 예상보다 많이 남았는가
    어긋나면 자동으로 되돌리지 않는다. 보고서 첫머리와 수동 검토 목록에 경고를 남긴다."""
    st = ctx.store
    cons = st.get_meta("contracts", []) or []
    touched = False
    for c in cons:
        if c.get("type") != "array_to_struct" or not c.get("applied") or c.get("held"):
            continue                              # 대기 중이라 결과에서 빼 둔 요청은 확인할 것이 없다
        problems = []
        dropped = st.one("SELECT COUNT(*) FROM edits WHERE origin='request' AND ref=? AND status='rejected'", (c["id"],)) or 0
        if dropped:
            problems.append("이 요청의 수정 %d건이 병합이나 검증에서 빠짐" % dropped)
        over = []
        for rel, e in sorted((c.get("subs") or {}).items()):
            row = st.q("SELECT status FROM files WHERE path=?", (rel,))
            if not row or row[0]["status"] in ("범위제외", "제외"):
                continue
            _d, text, _bad = build_merged(ctx, rel)
            actual = _count_sub(mask_code(text)[0], c["target"], c.get("shape", "1d"))
            not_fixed = 0
            for iid in e.get("issues") or []:
                if (st.one("SELECT status FROM issues WHERE id=?", (iid,)) or "") != "fixed":
                    not_fixed += 1
            expected = e.get("other", 0) + not_fixed
            if actual > expected:
                over.append("%s(남은 것 %d, 예상 %d)" % (rel, actual, expected))
        if over:
            problems.append("옛 접근 꼴이 예상보다 많이 남음: " + ", ".join(over[:8]))
        st.x("INSERT INTO verifications(path,level,result,detail) VALUES(?,?,?,?)",
             ("(요청 %s)" % c["id"], "E4", "불합격" if problems else "통과", "; ".join(problems) or "남은 옛 접근 꼴이 예상과 같음"))
        if problems:
            touched = True
            c["broken"] = "; ".join(problems)
            LOG8.error("요청 %s 의 결과가 어긋납니다: %s. 결과물이 컴파일되지 않을 수 있습니다" % (c["id"], c["broken"]))
            st.x("INSERT INTO issues(path,start,end,line,source,rule_id,tier,llm,title,detail,review,status,note) "
                 "VALUES('',0,0,0,'request',?,'T3',0,?,?,0,'manual',?)",
                 (c["id"], "요청사항: 배열 %s 의 변환 결과가 어긋남" % c["target"], c["broken"][:300], "사용처 목록과 diff 를 보고 사람이 맞춘다"))
        else:
            LOG8.info("요청 %s: 잔여 재탐지 통과(옛 접근 꼴이 예상과 같음)" % c["id"])
    if touched:
        st.set_meta("contracts", cons)
    st.commit()


# ============================================================================
# [S6 sLLM수정]  T3 이슈를 조각으로 잘라 sLLM 에 보내고 수정 블록을 검사한다
# 목적: 규칙으로 못 고친 이슈만 sLLM 에 맡긴다. 함수 전체가 아니라 "수정 지점 주변"만
#       보내므로 24k 한도와 함수 크기가 무관해진다. 큰 초기화 목록은 자리표시자로 바꾼다.
# 응답: 수정 블록(SEARCH/REPLACE) / NO_CHANGE / NEED_CONTEXT: 심볼
# 수용 검사: 형식, 원문 유일 일치, 대상 줄 근처, 자리표시자 미포함, 인코딩, 괄호 짝
# 산출: tasks, llm_calls, edits(origin='llm', base='post_rule'), logs/llm/
# 분할 순차: 한 번에 보낼 수 없는 구간(입력 한도 초과, 또는 예상 응답이 출력 상한 초과)은 문장 경계에서
#       나눠 앞 조각부터 차례로 보낸다. 뒤 조각에는 앞 조각에서 바꾼 내용을 붙인다. 한 조각이라도
#       실패하면 그 구간의 수정을 모두 취소한다(plan_chunks, _group_ledger, s6_llm 의 cancelled).
#       실제 sLLM 으로는 확인하지 못했다. 이 경로로 만든 수정은 모두 검토 대상이다.
# 토큰 한도 대응: (1) 보내기 직전에 크기를 다시 확인한다(보정값이 바뀌었거나 정의 보강으로 늘었을 수 있다)
#       (2) 서버가 한도 초과로 거절하면 서버가 알려 준 한도와 토큰 수를 반영한다 (3) 응답이 출력 상한에서
#       잘리면 수정 지점을 나눈다. 세 경우 모두 같은 요청을 다시 보내지 않고 더 작게 다시 계획한다(_replan).
#       작업 하나에 다시 계획은 2회까지. 그래도 안 되면 수동 검토로 보낸다.
# 이 구획의 함수(읽는 순서)
#   조각 만들기   build_view, _make_task, plan_tasks
#   분할          plan_chunks, _function_head, _group_ledger, _register_tasks
#   호출과 판정   s6_llm(차례 정하기, 병렬 호출, 결과 처리), _replan, _handle_response, check_block
# 수정: 프롬프트 문구는 SYSTEM_PROMPT/USER_TEMPLATE 또는 config/prompts/*.txt 에서 바꾼다.
# ============================================================================
LOG6 = Log("S6.sLLM수정")
ELIDE_MARK = "/*@@ELIDED"
_SR_RE = re.compile(r"<{5,}[ \t]*SEARCH[ \t]*\r?\n(.*?)\r?\n={5,}[ \t]*\r?\n(.*?)(?:\r?\n)?>{5,}[ \t]*REPLACE", re.S)
_NEED_RE = re.compile(r"NEED_CONTEXT\s*:\s*([A-Za-z_~][\w:~]*)")
_HOLD_RE = re.compile(r"(?m)^[ \t]*HOLD[ \t]*:[ \t]*(.+?)[ \t]*$")     # (0.14.4) 근거가 없어 바꿔도 동작이 같은지 확인할 수 없음
_ALLOW_MARGIN_LINES = 10

SYSTEM_PROMPT = """당신은 C++ 레거시 코드를 새 컴파일러 환경에 맞게 최소한으로 고치는 도구다.
규칙:
1. [수정 지침]에 해당하는 부분만 고친다. 그 밖의 코드, 주석, 공백, 이름은 바꾸지 않는다.
2. 출력은 아래 세 가지 중 하나만 쓴다. 설명 문장은 쓰지 않는다.
(가) 수정이 필요하면 수정 블록을 하나 이상 쓴다.
<<<<<<< SEARCH
[코드 조각]에서 그대로 복사한 줄(조각 안에서 한 번만 나오는 범위)
=======
바꾼 내용
>>>>>>> REPLACE
(나) 수정이 필요 없으면 NO_CHANGE 한 줄만 쓴다.
(다) 판단에 필요한 정의가 없으면 NEED_CONTEXT: 심볼이름 한 줄만 쓴다.
(라) 고쳐야 하지만 바꿔도 동작이 같다는 근거(입력의 최대 길이, 값의 범위 등)가 없으면 HOLD: 사유 한 줄을 쓴다.
    고친 블록과 함께 쓰면 블록이 없는 대상 줄은 보류로 남는다. NO_CHANGE 는 고칠 필요가 없을 때만 쓴다.
3. SEARCH 에는 [코드 조각]의 줄을 한 글자도 바꾸지 않고 복사한다.
4. /*@@ELIDED 로 시작하는 표식이 있는 줄은 SEARCH 와 REPLACE 에 넣지 않는다."""

USER_TEMPLATE = """[환경]
{env}

[수정 지침]
{guidance}

[수정 대상 줄] (코드 조각 안의 줄 번호와 내용)
{targets}
{context}{extra}{feedback}
[코드 조각] 파일 {path}, 원본 {start_line}~{end_line}줄
-----BEGIN CODE-----
{code}
-----END CODE-----"""


def _load_prompt(name, default):
    p = os.path.join(app_dir(), "config", "prompts", name)
    if os.path.isfile(p):
        with open(p, "r", encoding="utf-8-sig") as f:
            LOG6.info("프롬프트 파일 사용: %s" % p)
            return f.read()
    return default


def build_view(text, a, b, big_spans):
    """text[a:b] 에서 큰 초기화 목록을 자리표시자로 바꾼 '보기'를 만든다.
    돌려주는 값: (보기 본문, [(보기 시작, 본문 시작, 길이)] 원문 그대로인 구간 목록)"""
    parts, segs, vpos, cur, k = [], [], 0, a, 0
    for s, e in sorted(big_spans):
        if e <= a or s >= b:
            continue
        s2, e2 = max(s, a), min(e, b)
        if s2 > cur:
            seg = text[cur:s2]
            segs.append((vpos, cur, len(seg)))
            parts.append(seg)
            vpos += len(seg)
        k += 1
        ph = "{ %s#%d: 초기값 %d자 생략@@*/ }" % (ELIDE_MARK, k, e - s)
        parts.append(ph)
        vpos += len(ph)
        cur = max(cur, e2)
    if cur < b:
        seg = text[cur:b]
        segs.append((vpos, cur, len(seg)))
        parts.append(seg)
    return "".join(parts), segs


def view_to_text(segs, vs, ve):
    for v0, t0, n in segs:
        if v0 <= vs and ve <= v0 + n:
            return t0 + (vs - v0), t0 + (ve - v0)
    return None


def _fuzzy_find(view, search):
    """줄 끝 공백 차이만 무시하고 찾는다. 유일하게 일치할 때만 (시작, 끝)."""
    vlines = view.split("\n")
    slines = [l.rstrip() for l in search.split("\n")]
    while slines and not slines[-1]:
        slines.pop()
    while slines and not slines[0]:
        slines.pop(0)
    if not slines:
        return None
    vr = [l.rstrip() for l in vlines]
    n = len(slines)
    hits = [i for i in range(len(vr) - n + 1) if vr[i:i + n] == slines]
    if len(hits) != 1:
        return None
    i = hits[0]
    start = sum(len(l) + 1 for l in vlines[:i])
    end = start + sum(len(l) + 1 for l in vlines[i:i + n]) - 1
    return start, end


def _line_starts(text):
    return [0] + [m.end() for m in re.finditer("\n", text)]


def _trim_same_lines(ts, te, before, after):
    """(0.14.0) 수정(before -> after)의 앞뒤에서 같은 줄을 떼어 낸다. 결과 글은 같고, 덮는 범위만 줄어든다"""
    a, b = before.splitlines(True), after.splitlines(True)
    i = 0
    while i < min(len(a), len(b)) - 1 and a[i] == b[i]:
        i += 1
    j = 0
    while j < min(len(a), len(b)) - i - 1 and a[len(a) - 1 - j] == b[len(b) - 1 - j]:
        j += 1
    head = "".join(a[:i])
    tail = "".join(a[len(a) - j:]) if j else ""
    nb, na = "".join(a[i:len(a) - j]), "".join(b[i:len(b) - j])
    return ts + len(head), te - len(tail), nb, na


def check_block(task, search, replace):
    """수정 블록 하나의 수용 검사. 돌려주는 값: (수정 dict 또는 None, 기각 사유 또는 '')"""
    view, text1 = task["view"], task["text1"]
    search, replace = search.replace("\r\n", "\n"), replace.replace("\r\n", "\n")
    if ELIDE_MARK in search or ELIDE_MARK in replace:
        return None, "생략 표식이 있는 줄을 건드림"
    if not search.strip():
        return None, "SEARCH 가 비어 있음"
    n = view.count(search)
    if n == 1:
        vs = view.find(search)
        ve = vs + len(search)
    elif n > 1:
        return None, "SEARCH 가 코드 조각에서 %d번 일치함(한 번만 일치해야 함)" % n
    else:
        span = _fuzzy_find(view, search)
        if not span:
            return None, "SEARCH 가 코드 조각의 원문과 일치하지 않음"
        vs, ve = span
    span = view_to_text(task["segs"], vs, ve)
    if not span:
        return None, "생략 구간에 걸친 수정"
    ts, te = span
    before = text1[ts:te]
    if before == replace:
        return None, ""                                   # 바뀐 것이 없는 블록은 조용히 버린다
    l1 = bisect.bisect_right(task["ls1"], ts)
    l2 = bisect.bisect_right(task["ls1"], max(ts, te - 1))
    if l2 < task["t_first"] - _ALLOW_MARGIN_LINES or l1 > task["t_last"] + _ALLOW_MARGIN_LINES:
        return None, "수정 대상 줄에서 벗어난 곳을 고침"
    try:
        replace.encode(task["codec"])
    except UnicodeEncodeError:
        return None, "원본 파일의 인코딩으로 표현할 수 없는 문자가 있음"
    if balance_of(mask_preprocessor(mask_code(replace)[0])) != balance_of(mask_preprocessor(mask_code(before)[0])):
        return None, "괄호 짝이 원문과 달라짐"
    if task.get("retry_b"):                                    # (0.14.0) 재처리 차례 B: 앞뒤의 같은 줄을 떼어 앞 차례의 수정과 겹치지 않게 한다
        ts, te, before, replace = _trim_same_lines(ts, te, before, replace)
    repl = []
    if task.get("view_edits"):                                 # (0.14.1) 기준 실행이 이미 고친 줄은 건드리지 않는다(고친 것을 지키고, 위치를 되돌릴 수 있게)
        tl = _task_target_spans(task)                          # (0.14.2) 다만 [수정 대상 줄]에 든 고친 줄은 다시 고칠 수 있다(한 줄에 두 요청)
        spans = list(zip(_view_spans(task["view_edits"]), task["view_edits"]))
        moved = True
        while moved:
            moved = False
            for (vs, ve), b in spans:
                if not ((ts < ve and te > vs) or (ts == te and vs < ts < ve) or (vs == ve and ts < vs < te)):
                    continue
                if not any((vs < b2 and ve > a2) or (vs == ve and a2 <= vs <= b2) for a2, b2 in tl):
                    ln = bisect.bisect_right(task["ls1"], vs)
                    return None, "처음 실행에서 이미 고친 줄(%d줄 근처)을 건드림. [수정 대상 줄]만 고치고 이미 고친 줄은 그대로 둔다" % ln
                if ts > vs or te < ve:                         # 고친 범위를 다 덮게 넓힌다(글은 같다). 합친 수정이 그 기준 수정을 대신한다
                    nts, nte = min(ts, vs), max(te, ve)
                    replace = text1[nts:ts] + replace + text1[te:nte]
                    ts, te = nts, nte
                    before = text1[ts:te]
                    moved = True
                if b["id"] not in repl:
                    repl.append(b["id"])
    return {"start": ts, "end": te, "before": before, "after": replace, "replaces": repl}, ""


def _symbol_hits(ctx, short):
    """이름의 정의(#define, typedef, struct·class·union·enum)가 있는 (파일, 위치) 목록. 파일마다 처음 것 하나다. 이름별로 한 번만 찾는다.
    (0.14.4) 정규식이라 대소문자와 '_' 를 정확히 가린다. 앞선 선언(struct X;)은 정의가 아니므로 본문이 있는 것을 먼저 본다"""
    c = getattr(ctx, "_sym_hits", None)
    if c is None:
        c = ctx._sym_hits = {}
    if short not in c:
        rx = re.compile(r"^[ \t]*(?:#[ \t]*define[ \t]+%s\b.*|(?:typedef\b[^;]*\b%s[ \t]*;)|(?:struct|class|union|enum)[ \t]+%s\b[^;]*)"
                        % ((re.escape(short),) * 3), re.M)
        out = []
        for r in ctx.store.q("SELECT path FROM files WHERE kind='source' AND status IN ('대상','읽기전용','범위제외') ORDER BY path"):
            code = get_doc(ctx, r["path"]).code
            ms = list(rx.finditer(code))
            body = [m for m in ms if not re.match(r"\s*(?:struct|class|union|enum)\s+\w+\s*;", code[m.start():m.end() + 1])]
            if body or ms:
                out.append((r["path"], (body or ms)[0].start()))
        c[short] = out
    return c[short]


def find_symbol_snippet(ctx, name, rel=None):
    """NEED_CONTEXT 로 요청된 심볼의 정의를 찾아 앞부분을 돌려준다(없으면 빈 문자열).
    (0.10.8) 같은 이름의 정의가 여러 파일에 있으면 묻는 파일(rel)에서 보이는 것을 고른다(_pick_by_file). rel 이 없으면 처음 것이다."""
    st = ctx.store
    short = name.split("::")[-1]
    esc = short.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")    # (0.14.4) LIKE 의 '_'·'%' 를 글자 그대로
    rows = st.q("SELECT path, sig_start, end, name FROM functions WHERE name=? OR name LIKE ? ESCAPE '\\' LIMIT 50", (name, "%::" + esc))
    want = name if "::" in name else None                    # LIKE 는 대소문자를 가리지 않는다: 정확히 같은 이름만 남긴다
    rows = [r for r in rows if r["name"] == name or (r["name"].endswith("::" + short) and (want is None or r["name"].endswith(want)))]
    hits = _symbol_hits(ctx, short) if "::" not in name else []
    if rows and not hits:                                      # 타입·매크로 정의가 있으면 그것을 먼저 준다(함수 검색이 앞서 엉뚱한 것을 주지 않게)
        row = rows[0]
        if rel and len(rows) > 1:
            row = rows[_pick_by_file(ctx, rel, [r["path"] for r in rows])[0][0]]
        d = get_doc(ctx, row["path"])
        return "// %s (함수 %s)\n%s" % (row["path"], row["name"], d.text[row["sig_start"]:min(row["end"], row["sig_start"] + 1500)])
    if not hits:
        return ""
    (p, pos), note = hits[0], ""
    if len(hits) > 1:
        idx, basis = _pick_by_file(ctx, rel, [h[0] for h in hits]) if rel else (list(range(len(hits))), "")
        p, pos = hits[idx[0]]
        note = " (같은 이름의 정의 %d곳 가운데 %s)" % (len(hits), basis or "처음 것. 이 파일에서 보이는 것인지 확인하지 못함")
    return "// %s%s\n%s" % (p, note, get_doc(ctx, p).text[pos:pos + 1200])


def _need_decl_snippet(ctx, t, name):
    """(0.14.4) 모델이 요청한 이름이 변수면 묻는 자리에서 보이는 선언을 준다(지역·인자·멤버·전역). 포인터면 가리키는 버퍼의 크기는
    이 선언으로 알 수 없다고 적는다. 변수가 아니거나 찾지 못하면 ""(타입·함수 정의는 find_symbol_snippet 이 찾는다)"""
    if not re.match(r"^[A-Za-z_]\w*$", name or ""):
        return ""
    plan = t.get("plan") or {}
    aux = plan.get("aux")
    if not aux:
        return ""
    try:
        pos = t["ls1"][t["t_first"] - 1]
        r = lookup_decl(ctx, t["path"], aux["struct1"], pos, name, plan.get("big") or ())
    except Exception:
        return ""
    if not r or r.get("kind") in (None, "outside", "candidates") or not r.get("text"):
        return ""
    kind_ko = {"local": "지역 변수", "param": "함수 인자", "member": "멤버", "global": "전역"}.get(r["kind"], r["kind"])
    out = "// %s 의 선언(%s, %s)\n%s" % (name, kind_ko, t["path"], " ".join(str(r["text"]).split())[:400])
    if r.get("is_pointer") or r["kind"] == "param":
        out += "\n// %s 는 포인터(또는 함수 인자)다. 가리키는 버퍼의 크기(할당한 용량)는 이 선언으로 알 수 없다" % name
    return out


def _mark_manual(ctx, issue_ids, note):
    for iid in issue_ids:
        ctx.store.x("UPDATE issues SET status='manual', note=? WHERE id=?", (note, iid))


# ---- 0.10.3: 규칙이 정하지 못한 자리를 sLLM 에 맡길 때의 지침과 검사, 보고서의 보장 문구
_SX_LLM_TITLE = "요청사항: 전문 버퍼의 위치 접근을 기존 구조체의 필드 접근으로(sLLM 의 판단)"


def _sx_anon_text(e):
    """이름 없는 구조체를 가리키는 글: 파일:줄(필드 몇 개). 이름이 없으므로 정의의 위치로 적는다."""
    leafs = [x["path"] for x in e.get("nodes") or [] if x.get("leaf")]
    return "%s:%d(필드 %s%s)" % (e["rel"], e["line"], ", ".join(leafs[:4]), " 외" if len(leafs) > 4 else "")


def _sx_anon_log(sx, where, e, why):
    """이름이 없어 뺀 구조체를 실행 로그에 한 번만 적는다(같은 자리, 같은 구조체, 같은 까닭은 다시 적지 않는다)."""
    seen = sx.setdefault("_anon_logged", set())
    key = (where, e["rel"], e["line"], why)
    if key in seen:
        return
    seen.add(key)
    LOG5.info("%s: 이름 없는 구조체 %s 를 %s에서 뺐습니다. 이름으로 가리킬 수 없기 때문입니다(typedef 나 태그로 이름을 붙이면 대상이 됩니다)"
              % (where, _sx_anon_text(e), why))


def _sx_llm_cands(ctx, ft, text, sx, anon=None):
    """sLLM 에 필드 표를 줄 구조체 후보(많아야 4개). 요청이 지정한 구조체, text(함수 본문이나 조각)에 이름이 나온 구조체,
    text 에 나온 필드 이름을 둘 이상 가진 구조체 순서다. 배치를 확정한 구조체만 준다(위치를 말할 수 있어야 하므로).
    anon(목록)을 주면 이름이 없어서 뺀 구조체(이름만 있었으면 후보였던 것)를 거기에 넣는다."""
    names = set(re.findall(r"[A-Za-z_]\w*", text or ""))
    forced = ft.get("struct")
    forced = set(str(v) for v in forced.values()) if isinstance(forced, dict) else ({str(forced)} if forced else set())
    alias = {sx["ptrs"][a] for a in names if a in (sx.get("ptrs") or {})}
    out = []
    for e in sx["list"]:
        if not e.get("ok"):
            continue
        if not e.get("names"):                               # 이름 없는 구조체(struct { ... } 변수;)는 물음에서 이름으로 가리킬 수 없다
            if (e.get("outer") or {}).get("ok"):
                continue                                       # (0.10.8) 바깥 구조체의 필드로 이미 들어 있다
            if anon is not None and len({x["path"].split(".")[-1] for x in e["nodes"] if x.get("leaf")} & names) >= 2:
                anon.append(e)                               # 이름만 있었으면 후보였다: 부르는 쪽이 로그와 결과 문서에 적는다
            continue
        en = set(e["names"])
        common = len({x["path"].split(".")[-1] for x in e["nodes"] if x.get("leaf")} & names)
        score = (1000 if forced & en else 0) + (100 if (names | alias) & en else 0) + common
        if score >= 100 or common >= 2:
            out.append((score, e))
    out.sort(key=lambda x: (-x[0], x[1]["names"][-1]))
    return [e for _s, e in out[:4]]


_SX_LLM_FIX_TITLE = "요청사항: 전문 버퍼의 위치 접근을 offsetof 로(대응 확인, 규칙이 식의 꼴을 고쳐 쓰지 못해 sLLM 에 맡김)"


def _sx_fix_guidance(ctx, ft, rid, near_text, rel):
    """(0.11.0) 대응을 확인했지만 규칙이 식의 꼴 때문에 바꾸지 못한 접근을 sLLM 에 맡길 때의 지침. 줄마다 바꿀 식을 정해 준다."""
    ents = [x for x in ((ctx.store.get_meta("sx_llm_fix", {}) or {}).get(rel) or []) if x.get("kind") == "fix" and x.get("rid") == rid]
    near = [x for x in ents if x["text"] and x["text"] in (near_text or "")] or ents
    rows = []
    for x in near[:12]:
        pos = "offsetof(%s, %s)%s" % (x["tname"], x["path"], (" + %d" % x["idx"]) if x.get("idx") else "")
        ln = (", 길이 %d 를 쓰는 숫자는 sizeof(((%s*)0)->%s)" % (x["size"], x["tname"], x["path"])) if x.get("size") else ""
        rows.append("`%s` : 버퍼 %s 의 위치 %d, 길이 %s = %s.%s. 위치를 나타내는 식 -> %s%s"
                    % (x["text"][:120], x["buf"], x["off"], x["len"] if x["len"] is not None else "?", x["names"], x["path"], pos, ln))
    return ("이 조각의 [수정 대상 줄]은 전문 버퍼의 위치 접근이다. 도구가 위치와 길이를 확인했고 아래 필드와 같다. 규칙이 식의 꼴 때문에 바꾸지 못해 맡긴다. "
            "줄마다 위치를 나타내는 식(버퍼 이름 뒤의 + 식, 또는 [ ] 안의 식)만 아래에 적힌 식으로 바꾼다. 길이 인자가 그 필드 크기와 같은 숫자면 적힌 sizeof 식으로 바꾼다. "
            "대응: %s. 지킬 것: 위 줄 말고는 바꾸지 않는다. 버퍼의 선언, 전문 길이, 송수신 호출, 커서 변수의 계산, 그 밖의 문장은 그대로 둔다. "
            "새 변수, 포인터, 캐스팅, 매크로를 넣지 않는다. 이렇게 바꿀 수 없으면 NO_CHANGE 를 쓴다." % (" / ".join(rows) or "(대응 없음)"))


def _sx_rows_at(ctx, rel, text, line, buf):
    """본문 text 에서 line 을 품은 함수를 구조 분석으로 읽어 버퍼 buf 의 접근 목록을 돌려준다. 못 읽으면 None"""
    d = make_doc(rel, encode_work(get_doc(ctx, rel), text))
    if not d.ok:
        return None
    blocks = d.get_blocks()
    if not (0 < line <= len(d.line_starts)):
        return None
    pos = d.line_starts[line - 1]
    fi = block_at(blocks, pos, kinds=("func",))
    if fi < 0:
        return None
    fn = _SxFn(ctx, d, blocks[fi], _sx_view(ctx, _sx_structs(ctx), rel))
    fn.run(blocks)
    return [r for r in fn.rows if r["buf"] == buf]


def _sx_llm_check(ctx, t, edits):
    """(0.11.0) 전문 버퍼의 접근을 sLLM 에 맡긴 작업의 답을 받기 전에 본다. 돌려주는 값: (기각 사유 목록, {수정의 순번: 메모 목록})
      줄 제한: 이 버퍼의 대상 줄을 건드린 수정 블록은 대상 줄 안에서만 바꾼다
      접근표 대조: 바꾸기 전과 뒤의 본문을 같은 분석기로 읽어, 이 버퍼의 접근 수가 같고, 위치와 길이를 확정했던 접근(맡긴 줄 포함)이 그대로인지 본다
      맡긴 줄(대응 확인)은 정해 준 offsetof 식을 썼는지 본다. 쓴 offsetof·필드 크기는 검증 단계의 배치 검사 목록에 넣는다"""
    st, rel = ctx.store, t["path"]
    ids = list(t["issue_ids"])
    if not ids:
        return [], {}
    rows = st.q("SELECT id, title FROM issues WHERE id IN (%s)" % ",".join(str(int(x)) for x in ids))
    mine = {r["id"] for r in rows if r["title"] in (_SX_LLM_FIX_TITLE, _SX_LLM_TITLE)}
    if not mine:
        return [], {}
    ents = {x["iid"]: x for x in ((st.get_meta("sx_llm_fix", {}) or {}).get(rel) or []) if x["iid"] in mine}
    lines = {}
    for line, i in t["plan"]["members"]:
        if i["id"] in ents:
            lines[line] = ents[i["id"]]
    if not lines:
        return [], {}
    ls = t["ls1"]
    reasons, memos, touched = [], {}, []
    for k, e in enumerate(edits):
        la, lb = bisect.bisect_right(ls, e["start"]), bisect.bisect_right(ls, max(e["start"], e["end"] - 1))
        hit = [ln for ln in range(la, lb + 1) if ln in lines]
        if not hit:
            continue
        outside = [ln for ln in range(la, lb + 1) if ln not in lines]
        if outside:
            reasons.append("맡긴 줄 밖(%d줄)까지 바꿨다. 맡긴 줄(%s)의 위치·길이 식만 바꾼다" % (outside[0], ", ".join(str(x) for x in hit)))
        touched.append((k, hit))
    if reasons or not touched:
        return reasons, memos
    text1 = t["text1"]
    out, last = [], 0
    for e in sorted(edits, key=lambda x: x["start"]):
        out.append(text1[last:e["start"]])
        out.append(e["after"])
        last = e["end"]
    out.append(text1[last:])
    text2 = "".join(out)
    done = set()
    sx = _sx_view(ctx, _sx_structs(ctx), rel)                  # 그 파일에서 보이는 정의(같은 이름의 구조체가 다른 헤더에 있어도 섞이지 않는다)
    lc = st.get_meta("sx_layout_checks", {}) or {}
    for k, hit in touched:
        for ln in hit:
            x = lines[ln]
            key = (x["buf"], x["func"])
            if key in done:
                continue
            done.add(key)
            before = _sx_rows_at(ctx, rel, text1, ln, x["buf"])
            ln2 = bisect.bisect_right(_line_starts(text2), edits[k]["start"])
            after = _sx_rows_at(ctx, rel, text2, ln2, x["buf"])
            if before is None or after is None:
                reasons.append("바꾼 결과를 다시 읽지 못했다(%d줄)" % ln)
                continue
            if len(before) != len(after):
                reasons.append("버퍼 %s 의 접근 수가 달라졌다(%d -> %d). 맡긴 줄의 식만 바꾼다" % (x["buf"], len(before), len(after)))
                continue
            for r0, r1 in zip(before, after):
                firm = r0["off"] is not None and not r0["off"][0] and r0["len"] is not None
                if firm and (r0["dir"], r0["off"], r0["len"], r0["call"]) != (r1["dir"], r1["off"], r1["len"], r1["call"]):
                    reasons.append("%d줄의 위치·길이가 원래와 다르다(전: 위치 %s 길이 %s, 후: 위치 %s 길이 %s). 정해 준 필드의 식을 쓴다"
                                   % (r0["line"], r0["off"][1], r0["len"], r1["off"][1] if r1["off"] else "?", r1["len"]))
    for k, hit in touched:
        e = edits[k]
        fixes = [lines[ln] for ln in hit if lines[ln]["kind"] == "fix"]
        for x in fixes:
            want = re.compile(r"offsetof\s*\(\s*(?:struct\s+)?%s\s*,\s*%s\s*\)" % (re.escape(x["tname"].split()[-1]), re.escape(x["path"]).replace(r"\.", r"\s*\.\s*")))
            if not want.search(e["after"]):
                reasons.append("맡긴 줄을 정해 준 꼴(offsetof(%s, %s))로 고치지 않았다" % (x["tname"], x["path"]))
        if reasons:
            continue
        used = []
        for m in _SX_OFFSETOF_RX.finditer(e["after"]):
            used.append((m.group(1), "".join(m.group(2).split()), "off"))
        for m in _SX_FSIZE_RX.finditer(e["after"]):
            used.append((m.group(1), "".join(m.group(2).split()), "size"))
        for tn, path, what in used:
            ent = sx["by_name"].get(tn)
            node = next((n for n in (ent or {}).get("nodes", []) if n["path"] == path), None) if ent and ent.get("ok") else None
            if node is None:
                reasons.append("offsetof 에 쓴 %s.%s 를 구조 분석의 배치에서 찾지 못했다" % (tn, path))
                continue
            c = [tn if not rel.lower().endswith(".c") else (fixes[0]["tname"] if fixes else tn), path,
                 node["off"] if what == "off" else None, node["size"] if what == "size" else None, None, None]
            if c not in lc.setdefault(rel, []):
                lc[rel].append(c)
        if used:
            memos[k] = ["offsetof 치환(sLLM): " + ("대응 확인한 접근을 정해 준 식으로. 줄 제한·접근표 대조 통과" if fixes
                                                 else "원래 위치를 도구가 확정하지 못한 접근이라 바이트가 같은지는 사람이 확인해야 함")]
    if not reasons:
        st.set_meta("sx_layout_checks", lc)
    return reasons, memos


def _sx_llm_guidance(ctx, ft, near_text, rel=None):
    """전문 버퍼의 남은 자리(위치나 길이를 규칙이 확정하지 못한 접근)를 sLLM 에 맡길 때의 지침. 후보 구조체의 필드 표를 붙인다.
    (0.10.8) rel(조각이 든 파일)을 주면 그 파일에서 보이는 정의의 표를 붙인다(같은 이름의 정의가 다른 헤더에 있어도 섞이지 않는다)."""
    sx = _sx_view(ctx, _sx_structs(ctx), rel)
    try:
        cands = _sx_llm_cands(ctx, ft, near_text, sx)
    except Exception:
        cands = []
    if not cands:                                           # 조각에는 이름이 없다: 요청을 만들 때 함수에서 고른 후보를 쓴다
        picked = ((ft.get("_llm_by_file") or {}).get(rel) if rel else None) or ft.get("_llm_structs") or []
        cands = [sx["by_name"][n] for n in picked if n in sx["by_name"] and sx["by_name"][n].get("ok")][:4]
    tables = "; ".join("%s(크기 %d%s): %s" % (e["names"][-1], e["size"], (", 정의 %s" % e["rel"]) if e["names"][-1] in sx["dup"] else "", " ".join(
        "%s[%d..%d)" % (x["path"], x["off"], x["off"] + x["size"]) for x in e["nodes"] if x.get("leaf"))[:700]) for e in cands)
    how = ("이 조각에 그 구조체를 겹쳐 보는 포인터나 구조체 변수가 이미 있으면 그것의 필드를 쓴다. 없으면 ((구조체*)버퍼)->필드 꼴로 쓴다(버퍼가 const 면 const 구조체*)."
           if ft.get("cast") == "add" else
           "이 조각에 그 구조체를 겹쳐 보는 포인터나 구조체 변수가 이미 있으면 그것의 필드를 쓴다. 없으면 그 줄은 고치지 않는다(새 포인터나 캐스팅을 추가하지 않는다).")
    text = " ".join(str(ft.get("_text") or "").split())
    return ("%s이 조각의 [수정 대상 줄]은 전문 버퍼의 위치를 숫자나 커서로 직접 계산해 접근한다. 도구가 위치나 길이를 확정하지 못해 판단을 맡기는 줄이다. "
            "아래 기존 구조체의 필드와 위치·길이가 정확히 같은 접근만 그 필드의 접근으로 고친다. 구조체와 필드[시작..끝): %s. %s "
            "버퍼의 선언, 전문 길이, 송수신 호출, 커서를 올리는 문장은 그대로 둔다. 위치가 실행 중에 정해지거나 필드와 맞는지 확실하지 않으면 그 줄은 그대로 둔다. "
            "고칠 줄이 하나도 없으면 NO_CHANGE 를 쓴다."
            % (("요청: %s " % (text if text.endswith((".", "다", "요")) else text + ".")) if text else "", tables or "(후보 없음)", how))


def _sizeof_pointer_check(ctx, t, edits):
    """보안 CRT 함수(_s)의 크기 인자로 sizeof(이름)이나 _countof(이름)을 새로 썼는데 그 이름이 배열이 아니면 기각 사유를 돌려준다.
    포인터나 함수 인자의 sizeof 는 버퍼의 크기가 아니라 포인터의 크기다(문법은 맞고 값이 틀린 수정)."""
    aux = (t.get("plan") or {}).get("aux")
    if not aux:
        return []
    bad, big = [], (t["plan"].get("big") or ())
    for e in edits:
        if not re.search(r"\w_s\s*\(", e["after"]):
            continue
        for m in re.finditer(r"\b(?:sizeof|_countof)\s*\(\s*([A-Za-z_]\w*)\s*\)", e["after"]):
            name = m.group(1)
            if name in bad or re.search(r"\b(?:sizeof|_countof)\s*\(\s*%s\s*\)" % re.escape(name), e["before"]):
                continue
            try:
                r = lookup_decl(ctx, t["path"], aux["struct1"], e["start"], name, big)
            except Exception:
                r = None
            if r and r.get("certain", True) and r.get("kind") in ("local", "param", "member", "global") and \
                    (r.get("is_pointer") or (r["kind"] in ("local", "param") and not r.get("is_array"))):
                bad.append(name)
    if not bad:
        return []
    return ["크기 인자에 포인터의 sizeof 를 썼다: %s. 이 이름은 배열이 아니라 포인터(또는 함수 인자)여서 sizeof 가 버퍼의 크기가 아니다. "
            "버퍼의 크기를 알 수 없는 호출은 고치지 않는다(NO_CHANGE)" % ", ".join(bad[:4])]


# 3단계에서 sLLM 이 새로 써도 되는 보안 CRT 함수와 그 대상 인자의 번호. 이 표 밖의 함수는 동작이나 문장의 구조가 달라져 받지 않는다
# (strncpy_s: 끝의 0 과 채움 / fopen_s: 공유 불가 / localtime_s: 결과를 받는 방식 / 넓은 글자 함수: 크기의 단위)
_SCRT_LLM_OK = {"strcpy_s": 0, "strcat_s": 0, "sprintf_s": 0, "vsprintf_s": 0, "gets_s": 0, "_strlwr_s": 0, "_strupr_s": 0,
                "_itoa_s": 1, "_ltoa_s": 1, "_ultoa_s": 1, "_i64toa_s": 1, "_ui64toa_s": 1}


def _char_arr_bytes(ctx, rel, struct1, pos, name, big):
    """(0.14.4) 그 자리에서 보이는 name 이 크기를 아는 char 1차원 배열이면 그 바이트(지역·멤버·전역. 함수 인자와 포인터는 None)"""
    try:
        r = lookup_decl(ctx, rel, struct1, pos, name, big)
    except Exception:
        return None
    if not r or r.get("kind") not in ("local", "member", "global") or not r.get("is_array") or r.get("is_pointer") or r.get("certain") is False:
        return None
    dm = re.search(r"\b%s\s*((?:\[[^\]]*\])+)" % re.escape(name), r.get("text") or "")
    if not dm or dm.group(1).count("[") != 1 or not re.search(r"\b(?:char|CHAR|TCHAR)\b", (r.get("text") or "")[:dm.start()]):
        return None
    try:
        return _scrt_size(dm.group(1)[1:-1], get_doc(ctx, rel), ctx)
    except Exception:
        return None


def _scrt_judge(ctx, rel, aux, big, pos, fname, dest, rest, r=None):
    """(0.14.4) 보안 CRT 호출 하나(옛 호출이든 sLLM 이 바꾼 호출이든)를 바꿔도 동작이 같다고 증명되는가.
    [근거](물음)와 받는 쪽 검사(_scrt_llm_proof)가 이 함수 하나로 판정한다(지침과 검사가 어긋나지 않게).
    rest: 목적지 다음의 인자 글(크기 인자는 뺀 것). 돌려주는 값: (받지 않는 사유 또는 "", 근거 dict)"""
    H = "보류(안전성 미입증): "                                 # 증명하지 못한 것은 다시 물어도 증명되지 않는다: 받지 않고 보류
    s1, blocks = aux["struct1"], aux.get("blocks1") or []
    f = {"dest": dest, "fname": fname}
    if r is None:
        try:
            r = lookup_decl(ctx, rel, s1, pos, dest, big)
        except Exception as ex:
            return "보류(검사를 하지 못함): %s 의 선언을 찾다 실패(%s)" % (dest, ex), f
    kind = (r or {}).get("kind")
    f["kind"], f["decl"] = kind, " ".join(str((r or {}).get("text") or "").split())[:160]
    if not r or kind not in ("local", "global"):
        return H + "%s: 대상 %s 가 %s 다(지역 배열과 이 파일 안의 static 배열만 크기와 쓰임을 확인할 수 있다)" % (
            fname, dest, {"param": "함수 인자(호출한 쪽의 버퍼 크기를 모른다)", "member": "구조체·클래스의 멤버(고정 길이 필드일 수 있다)"}.get(kind, "확인하지 못한 이름")), f
    if r.get("is_pointer") or not r.get("is_array"):
        return H + "%s: 대상 %s 가 배열이 아니다(포인터면 가리키는 버퍼의 크기를 모른다)" % (fname, dest), f
    if kind == "global" and not re.match(r"^\s*(?:(?:const|volatile)\s+)*static\b", r.get("text") or ""):
        return H + "%s: 대상 %s 가 다른 파일에서도 쓸 수 있는 전역 배열이다(다른 파일의 바이트 단위 쓰임을 확인하지 못함)" % (fname, dest), f
    dm = re.search(r"\b%s\s*((?:\[[^\]]*\])+)" % re.escape(dest), r.get("text") or "")
    if not dm or dm.group(1).count("[") != 1 or not re.search(r"\b(?:char|CHAR|TCHAR)\b", (r.get("text") or "")[:dm.start()]):
        return H + "%s: 대상 %s 가 char 1차원 배열임을 확인하지 못했다" % (fname, dest), f
    d = get_doc(ctx, rel)
    size = _scrt_size(dm.group(1)[1:-1], d, ctx)
    f["size"] = size
    if not size or size <= 0:
        return H + "%s: 대상 %s 의 배열 크기(%s)를 숫자로 확인하지 못했다" % (fname, dest, dm.group(1)[1:-1].strip()[:30]), f
    lo, hi = 0, len(s1)
    if kind == "local":
        fi = block_at(blocks, pos, kinds=("func",))
        if fi >= 0:
            lo, hi = blocks[fi]["open"], blocks[fi]["close"]
    uses, lsx = [], _line_starts(s1)
    for um in re.finditer(r"\b%s\b" % re.escape(dest), s1[pos:hi]):   # 뒤의 쓰임(근거로 보여 준다)
        a = s1.rfind("\n", 0, pos + um.start()) + 1
        b = s1.find("\n", pos + um.start())
        line = bisect.bisect_right(lsx, a)
        txt = " ".join(d_text_slice(aux, a, b).split())
        if (line, txt) not in uses and pos + um.start() > s1.find("\n", pos):
            uses.append((line, txt))
        if len(uses) >= 4:
            break
    f["uses"] = uses
    for rm in _scrt_raw_re().finditer(s1, lo, hi):
        rc = _paren_close(s1, rm.end() - 1)
        if rc > 0 and re.search(r"\b%s\b" % re.escape(dest), s1[rm.end():rc]):
            f["raw"] = s1[rm.start():rm.end()].rstrip("( ")
            return H + "%s: 대상 %s 가 바이트 단위 함수에도 쓰인다(%s. 끝에 0 이 없는 고정 길이 자료일 수 있다)" % (fname, dest, f["raw"]), f
    mn, mx, why = _scrt_need(fname, rest, d.codec, lambda nm: _char_arr_bytes(ctx, rel, s1, pos, nm, big))
    f.update(mn=mn, mx=mx, why=why)
    base = fname[:-2] if fname.endswith("_s") else fname
    if base in ("strcpy",) and rest and not _c_literals(rest[0]):
        a0 = rest[0].strip()
        sz0 = _char_arr_bytes(ctx, rel, s1, pos, a0, big) if re.fullmatch(r"[A-Za-z_]\w*", a0) else None
        f["src"] = ("%s: 크기 %d 인 char 배열(최대 %d자)" % (a0, sz0, sz0 - 1)) if sz0 else ("%s: 길이를 모름(포인터, 함수 인자, 크기를 모르는 배열, 식)" % a0[:40])
    if mn is not None and mn + 1 > size:
        return "보류(원래 코드가 넘침 의심): %s: 쓸 내용의 최소 %d바이트와 NUL 도 배열 %s(%d바이트)에 들어가지 않는다" % (fname, mn, dest, size), f
    if mx is None:
        return H + "%s: %s" % (fname, why), f
    if mx + 1 > size:
        return H + "%s: 쓸 내용의 최대 %d바이트와 NUL 이 배열 %s(%d바이트)에 들어가지 않을 수 있다" % (fname, mx, dest, size), f
    return "", f


def d_text_slice(aux, a, b):
    """근거에 보일 원문(가리지 않은 본문). aux 에 원문이 없으면 가린 본문"""
    t1 = aux.get("text1") or aux["struct1"]
    return t1[a:b if b >= 0 else len(t1)]


def _scrt_evidence(ctx, rel, aux, big, text1, ls1, members, vline_of, holds=None):
    """(0.14.4) [근거: 보안 함수로 바꿀 수 있는지] 보안 CRT 대상 줄마다 목적지·원본·형식의 최대 길이·뒤의 쓰임과 도구의 판정.
    받는 쪽 검사(_scrt_judge)와 같은 계산이다. 판정이 '바꾸지 않음'인 호출은 모델이 바꿔도 받지 않는다.
    holds(dict)를 주면 줄의 호출이 모두 '바꾸지 않음'인 이슈의 보류 사유를 넣는다(모델이 NO_CHANGE 로 답해도 '수정 불필요'로 적지 않게)"""
    rx = _rx(next(r["pattern"] for r in RULES if r["id"] == "R-T0-CRT-SECURE"))
    s1, out = aux["struct1"], []
    for line, i in members:
        if i["rule_id"] != "R-T3-CRT-SECURE-REST":
            continue
        n0, why_line, ok_line = len(out), [], False
        a = ls1[line - 1]
        b = ls1[line] if line < len(ls1) else len(text1)
        for m in rx.finditer(s1, a, b):
            name = s1[m.start():m.end()].rstrip("( \t")
            cl = _paren_close(s1, m.end() - 1)
            if cl < 0:
                continue
            parts = _split_top(s1, m.end(), cl)
            name = name.strip()
            k = _SCRT_LLM_OK.get(name + "_s")                    # 목적지 인자의 자리(_itoa 계열은 둘째)
            call = " ".join(text1[m.start():cl + 1].split())[:120]
            vl = vline_of.get(line)
            if k is None:
                out.append("- %s%s: 고칠 대상이 아니다(NO_CHANGE). %s 는 보안 함수로 바꾸면 동작이나 문장의 구조가 달라진다(경고는 설정으로 꺼진다)"
                           % (("%d번째 줄 " % vl) if vl else "", call, name))
                ok_line = True                                   # 근거 부족이 아니라 고칠 대상이 아님: 보류로 적지 않는다
                continue
            if len(parts) < k + 1:
                continue
            dest = text1[parts[k][0]:parts[k][1]].strip()
            head = "- %s%s" % (("%d번째 줄 " % vl) if vl else "", call)
            if not re.fullmatch(r"[A-Za-z_]\w*", dest):
                out.append(head + ": 바꾸지 않는다(HOLD). 목적지가 이름 하나가 아니다(필드나 버퍼의 중간 위치)")
                why_line.append("보류(안전성 미입증): %s: 목적지 %s 가 이름 하나가 아니다(멤버 필드나 버퍼의 중간 위치. 크기와 끝의 0 을 확인하지 못함)" % (name, dest[:40]))
                continue
            try:
                why, f = _scrt_judge(ctx, rel, aux, big, m.start(), name, dest, [text1[x:y] for x, y in parts[k + 1:]])
            except Exception as ex:
                why, f = "보류(검사를 하지 못함): %s" % type(ex).__name__, {}
            facts = []
            if f.get("decl"):
                facts.append("목적지 %s = %s(%s%s)" % (dest, f["decl"][:90], {"local": "지역", "global": "전역", "param": "함수 인자",
                                                                               "member": "멤버"}.get(f.get("kind"), f.get("kind") or "?"),
                                                    (", %d바이트" % f["size"]) if f.get("size") else ""))
            if f.get("src"):
                facts.append("원본 " + f["src"])
            if f.get("mx") is not None:
                facts.append("쓸 내용 최대 %d바이트 + NUL" % f["mx"])
            elif f.get("why"):
                facts.append(f["why"])
            if f.get("uses"):
                facts.append("뒤의 쓰임: " + " / ".join("%s" % u[1][:70] for u in f["uses"][:3]))
            verdict = "바꿀 수 있다(크기 인자는 sizeof(%s))" % dest if not why else "바꾸지 않는다(HOLD). " + why.split(": ", 1)[-1]
            out.append("%s: %s. 근거: %s" % (head, verdict, "; ".join(facts) or "-"))
            if why:
                why_line.append(why if why.startswith("보류(") else "보류(안전성 미입증): " + why)
            else:
                ok_line = True
        if holds is not None and why_line and not ok_line and len(out) > n0:
            holds[i["id"]] = why_line[0]
    return out


def _scrt_llm_proof(ctx, t, aux, e, m, new, k, args, raw_args, dest, r):
    """(0.14.3) sLLM 이 쓴 보안 CRT 호출 하나가 동작이 같다고 증명되는가. 자동 규칙(_scrt_site)이 보는 조건을 같게 다시 본다.
      - 대상이 이 함수의 지역 배열이나 이 파일 안의 static 배열이다(함수 인자는 크기를 모른다, 멤버는 고정 길이 필드일 수 있다,
        static 이 아닌 전역은 다른 파일의 쓰임을 확인하지 못한다)
      - char 1차원 배열이고 크기를 숫자로 안다
      - 같은 버퍼가 바이트 단위 함수(memcpy, send 등)에 쓰이지 않는다(끝에 0 이 없는 고정 길이 자료일 수 있다)
      - 쓸 내용의 최대 길이 + NUL <= 배열 바이트(원본이 변수, strcat, %s·%f 처럼 증명하지 못하면 받지 않는다)
    돌려주는 값: 받지 않는 사유(증명되면 "")"""
    rest = [x for q, x in enumerate(raw_args or []) if q > k + 1]
    why, f = _scrt_judge(ctx, t["path"], aux, (t.get("plan") or {}).get("big") or (), e["start"], new, dest, rest, r)   # (0.14.4) [근거]와 같은 판정
    LOG6.trace("C46", "sLLM검사 %s %s(%s) 판정=%s 근거=%s" % (t["path"], new, dest, why or "받음", _tv(f, 300)))
    return why


def _is_hold_reason(w):
    """(0.14.3) 안전성을 증명하지 못해(또는 검사를 하지 못해) 받지 않은 사유인가. 다시 물어도 증명되지 않으므로 보류한다.
    확정 결함(포인터의 sizeof, 없는 이름, 동작이 달라지는 함수)은 보류가 아니라 기각이다"""
    w = str(w)
    if w.startswith("겹지정: "):                               # 겹지정 검사의 사유는 앞에 표지가 붙는다
        w = w[len("겹지정: "):]
    return w.startswith("보류(")


def _drop_why_by_issue(t, dropped):
    """(0.14.3) 뺀 블록의 사유를 그 블록이 덮는 이슈마다 나눈다(작업 전체의 사유를 모으지 않는다).
    돌려주는 값: {이슈 id: [사유, …]} (덮는 블록이 없는 이슈는 들지 않는다)"""
    out = {}
    for e, w in dropped:
        a = bisect.bisect_right(t["ls1"], e["start"])          # 블록의 첫 줄
        b = bisect.bisect_right(t["ls1"], max(e["start"], e["end"] - 1))   # 블록의 끝 줄
        for line, i in t["plan"]["members"]:
            if a <= line <= b:                                 # 이 블록이 덮는 이슈
                out.setdefault(i["id"], [])
                if w not in out[i["id"]]:
                    out[i["id"]].append(w)
    return out


def _hold_note(ctx, i, ws):
    """(0.14.3) 보류한 이슈의 사유 글. 설정으로 경고가 꺼지는 규칙이면 그 설정을 덧붙인다"""
    msg = "; ".join(ws[:2])
    note = msg if msg.startswith("보류(") else "보류(안전성 미입증): " + msg
    if i["source"] != "request" and (ctx.rule_by_id.get(i["rule_id"]) or {}).get("soft"):
        note += ". 원래 호출을 그대로 두고 경고는 설정(%s)으로 끈다" % SOFT_SETTING.get(i["rule_id"], "프로젝트 설정")
    return note[:600]


def _secure_convert_check(ctx, t, edits):
    """3단계(R-T3-CRT-SECURE-REST)의 작업에서 sLLM 이 새로 쓴 보안 CRT 호출이 도구가 확인할 수 있는 꼴인지 본다.
    받는 꼴은 하나다: 표에 있는 함수이고, 대상이 이름 하나이며 그 선언이 배열이고, 크기 인자가 sizeof(대상) 또는 _countof(대상).
    실제 코드에서 나온 결함(고정 길이 필드에 NUL 을 더 쓰는 것, 공간 부족, 잘림, 없는 이름)이 이 검사에서 걸린다."""
    plan = t.get("plan") or {}
    aux = plan.get("aux")
    if not aux or not any(str(g).startswith("- [R-T3-CRT-SECURE-REST]") for g in plan.get("guidance") or []):
        return []
    why, big = [], (plan.get("big") or ())
    for e in edits:
        after = mask_code(e["after"])[0]
        for m in re.finditer(r"(?<![\w.>:])(\w+_s)\s*\(", after):
            raw_args = None
            new = m.group(1)
            if re.search(r"(?<![\w.>:])%s\s*\(" % re.escape(new), e["before"]):
                continue                                      # 원래 있던 호출이다
            if new not in _SCRT_LLM_OK:
                why.append("%s: 이 함수로 바꾸면 동작이나 문장의 구조가 달라진다" % new)
                continue
            cl = _paren_close(after, m.end() - 1)
            spans = _split_top(after, m.end(), cl) if cl > 0 else []
            args = [after[a:b].strip() for a, b in spans]
            raw_args = [e["after"][a:b] for a, b in spans]          # 리터럴의 글은 가리지 않은 원문에서 읽는다
            k = _SCRT_LLM_OK[new]
            if len(args) < k + 2:
                why.append("%s: 인자의 수가 맞지 않는다" % new)
                continue
            dest, size = args[k], args[k + 1]
            if not re.match(r"^[A-Za-z_]\w*$", dest):
                why.append("%s: 대상(%s)이 이름 하나가 아니다. 구조체의 필드나 버퍼의 중간 위치는 끝에 0 이 들어갈 자리가 없을 수 있다" % (new, dest[:30]))
                continue
            if not re.match(r"^(?:sizeof|_countof)\s*\(\s*%s\s*\)$" % re.escape(dest), size):
                why.append("%s: 크기 인자는 sizeof(%s) 여야 한다(%s 를 썼다)" % (new, dest, size[:30]))
                continue
            j = cl + 1                                         # (0.14.3) 문장 하나로 쓴 호출만(보안 함수는 반환 타입이 다르다)
            while j < len(after) and after[j].isspace():
                j += 1
            if j >= len(after) or after[j] != ";" or not _is_plain_stmt(after, m.start()):
                why.append("%s: 반환값을 쓰거나 다른 식 안에 있는 호출이다(보안 함수는 반환 타입과 실패 처리가 다르다)" % new)
                continue
            try:
                r = lookup_decl(ctx, t["path"], aux["struct1"], e["start"], dest, big)
            except Exception as ex:
                why.append("보류(검사를 하지 못함): %s 의 선언을 찾다 실패(%s)" % (dest, ex))
                continue
            if not r or not r.get("is_array") or r.get("is_pointer") or r.get("certain") is False:
                why.append("%s: 대상 %s 의 선언이 배열임을 확인하지 못했다" % (new, dest))
                continue
            proof = _scrt_llm_proof(ctx, t, aux, e, m, new, k, args, raw_args, dest, r)     # (0.14.3) 자동 규칙과 같은 조건 + 최대 길이
            if proof:
                why.append(proof)
    if not why:
        return []
    why = list(OrderedDict.fromkeys(why))                     # 같은 사유는 한 번만
    if all(w.startswith("보류(") for w in why):                # 확정 결함은 없고 안전성만 증명하지 못함: 보류(다시 묻지 않는다)
        return ["; ".join(why[:4])]
    return ["보안 함수로 바꾼 꼴을 받을 수 없다: %s. 대상이 선언이 보이는 지역·전역 배열이고, 쓸 내용의 최대 길이와 NUL 이 그 배열에 "
            "들어간다고 확인되는 호출만 고치고, 나머지는 고치지 않는다(NO_CHANGE)" % "; ".join(why[:4])]


def _blocked_header_lines(ctx):
    """컴파일 검사를 막은 헤더(원본의 C1083)의 이름과 분류. 보고서 2절에 붙인다."""
    st, by = ctx.store, OrderedDict()
    for r in st.q("SELECT path, detail FROM verifications WHERE level='L3' AND result LIKE '미수행%' ORDER BY id"):
        m = re.search(r"C1083[^']*'([^']+)'", r["detail"] or "")
        by.setdefault(m.group(1) if m else "(헤더 이름을 읽지 못함)", set()).add(r["path"])
    if not by:
        return []
    names = {}
    for r in st.q("SELECT path, kind, status FROM files"):
        names.setdefault(os.path.basename(r["path"]).lower(), []).append((r["path"], r["kind"], r["status"]))
    rows = []
    for h, paths in by.items():
        base = os.path.basename(h.replace("\\", "/")).lower()
        hit = names.get(base) or []
        if any(k == "backup" for _p, k, _s in hit):
            what = "백업으로 보여 뺀 파일이다(%s). 쓰는 파일이면 --backups keep 으로 돌리거나 이름을 바꾼다" % next(p for p, k, _s in hit if k == "backup")
        elif hit:
            what = "패키지 안에 있다(%s). 프로젝트의 include 경로가 이 폴더를 가리키지 않거나, 경로에 풀지 못한 매크로($(...))가 있다" % hit[0][0]
        elif base.endswith(("_i.h", "_h.h", "_p.h", ".tlh", ".tli")):
            what = "빌드할 때 만들어지는 파일로 보인다(MIDL, #import). 한 번 빌드한 뒤의 폴더에서 돌리면 찾는다"
        else:
            what = "패키지와 프로젝트의 include 경로에서 찾지 못했다. 패키지 밖의 헤더면 프로젝트의 include 경로에 그 폴더가 있는지 확인한다"
        rows.append((h, len(paths), what))
    return ["", "컴파일 검사를 막은 헤더(원본을 컴파일할 때의 C1083):", ""] + _table(["헤더", "막힌 변경 파일", "분류와 할 일"], rows)


def _guarantee_lines(ctx, grade_txt):
    """보고서 2절의 보장 범위. 등급(할 수 있는 검사)이 아니라 실제로 한 검사의 결과에서 문장을 만든다."""
    if ctx.grade != "나":
        return ["- " + grade_txt.get(ctx.grade, "")]
    st, last = ctx.store, {}
    changed = [r["path"] for r in st.q("SELECT path FROM files WHERE status IN ('변경됨','부분수정') ORDER BY path")]
    for r in st.q("SELECT path, result FROM verifications WHERE level='L3' ORDER BY id"):
        last[r["path"]] = r["result"] or ""
    n_ok = sum(1 for p in changed if last.get(p, "").startswith("통과"))
    n_skip = sum(1 for p in changed if last.get(p, "").startswith("미수행"))
    n_bad = sum(1 for p in changed if last.get(p, "").startswith("불합격"))
    n_none = len(changed) - n_ok - n_skip - n_bad
    L = ["- 파일 단위 컴파일 검사를 할 수 있는 환경이다. 등급은 할 수 있는 검사를 뜻하고, 실제로 한 검사는 다음과 같다.",
         "- 변경 파일 %d개: 컴파일 검사 통과 %d개, 미수행 %d개, 새 오류가 남은 것 %d개, 검사하지 않은 것 %d개(헤더이거나 컴파일 검사를 껐을 때)"
         % (len(changed), n_ok, n_skip, n_bad, n_none)]
    if n_ok:
        L.append("- 통과한 %d개는 새 컴파일 오류가 없음을 확인했다. 링크 성공은 보장하지 않는다." % n_ok)
        if n_skip or n_none or n_bad:
            L.append("- 나머지 %d개의 보장 범위는 정적 검사까지다(알려진 패턴의 처리와 새 구문 오류가 없음)." % (n_skip + n_none + n_bad))
    else:
        L.append("- **컴파일 검사로 확인한 변경 파일이 없다.** 보장 범위는 정적 검사까지다(알려진 패턴의 처리와 새 구문 오류가 없음). "
                 "컴파일과 링크 성공은 보장하지 않는다.")
    return L + _blocked_header_lines(ctx)


def _request_guidance(ctx, rid, near_text="", rel=None):
    """규칙 카탈로그에 없는 ID 의 이슈에 붙일 수정 지침. 요청문의 의도와 배열 요청이 여기서 나온다."""
    if str(rid).startswith("IMPACT-"):                         # (0.11.0) 영향 전파: 바뀐 선언의 전후
        return (getattr(ctx, "_impact_guide", None) or {}).get(rid, "")
    for a in ctx.request.get("asks") or []:
        if a["id"] == rid:                       # 요청문의 의도: 그 의도만의 요청문을 지침으로 주고, 원문을 함께 붙인다
            names = set(re.findall(r"[A-Za-z_]\w*", near_text or ""))
            tg = [t for t in a["targets"] if t in names] or a["targets"]      # 대상이 많으면 이 조각에 나온 것만 적는다
            where = a.get("where") or "any"
            g = ""                                # 이 줄의 제목(사용자 요청: ...)에 요청문이 이미 있다. 제목에서 잘릴 만큼 길 때만 전체를 다시 적는다
            if len(a["text"]) > 140:
                g = "요청문 전체: %s " % (a["text"] if a["text"].endswith((".", "다", "요")) else a["text"] + ".")
            if tg:
                g += "대상은 %s 이다. " % ", ".join(tg[:20])
            if where in _ASK_CTRL or where in ("string", "comment"):
                g += "%s에 있는 것만 본다. " % _WHERE_KO[where]
            g += ("이 조각의 [수정 대상 줄]을 이 요청대로 고친다. 요청과 관계없는 줄이거나 고칠 필요가 없으면 그대로 둔다. "
                  "고칠 줄이 하나도 없으면 NO_CHANGE 를 쓴다.")
            orig = " ".join(str(a.get("orig") or "").split())
            if orig and orig != " ".join(a["text"].split()):
                g += " (요청 원문: %s)" % orig[:300]
            return g
    for ft in ctx.request.get("features", []):
        if str(rid).endswith("-FIX") and ft.get("id") == str(rid)[:-4] and ft.get("type") == "buffer_fields":
            return _sx_fix_guidance(ctx, ft, rid, near_text, rel)
        if ft.get("id") == rid and ft.get("type") == "buffer_fields":
            return _sx_llm_guidance(ctx, ft, near_text, rel)
    for ft in ctx.request.get("features", []):
        if ft.get("id") == rid and ft.get("type") == "array_to_struct":
            names = set(re.findall(r"[A-Za-z_]\w*", near_text or ""))
            near = [(k, v) for k, v in ft["mapping"].items() if k in names or v in names] or list(ft["mapping"].items())[:12]
            tgt, elem = ft["target"], ft.get("_elem") or "요소타입"
            ptr = ("const " if ft.get("_const") and "const" not in elem else "") + elem + "*"
            if ft.get("_shape") == "2d":
                pairs = ", ".join("%s[행][%s] -> %s[행].%s" % (tgt, k, tgt, v) for k, v in near[:24])
                how = ("열이 변수인 곳은 ((%s)&%s[행])[열] 꼴로 쓴다. 행을 통째로 넘기는 곳은 (%s)&%s[행] 으로 쓴다." % (ptr, tgt, ptr, tgt))
            else:
                pairs = ", ".join("%s[%s] -> %s.%s" % (tgt, k, tgt, v) for k, v in near[:24])
                how = ("인덱스가 변수여서 필드를 정할 수 없는 곳은 ((%s)&%s)[인덱스] 꼴로 쓴다. 이름을 통째로 넘기는 곳은 (%s)&%s 로 쓴다."
                       % (ptr, tgt, ptr, tgt))
            return ("배열 %s 은(는) 구조체로 바뀐다. 대응: %s. 상수 인덱스 접근은 이미 필드로 바꿨다. 이 줄처럼 남은 사용처를 고친다. "
                    "가리키는 필드를 정할 수 있으면 필드 접근으로 고친다. %s 고칠 방법이 없으면 NO_CHANGE 를 쓴다."
                    % (tgt, pairs, how)) + _contract_excerpt(ft, near_text) + ((" 사용자 요청: %s" % ft["_text"]) if ft.get("_text") else "")
    return ""


def _common_guidance(ctx):
    """요청 파일의 공통 요청(common)을 [수정 지침] 뒤에 붙일 줄 목록으로 만든다."""
    items = [str(x).strip() for x in (ctx.request.get("common") or []) if str(x).strip()]
    if not items:
        return []
    return ["", "[공통 요청] 이 작업의 모든 수정에 적용한다."] + ["- " + x for x in items]


# ---------------------------------------------------------------------------
# 참고 영역: 조각 밖에 있는 선언과 감싼 구문의 머리 (0.8.0. 15_구분별_검토현황과_구현명세 6.2 의 D3, D4, D5)
# 조각은 대상 줄 주변만 담으므로, 대상 줄에 쓰인 변수가 어떻게 선언됐는지는 조각에 없을 수 있다.
# 그러면 모델이 sizeof(포인터) 같은 "문법은 맞고 값이 틀린" 수정을 낸다. 선언을 찾아 [참고]로 붙인다.
# [참고]는 [코드 조각] 밖에 있으므로 SEARCH 에 일치하지 않는다. 모델이 고칠 수 없는 읽기 전용 정보다.
# ---------------------------------------------------------------------------
_REF_SKIP = {"if", "else", "for", "while", "do", "switch", "case", "default", "break", "continue", "return", "goto", "sizeof",
             "new", "delete", "this", "true", "false", "NULL", "nullptr", "const", "static", "extern", "struct", "class", "union",
             "enum", "typedef", "void", "int", "char", "short", "long", "unsigned", "signed", "float", "double", "bool", "wchar_t",
             "auto", "register", "volatile", "inline", "public", "private", "protected", "virtual", "template", "typename",
             "namespace", "using", "try", "catch", "throw", "operator", "TRUE", "FALSE", "BOOL", "DWORD", "WORD", "BYTE",
             "UINT", "LONG", "ULONG", "LPCSTR", "LPSTR", "LPCTSTR", "LPTSTR", "TCHAR", "WCHAR", "CHAR", "INT", "VOID", "HANDLE",
             "size_t", "std", "stdin", "stdout", "stderr"}
_MEMBER_DECL = (r"(?m)^[ \t]*(?:(?:static|mutable|const|unsigned|signed|struct|volatile|constexpr|inline)\s+)*"
                r"[A-Za-z_][\w:<>, \t\*&]*?[\s\*&]%s[ \t]*((?:\[[^\]\n]*\])*)[ \t]*(?:=[^;]*|\{[^;]*\})?;")


def _snippet_cached(ctx, name, rel=None):
    """find_symbol_snippet 의 결과를 이름별로 기억해 둔다(같은 이름을 작업마다 다시 찾지 않게).
    정의가 여러 파일에 있는 이름은 묻는 파일(rel)마다 따로 기억한다(파일마다 보이는 정의가 다르다)."""
    c = ctx._snips
    key = (name, rel) if (rel and len(_symbol_hits(ctx, name.split("::")[-1])) > 1) else name
    if key not in c:
        c[key] = find_symbol_snippet(ctx, name, rel)
    return c[key]


def _global_index(ctx):
    """파일 범위(어느 블록에도 들지 않은 자리)의 변수 선언 색인. {이름: [(파일, 선언 글, 배열인가, 포인터인가)]}
    처음 필요할 때 한 번 만든다. 줄의 처음에서 시작하는 선언만 본다(들여쓴 선언, 한 문장에 여러 변수를 둔 선언은 빠질 수 있다)."""
    if ctx._gdecl is not None:
        return ctx._gdecl
    idx = {}
    rx = re.compile(r"(?m)^(?:(?:extern|static|const|volatile|unsigned|signed|struct)\s+)*[A-Za-z_][\w:]*(?:[ \t]*<[^;{}()\n]*>)?"
                    r"[ \t\*&]+([A-Za-z_]\w*)[ \t]*((?:\[[^\]\n]*\])*)[ \t]*(?==|;)")
    for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
        d = get_doc(ctx, r["path"])
        if not d.ok:
            continue
        blocks = None
        for m in rx.finditer(d.struct):
            if m.group(0).split()[0] in _NOT_DECL_WORDS:
                continue
            if blocks is None:
                blocks = d.get_blocks()
            k = block_at(blocks, m.start(1))
            while k >= 0 and blocks[k]["kind"] == "container" and re.search(r"\bnamespace\b|\bextern\b", d.struct[blocks[k]["head"]:blocks[k]["open"]]):
                k = blocks[k]["parent"]
            if k >= 0:
                continue                                     # 함수나 구조체 안: 파일 범위가 아니다
            head = m.group(0)
            idx.setdefault(m.group(1), []).append((r["path"], " ".join(head.split()), bool(m.group(2)),
                                                   "*" in head[:m.start(1) - m.start()] and not m.group(2)))
    ctx._gdecl = idx
    return idx


def _class_index(ctx):
    """이름 있는 구조체·클래스 본문의 위치. {이름: [(파일, 여는 위치, 닫는 위치)]}. 처음 필요할 때 한 번 만든다."""
    if ctx._classes is not None:
        return ctx._classes
    idx = {}
    for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
        d = get_doc(ctx, r["path"])
        if not d.ok or not re.search(r"\b(?:class|struct|union)\b", d.struct):
            continue
        for b in d.get_blocks():
            if b["kind"] != "container":
                continue
            names = [b["name"]] if b["name"] else []
            if re.match(r"\s*typedef\b", d.struct[b["head"]:b["open"]]):     # typedef struct { ... } 이름; 의 이름도 같은 본문을 가리킨다
                sc = d.struct.find(";", b["close"])
                if 0 <= sc - b["close"] < 200:
                    names += re.findall(r"[A-Za-z_]\w*", d.struct[b["close"]:sc])
            for nm in names:
                idx.setdefault(nm, []).append((r["path"], b["open"], b["close"], b["head"]))
    ctx._classes = idx
    return idx


def lookup_decl(ctx, rel, struct, pos, name, big=()):
    """이름의 선언을 찾는다: 지역 -> 인자 -> (함수가 Class::method 면) 클래스 멤버 -> 파일 범위.
    돌려주는 값: {"kind": local|param|member|global|candidates, "text", "is_array", "is_pointer", "certain"} 또는 None
    struct 는 pos 가 속한 본문(전처리기까지 가린 것)이다. 규칙 수정을 반영한 본문을 줘도 된다."""
    r = find_decl(struct, pos, name, big)
    if r is None:
        return None
    if r["kind"] in ("local", "param"):
        return r
    cm = re.search(r"([A-Za-z_]\w*)\s*::\s*~?\w+\s*\(", r.get("head") or "")
    if cm:
        rx = re.compile(_MEMBER_DECL % re.escape(name))
        chits = _class_index(ctx).get(cm.group(1), [])
        if len(chits) > 1:                                     # (0.10.8) 같은 이름의 클래스가 여러 곳: 이 파일에서 보이는 것부터 본다
            first = _pick_by_file(ctx, rel, [h[0] for h in chits])[0]
            chits = [chits[k] for k in first] + [h for k, h in enumerate(chits) if k not in first]
        for crel, a, b, _h in chits:
            m = rx.search(get_doc(ctx, crel).struct, a, b)
            if m:
                txt = " ".join(m.group(0).split())
                return {"kind": "member", "text": "%s (클래스 %s 의 멤버)" % (txt[:180], cm.group(1)), "is_array": bool(m.group(1)),
                        "is_pointer": "*" in _decl_before(txt, name).rsplit(",", 1)[-1] and not m.group(1), "certain": True}   # (0.13.0, 37)
    cands = _global_index(ctx).get(name) or []
    same = [c for c in cands if c[0] == rel]
    pick = same[0] if same else (cands[0] if len(cands) == 1 else None)
    if pick:
        return {"kind": "global", "text": "%s (%s 의 파일 범위 선언)" % (pick[1][:180], pick[0]), "is_array": pick[2],
                "is_pointer": pick[3], "certain": True}
    if cands:
        return {"kind": "candidates", "text": "%s (%s 외 %d곳. 확정 아님)" % (cands[0][1][:160], cands[0][0], len(cands) - 1),
                "is_array": cands[0][2], "is_pointer": cands[0][3], "certain": False}
    return None


def _decl_refs(ctx, rel, struct1, text1, ls1, big, members, a, b, limit):
    """대상 줄에 쓰인 이름의 선언 가운데 조각(a~b) 밖에 있는 것을 [참고: 선언]의 줄 목록으로 만든다.
    변수는 선언 문장을, 함수는 머리글 한 줄을, 타입·매크로는 정의 앞부분을 붙인다. 합계 limit 글자까지만 넣는다."""
    out, seen, used = [], set(), 0
    kind_ko = {"local": "지역 변수", "param": "함수 인자", "member": "멤버", "global": "전역", "candidates": "후보"}

    def add(line):
        nonlocal used
        if used + len(line) > limit:
            return False
        out.append(line)
        used += len(line)
        return True

    def type_ref(decl_text, name):
        """선언의 타입 이름이 구조체나 typedef 면 그 정의의 앞부분도 붙인다(멤버의 크기를 알 수 있게)."""
        m = re.match(r"(?:(?:const|static|unsigned|signed|struct|volatile|extern)\s+)*([A-Za-z_]\w*)", decl_text)
        tname = m.group(1) if m else ""
        if tname and tname not in _REF_SKIP and tname != name and tname not in seen:
            seen.add(tname)
            hits, tag = [], ""
            for h in _class_index(ctx).get(tname) or []:      # 태그와 typedef 이름이 같으면 같은 본문이 두 번 나온다
                if (h[0], h[1]) not in [(q[0], q[1]) for q in hits]:
                    hits.append(h)
            hit = hits[0] if hits else None
            if len(hits) > 1:                                  # (0.10.8) 같은 이름의 정의가 여러 곳: 이 파일에서 보이는 것을 붙인다
                idx, basis = _pick_by_file(ctx, rel, [h[0] for h in hits])
                texts = {" ".join(get_doc(ctx, hits[i][0]).struct[hits[i][1]:hits[i][2]].split()) for i in idx}
                if len(idx) > 1 and len(texts) > 1:            # 가리지 못했다: 다른 쪽 정의를 붙이면 틀린 필드로 고치게 된다. 붙이지 않는다
                    add("- %s 의 정의: 같은 이름의 정의가 %d곳(%s)에 있고 이 파일에서 보이는 것을 정하지 못해 붙이지 않는다. 필드의 이름과 크기를 추측하지 않는다"
                        % (tname, len(hits), ", ".join(sorted({h[0] for h in hits}))[:160]))
                    return
                hit, tag = hits[idx[0]], "(%s. 같은 이름의 정의 %d곳 가운데 %s)" % (hits[idx[0]][0], len(hits), basis or "글이 같은 것")
            if hit:                                            # 구조체 본문을 그대로(남은 자리가 넉넉하면 480자, 아니면 300자까지)
                dd = get_doc(ctx, hit[0])
                sc = dd.struct.find(";", hit[2])
                body = " ".join(dd.text[hit[3]:(sc + 1 if 0 <= sc - hit[2] < 200 else hit[2])].split())
                n_cut = 480 if (limit - used) > 600 else 300
                add("- %s 의 정의%s: %s" % (tname, tag, body[:n_cut] + (" ...(뒤 생략)" if len(body) > n_cut else "")))
            else:
                snip = _snippet_cached(ctx, tname, rel)
                body = " ".join(snip.split("\n", 1)[-1].split())[:300] if snip else ""
                if re.search(r"\b(?:struct|class|union|typedef|enum)\b", body):
                    add("- %s 의 정의: %s" % (tname, body))

    for line, _i in members:
        ps = ls1[line - 1]
        pe = ls1[line] if line < len(ls1) else len(text1)
        for m in re.finditer(r"[A-Za-z_]\w*", struct1[ps:pe]):
            name = m.group(0)
            if name in _REF_SKIP or name in seen or len(seen) >= 14:
                continue
            seen.add(name)
            pos = ps + m.start()
            if re.match(r"\s*\(", struct1[ps + m.end():ps + m.end() + 4]):       # 함수 호출: 머리글 한 줄
                row = ctx.store.q("SELECT path, sig_start, body_start FROM functions WHERE name=? OR name LIKE ? LIMIT 1", (name, "%::" + name))
                if row:
                    add("- %s (함수): %s" % (name, " ".join(get_doc(ctx, row[0]["path"]).text[row[0]["sig_start"]:row[0]["body_start"]].split())[:200]))
                continue
            dc = lookup_decl(ctx, rel, struct1, pos, name, big)
            if dc is None:
                if name.isupper() or name.endswith(("_T", "_t")):                 # 매크로 상수나 타입 이름
                    snip = _snippet_cached(ctx, name, rel)
                    if snip:
                        add("- %s: %s" % (name, " ".join(snip.split("\n", 1)[-1].split())[:200]))
                continue
            dpos = dc.get("pos", -1)
            if dc["kind"] in ("local", "param") and a <= dpos < b:
                continue                                       # 선언이 조각 안에 있다. 다시 붙이지 않는다
            if not add("- %s: %s  (%s%s)" % (name, dc["text"], kind_ko.get(dc["kind"], dc["kind"]), "" if dc.get("certain") else ", 확정 아님")):
                return out
            type_ref(dc["text"], name)
            if dc["kind"] == "local" and "=" in dc["text"]:    # 초기값에 쓰인 이름을 한 단계 따라간다(char* p = user->name 에서 user)
                for n2 in re.findall(r"[A-Za-z_]\w*", dc["text"].split("=", 1)[1])[:3]:
                    if n2 in _REF_SKIP or n2 in seen:
                        continue
                    seen.add(n2)
                    d2 = lookup_decl(ctx, rel, struct1, dpos, n2, big)
                    if d2 and not (d2["kind"] in ("local", "param") and a <= d2.get("pos", -1) < b):
                        add("- %s: %s  (%s)" % (n2, d2["text"], kind_ko.get(d2["kind"], d2["kind"])))
                        type_ref(d2["text"], n2)
    return out


def _enclosing_refs(text1, blocks1, ls1, pos, la):
    """대상 위치를 감싼 제어문 가운데 머리 줄이 조각보다 위에 있는 것을 [참고: 감싼 구문]의 줄 목록으로 만든다(안쪽 3개까지)."""
    chain = []
    k = block_at(blocks1, pos)
    while k >= 0:
        b = blocks1[k]
        if b["kind"] in ("if", "for", "while", "switch", "else", "do", "try", "catch"):
            hl = bisect.bisect_right(ls1, b["head"])
            if hl < la:
                chain.append("- %d줄: %s" % (hl, " ".join(text1[b["head"]:b["open"]].split())[:160]))
        k = b["parent"]
    return list(reversed(chain[:3]))


def _snap_big(struct1, ls1, big, la, lb):
    """조각의 시작이나 끝이 큰 초기화 목록 안에 떨어지면, 그 목록이 속한 문장의 처음(선언 머리)과 끝(;)까지 넓힌다.
    넓히지 않으면 조각 첫 줄이 '{ /*생략*/ };' 만 남아 무엇의 초기값인지 알 수 없다. 생략 구간은 표식 한 줄이라 크기는 늘지 않는다."""
    a = ls1[la - 1]
    b = ls1[lb] - 1 if lb < len(ls1) else len(struct1)
    for s2, e2 in big:
        if s2 < a <= e2:
            la = min(la, bisect.bisect_right(ls1, stmt_start_of(struct1, s2)))
        if s2 <= b < e2:
            sc = struct1.find(";", e2)
            lb = max(lb, bisect.bisect_right(ls1, sc if sc >= 0 else e2))
    return la, min(lb, len(ls1))


def _issue_coupled(ctx, issue):
    """이 이슈가 '결합 수정'인가. 결합 수정은 함수 전체에서 일관돼야 하는 변경이라 한 구간으로 묶어 차례로 처리한다.
    규칙이나 요청에 "coupling": "coupled" 라고 적은 것만 결합이다. 적지 않으면 독립 수정이다."""
    rule = ctx.rule_by_id.get(issue["rule_id"])
    if rule is not None:
        return rule.get("coupling") == "coupled"
    for ft in ctx.request.get("features", []):
        if ft.get("id") == issue["rule_id"]:
            return ft.get("coupling") == "coupled"
    for a in ctx.request.get("asks") or []:
        if a.get("id") == issue["rule_id"]:
            return a.get("coupling") == "coupled"
    return False


def _make_task(rel, d, text1, ls1, big, members, la, lb, fn, guidance, env_txt, note_ctx="", aux=None):
    """본문 text1 의 la~lb 줄을 조각으로 하는 작업 하나를 만든다. members 는 (줄 번호, 이슈) 목록.
    plan 에는 이 작업을 더 작게 다시 만들 때(_replan) 필요한 재료를 넣어 둔다.
    aux: 참고 영역을 만들 재료({"ctx", "struct1", "blocks1", "limit"}). 주면 감싼 구문의 머리와 선언을 [참고]로 붙인다."""
    if aux:
        la, lb = _snap_big(aux["struct1"], ls1, big, la, lb)
    a = ls1[la - 1]
    b = ls1[lb] - 1 if lb < len(ls1) else len(text1)
    view, segs = build_view(text1, a, b, big)
    vls = _line_starts(view)
    targets, vline_of, scrt_hold = [], {}, {}
    for line, i in members:
        tp = ls1[line - 1]
        vpos = None
        for v0, t0, n in segs:
            if t0 <= tp <= t0 + n:
                vpos = v0 + (tp - t0)
                break
        if vpos is None:
            continue
        vline = bisect.bisect_right(vls, vpos)
        vline_of[line] = vline
        ve = vls[vline] - 1 if vline < len(vls) else len(view)
        targets.append("- %d번째 줄 [%s]: %s" % (vline, i["rule_id"], view[vls[vline - 1]:ve].strip()[:200]))
    context = note_ctx
    if fn and fn[0]["start_line"] < la:
        context += "\n[참고: 이 조각이 속한 함수]\n%s\n" % d.text[fn[0]["sig_start"]:fn[0]["body_start"]].strip()[:600]
    refs_text = ""
    if aux and aux.get("limit", 0) > 0:
        enc = _enclosing_refs(text1, aux["blocks1"], ls1, ls1[members[0][0] - 1] + 1, la)
        if enc:
            refs_text += "\n[참고: 감싼 구문] 조각보다 위에 있어 보이지 않는 머리 줄이다. 고칠 수 없다.\n%s\n" % "\n".join(enc)
        try:
            decls = _decl_refs(aux["ctx"], rel, aux["struct1"], text1, ls1, big, members, a, b, aux["limit"])
        except Exception as e:                                # 참고는 보조 정보다. 찾다가 실패해도 작업은 계속한다
            LOG6.debug("%s %d줄: 선언 찾기 실패(%s)" % (rel, members[0][0], e))
            decls = []
        if decls:
            refs_text += "\n[참고: 선언] 대상 줄에 쓰인 이름의 선언이다. 조각 밖에 있으므로 고칠 수 없다.\n%s\n" % "\n".join(decls)
        if any(i["rule_id"] == "R-T3-CRT-SECURE-REST" for _l, i in members):   # (0.14.4) 보안 함수로 바꿀 수 있는지의 근거와 판정
            try:
                ev = _scrt_evidence(aux["ctx"], rel, dict(aux, text1=text1), big, text1, ls1, members, vline_of, scrt_hold)
            except Exception as e:
                LOG6.warn("%s %d줄: 보안 함수의 근거를 만들지 못함(%s). 이 작업의 보안 함수 변환은 받는 쪽 검사가 판정합니다" % (rel, members[0][0], e))
                ev = []
            if ev:
                refs_text += ("\n[근거: 보안 함수로 바꿀 수 있는지] 도구가 목적지·원본·형식의 최대 길이로 판정한 것이다. 받는 쪽 검사도 같은 판정을 쓴다. "
                              "'바꿀 수 있다'인 호출만 바꾸고, '바꾸지 않는다(HOLD)'인 호출은 바꾸지 말고 HOLD: 사유 를 쓴다.\n%s\n" % "\n".join(ev))
        context += refs_text
    return {"path": rel, "refs_text": refs_text, "issue_ids": [i["id"] for _l, i in members], "text1": text1, "ls1": ls1, "segs": segs,
            "view": view, "codec": d.codec, "t_first": members[0][0], "t_last": members[-1][0], "la": la, "lb": lb,
            "fmt": {"env": env_txt, "guidance": "\n".join(guidance), "targets": "\n".join(targets),
                    "context": context, "path": rel, "start_line": la, "end_line": lb, "code": view},
            "plan": {"d": d, "big": big, "fn": fn, "guidance": guidance, "env": env_txt, "members": list(members), "aux": aux},
            "view_edits": list((aux or {}).get("view_edits") or []), "view_post": (aux or {}).get("view_post"),
            "extra": "", "feedback": "", "attempts": 0, "ctx_rounds": 0, "over": 0,
            "scrt_hold": scrt_hold}                            # (0.14.4) 도구의 판정이 '바꾸지 않음'인 이슈 -> 보류 사유


def _function_head(ctx, rel, d, fn, lim):
    """분할 조각에 참고로 붙일 함수 앞부분(지역 변수 선언이 모여 있는 곳).
    돌려주는 값: (앞부분의 끝 줄 번호, 본문) 또는 None"""
    n = int(lim.get("chunk_head_lines", 25))
    if not fn or n <= 0:
        return None
    ls0 = _line_starts(d.text)
    l0 = bisect.bisect_right(ls0, fn[0]["body_start"])
    l1 = min(len(ls0), l0 + n)
    a = ls0[l0 - 1]
    b = ls0[l1] - 1 if l1 < len(ls0) else len(d.text)
    big0 = [(r["start"], r["end"]) for r in ctx.store.q("SELECT start, end FROM big_inits WHERE path=?", (rel,))]
    view, _segs = build_view(d.text, a, b, big0)
    return l1, view[:1500]


def plan_chunks(ctx, rel, d, text1, ls1, big, cl, fn, guidance, env_txt, max_targets=0, la_min=0):
    """분할 순차: 한 번에 보낼 수 없는 구간을 문장 경계에서 나눠 조각 작업 목록을 만든다(나눌 수 없으면 None).
    원칙: (1) 문장 중간에서 자르지 않는다 (2) 조각마다 입력과 예상 출력이 한도 안에 든다
          (3) 수정 지점이 없는 조각은 보내지 않는다 (4) 조각은 앞에서부터 순서대로 처리한다(s6_llm)
    max_targets: 조각 하나에 넣을 수정 지점의 최대 수(0 은 제한 없음). 응답이 출력 상한에서 잘렸을 때 쓴다.
    la_min: 첫 조각이 이 줄보다 앞에서 시작하지 않게 한다. 분할 묶음의 남은 부분만 다시 나눌 때, 이미 끝난
            앞 조각의 줄과 겹치지 않게 하기 위한 것이다(겹치면 같은 줄을 두 번 고치게 된다).
    크기 계산에는 실행 중 배운 보정 비율과 서버 몫(overhead_tokens)을 반영한다."""
    lim, llm = ctx.cfg["limits"], ctx.cfg["llm"]
    la0, lb0 = max(1, cl[0][0] - 3, la_min), min(len(ls1), cl[-1][0] + 3)
    code1 = mask_preprocessor(mask_code(text1)[0])
    ratio = float(llm.get("_ratio", 1.0))

    def tok(s):
        return max(0, int((est_tokens(s) - 8) * ratio))

    # 1) 조각을 시작할 수 있는 줄: 그 앞의 마지막 코드 문자가 ; { } 이고 소괄호가 열려 있지 않은 줄
    bounds, depth, prev = [], 0, ";"
    for ln in range(la0, lb0 + 1):
        if ln > la0:
            seg = code1[ls1[ln - 2]:ls1[ln - 1]]
            depth += seg.count("(") - seg.count(")")
            s = seg.rstrip()
            if s:
                prev = s[-1]
        p = ls1[ln - 1]
        if ln == la0 or (depth <= 0 and prev in ";{}" and not any(s0 < p <= e0 for s0, e0 in big)):
            bounds.append(ln)

    # 2) 경계 사이 구간별 크기: 입력 토큰 추정, 예상 출력 토큰, 그 안의 수정 지점
    segs = []
    for k, la in enumerate(bounds):
        lb = (bounds[k + 1] - 1) if k + 1 < len(bounds) else lb0
        a = ls1[la - 1]
        b = ls1[lb] - 1 if lb < len(ls1) else len(text1)
        view, _s = build_view(text1, a, b, big)
        mem = [(l, i) for l, i in cl if la <= l <= lb]
        t_in, t_out = tok(view), 0
        for l, _i in mem:
            lt = tok(text1[ls1[l - 1]:(ls1[l] if l < len(ls1) else len(text1))])
            t_in += lt + 12                       # 수정 대상 줄 목록에도 한 번 더 들어간다
            t_out += 2 * lt + 30                  # 수정 블록은 원문 줄과 바꾼 줄을 모두 쓴다
        segs.append((la, lb, t_in, t_out, mem))
    fixed = count_tokens(llm, ctx.system_prompt + ctx.user_template.format(
        extra="", feedback="", env=env_txt, guidance="\n".join(guidance), targets="", context="", path=rel,
        start_line=0, end_line=0, code=""))
    reserve = tok("x" * int(lim.get("chunk_ledger_chars", 1500))) + 700     # 앞 조각 변경 내용 + 머리 정보 + 기각 사유
    room = llm["max_total_tokens"] - llm["max_output_tokens"] - overhead_tokens(llm)
    in_budget = int(room / 1.1) - fixed - reserve
    out_budget = int(llm["max_output_tokens"] * 0.8)
    head = _function_head(ctx, rel, d, fn, lim)
    if head:
        head_tok = tok(head[1]) + 40
        if in_budget - head_tok < max(300, in_budget // 3):
            head = None                           # 함수 앞부분을 붙이면 코드를 넣을 자리가 너무 줄어든다. 붙이지 않는다
        else:
            in_budget -= head_tok

    for _try in range(3):
        if in_budget < 150:
            return None
        chunks, cur = [], None
        for la, lb, t_in, t_out, mem in segs:
            if t_in > in_budget or t_out > out_budget:
                return None                       # 경계 하나 사이가 한도를 넘는다. 나눌 수 없는 구간
            if (cur and cur[2] + t_in <= in_budget and cur[3] + t_out <= out_budget
                    and (not max_targets or not mem or len(cur[4]) + len(mem) <= max_targets)):
                cur[1], cur[2], cur[3], cur[4] = lb, cur[2] + t_in, cur[3] + t_out, cur[4] + mem
            else:
                if cur:
                    chunks.append(cur)
                cur = [la, lb, t_in, t_out, list(mem)]
        if cur:
            chunks.append(cur)
        chunks = [c for c in chunks if c[4]]
        if not chunks:
            return None
        # 3) 조각 작업을 만들고 실제 프롬프트 크기를 다시 확인한다
        tasks, fits = [], True
        for k, (la, lb, _ti, _to, mem) in enumerate(chunks, 1):
            note = ""
            if len(chunks) > 1:
                note = ("\n[분할 처리] 한 구간을 %d조각으로 나눈 것 중 %d번째다. 조각 밖의 코드는 보이지 않아도 "
                        "이어져 있다. 이 조각 안의 수정 대상 줄만 고친다.\n" % (len(chunks), k))
                if head and la > head[0]:
                    note += ("\n[참고: 함수 앞부분(수정 전 원본). 지역 변수 선언을 보기 위한 것이며 고치지 않는다]\n%s\n"
                             % head[1])
            t = _make_task(rel, d, text1, ls1, big, mem, la, lb, fn, guidance, env_txt, note, aux=ctx._aux.get(rel))
            need = count_tokens(llm, ctx.system_prompt + ctx.user_template.format(extra="", feedback="", **t["fmt"]))
            if not fits_limit(llm, need + reserve - 400):
                fits = False
                break
            t["est_in"] = need
            tasks.append(t)
        if fits:
            return tasks
        in_budget = int(in_budget * 0.8)          # 추정이 빗나갔으면 조각을 더 작게 잡아 다시 나눈다
    return None


def _group_ledger(ctx, members, t):
    """분할 순차: 앞 조각에서 수용된 수정을 '원문 => 바뀐 내용' 목록으로 요약한다(글자 수 제한)."""
    cap = int(ctx.cfg["limits"].get("chunk_ledger_chars", 1500))
    refs = ["task%d" % x["id"] for x in members if x["part"] < t["part"]]
    if not refs or cap <= 0:
        return ""
    rows = ctx.store.q("SELECT before, after FROM edits WHERE origin='llm' AND status='accepted' AND ref IN (%s) "
                       "ORDER BY start" % ",".join("?" * len(refs)), refs)
    lines, used, seen = [], 0, set()
    for n, r in enumerate(rows):
        item = "- %s  =>  %s" % (" ".join(r["before"].split())[:120], " ".join(r["after"].split())[:160])
        if item in seen:
            continue
        if used + len(item) > cap:
            lines.append("- (이하 %d건 생략)" % (len(rows) - n))
            break
        seen.add(item)
        lines.append(item)
        used += len(item) + 1
    return "\n".join(lines)


def _est_out(task):
    """이 작업의 응답(수정 블록)이 차지할 토큰 수의 추정. 수정 블록은 원문 줄과 바꾼 줄을 모두 쓴다."""
    return sum(2 * est_tokens(x) + 30 for x in task["fmt"]["targets"].split("\n") if x)


def _register_tasks(ctx, new, groups=None, gid=0, done_n=0):
    """작업 목록을 tasks 표에 넣고 번호를 붙인다. 여러 조각이면(또는 이미 분할 묶음이면) 묶음 번호도 붙인다.
    done_n 은 같은 묶음에서 이미 지나간 조각 수(다시 계획할 때). 돌려주는 값: 묶음 번호(묶음이 아니면 0)."""
    st = ctx.store
    multi = bool(gid) or len(new) > 1
    total = done_n + len(new)
    for k, t in enumerate(new, 1):
        cur = st.x("INSERT INTO tasks(path,start_line,end_line,issue_ids,status,attempts,note,grp,part,parts) "
                   "VALUES(?,?,?,?,?,?,?,?,?,?)",
                   (t["path"], t["la"], t["lb"], ",".join(str(x) for x in t["issue_ids"]), "pending", 0, "",
                    0, done_n + k if multi else None, total if multi else None))
        t["id"] = cur.lastrowid
        LOG6.trace("C21", "작업=%d 파일=%s 줄=%d~%d 이슈=%s 대상줄=%s 입력추정=%s 재처리조각=%s 기준수정반영=%d" % (
            t["id"], t["path"], t["la"], t["lb"], ",".join(str(x) for x in t["issue_ids"]),
            ",".join(str(l) for l, _i in (t.get("plan") or {}).get("members") or []), t.get("est_in"),
            bool(getattr(ctx, "_retry_phase_b", False)), len(t.get("view_edits") or [])))
        if multi:
            gid = gid or t["id"]
            t["group"], t["part"], t["parts"] = gid, done_n + k, total
            st.x("UPDATE tasks SET grp=? WHERE id=?", (gid, t["id"]))
    if multi and groups is not None:
        keep = [x for x in groups.get(gid, []) if x["part"] <= done_n]
        for x in keep:
            x["parts"] = total
            st.x("UPDATE tasks SET parts=? WHERE id=?", (total, x["id"]))
        groups[gid] = keep + new
    return gid if multi else 0


def plan_tasks(ctx, only_ids=None):
    """T3(llm) 이슈를 파일별로 모아, 가까운 것끼리 한 작업으로 묶고 프롬프트에 넣을 조각을 만든다.
    only_ids 를 주면 그 이슈만 계획한다(0.11.0: 영향 전파의 이슈)."""
    st, lim, llm = ctx.store, ctx.cfg["limits"], ctx.cfg["llm"]
    env_txt = "\n".join("- " + s for s in env_summary_lines(ctx.env))
    common = _common_guidance(ctx)
    tasks = []
    by_file = {}
    only = set(only_ids) if only_ids is not None else None
    for r in st.q("SELECT * FROM issues WHERE tier='T3' AND llm=1 AND status='open' ORDER BY path, start"):
        if only is not None and r["id"] not in only:
            continue
        by_file.setdefault(r["path"], []).append(r)
    for rel, issues in by_file.items():
        d = get_doc(ctx, rel)
        ids_all = [i["id"] for i in issues]
        if d.eol == "mixed":
            _mark_manual(ctx, ids_all, "줄끝이 섞인 파일은 sLLM 수정을 하지 않음")
            continue
        e0 = live_edits(ctx, rel, "snapshot")
        text1, _bad = apply_edits(d.text, e0)
        vE = _retry_view_edits(ctx, rel, text1)            # (0.14.1) 재처리 차례 B: 기준 실행의 수정(살아 있는 것)을 반영한 본문으로 조각을 만든다
        text_post = text1
        if vE:
            text1 = apply_edits(text1, vE)[0]                  # 조각은 고친 뒤의 모습. 받은 수정은 기록할 때 규칙 수정 반영 본문의 위치로 되돌린다
        ls1 = _line_starts(text1)
        big = []
        for b in st.q("SELECT start, end FROM big_inits WHERE path=?", (rel,)):
            s2, e2 = shift_pos(b["start"], e0), shift_pos(b["end"], e0)
            if vE and s2 is not None and e2 is not None:
                s2, e2 = shift_pos(s2, vE), shift_pos(e2, vE)
            if s2 is not None and e2 is not None:
                big.append((s2, e2))
        located = []
        for i in issues:
            p = shift_pos(i["start"], e0)
            if p is None:
                st.x("UPDATE issues SET status='skipped', note='규칙 수정 범위에 포함됨' WHERE id=?", (i["id"],))
                continue
            if vE:
                p = _view_pos_in(p, vE)                        # (0.14.2) 기준 실행이 고친 줄 안이면 그 고친 줄을 대상 줄로 둔다
            located.append((bisect.bisect_right(ls1, p), i))
        clusters = []
        for line, i in located:
            if clusters and line - clusters[-1][-1][0] <= lim["cluster_gap_lines"]:
                clusters[-1].append((line, i))
            else:
                clusters.append([(line, i)])
        # 참고 영역의 재료(규칙 수정을 반영한 본문 기준). 선언 찾기와 블록 판단에 쓴다
        struct1 = mask_preprocessor(mask_code(text1)[0])
        aux = {"ctx": ctx, "struct1": struct1, "blocks1": block_tree(_apply_brace_macros(struct1))[0],
               "limit": int(lim.get("ref_chars", 1500) or 0) if lim.get("ref_decl", True) else 0,
               "view_edits": vE, "view_post": text_post if vE else None}   # (0.14.1) 조각에 반영한 기준 실행의 수정과 반영 전 본문
        ctx._aux[rel] = aux
        # 독립 수정은 작업 하나의 크기에 상한을 둔다. 한 번의 실패가 미치는 범위를 줄이기 위한 것이다(14_확인... 2절)
        max_t, max_l = int(lim.get("task_max_targets", 8) or 0), int(lim.get("task_max_lines", 150) or 0)
        packs = []
        for cl in clusters:
            if (not max_t and not max_l) or any(_issue_coupled(ctx, i) for _l, i in cl):
                packs.append(cl)                             # 결합 수정(또는 상한을 끈 경우): 구간을 통째로 둔다
                continue
            cur = []
            for item in cl:
                if cur and ((max_t and len(cur) >= max_t) or (max_l and item[0] - cur[0][0] >= max_l)):
                    packs.append(cur)
                    cur = []
                cur.append(item)
            if cur:
                packs.append(cur)
        if len(packs) > len(clusters):
            LOG6.info("%s: 수정 지점 %d곳을 작업 %d건으로 나눔(작업당 지점 %d곳, %d줄 이내)" % (rel, len(located), len(packs), max_t, max_l))
        for cl in packs:
            t_first, t_last = cl[0][0], cl[-1][0]
            ids = [i["id"] for _l, i in cl]
            guidance = []
            near_text = text1[ls1[max(0, t_first - 26)]:(ls1[t_last + 25] if t_last + 25 < len(ls1) else len(text1))]   # 계약 발췌에 쓴다
            for _l, i in cl:
                g = ctx.rule_by_id.get(i["rule_id"], {}).get("guidance", "") or _request_guidance(ctx, i["rule_id"], near_text, rel)
                item = "- [%s] %s: %s" % (i["rule_id"], i["title"], g)
                if item not in guidance:
                    guidance.append(item)
            guidance += common
            fn = st.q("SELECT name, sig_start, body_start, start_line FROM functions WHERE path=? AND sig_start<=? AND end>? "
                      "ORDER BY sig_start DESC LIMIT 1", (rel, cl[0][1]["start"], cl[0][1]["start"]))
            task = None
            ctx_lines = lim["slice_context_lines"]
            for attempt_ctx in (ctx_lines, ctx_lines // 2, 5, 0):     # 주변 줄을 줄여 가며 한도에 맞춘다
                la, lb = max(1, t_first - attempt_ctx), min(len(ls1), t_last + attempt_ctx)
                task = _make_task(rel, d, text1, ls1, big, cl, la, lb, fn, guidance, env_txt, aux=aux)
                need = count_tokens(llm, ctx.system_prompt + ctx.user_template.format(extra="", feedback="", **task["fmt"]))
                if fits_limit(llm, need):
                    task["est_in"] = need
                    break
                task = None
            if task is not None and _est_out(task) > llm["max_output_tokens"] * 0.8:
                task = None                        # 응답이 출력 상한을 넘을 것 같으면 나눠 보낸다
            if task is None:
                parts = None
                if lim.get("chunk_enabled", True):
                    parts = plan_chunks(ctx, rel, d, text1, ls1, big, cl, fn, guidance, env_txt)
                if not parts:
                    why = ("조각이 토큰 한도를 넘고, 나눌 수 있는 문장 경계가 없음" if lim.get("chunk_enabled", True)
                           else "조각이 토큰 한도를 넘음(분할 순차를 끔)")
                    _mark_manual(ctx, ids, why)
                    LOG6.warn("%s %d~%d줄: 토큰 한도를 넘고 나눌 수 없어 수동 검토로 보냅니다" % (rel, t_first, t_last))
                    continue
                _register_tasks(ctx, parts)
                tasks.extend(parts)
                if len(parts) > 1:
                    LOG6.info("%s %d~%d줄: 한 번에 보낼 수 없어 %d조각으로 나눠 순서대로 처리합니다(분할 순차)"
                              % (rel, t_first, t_last, len(parts)))
                continue
            _register_tasks(ctx, [task])
            tasks.append(task)
    st.commit()
    return tasks


def _task_prompt(ctx, task):
    extra = ("\n[추가 정의]\n%s\n" % task["extra"]) if task["extra"] else ""
    extra += _retry_note(ctx, task)                        # (0.14.0) 재처리에서 사람이 고른 주제: 코멘트와 지난번 실패 사유
    fb_all = "\n".join(x for x in (task["feedback"], task.get("post_fb") or "") if x)    # 수정 뒤 검사의 결과(post_fb)는 재시도가 끝날 때까지 늘 붙인다
    fb = ("\n[이전 응답이 기각된 이유] 아래 문제를 고쳐 다시 답한다.\n%s\n" % fb_all) if fb_all else ""
    if task.get("ledger"):
        extra += "\n[앞 조각에서 바꾼 내용] 같은 이름과 방식으로 일관되게 고친다.\n%s\n" % task["ledger"]
    return ctx.user_template.format(extra=extra, feedback=fb, **task["fmt"])


def _replan(ctx, t, groups, why, split=False):
    """토큰 한도에 걸린 작업을 더 작게 다시 만든다. 같은 요청을 그대로 다시 보내지 않기 위한 것이다.
    일반 작업: 주변 줄을 줄여 보고, 안 되면 문장 경계에서 나눈다(분할 순차).
    분할 조각: 그 조각부터 남은 조각 전부를 지금의 보정값으로 다시 나눈다(앞에서 끝난 조각은 그대로 둔다).
    split=True(응답이 출력 상한에서 잘린 경우): 주변 줄을 줄여도 소용없으므로 수정 지점을 절반씩 나눈다.
    돌려주는 값: (대체 작업 목록, 대체되어 사라지는 옛 작업 번호 집합) 또는 None(더 줄일 수 없음)"""
    st, llm, lim = ctx.store, ctx.cfg["llm"], ctx.cfg["limits"]
    P = t["plan"]
    gid = t.get("group") or 0
    if gid:
        rest = [x for x in groups[gid] if x["part"] >= t["part"]]
        members = [m for x in rest for m in x["plan"]["members"]]
        done_n = t["part"] - 1
    else:
        rest, members, done_n = [t], P["members"], 0
    new = None
    if not gid and not split:
        for c in (lim["slice_context_lines"] // 2, 5, 0):
            la, lb = max(1, members[0][0] - c), min(len(t["ls1"]), members[-1][0] + c)
            if lb - la >= t["lb"] - t["la"]:
                continue                           # 지금보다 작아지지 않는 범위는 건너뛴다
            nt = _make_task(t["path"], P["d"], t["text1"], t["ls1"], P["big"], members, la, lb, P["fn"],
                            P["guidance"], P["env"], aux=P.get("aux"))
            nt["extra"], nt["ctx_rounds"] = t["extra"], t["ctx_rounds"]      # 보강해 둔 정의는 가져간다
            nt["forced"] = list(t.get("forced") or [])
            for k in ("post_fb", "post_round", "post_err"):    # 수정 뒤 검사의 재시도 중에 다시 나눈 작업도 재시도로 본다
                if t.get(k):
                    nt[k] = t[k]
            need = count_tokens(llm, ctx.system_prompt + _task_prompt(ctx, nt))
            if fits_limit(llm, need) and _est_out(nt) <= llm["max_output_tokens"] * 0.8:
                nt["est_in"] = need
                new = [nt]
                break
    if new is None:
        if not lim.get("chunk_enabled", True):
            return None
        max_targets = 0
        if split:
            max_targets = len(P["members"]) // 2
            if max_targets < 1:
                return None                        # 수정 지점이 하나뿐이면 더 나눌 수 없다
        new = plan_chunks(ctx, t["path"], P["d"], t["text1"], t["ls1"], P["big"], members, P["fn"], P["guidance"],
                          P["env"], max_targets=max_targets, la_min=t["la"] if gid else 0)
        if not new:
            return None
        if new[0]["la"] <= t["la"] and new[0]["lb"] >= t["lb"] and len(new[0]["issue_ids"]) >= len(t["issue_ids"]):
            return None                            # 나눠도 방금 보낸 것보다 작아지지 않는다
    for nt in new:                                         # (0.14.1) 재처리: 같은 본문(t["text1"])에서 나눴으므로 같은 반영 수정을 지닌다
        nt["view_edits"] = list(t.get("view_edits") or [])
        nt["view_post"] = t.get("view_post")
    for x in rest:
        st.x("UPDATE tasks SET status='replanned', note=? WHERE id=?", ("다시 계획함: " + why, x["id"]))
    _register_tasks(ctx, new, groups, gid, done_n)
    for nt in new:
        nt["over"] = t["over"]
    return new, {x["id"] for x in rest}


def _explain_no_calls(ctx, n_off):
    """수정 요청을 한 건도 보내지 않을 때 그 이유를 모아 로그와 보고서에 낸다(조용히 끝나지 않게 한다)."""
    st, why = ctx.store, []
    if n_off:
        why.append("환경 호환성 규칙의 sLLM 대상 %d건은 --compat-llm %d 이어서 보내지 않음(수동 검토 목록에 있음. 보내려면 --compat-llm 3)"
                   % (n_off, compat_level(ctx)))
    if not (ctx.request.get("asks_raw") or ctx.request.get("features")):
        why.append("요청문(--ask)과 요청 파일(--request)을 주지 않음")
    n_un = st.one("SELECT COUNT(*) FROM issues WHERE source='request' AND status='manual' "
                  "AND title IN ('요청을 분석하지 못함', '요청의 대상을 찾지 못함')") or 0
    if n_un:
        why.append("요청문 가운데 분석하지 못했거나 대상을 찾지 못한 것 %d건(out/ask_plan.json 과 manual_review.md 에 이유가 있음)" % n_un)
    for c in st.get_meta("contracts", []) or []:
        if c.get("type") == "array_to_struct" and c.get("applied") is False:
            why.append("배열 요청 %s 은(는) 적용하지 않음: %s" % (c["id"], " / ".join((c.get("reasons") or ["(이유 기록 없음)"])[:2])))
        elif c.get("type") == "array_to_struct":
            why.append("배열 요청 %s 은(는) 전부 규칙으로 바꿈(sLLM 에 맡길 사용처가 없음)" % c["id"])
        elif c.get("type") in ("buffer_fields", "record_group"):
            why.append(("구조 분석 요청 %s: 지역 병렬 배열의 묶음은 규칙으로만 처리함(sLLM 에 보내지 않는다)" % c["id"]) if c["type"] == "record_group" else
                       ("구조 분석 요청 %s: sLLM 에 맡길 자리가 없음(위치나 길이를 확정하지 못한 접근이 없거나, 필드 표를 줄 이름 있는 구조체 후보가 없거나, "
                        "요청에서 llm 을 껐다. 접근별 사유는 out/struct_scan.md)" % c["id"]))
        elif c.get("type") == "요청문(찾기)":
            why.append("요청 %s 은(는) 찾기 전용이라 수정 요청을 보내지 않음" % c["id"])
        elif c.get("type") == "요청문(환경 호환성)":
            why.append("요청 %s: 환경 호환성 변경은 요청문으로 처리하지 않음(규칙이 수행. sLLM 에 보내는 것은 --compat-llm 3)" % c["id"])
    if not why:
        why.append("규칙과 요청 어디에서도 sLLM 에 맡길 대상이 나오지 않음")
    st.set_meta("no_call_reasons", why)
    LOG6.warn("sLLM 에 수정 요청을 한 건도 보내지 않습니다. 이유:")
    for w in why:
        LOG6.warn("  - " + w)


# ---------------------------------------------------------------------------
# (0.11.1) 수정의 영향도(범위 제어, 영향 전파)와 수정 뒤 검사(컴파일 사전 검사, sLLM 재검토, 재시도). 37_설계_영향도.md
# 목적: 받은 수정이 바깥(다른 함수, 다른 파일)을 깨는지 위치가 아니라 내용(선언의 전후)으로 판정하고, 모드에 따라 막거나 함께 고친다.
#       sLLM 수정은 병합한 결과로 한 번 더 검사하고, 걸리면 오류를 붙여 정해진 횟수만큼 다시 고치게 한다.
# 한계: 글자 수준의 판정이다. 함수 본문 안의 수정이 다른 함수를 다르게 부르는 것(호출 쪽의 어긋남)은 보지 않는다.
#       같은 이름이 여러 곳에 정의된 것, 이름이 아닌 길로 불리는 것(함수 포인터, 콜백, 매크로)은 '판정 못 함'으로 두고 전파하지 않는다.
# ---------------------------------------------------------------------------
POST_RETRY_ROUNDS = 1          # 수정 뒤 검사(컴파일, sLLM 재검토)에서 걸린 sLLM 수정을 오류를 붙여 다시 고치게 하는 횟수(고정)
IMPACT_MAX_DEPTH = 2           # 영향 전파의 깊이 한도(처음 수정이 0. 전파한 수정이 또 선언을 바꾸면 +1)
IMPACT_MAX_FILES = 10          # 변경 묶음 하나가 고칠 수 있는 파일 수
IMPACT_MAX_SITES = 30          # 변경 묶음 하나가 고칠 수 있는 곳(영향받는 곳)의 수
IMPACT_MAX_TASKS = 20          # 변경 묶음 하나가 보낼 수 있는 전파 작업(sLLM 호출)의 수
IMPACT_MODES = ("report", "limit", "propagate")
IMPACT_KINDS = OrderedDict((("func", "함수 머리"), ("var", "전역 변수"), ("macro", "매크로"), ("typedef", "typedef"),
                            ("type", "구조체·클래스의 머리"), ("member", "구조체·클래스 멤버")))
IMPACT_PROPAGATE_KINDS = ("func", "var")   # 전파하는 종류. 나머지는 바뀌면 막거나(limit, propagate) 보고만(report) 한다
REVIEW_MAX_EDITS = 8           # sLLM 재검토 한 번에 보는 수정 수
REVIEW_RULE_EDITS = True       # 재검토에 규칙·요청사항 수정도 넣는가(수정 범위 모두). 규칙 수정이 많은 패키지는 호출이 크게 는다
REVIEW_CTX_LINES = 8           # 재검토 조각에서 수정 앞뒤로 보여 주는 줄 수
REVIEW_MAX_LINES = 150         # 재검토 조각 하나의 줄 수 상한
REVIEW_SYSTEM = ("너는 C++ 코드의 변경을 검토한다. 이미 들어간 변경이 새 컴파일 오류를 만들거나 지침과 어긋나는지만 본다. "
                 "확실한 것만 ERROR 로 적고, 확실하지 않으면 OK 로 둔다. 정해진 꼴로만 답한다.")
REVIEW_USER = """[환경]
{env}

[검토할 변경] 아래 변경은 이미 코드에 들어가 있다. 변경마다 두 가지만 본다.
1. 이 변경 때문에 새로 생기는 컴파일 오류(선언되지 않은 이름, 인자 수나 타입의 불일치, 없는 멤버, 괄호나 세미콜론)
2. 변경이 지침과 어긋나거나, 지침에 없는 동작을 바꿈
원래 코드에 있던 문제, 변경과 관계없는 줄, 코드 모양은 보지 않는다.
{edits}

[코드] {path} (변경이 들어간 뒤, {start_line}~{end_line}줄. 줄 앞의 숫자는 줄 번호다)
{code}

[답의 꼴] 변경마다 한 줄로만 답한다. 다른 말은 쓰지 않는다.
R1: OK
R2: ERROR 사유 한 줄
"""


def impact_mode(ctx):
    """--impact 의 값(report, limit, propagate). 명령줄(또는 처음 실행의 값), 설정 limits.impact_mode, report 순서"""
    v = (ctx.opts or {}).get("impact") or ctx.cfg["limits"].get("impact_mode") or "report"
    return v if v in IMPACT_MODES else "report"


def post_check_on(ctx):
    """--post-check 의 값. 명령줄(또는 처음 실행의 값), 설정 limits.post_check, 끔 순서"""
    v = (ctx.opts or {}).get("post_check")
    if v is None:
        v = ctx.cfg["limits"].get("post_check", False)
    return bool(v) and str(v).lower() not in ("false", "0", "no", "")


_NORM_TOK_RE = re.compile(r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|[A-Za-z_]\w*|\d[\w.]*|\S')


def _tok_norm(text):
    """주석과 공백을 무시한 토큰열. 선언의 전후가 같은지 볼 때 쓴다(문자열 리터럴과 매크로 사이의 공백 같은 것은 같다고 본다)."""
    return " ".join(_NORM_TOK_RE.findall(_strip_comments(text)))


def _scope_block(b, struct):
    """namespace, extern "C" 블록인가(그 안은 파일 범위로 본다)"""
    return b["kind"] == "container" and bool(re.match(r'\s*(?:namespace\b|extern\s*")', struct[b["head"]:b["open"]]))


def _decl_name(region, kind):
    """선언의 글에서 이름을 뽑는다. 못 뽑으면 빈 글"""
    s = " ".join(mask_code(region)[0].split())
    if kind == "macro":
        m = re.search(r"#\s*define\s+([A-Za-z_]\w*)", s)
        return m.group(1) if m else ""
    if kind == "typedef":
        m = re.search(r"\(\s*\*\s*([A-Za-z_]\w*)\s*\)", s) or re.search(r"([A-Za-z_]\w*)\s*(?:\[[^\]]*\]\s*)*;?\s*$", s.rstrip(";"))
        return m.group(1) if m else ""
    if kind == "func":
        m = re.search(r"((?:[A-Za-z_]\w*\s*::\s*)*~?[A-Za-z_]\w*)\s*\(", s)
        return re.sub(r"\s+", "", m.group(1)) if m else ""
    head = re.split(r"[=;{]", s)[0]
    head = re.sub(r"\[[^\]]*\]", "", head).strip().rstrip(",")
    m = re.search(r"([A-Za-z_]\w*)\s*$", head)
    return m.group(1) if m else ""


def _diff_span(text, start, end, after):
    """(0.13.1, 43) 수정(text[start:end] -> after)에서 실제로 다른 글의 범위(text 기준). 앞뒤의 같은 글을 떼어 낸다.
    글을 넣기만 했으면 넣은 자리 하나(ds == de)다."""
    src, aft = text[start:end], after or ""
    n = min(len(src), len(aft))
    p = 0
    while p < n and src[p] == aft[p]:
        p += 1
    q = 0
    while q < n - p and src[len(src) - 1 - q] == aft[len(aft) - 1 - q]:
        q += 1
    ds = start + p
    return ds, max(ds, end - q)


def _iface_change(text, struct, blocks, start, end, after):
    """수정 하나(text[start:end] -> after)가 인터페이스(다른 곳에서 이름으로 쓰는 선언)를 바꾸는지 본다.
    돌려주는 값: None(바뀌지 않음, 함수 본문 안) 또는 {"kind", "name", "before", "after", "a", "b"}. a, b 는 text 에서 선언의 범위다."""
    if not text[start:end].strip() and re.fullmatch(r"(?:[ \t]*#[^\n]*(?:\n|$))+", after or ""):
        return None                                           # (0.11.2) 전처리기 줄만 넣었다(include 등): 옆 선언의 변경이 아니다
    ls = text.rfind("\n", 0, start) + 1
    kind, a, b, name_pre = None, 0, 0, ""
    if re.match(r"[ \t]*#[ \t]*define\b", text[ls:ls + 200]):
        kind, a, b = "macro", ls, ls
        while True:                                            # 줄 이음(역슬래시)까지가 한 정의다
            nl = text.find("\n", b)
            if nl < 0:
                b = len(text)
                break
            b = nl + 1
            if not text[:nl].rstrip("\r").endswith("\\"):
                break
        b = max(b, end)
    else:
        fi = block_at(blocks, start, kinds=("func",))
        if fi >= 0 and end <= blocks[fi]["close"]:
            return None                                       # 함수 본문 안: 정의의 안쪽이라 인터페이스가 아니다
        ds, de = _diff_span(text, start, end, after)
        for blk in blocks:                                    # (0.13.1, 43) 수정 블록이 한 줄 함수의 머리까지 덮어도, 실제로 다른 글이 본문 안에만 있으면 본문 수정이다
            if blk["kind"] == "func" and blk["open"] < ds and de <= blk["close"]:
                return None
        for blk in blocks:                                    # 함수 머리(정의)
            if blk["kind"] == "func" and blk["head"] <= start <= blk["open"]:
                kind, a, b = "func", blk["head"], max(blk["open"], end)
                name_pre = blk["name"]
                break
        if kind is None:
            ci = -1
            for k, blk in enumerate(blocks):
                if blk["kind"] == "container" and not _scope_block(blk, struct) and blk["head"] <= start <= blk["close"]:
                    if ci < 0 or blk["head"] >= blocks[ci]["head"]:
                        ci = k
            if ci >= 0 and start <= blocks[ci]["open"]:
                kind, a, b = "type", blocks[ci]["head"], max(blocks[ci]["open"], end)
                name_pre = blocks[ci]["name"]
            else:
                lo = blocks[ci]["open"] + 1 if ci >= 0 else 0
                a = max(struct.rfind(c, lo, start) for c in ";{}") + 1
                a = max(a, lo)
                while True:                                    # 앞의 전처리기 줄(#pragma, #include 등)과 빈 줄은 선언이 아니다
                    m = re.match(r"[ \t\r\n]*#[^\n]*\n", text[a:start])
                    if not m:
                        break
                    a += m.end()
                semi = struct.find(";", max(start, end - 1))        # 수정이 끝나는 곳의 세미콜론까지가 한 선언이다
                b = len(text) if semi < 0 else semi + 1
                region = mask_code(text[a:b])[0]
                if ci >= 0:
                    kind = "member"
                elif re.search(r"\btypedef\b", region):
                    kind = "typedef"
                elif re.search(r"[A-Za-z_]\w*\s*\(", region) and not re.search(r"=\s*[^;]*\(", region):
                    kind = "func"
                else:
                    kind = "var"
                if ci >= 0:
                    name_pre = blocks[ci]["name"]
    before = text[a:b]
    after_reg = text[a:start] + after + text[end:b]
    if _tok_norm(before) == _tok_norm(after_reg):
        return None
    n_kind = "func" if (kind == "member" and re.search(r"[A-Za-z_]\w*\s*\(", mask_code(before)[0])) else kind
    name = _decl_name(before, n_kind) or _decl_name(after_reg, n_kind)
    if kind == "func" and name_pre:
        name = name_pre if "::" in name_pre or not name else name
    if kind == "member" and name_pre and name:
        name = "%s::%s" % (name_pre, name)
    elif kind == "type":
        name = name_pre or _decl_name(before, "var")
    if not name:
        return None
    return {"kind": kind, "name": name, "before": " ".join(before.split())[:300], "after": " ".join(after_reg.split())[:300],
            "a": a, "b": b, "member_func": n_kind == "func" and kind == "member"}


def _fn_spans(ctx, rel):
    """파일 rel 의 함수 범위 [(서명 시작, 본문 시작, 끝, 이름)]. 한 번만 읽는다."""
    c = getattr(ctx, "_fnsp", None)
    if c is None:
        c = ctx._fnsp = {}
    if rel not in c:
        c[rel] = [(r["sig_start"], r["body_start"], r["end"], r["name"])
                  for r in ctx.store.q("SELECT sig_start, body_start, end, name FROM functions WHERE path=? ORDER BY sig_start", (rel,))]
    return c[rel]


def _name_sites(ctx, short):
    """이름(짧은 이름)이 나오는 모든 곳(스냅샷 기준). [{"rel", "pos", "line", "kind": use/def/decl, "call", "member", "fn", "scope"}]
    use: 함수 본문 안, def: 함수 정의의 머리, decl: 그 밖(선언, 파일 범위, 구조체 안). 주석과 문자열 안은 뺀다."""
    c = getattr(ctx, "_nsites", None)
    if c is None:
        c = ctx._nsites = {}
    if short in c:
        return c[short]
    rx, out = re.compile(r"(?<![\w$])%s(?![\w$])" % re.escape(short)), []
    for r in ctx.store.q("SELECT path, status FROM files WHERE kind='source' ORDER BY path"):
        try:
            d = get_doc(ctx, r["path"])
        except Exception:
            continue
        if not d.ok or short not in d.text:
            continue
        code, spans = d.code, _fn_spans(ctx, r["path"])
        for m in rx.finditer(code):
            pos = m.start()
            kind, fn = "decl", ""
            for s0, b0, e0, nm in spans:
                if b0 <= pos < e0:
                    kind, fn = "use", nm
                    break
                if s0 <= pos < b0:
                    kind, fn = "def", nm
                    break
            prev = code[max(0, pos - 3):pos].rstrip()
            out.append({"rel": r["path"], "pos": pos, "line": d.line_of(pos), "kind": kind, "fn": fn, "scope": r["status"],
                        "call": code[m.end():m.end() + 60].lstrip().startswith("("),
                        "member": prev.endswith(".") or prev.endswith("->") or prev.endswith("::")})
    c[short] = out
    return out


def _shadowed(ctx, s, short):
    """쓰인 곳 s 에서 이름이 그 함수의 지역 변수나 인자를 가리키는가"""
    try:
        d = get_doc(ctx, s["rel"])
        semi = d.struct.find(";", s["pos"])                    # 그 문장의 끝 뒤에서 거꾸로 찾는다(그 자리가 지역 변수의 선언 자체일 수 있다)
        r = find_decl(d.struct, (semi + 1) if semi >= 0 else s["pos"], short)
    except Exception:
        return False
    return bool(r) and r.get("kind") in ("local", "param")


def _writable(ctx, rel):
    """도구가 고칠 수 있는 파일인가(같은 바이트로 다시 쓸 수 있는 소스이고, 제외·백업이 아니다). 처리 범위(--only)와는 따로 본다."""
    c = getattr(ctx, "_wr", None)
    if c is None:
        c = ctx._wr = {}
    if rel not in c:
        row = ctx.store.q("SELECT kind, status, roundtrip FROM files WHERE path=?", (rel,))
        c[rel] = bool(row) and row[0]["kind"] == "source" and bool(row[0]["roundtrip"]) and row[0]["status"] not in ("제외", "백업제외")
    return c[rel]


def _out_of_scope(ctx, rel):
    """--only, --exclude 로 정한 처리 범위 밖인가"""
    return not in_scope(rel, ctx.opts.get("only") or [], ctx.opts.get("exclude") or [])


def _export_names(ctx):
    """패키지 밖에서 쓸 수 있다고 표시된 이름: .def 파일의 EXPORTS, 예외 파일의 exports. 한 번만 만든다."""
    c = getattr(ctx, "_exports", None)
    if c is not None:
        return c
    c = set(str(x) for x in ((getattr(ctx, "exceptions", None) or {}).get("exports") or []))
    for r in ctx.store.q("SELECT path FROM files WHERE lower(path) LIKE '%.def'"):
        try:
            raw = read_bytes(ctx.snap(r["path"])).decode("latin-1")
        except Exception:
            continue
        sec = False
        for line in raw.splitlines():
            t = line.split(";")[0].strip()
            if re.match(r"^(EXPORTS)\b", t, re.I):
                sec = True
                t = t[7:].strip()
            elif re.match(r"^(LIBRARY|NAME|IMPORTS|SECTIONS|DESCRIPTION|HEAPSIZE|STACKSIZE|VERSION)\b", t, re.I):
                sec = False
            if sec and t:
                m = re.match(r"([A-Za-z_]\w*)", t)
                if m:
                    c.add(m.group(1))
    ctx._exports = c
    return c


def _includers(ctx):
    """(0.11.3) 헤더 -> 그 헤더에 include 로 닿는 소스(.c, .cpp 등 헤더가 아닌 파일)의 집합. 한 번 만든다."""
    m = getattr(ctx, "_incl_by", None)
    if m is None:
        m = ctx._incl_by = {}
        for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
            if r["path"].lower().endswith(_HEADER_EXT):
                continue
            for h in _inc_reach(ctx, r["path"]):
                if h != r["path"]:
                    m.setdefault(h, set()).add(r["path"])
    return m


def _file_projects(ctx, rel):
    """(0.11.3) 파일 rel 이 들어가는 링크 단위(프로젝트 파일)의 집합.
    소스는 그 파일을 실은 프로젝트. 헤더는 그 헤더에 include 로 닿는 소스들의 프로젝트(부르는 소스가 없으면 헤더를 실은 프로젝트).
    모르면 None: 어느 프로젝트에도 실리지 않은 소스, 프로젝트를 모르는 소스가 부르는 헤더(문서 43의 1-a: 모르면 막는다)"""
    c = getattr(ctx, "_fproj", None)
    if c is None:
        c = ctx._fproj = {}
    if rel in c:
        return c[rel]
    pa, out = _projects_all(ctx), None                        # (0.13.1, 45) 소스를 실은 프로젝트 모두
    if rel.lower().endswith(_HEADER_EXT):
        srcs = _includers(ctx).get(rel) or set()
        if srcs:
            ps = [pa.get(norm_rel(x).lower()) for x in srcs]
            out = None if any(not p for p in ps) else frozenset(p for x in ps for p in x)
        elif pa.get(norm_rel(rel).lower()):
            out = frozenset(pa[norm_rel(rel).lower()])
    elif pa.get(norm_rel(rel).lower()):
        out = frozenset(pa[norm_rel(rel).lower()])
    c[rel] = out
    return out


def _def_is_static(ctx, rel, sig_start, body_start):
    """함수 정의(functions 표의 한 줄)의 머리에 static 이 있는가"""
    try:
        d = get_doc(ctx, rel)
    except Exception:
        return False
    ls = d.code.rfind("\n", 0, sig_start) + 1
    return bool(re.search(r"\bstatic\b", d.code[ls:body_start]))


def _fn_scope(ctx, ch, rel, sites):
    """(0.11.3) 바뀐 자유 함수가 닿는 범위로 영향받는 곳과 같은 이름의 정의를 가른다.
      static 함수: 그 파일 안. 그 밖의 자유 함수: 그 파일이 들어가는 프로젝트(링크 단위) 안.
      다른 범위의 같은 이름은 다른 함수다(다른 파일의 static, 다른 프로젝트의 함수). 영향받는 곳에서 빼고 정의의 수에 넣지 않는다.
    돌려주는 값: None(범위를 모름. 예전처럼 패키지 전체로 본다) 또는
      {"label", "sites", "n_def", "others": [(경로, 줄)], "dropped": 뺀 곳의 수, "shared": [다른 프로젝트에도 들어가는 파일]}"""
    short = ch["name"].split("::")[-1]
    decl_txt = ch["before"] + " " + ch["after"]
    is_static = bool(re.search(r"\bstatic\b", decl_txt))
    if is_static and rel.lower().endswith(_HEADER_EXT):
        return None                                           # 헤더의 static: 부르는 파일마다 따로 생긴다. 가르지 않는다
    defs = ctx.store.q("SELECT path, name, sig_start, body_start, start_line FROM functions WHERE name=? OR name LIKE ? ORDER BY path, sig_start",
                       (short, "%::" + short))
    if is_static:
        unit, label = None, "파일 %s(static)" % rel
        mine = [r for r in defs if r["path"] == rel]
        others = [(r["path"], r["start_line"]) for r in defs if r["path"] != rel]
        kept = [s for s in sites if s["rel"] == rel]
        return {"label": label, "sites": kept, "n_def": len({(r["path"], r["name"]) for r in mine}) or 1, "others": others,
                "dropped": len(sites) - len(kept), "shared": []}
    unit = _file_projects(ctx, rel)
    if not unit:
        return None
    try:
        max_p = max(1, int(ctx.cfg["limits"].get("impact_max_projects", 2) or 2))
    except (TypeError, ValueError):
        max_p = 2
    for _k in range(3):                                        # (0.12.2, 8) 공용 헤더를 거쳐 닿는 프로젝트를 범위에 더한다(한도 max_p)
        more = set(unit)
        for s0 in sites:
            fp = _file_projects(ctx, s0["rel"])
            if fp and fp & unit and s0["rel"].lower().endswith(_HEADER_EXT):
                more |= fp
        if more == set(unit) or len(more) > max_p:
            break
        unit = frozenset(more)
    statics = set()                                            # 같은 프로젝트 안이라도 자기 static 정의가 있는 파일의 같은 이름은 그 static 이다
    n_def, mine_keys, others, per_p = 0, set(), [], {}
    for r in defs:
        fp = _file_projects(ctx, r["path"])
        if fp is None:
            return None                                       # 정의가 든 파일의 소속을 모른다(1-a: 모르면 막는다)
        free = "::" not in r["name"]
        if not (fp & unit):
            others.append((r["path"], r["start_line"]))
            continue
        if free and r["path"] != rel and _def_is_static(ctx, r["path"], r["sig_start"], r["body_start"]):
            statics.add(r["path"])
            others.append((r["path"], r["start_line"]))
            continue
        if (r["path"], r["name"]) not in mine_keys:
            mine_keys.add((r["path"], r["name"]))
            for pj in fp & unit:                               # 프로젝트마다 센다(공용 헤더의 함수는 프로젝트마다 정의가 하나씩 있다)
                per_p[pj] = per_p.get(pj, 0) + 1
    n_def = max(per_p.values()) if per_p else 0
    kept, shared = [], set()
    for s in sites:
        fp = _file_projects(ctx, s["rel"])
        if fp is None:
            return None                                       # 영향받을 수 있는 파일의 소속을 모른다
        if not (fp & unit) or s["rel"] in statics:
            continue
        if fp - unit:
            shared.add(s["rel"])
        kept.append(s)
    return {"label": "프로젝트 %s" % ", ".join(sorted(unit)) + (" (공용 헤더를 거쳐 함께 봄)" if len(unit) > len(_file_projects(ctx, rel) or ()) else ""),
            "sites": kept, "n_def": max(n_def, 1), "others": others,
            "dropped": len(sites) - len(kept), "shared": sorted(shared)}


def _fgrp_note(ctx, t, edits, results):
    """(0.11.3, 1-b 나) propagate: 요청(ASK-…)이 바꾼 함수 머리를 (요청, 이름)으로 모은다. results: [(블록 번호, ch, ev, 기각 여부)]
    같은 작업의 앞 기록은 이번 답으로 바꾼다(작업은 한 번 들어오면 계속 구성원이다)."""
    if t.get("depth"):
        return
    rids = sorted({r["rule_id"] for r in ctx.store.q("SELECT rule_id FROM issues WHERE id IN (%s)" % ",".join(str(int(x)) for x in t["issue_ids"]))
                   if (r["rule_id"] or "").startswith("ASK-")}) if t.get("issue_ids") else []
    if not rids:
        return
    g = ctx.__dict__.setdefault("_fgrp", OrderedDict())
    for key in g:
        if key[0] in rids and t["id"] in g[key]:
            g[key][t["id"]] = []
    for k, ch, ev, bad in results:
        if ch["kind"] != "func" or ch.get("member_func"):
            continue
        short = ch["name"].split("::")[-1]
        for rid in rids:
            g.setdefault((rid, short), OrderedDict()).setdefault(t["id"], []).append(
                {"path": t["path"], "line": ev.get("line", 0), "after": edits[k]["after"], "bad": bad, "scope": ev.get("scope") or "범위 모름",
                 "key": _scope_key(ctx, t["path"], ch["before"]), "before": ch["before"], "head": ch["after"]})


def _fgrp_settle(ctx):
    """(0.11.3, 1-b 나) propagate: 한 요청이 같은 이름 함수의 머리를 여러 곳(다른 파일의 static, 다른 프로젝트, 선언과 정의)에서 바꿨는데
    그 가운데 하나라도 들어가지 못했으면, 그 요청의 그 이름 변경을 모두 뺀다(요청이 일부만 적용되지 않게). 돌려주는 값: 뺀 작업 수"""
    if impact_mode(ctx) != "propagate":
        return 0
    st, n = ctx.store, 0
    for (rid, short), mem in (getattr(ctx, "_fgrp", None) or {}).items():
        if len(mem) < 2:
            continue
        status = {}
        for tid, recs in mem.items():
            ts = st.one("SELECT status FROM tasks WHERE id=?", (tid,)) or ""
            cs = (ctx._all_tasks.get(tid) or {}).get("cset") if getattr(ctx, "_all_tasks", None) else None
            failed = ts in ("manual", "cancelled") or bool(cs and (ctx._csets.get(cs) or {}).get("failed"))
            if not failed:
                if not recs or any(r["bad"] for r in recs):
                    failed = True
                else:
                    live = {r["after"] for r in st.q("SELECT after FROM edits WHERE origin='llm' AND ref=? AND status IN (?,?,?,?)", ("task%d" % tid,) + _LIVE)}
                    failed = any(r["after"] not in live for r in recs)
            status[tid] = failed
        bad = [tid for tid, f in status.items() if f]
        if not bad or len(bad) == len(status):
            continue                                           # 모두 들어갔거나 모두 빠졌다
        where = ", ".join("%s(task%d)" % (ctx._all_tasks[tid]["path"] if tid in getattr(ctx, "_all_tasks", {}) else "?", tid) for tid in bad[:3])
        why = ("같은 요청(%s)이 바꾼 같은 이름 함수 %s 가운데 %s 의 변경이 들어가지 못해 이 요청의 %s 변경을 모두 뺀다(요청이 일부만 적용되지 않게. 문서 43의 1-b)"
               % (rid, short, where, short))
        for tid, f in status.items():
            if f:
                continue
            cs = (ctx._all_tasks.get(tid) or {}).get("cset")
            if cs and cs in ctx._csets and not ctx._csets[cs]["failed"]:
                _cset_fail(ctx, cs, why)
            else:
                _drop_named(ctx, tid, {short}, why)            # (0.11.5) 그 이름을 건드린 수정만
            n += 1
        st.commit()
        ctx.__dict__.setdefault("_fgrp_dropped", []).append(why)
        LOG6.warn(why)
    return n


# ---- (0.11.4) C1: 인자의 종류(문자열, 수, 0, 주소)로 묶이는 선언을 가린다 ----------------------------------
_KIND_NUM_T = re.compile(r"^(?:const\s+)?(?:(?:unsigned|signed)\s+)?(?:int|long(?:\s+long)?|short|char|float|double|bool|BOOL|BYTE|WORD|DWORD|UINT|ULONG|LONG|"
                         r"INT|SHORT|USHORT|UCHAR|CHAR|size_t|ssize_t|time_t|__int64|INT_PTR|UINT_PTR|LONG_PTR|DWORD_PTR|WPARAM|LPARAM|"
                         r"int8_t|int16_t|int32_t|int64_t|uint8_t|uint16_t|uint32_t|uint64_t|unsigned|signed)$")
_KIND_STR_T = re.compile(r"^(?:const\s+)?(?:char|TCHAR|wchar_t|WCHAR|_TCHAR)\s*\*$|^(?:LPCSTR|LPSTR|LPCTSTR|LPTSTR|LPCWSTR|LPWSTR|PCSTR|PSTR|PCTSTR|PTSTR)$|"
                         r"^(?:const\s+)?(?:CString|CStringA|CStringW|std::string|std::wstring|string|wstring)\s*&?$")


def _param_kind(ptype):
    """인자 타입의 종류: num(정수·실수), str(문자열을 받음), vptr(void*), ptr(그 밖의 포인터), None(모름: 참조, 클래스, 모르는 typedef)"""
    t = " ".join((ptype or "").replace("*", " * ").split()).replace(" *", "*")
    if not t or t == "...":
        return None
    if _KIND_STR_T.match(t):
        return "str"
    if re.match(r"^(?:const\s+)?void\s*\*$|^(?:LPVOID|LPCVOID|PVOID)$", t):
        return "vptr"
    if t.endswith("*"):
        return "ptr"
    if _KIND_NUM_T.match(t):
        return "num"
    return None


def _var_kind(info):
    """(0.12.3, C-12) find_decl 이 찾은 변수 선언의 종류: num, cstr(char 포인터·배열), ptr(그 밖의 포인터·배열), str(CString 등), None(모름)"""
    if not info or info.get("kind") not in ("local", "param"):
        return None
    txt = " ".join((info.get("text") or "").split())
    m = re.match(r"^(?:(?:const|static|volatile|register|unsigned|signed)\s+)*([A-Za-z_]\w*(?:\s*::\s*\w+)*)", txt)
    if not m:
        return None
    base = m.group(1)
    if info.get("is_array") or info.get("is_pointer"):
        return "cstr" if base in ("char", "TCHAR", "wchar_t", "WCHAR", "CHAR", "_TCHAR") else "ptr"
    if re.fullmatch(r"(?:CString|CStringA|CStringW|std::string|std::wstring|string|wstring)", base):
        return "str"
    if re.fullmatch(r"(?:LPCSTR|LPSTR|LPCTSTR|LPTSTR|LPCWSTR|LPWSTR|PCSTR|PSTR|PCTSTR|PTSTR)", base):
        return "cstr"
    if _KIND_NUM_T.match(base) or base in ("unsigned", "signed"):
        return "num"
    return None


def _arg_kind(a, typeof=None):
    """(0.12.3) typeof(이름) 이 있으면 맨 이름 하나인 인자는 그 변수의 선언으로 종류를 정한다(C-12)"""
    a0 = " ".join((a or "").split())
    if typeof is not None and re.fullmatch(r"[A-Za-z_]\w*", a0) and a0 not in ("NULL", "nullptr", "TRUE", "FALSE", "true", "false", "__LINE__"):
        k = typeof(a0)
        if k:
            return k
    return _arg_kind0(a)


def _arg_kind0(a):
    """호출 인자 글 하나의 종류: str(문자열 리터럴), zero(0, NULL, nullptr), num(그 밖의 수 리터럴, sizeof, __LINE__), addr(&이름), None(모름)"""
    a = " ".join((a or "").split())
    if re.fullmatch(r'(?:L|_T\(|TEXT\()?\s*"(?:[^"\\]|\\.)*"\s*\)?(?:\s*"(?:[^"\\]|\\.)*")*', a):
        return "str"
    if re.fullmatch(r"0|NULL|nullptr|0L|0U", a):
        return "zero"
    if re.fullmatch(r"[-+]?(?:0[xX][0-9A-Fa-f]+|\d+(?:\.\d*)?(?:[eE][-+]?\d+)?)[uUlLfF]*|'(?:[^'\\]|\\.)+'|sizeof\s*\(.*\)|__LINE__|TRUE|FALSE|true|false", a):
        return "num"
    if re.fullmatch(r"&\s*[A-Za-z_][\w.\->\[\]]*", a):
        return "addr"
    return None


def _kind_ok(ak, pk):
    """인자 종류 ak 를 인자 타입 종류 pk 에 넘길 수 있는가(모르면 된다고 본다)"""
    if ak is None or pk is None:
        return True
    if ak == "zero":
        return True
    if ak == "str":
        return pk in ("str", "vptr")
    if ak == "num":
        return pk == "num"
    if ak == "addr":
        return pk in ("ptr", "vptr", "str")
    if ak == "cstr":                                           # (0.12.3) char 포인터·배열 변수
        return pk in ("str", "vptr", "ptr")
    if ak == "ptr":
        return pk in ("ptr", "vptr")
    return True


def _call_args(call_text):
    """호출 글 f(a, b) 의 인자 글 목록"""
    op = call_text.find("(")
    cl = call_text.rfind(")")
    if op < 0 or cl < op:
        return []
    inner = call_text[op + 1:cl]
    return [] if not inner.strip() else [inner[a:b].strip() for a, b in _sx_split(inner, 0, len(inner))]


def _kind_bind(call_text, n, sigs, ti=5, lo=0, hi=1, typeof=None):
    """호출(인자 n 개)이 묶일 수 있는 선언들. 인자 수가 맞고 인자의 종류가 어긋나지 않는 것. sigs 의 타입 묶음은 ti 번째, 최소·최대 인자 수는 lo, hi 번째"""
    args = _call_args(call_text)
    out = []
    for s in sigs:
        if not (s[lo] <= n <= s[hi]):
            continue
        types = s[ti] or ()
        if all(_kind_ok(_arg_kind(args[i], typeof), _param_kind(types[i]) if i < len(types) else None) for i in range(min(len(args), len(types)))):
            out.append(s)
    return out


# ---- (0.11.4) A1(다): 같은 요청이 같은 이름 함수를 다른 범위에서 바꿨는데 이 범위는 고치지 않은 것을 한 번 더 묻는다 ----------
SCOPE_ASK_MAX = 10             # 범위 확인 물음의 최대 작업 수 기본값(limits.scope_ask_max 로 바꾼다. 넘는 범위는 답이 애매한 것으로 본다)
SCOPE_NA_TOKEN = "NOT_APPLICABLE"   # (0.11.5) 범위 확인 물음에서 "이 함수는 해당하지 않음"을 알리는 줄 머리의 표지(NO_CHANGE, NEED_CONTEXT 와 같은 꼴)
_SCOPE_NA_RX = re.compile(r"(?m)^[ \t>*-]*(?:%s|해당\s*없음)[ \t]*[:：][ \t]*(\S[^\n]*)$" % SCOPE_NA_TOKEN)


def _scope_na_reason(content):
    """(0.11.5) 범위 확인 답에서 '해당 없음'의 이유. 수정 블록 안의 글은 보지 않는다. 줄 머리의 표지(NOT_APPLICABLE: 또는 해당 없음:)만 읽는다. 없으면 None"""
    rest = _SR_RE.sub("", content or "")
    m = _SCOPE_NA_RX.search(rest)
    return m.group(1).strip() if m else None


def _scope_ask_max(ctx):
    try:
        return max(0, int(ctx.cfg["limits"].get("scope_ask_max", SCOPE_ASK_MAX)))
    except (TypeError, ValueError):
        return SCOPE_ASK_MAX


def _scope_key(ctx, rel, line_text):
    """같은 이름 함수의 범위 열쇠: static 이면 ("file", 경로), 그 밖은 ("proj", 프로젝트 집합). 모르면 None"""
    if re.search(r"\bstatic\b", line_text):
        return None if rel.lower().endswith(_HEADER_EXT) else ("file", rel)
    fp = _file_projects(ctx, rel)
    return ("proj", fp) if fp else None


def _scope_missing(ctx, all_tasks):
    """요청(ASK-…)이 대상으로 잡은 같은 이름 함수의 선언·정의 줄 가운데, 그 범위에서 머리를 바꾼 작업이 없는 것.
    돌려주는 값: [{"rid", "short", "tid", "path", "line", "text", "label", "done": [바꾼 곳의 (경로, 전, 후)]}]
    같은 요청이 그 이름의 머리를 어디서도 바꾸지 않았으면(요청이 머리를 바꾸는 것이 아니면) 보지 않는다."""
    st, out = ctx.store, []
    grp = getattr(ctx, "_fgrp", None) or {}
    for (rid, short), mem in grp.items():
        done, cover = [], set()
        for tid, recs in mem.items():
            live = {r["after"] for r in st.q("SELECT after FROM edits WHERE origin='llm' AND ref=? AND status IN (?,?,?,?)", ("task%d" % tid,) + _LIVE)}
            for r in recs:
                if not r["bad"] and r["after"] in live:
                    done.append((r["path"], r.get("before", ""), r.get("head", "")))
                    if r.get("key"):
                        cover.add(r["key"])
        if not done:
            continue
        for iss in st.q("SELECT id, path, line FROM issues WHERE rule_id=? ORDER BY path, line", (rid,)):
            try:
                d = get_doc(ctx, iss["path"])
                ln = d.text.split("\n")[iss["line"] - 1] if 0 < iss["line"] <= d.text.count("\n") + 1 else ""
            except Exception:
                continue
            if not ln or not _decl_types_in(ln, short):
                continue                                       # 이 줄은 그 이름의 선언·정의 머리가 아니다
            key = _scope_key(ctx, iss["path"], ln)
            if key is None or key in cover:
                continue
            if any(_decl_types_in(e["before"] or "", short) != _decl_types_in(e["after"] or "", short)
                   for e in st.q("SELECT before, after FROM edits WHERE path=? AND origin='llm' AND status IN (?,?,?,?)", (iss["path"],) + _LIVE)):
                continue                                       # (0.12.2) 그 파일의 머리를 다른 작업(전파 등)이 이미 바꿨다                                       # 범위를 모르거나(1-a), 이미 바꾼 범위다(선언·정의의 짝은 정합 검사가 본다)
            tid = next((t["id"] for t in sorted(all_tasks.values(), key=lambda x: -x["id"]) if iss["id"] in (t.get("issue_ids") or []) and not t.get("depth")), None)
            if tid is None or tid in mem:
                continue                                       # 그 작업이 머리를 바꾸려다 실패했다: 1-b 가 다룬다
            out.append({"rid": rid, "short": short, "tid": tid, "iid": iss["id"], "path": iss["path"], "line": iss["line"], "text": " ".join(ln.split()),
                        "label": ("파일 %s(static)" % key[1]) if key[0] == "file" else "프로젝트 %s" % ", ".join(sorted(key[1])), "done": done})
    return out


def _scope_ask(ctx, all_tasks):
    """(A1 다, propagate) _scope_missing 의 범위를 그 작업에 전용 물음으로 한 번 더 보낸다. 돌려주는 값: 다시 보낼 작업 목록"""
    if impact_mode(ctx) != "propagate":
        return []
    if getattr(ctx, "_scope_asked", False):
        return _scope_reask(ctx, all_tasks)                    # (0.11.5) 두 번째: 답이 애매한 것만 형식을 다시 묻는다(한 번)
    ctx._scope_asked = True
    st, miss = ctx.store, _scope_missing(ctx, all_tasks)
    if not miss:
        return []
    by_t = OrderedDict()
    for x in miss:
        by_t.setdefault(x["tid"], []).append(x)
    out = []
    for k, (tid, xs) in enumerate(by_t.items()):
        t = all_tasks.get(tid)
        if t is None:
            continue
        if k >= _scope_ask_max(ctx):                           # 한도 밖: 묻지 않고 답이 애매한 것으로 친다(1-b 로 함께 빠진다)
            for x in xs:
                ctx._scope_q.append(dict(x, state="limit"))
            continue
        lines = []
        for x in xs:
            ex = "; ".join("%s: %s -> %s" % (p, b, a) for p, b, a in x["done"][:2])
            lines.append("- 같은 요청이 같은 이름의 함수 %s 를 다른 범위에서 이렇게 바꿨다: %s\n"
                         "  이 조각의 %s(%d줄: %s)는 범위(%s)가 달라 다른 함수다. 요청이 이 함수에도 해당하는지 판단한다.\n"
                         "  해당하면 같은 뜻으로 이 함수의 머리와 이 조각의 쓰임을 고친다. 해당하지 않으면 이 함수의 머리와 쓰임은 고치지 않고(이 조각의 다른 지침은 그대로 따른다), "
                         "답의 끝에 %s: 이유 를 한 줄로 쓴다(줄의 맨 앞에 %s 와 콜론. 고칠 줄이 하나도 없으면 NO_CHANGE 다음 줄에)."
                         % (x["short"], ex, x["short"], x["line"], x["text"][:120], x["label"], SCOPE_NA_TOKEN, SCOPE_NA_TOKEN))
        n_prev = st.one("SELECT COUNT(*) FROM edits WHERE origin='llm' AND ref=? AND status IN (?,?,?,?)", ("task%d" % tid,) + _LIVE) or 0
        _reopen_task(ctx, t, "같은 요청의 다른 범위를 확인하려고 다시 물음(이 수정은 새 답으로 바꾼다)", "같은 요청의 다른 범위 확인")
        t["scope_q"] = xs
        t["feedback"] = ""
        t["post_fb"] = "[같은 요청의 다른 범위]\n" + "\n".join(lines)
        for x in xs:
            ctx._scope_q.append(dict(x, state="asked", n_prev=n_prev))
        out.append(t)
    st.commit()
    if out:
        LOG6.info("같은 요청의 다른 범위: 요청이 다른 범위의 같은 이름 함수만 바꾼 작업 %d건을 전용 물음으로 다시 보냅니다(범위 %d곳)" % (len(out), len(miss)))
    return out


def _scope_reask(ctx, all_tasks):
    """(0.11.5) 범위 확인 물음의 답이 애매한(머리를 바꾸지도, NOT_APPLICABLE 줄을 쓰지도 않은) 작업에 형식만 한 번 더 묻는다. 돌려주는 값: 다시 보낼 작업"""
    if getattr(ctx, "_scope_reasked", False):
        return []
    ctx._scope_reasked = True
    st, grp, out = ctx.store, getattr(ctx, "_fgrp", None) or {}, []
    for tid in OrderedDict.fromkeys(x["tid"] for x in ctx._scope_q if x["state"] == "asked"):
        t = all_tasks.get(tid)
        xs = [x for x in ctx._scope_q if x["tid"] == tid and x["state"] == "asked"]
        if t is None or any(grp.get((x["rid"], x["short"]), {}).get(tid) for x in xs) or _scope_na_reason(t.get("last_content")):
            continue                                           # 머리를 바꿨거나 이유를 썼다: 다시 묻지 않는다
        _reopen_task(ctx, t, "같은 요청의 다른 범위 확인: 형식을 다시 물음(이 수정은 새 답으로 바꾼다)", "같은 요청의 다른 범위 확인(형식 다시)")
        t["feedback"] = ("- 앞의 답에서 이 함수(%s)를 고쳤는지, 해당하지 않는지 알 수 없었다. 둘 가운데 하나로만 답한다: "
                         "해당하면 머리와 쓰임을 고친 수정 블록, 해당하지 않으면 줄의 맨 앞에 %s: 이유 한 줄."
                         % (", ".join(sorted({x["short"] for x in xs})), SCOPE_NA_TOKEN))
        for x in xs:
            x["reasked"] = True
        out.append(t)
    st.commit()
    if out:
        LOG6.info("같은 요청의 다른 범위: 답이 애매한 작업 %d건에 형식을 한 번 더 묻습니다" % len(out))
    return out


def _scope_settle(ctx):
    """(A1 다) 범위 확인 물음의 답을 정리한다(_fgrp_settle 앞). 머리를 바꿨으면 1-b 의 구성원이 된다(_fgrp_note).
    '해당 없음: 이유' 이면 다른 범위의 변경은 그대로 두고 이유를 적는다. 그 밖(고치지 않음, 형식이 다름, 실패, 한도)은 1-b 처럼 함께 뺀다."""
    st = ctx.store
    grp = getattr(ctx, "_fgrp", None) or {}
    for x in getattr(ctx, "_scope_q", []) or []:
        t = (getattr(ctx, "_all_tasks", {}) or {}).get(x["tid"]) or {}
        mem = grp.setdefault((x["rid"], x["short"]), OrderedDict())
        if x["state"] == "asked" and mem.get(x["tid"]):
            x["state"], x["result"] = "changed", "머리를 바꿈(묶음에 넣음)"
            continue
        na = _scope_na_reason(t.get("last_content"))
        if x["state"] == "asked" and na:
            x["state"], x["result"] = "na", "해당 없음: " + na[:200] + (" (형식을 다시 물은 뒤)" if x.get("reasked") else "")
            note = "같은 요청(%s)이 다른 범위의 %s 를 바꿨고, 이 범위(%s)는 sLLM 이 해당 없음으로 답함: %s. 사람이 확인한다" % (x["rid"], x["short"], x["label"], na[:200])
            st.x("UPDATE issues SET status='manual', note=? WHERE id=?", (note[:600], x["iid"]))
            continue
        why = {"asked": "답이 애매함(머리를 바꾸지도, %s: 이유를 쓰지도 않음%s)" % (SCOPE_NA_TOKEN, ". 형식을 다시 물은 뒤에도" if x.get("reasked") else ""),
               "limit": "물음 한도(%d건, limits.scope_ask_max) 밖" % _scope_ask_max(ctx)}.get(x["state"], x["state"])
        x["state"], x["result"] = "unclear", why
        mem[x["tid"]] = []                                     # 실패한 구성원으로 넣는다: _fgrp_settle 이 같은 요청의 그 이름 변경을 모두 뺀다
        _drop_named(ctx, x["tid"], {x["short"]}, "같은 요청의 다른 범위 확인: %s. 이 요청의 %s 변경을 함께 뺀다(문서 44의 A1)" % (why, x["short"]))
        st.x("UPDATE issues SET status='manual', note=? WHERE id=?",
             (("같은 요청(%s)의 다른 범위(%s) 확인: %s. 이 요청의 %s 변경을 모두 뺀다(문서 44의 A1)" % (x["rid"], x["label"], why, x["short"]))[:600], x["iid"]))
    st.commit()


def _scope_report_lines(ctx):
    """impact.md 에 붙일 '같은 요청의 다른 범위' 절(report·limit 은 묻지 않고 적기만 한다)"""
    qs = getattr(ctx, "_scope_q", []) or []
    if impact_mode(ctx) != "propagate":
        try:
            qs = [dict(x, result="묻지 않음(--impact %s 는 적기만 함)" % impact_mode(ctx)) for x in _scope_missing(ctx, getattr(ctx, "_all_tasks", {}) or {})]
        except Exception as ex:
            LOG6.debug("같은 요청의 다른 범위를 찾지 못함(%s)" % ex)
            qs = []
    if not qs:
        return []
    L = ["", "## 같은 요청이 고치지 않은 같은 이름 함수의 범위(0.11.4)", "",
         "요청이 같은 이름의 함수를 한 범위에서 바꿨는데 다른 범위의 같은 이름 함수는 고치지 않은 곳이다. "
         "propagate 는 그 범위를 한 번 더 묻는다(해당하면 고침, 'NOT_APPLICABLE: 이유'면 그대로, 애매하면 형식만 한 번 더 묻고, 그래도 애매하면 그 요청의 그 이름 변경을 모두 뺌).", ""]
    L += _table(["요청", "함수", "파일:줄", "범위", "결과"], [(x["rid"], x["short"], "%s:%d" % (x["path"], x["line"]), x["label"], x.get("result") or x["state"]) for x in qs])
    return L


def _impact_eval(ctx, ch, rel, text, blocks, e0, own_spans):
    """인터페이스 변경 하나의 영향받는 곳과 막을 사유. 돌려주는 값: {"sites", "files", "block": [사유], "doubt": [판정 못 한 까닭]}
    own_spans: 같은 파일에서 이 작업의 수정이 덮은 범위(text 기준). 그 안의 쓰임은 이미 함께 바뀐 것으로 본다."""
    short = ch["name"].split("::")[-1]
    left, block, doubt = [], [], []
    for s in _name_sites(ctx, short):
        if s["rel"] == rel:
            p = shift_pos(s["pos"], e0) if e0 else s["pos"]
            if p is None or ch["a"] <= p < ch["b"] or any(x <= p < y for x, y in own_spans):
                continue
        if s["kind"] == "use" and not s["member"] and ch["kind"] in ("var", "func", "typedef", "macro") and _shadowed(ctx, s, short):
            continue                                          # 그 함수 안에서 같은 이름을 지역 변수나 인자로 선언했다(다른 것이다)
        if s["kind"] == "def" and ch["kind"] == "var" and s["fn"].split("::")[-1] != short:
            continue                                          # 다른 함수의 머리에 나온 같은 이름: 그 함수의 인자다
        if ch["kind"] == "member" and not ch.get("member_func") and s["kind"] == "use" and not s["member"]:
            if not s["fn"] or not s["fn"].startswith(ch["name"].split("::")[0] + "::"):
                continue                                      # 멤버 이름과 같은 지역 이름일 가능성이 크다(바깥 함수의 맨 이름)
        left.append(s)
    scope = None
    if ch["kind"] == "func" and not ch.get("member_func"):
        try:
            scope = _fn_scope(ctx, ch, rel, left)              # (0.11.3) 같은 이름의 다른 함수(다른 파일의 static, 다른 프로젝트)를 가른다
        except Exception as ex:
            LOG6.debug("%s: 함수 %s 의 범위를 가르지 못함(%s)" % (rel, ch["name"], ex))
        if scope:
            left = scope["sites"]
    files = sorted({s["rel"] for s in left})
    decl_txt = ch["before"] + " " + ch["after"]
    in_c = False
    for blk in blocks:
        if blk["kind"] == "container" and blk["head"] <= ch["a"] < blk["close"] and re.match(r'\s*extern\s*"C"', text[blk["head"]:blk["open"]]):
            in_c = True
    if re.search(r"__declspec\s*\(\s*dll(?:export|import)\s*\)|\bextern\s*\"C\"", decl_txt) or in_c or short in _export_names(ctx):
        block.append("패키지 밖에서 쓰는 인터페이스(dllexport, extern \"C\", .def, 예외 파일의 exports)")
    if ch["kind"] in ("func",) or ch.get("member_func"):
        if scope:
            n_def = scope["n_def"]
            if n_def > 1:
                doubt.append("같은 범위(%s)에 같은 이름의 함수 정의가 %d곳(오버로드나 다른 클래스의 같은 이름을 가르지 못함)" % (scope["label"], n_def))
            if scope["shared"]:
                doubt.append("영향받는 파일이 다른 프로젝트에도 들어감(%s)" % ", ".join(scope["shared"][:3]))
        else:
            n_def = ctx.store.one("SELECT COUNT(DISTINCT path || ':' || name) FROM functions WHERE name=? OR name LIKE ?", (short, "%::" + short)) or 0
            if n_def > 1:
                doubt.append("같은 이름의 함수 정의가 %d곳(오버로드나 다른 클래스의 같은 이름을 가르지 못함. 파일이 어느 프로젝트에 드는지 몰라 범위로 가르지 못함)" % n_def)
        if any(s["kind"] == "use" and not s["call"] and not s["member"] for s in left):
            doubt.append("호출이 아닌 꼴로 쓰는 곳이 있음(함수 포인터, 콜백 등록)")
        if re.search(r"\bvirtual\b", decl_txt):
            doubt.append("가상 함수(재정의를 모두 찾았는지 확인할 수 없음)")
        if not left and ch["kind"] == "func" and not re.search(r"\bstatic\b", decl_txt):
            doubt.append("이름으로 부르는 곳이 보이지 않음(콜백이거나 패키지 밖에서 부를 수 있음)")
    elif ch["kind"] == "var":
        n_g = len([x for x in (_global_index(ctx).get(short) or []) if not x[1].startswith("extern")])
        if n_g > 1:
            doubt.append("같은 이름의 전역 변수 정의가 %d곳" % n_g)
    locked = sorted({s["rel"] for s in left if not _writable(ctx, s["rel"])})
    if locked:
        block.append("영향받는 곳이 고칠 수 없는 파일에 있음(인코딩·제외·백업. %s)" % ", ".join(locked[:3]))
    outside = sorted({s["rel"] for s in left if _out_of_scope(ctx, s["rel"])})   # 처리 범위 밖: propagate 는 고친다, limit 은 막는다
    sc = None
    if scope:
        sc = scope["label"] + ("; 같은 이름의 다른 함수 %d개(영향받는 곳에서 뺀 쓰임 %d곳)" % (len(scope["others"]), scope["dropped"]) if scope["others"] else "")
    elif ch["kind"] == "func" and not ch.get("member_func"):
        sc = "범위 모름(패키지 전체로 봄)"
    return {"sites": left, "files": files, "block": block, "doubt": doubt, "outside": outside, "scope": sc,
            "others": (scope or {}).get("others") or []}


def _impact_record(ctx, ch, rel, line, origin, ref, ev, action):
    """out/impact.md 에 낼 한 줄을 모은다."""
    rows = getattr(ctx, "_impacts", None)
    if rows is None:
        rows = ctx._impacts = []
    key = (rel, line, ch["name"], ref, action, ch["after"])
    if key in getattr(ctx, "_impact_keys", set()):
        return                                                 # 같은 작업의 재요청에서 같은 판정이 되풀이됐다
    ctx._impact_keys = getattr(ctx, "_impact_keys", set()) | {key}
    rows.append({"rel": rel, "line": line, "origin": origin, "ref": ref, "kind": ch["kind"], "name": ch["name"],
                 "before": ch["before"], "after": ch["after"], "n_sites": len(ev["sites"]), "files": ev["files"],
                 "why": ev["block"] + ev["doubt"], "action": action, "scope": ev.get("scope"), "others": ev.get("others") or []})


def _virtual_named(ctx, short):
    """(0.12.2) 패키지 어디에선가 이름 short 가 가상 함수로 선언됐는가(virtual ... short( 또는 short(...) override)"""
    c = getattr(ctx, "_virt", None)
    if c is None:
        c = ctx._virt = {}
    if short not in c:
        rx = re.compile(r"\bvirtual\b[^;{}()]*\b%s\s*\(|\b%s\s*\([^;{}]*\)\s*(?:const\s*)?(?:override|final)\b" % (re.escape(short), re.escape(short)))
        hit = False
        for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
            try:
                if short in get_doc(ctx, r["path"]).code and rx.search(get_doc(ctx, r["path"]).code):
                    hit = True
                    break
            except Exception:
                continue
        c[short] = hit
    return c[short]


def _hard_iface(ctx, ch, ev):
    """(0.12.2, C-31·32) 컴파일로 잡히지 않고 동작이 바뀔 수 있는 함수 머리 변경의 사유(없으면 "").
      가상 함수: 재정의 관계가 끊겨도 컴파일된다(다른 함수가 불린다)
      함수 포인터·콜백으로 넘기는 함수: 캐스팅으로 넘기면 컴파일되고 실행 중에 인자가 어긋난다"""
    if ch["kind"] not in ("func", "member") and not ch.get("member_func"):
        return ""
    short = ch["name"].split("::")[-1]
    decl = ch["before"] + " " + ch["after"]
    if ch["kind"] == "member" and not ch.get("member_func"):
        return ""
    if re.search(r"\b(?:virtual|override)\b", decl) or ((ch.get("member_func") or "::" in ch["name"]) and _virtual_named(ctx, short)):
        return "가상 함수의 머리 변경(재정의 관계가 컴파일 오류 없이 끊길 수 있어 수동 검토)"
    if any(x["kind"] == "use" and not x["call"] for x in ev.get("sites") or []):
        return "함수 포인터·콜백으로 넘기는 함수의 머리 변경(캐스팅으로 넘기면 컴파일 오류 없이 인자가 어긋날 수 있어 수동 검토)"
    return ""


def _impact_on_accept(ctx, t, edits):
    """sLLM 수정 블록들의 인터페이스 변경을 보고 모드에 따라 판정한다. 돌려주는 값: ({블록 번호: 기각 사유}, [전파할 것])
    report: 기록만. limit: 영향받는 곳이 이 작업 밖에 있거나 판정을 못 하면 그 블록을 받지 않는다.
    propagate: 전파할 수 있으면 받고, 받은 뒤에 전파를 예약한다(_impact_commit). 받지 않는 블록만 빼고 나머지는 받는다."""
    aux = (t.get("plan") or {}).get("aux")
    if not aux:
        return {}, []
    mode, rel, text1 = impact_mode(ctx), t["path"], t["text1"]
    e0 = live_edits(ctx, rel, "snapshot")
    own = [(x["start"], x["end"]) for x in edits]           # 이 작업의 수정이 덮은 범위(text1 기준). 그 안의 쓰임은 함께 바뀐 것으로 본다
    reasons, queue = dict(_impact_scope_bad(t, edits)), []
    depth = int(t.get("depth") or 0)
    grp = []                                                   # (0.11.3) [(블록 번호, ch, ev, 기각 여부)]
    for k, e in enumerate(edits):
        if k in reasons:
            continue
        try:
            ch = _iface_change(text1, aux["struct1"], aux["blocks1"], e["start"], e["end"], e["after"])
        except Exception as ex:
            LOG6.debug("%s: 인터페이스 변경 판정 실패(%s)" % (rel, ex))
            continue
        if not ch:
            continue
        ev = _impact_eval(ctx, ch, rel, text1, aux["blocks1"], e0, own)
        line = bisect.bisect_right(t["ls1"], ch["a"])
        ev["line"] = line
        label = "%s %s" % (IMPACT_KINDS.get(ch["kind"], ch["kind"]), ch["name"])
        hard = _hard_iface(ctx, ch, ev)                        # (0.12.2, C-31·32) 컴파일로도 잡히지 않는 변경: 모든 모드에서 받지 않는다
        if hard:
            reasons[k] = ("%s(%d줄)의 선언을 바꿀 수 없다: %s. 선언을 바꾸지 않고 고친다. 그렇게 고칠 수 없으면 NO_CHANGE" % (label, line, hard))
            ev["block"] = list(ev["block"]) + [hard]
            _impact_record(ctx, ch, rel, line, "llm", "task%d" % t["id"], ev, "기각(모든 모드: 수동 검토)")
            grp.append((k, ch, ev, True))
            continue
        n_s, n_f = len(ev["sites"]), len(ev["files"])
        if mode == "report":
            _impact_record(ctx, ch, rel, line, "llm", "task%d" % t["id"], ev, "받음(보고만)")
            grp.append((k, ch, ev, False))
            continue
        why = list(ev["block"])
        if mode == "limit":
            if n_s:
                why.append("다른 곳 %d곳(파일 %d개)이 이 선언을 쓴다(사이드이펙트)" % (n_s, n_f))
            why += [x for x in ev["doubt"] if not x.startswith("이름으로 부르는 곳이")] if n_s else []
        else:
            if ch["kind"] not in IMPACT_PROPAGATE_KINDS and not ch.get("member_func") and n_s:
                why.append("%s의 변경은 전파하지 않음" % IMPACT_KINDS.get(ch["kind"], ch["kind"]))
            if ch.get("member_func") and n_s:
                why.append("멤버 함수의 머리 변경은 전파하지 않음(재정의와 가상 호출을 다 찾을 수 없음)")
            why += ev["doubt"]
            if depth >= IMPACT_MAX_DEPTH and n_s:
                why.append("전파의 깊이 한도(%d)에 닿음" % IMPACT_MAX_DEPTH)
            if n_f > IMPACT_MAX_FILES or n_s > IMPACT_MAX_SITES:
                why.append("영향받는 곳이 한도를 넘음(%d곳, 파일 %d개. 한도 %d곳, %d개)" % (n_s, n_f, IMPACT_MAX_SITES, IMPACT_MAX_FILES))
        if why:
            reasons[k] = ("%s(%d줄)의 선언을 바꿀 수 없다: %s. 선언을 바꾸지 않고 고친다. 그렇게 고칠 수 없으면 NO_CHANGE"
                          % (label, line, "; ".join(why[:3])))
            _impact_record(ctx, ch, rel, line, "llm", "task%d" % t["id"], ev, "기각(%s)" % mode)
        elif mode == "propagate" and n_s:
            queue.append((k, ch, ev, line))
        else:
            _impact_record(ctx, ch, rel, line, "llm", "task%d" % t["id"], ev, "받음(영향받는 곳 없음)" if not n_s else "받음")
        grp.append((k, ch, ev, bool(why)))
    try:
        _fgrp_note(ctx, t, edits, grp)
    except Exception as ex:
        LOG6.debug("요청별 같은 이름 함수의 기록 실패(%s)" % ex)
    return reasons, queue


def _func_sig(text):
    """함수 선언의 꼴(이름, 인자의 타입 목록). 인자 이름, 기본값, extern, 세미콜론은 뺀다. 읽지 못하면 None"""
    s = mask_code(text)[0]
    m = re.search(r"((?:[A-Za-z_]\w*\s*::\s*)*~?[A-Za-z_]\w*)\s*\(", s)
    if not m:
        return None
    op = m.end() - 1
    cl = _match_fwd(s, op, "(", ")", 20000)
    if cl < 0:
        return None
    params = []
    for a, b in _sx_split(s, op + 1, cl):
        p = re.sub(r"=.*$", "", s[a:b]).strip()
        toks = re.findall(r"[A-Za-z_]\w*|\S", p)
        if len(toks) > 1 and re.match(r"[A-Za-z_]", toks[-1]) and toks[-1] not in ("int", "char", "long", "short", "void", "unsigned", "signed", "const"):
            toks = toks[:-1]                                   # 인자 이름을 뺀다
        params.append(" ".join(toks))
    head = re.sub(r"\b(?:extern|static|inline|virtual|__declspec\s*\([^)]*\))\b", "", s[:m.start()]).split()
    return (re.sub(r"\s+", "", m.group(1)).split("::")[-1], tuple(head[-2:]), tuple(x for x in params if x and x != "void"))


def _impact_scope_bad(t, edits):
    """전파 작업(영향받는 곳을 고치는 작업)의 수정 블록 가운데 영향받는 줄에 닿지 않는 것. 돌려주는 값: {블록 번호: 사유}
    전파는 바뀐 선언에 맞추는 일만 한다. 같은 조각의 다른 줄을 고치면 원래 코드의 뜻이 바뀔 수 있어 받지 않는다."""
    if not t.get("cset") or not t.get("depth"):
        return {}
    lines = [ln for ln, _i in t["plan"]["members"]]
    bad = {}
    for k, e in enumerate(edits):
        l1 = bisect.bisect_right(t["ls1"], e["start"])
        l2 = bisect.bisect_right(t["ls1"], max(e["start"], e["end"] - 1))
        if not any(l1 <= ln <= l2 for ln in lines):
            bad[k] = "영향받는 줄(%s) 밖을 고쳤다(%d~%d줄). 전파는 바뀐 선언에 맞추는 줄만 고친다" % (", ".join(str(x) for x in lines[:4]), l1, l2)
    return bad


def _impact_commit(ctx, t, queue):
    """받은 수정의 전파를 예약한다(수용이 정해진 뒤에 부른다).
    전파 작업이 바꾼 선언이 이 묶음의 앞 변경과 같은 꼴이면(선언을 맞춘 것) 새 변경으로 보지 않는다."""
    if not queue:
        return
    cs, depth = _cset_of(ctx, t), int(t.get("depth") or 0)
    c = ctx._csets[cs]
    c.setdefault("names", set()).update(ch["name"].split("::")[-1] for ch, _ev, _line in queue)   # (0.11.5) 실패 때 좁혀 되돌릴 이름
    for ch, ev, line in queue:
        if ch["kind"] == "func" and t.get("depth"):
            sig = _func_sig(ch["after"])
            prev = [q for q in c["changes"] if q["ch"]["kind"] == "func" and q["ch"]["name"].split("::")[-1] == ch["name"].split("::")[-1]]
            if sig and any(_func_sig(q["ch"]["after"]) == sig for q in prev):
                _impact_record(ctx, ch, t["path"], line, "llm", "task%d" % t["id"], ev, "받음(선언을 맞춤, 변경 묶음 #%d)" % cs)
                continue
        ctx._prop_queue.append({"cset": cs, "depth": depth, "ch": ch, "rel": t["path"], "line": line, "sites": ev["sites"], "files": ev["files"]})
        _impact_record(ctx, ch, t["path"], line, "llm", "task%d" % t["id"], ev, "받음, 전파(변경 묶음 #%d)" % cs)


def _cset_of(ctx, t):
    """작업 t 의 변경 묶음 번호. 없으면 t 를 처음 수정으로 하는 묶음을 연다."""
    cs = t.get("cset")
    if not cs:
        cs = t["cset"] = t["id"]
        ctx._csets[cs] = {"tasks": {t["id"]}, "seed": t["id"], "sites": 0, "files": set(), "n_tasks": 0, "failed": "", "changes": [], "seen": set()}
    return cs


def _impact_static(ctx):
    """규칙·요청사항 수정의 인터페이스 변경(보고만). 규칙이 정한 변경이라 모드와 관계없이 막지 않는다."""
    st = ctx.store
    for row in st.q("SELECT DISTINCT path FROM edits WHERE base='snapshot' AND status IN (?,?,?,?) ORDER BY path", _LIVE):
        rel = row["path"]
        try:
            d = get_doc(ctx, rel)
            blocks = d.get_blocks()
            for e in live_edits(ctx, rel, "snapshot"):
                ch = _iface_change(d.text, d.struct, blocks, e["start"], e["end"], e["after"])
                if not ch:
                    continue
                ev = _impact_eval(ctx, ch, rel, d.text, blocks, [], [(e["start"], e["end"])])
                _impact_record(ctx, ch, rel, d.line_of(ch["a"]), e["origin"], e["ref"] or "", ev, "받음(규칙·요청사항이 정한 변경. 보고만)")
        except Exception as ex:
            LOG6.warn("%s: 규칙 수정의 영향 판정 실패(%s)" % (rel, ex))


def _impact_plan(ctx, all_tasks):
    """전파 예약(ctx._prop_queue)을 영향받는 곳의 이슈로 만들고 작업으로 계획한다. 돌려주는 값: 새 작업 목록"""
    st, queue = ctx.store, ctx._prop_queue
    ctx._prop_queue = []
    sql = ("INSERT INTO issues(path,start,end,line,source,rule_id,tier,llm,title,detail,after,review,status,note) "
           "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)")
    made, by_cset = 0, OrderedDict()
    for q in queue:
        by_cset.setdefault(q["cset"], []).append(q)
    for cs, items in by_cset.items():
        c = ctx._csets[cs]
        if c["failed"]:
            continue
        sites = OrderedDict()
        refs_c = tuple("task%d" % x for x in c["tasks"])
        mine = {}                                              # 파일 -> 이 묶음의 작업이 이미 고친 범위(규칙 수정 뒤 본문 기준)
        for q in items:
            for s in q["sites"]:
                key = (s["rel"], s["line"])
                if key in c["seen"]:
                    continue                                   # 이 묶음에서 이미 예약한 곳
                if s["rel"] not in mine:
                    mine[s["rel"]] = [(e["start"], e["end"]) for e in st.q(
                        "SELECT start, end FROM edits WHERE path=? AND origin='llm' AND base='post_rule' AND status IN (?,?,?,?) AND ref IN (%s)"
                        % ",".join("?" * len(refs_c)), (s["rel"],) + _LIVE + refs_c)]
                p = shift_pos(s["pos"], live_edits(ctx, s["rel"], "snapshot"))
                if p is not None and any(a <= p < b for a, b in mine[s["rel"]]):
                    continue                                   # 이 묶음의 작업이 이미 고친 곳
                c["seen"].add(key)
                sites.setdefault(key, (s, q))
            c["changes"].append(q)
        if not sites:
            continue
        c["sites"] += len(sites)
        c["files"].update(s["rel"] for s, _q in sites.values())
        if c["sites"] > IMPACT_MAX_SITES or len(c["files"]) > IMPACT_MAX_FILES:
            _cset_fail(ctx, cs, "영향받는 곳이 한도를 넘음(%d곳, 파일 %d개)" % (c["sites"], len(c["files"])))
            continue
        busy, done_by = [], []
        for (srel, sline), (s, q) in list(sites.items()):
            for e in st.q("SELECT start, end, after, ref FROM edits WHERE path=? AND origin='llm' AND base='post_rule' AND status IN (?,?,?,?) AND ref NOT IN (%s)"
                          % ",".join("?" * len(c["tasks"])), (srel,) + _LIVE + tuple("task%d" % x for x in c["tasks"])):
                p = shift_pos(s["pos"], live_edits(ctx, srel, "snapshot"))
                if p is not None and e["start"] <= p < e["end"]:
                    if _impact_site_ok(q["ch"], e["after"]):    # (0.11.2) 다른 작업(같은 요청 등)이 이미 바뀐 선언에 맞춰 고쳤다: 전파할 것이 없다
                        done_by.append("%s:%d(%s)" % (srel, sline, e["ref"]))
                        sites.pop((srel, sline), None)
                    else:
                        busy.append("%s:%d" % (srel, sline))
        if done_by:
            LOG6.info("변경 묶음 #%d: 영향받는 곳 %d곳은 다른 작업이 이미 바뀐 선언에 맞춰 고쳤습니다(%s)" % (cs, len(done_by), ", ".join(done_by[:4])))
            c["done_by"] = c.get("done_by", []) + done_by
        if busy:
            _cset_fail(ctx, cs, "영향받는 곳이 다른 sLLM 수정과 겹치는데 그 수정이 바뀐 선언에 맞지 않음(%s)" % ", ".join(busy[:3]))
            continue
        if not sites:
            continue
        rid = "IMPACT-%d" % cs
        guide = ["- %s %s(%s:%d)의 선언이 바뀌었다. 전: %s / 후: %s" % (IMPACT_KINDS.get(q["ch"]["kind"], ""), q["ch"]["name"], q["rel"], q["line"],
                                                              q["ch"]["before"], q["ch"]["after"]) for q in c["changes"]]
        ctx._impact_guide[rid] = ("\n".join(guide) + "\n- 이 줄을 바뀐 선언에 맞춘다(호출의 인자, 다른 선언, 정의, 쓰는 꼴). "
                                  "꼭 필요할 때만 이 줄이 든 함수의 머리도 바꾼다. 맞출 것이 없으면 NO_CHANGE")
        for (srel, sline), (s, q) in sites.items():
            d = get_doc(ctx, srel)
            le = d.text.find("\n", s["pos"])
            st.x(sql, (srel, s["pos"], le if le > 0 else len(d.text), sline, "impact", rid, "T3", 1,
                       "영향 전파: %s 의 선언이 바뀜(변경 묶음 #%d)" % (q["ch"]["name"], cs), q["ch"]["after"], "", 1, "open",
                       "깊이 %d" % (q["depth"] + 1)))
            made += 1
            ctx._site_depth[(srel, s["pos"])] = q["depth"] + 1
    st.commit()
    if not made:
        return []
    ids = [r["id"] for r in st.q("SELECT id FROM issues WHERE source='impact' AND status='open' ORDER BY id")]
    tasks = plan_tasks(ctx, only_ids=ids)
    for t in tasks:
        rids = {r["rule_id"] for r in st.q("SELECT rule_id FROM issues WHERE id IN (%s)" % ",".join(str(x) for x in t["issue_ids"]))}
        cs_list = sorted(int(x.split("-")[1]) for x in rids if x.startswith("IMPACT-"))
        if not cs_list:
            continue
        cs = cs_list[0]
        for other in cs_list[1:]:                               # 두 묶음의 영향받는 곳이 한 작업에 들었다: 묶음을 합친다
            if other in ctx._csets and other != cs:
                ctx._csets[cs]["tasks"] |= ctx._csets[other]["tasks"]
                ctx._csets[cs]["seen"] |= ctx._csets[other]["seen"]
                for tid in ctx._csets[other]["tasks"]:
                    if tid in all_tasks:
                        all_tasks[tid]["cset"] = cs
                ctx._csets.pop(other)
        t["cset"] = cs
        t["depth"] = max([ctx._site_depth.get((t["path"], r["start"]), 1)
                          for r in st.q("SELECT start FROM issues WHERE id IN (%s)" % ",".join(str(x) for x in t["issue_ids"]))] or [1])
        c = ctx._csets[cs]
        c["tasks"].add(t["id"])
        c["n_tasks"] += 1
        all_tasks[t["id"]] = t
        if c["n_tasks"] > IMPACT_MAX_TASKS:
            _cset_fail(ctx, cs, "전파 작업이 한도(%d건)를 넘음" % IMPACT_MAX_TASKS)
    LOG6.info("영향 전파: 영향받는 곳 %d곳을 작업 %d건으로 보냅니다(변경 묶음 %d개)" % (made, len(tasks), len(by_cset)))
    return [t for t in tasks if not ctx._csets.get(t.get("cset"), {}).get("failed")]


def _reject_task_edits(ctx, tid, note, held=False):
    """(0.12.0) 작업 tid 의 살아 있는 sLLM 수정을 모두 기각한다(held 면 대기로 둔 것도). 이슈는 건드리지 않는다. 돌려주는 값: 기각한 수 수"""
    sts = _LIVE + (("held",) if held else ())
    q = "origin='llm' AND ref=? AND status IN (%s)" % ",".join("?" * len(sts))
    gone = [r["id"] for r in ctx.store.q("SELECT id FROM edits WHERE " + q, ("task%d" % tid,) + sts)]
    n = len(gone)
    if n:
        ctx.store.x("UPDATE edits SET status='rejected', note=? WHERE " + q, (note[:600], "task%d" % tid) + sts)
        who = sys._getframe(1).f_code.co_name
        LOG6.trace("C25", "뺌(작업 단위) 작업=%d 수정=%s 부른곳=%s 사유=%s" % (tid, ",".join(str(x) for x in gone), who, _tv(note, 400)))
        _TRACE.add("reject", (who, note or ""))
        _retry_restore(ctx, gone)                              # (0.14.2) 기준 수정을 덮은 수정이 빠지면 기준 수정을 되살린다
    return n


def _reopen_task(ctx, t, edit_note, task_note):
    """(0.12.0) 작업 t 를 다시 물을 수 있게 연다: 받은 수정은 빼고(새 답으로 바꾼다), 이슈는 open, 작업은 retry, 시도 수와 받은 글은 비운다.
    물음에 붙일 글(feedback, post_fb)은 부르는 쪽이 정한다."""
    _reject_task_edits(ctx, t["id"], edit_note)
    for iid in t["issue_ids"]:
        ctx.store.x("UPDATE issues SET status='open' WHERE id=?", (iid,))
    ctx.store.x("UPDATE tasks SET status='retry', note=? WHERE id=?", (task_note, t["id"]))
    t["attempts"] = 0
    t["last_content"] = ""
    ctx._post_checked.discard(t["id"])


def _name_rx(names):
    """이름들 가운데 하나가 낱말로 든 글을 찾는 정규식(없으면 None)"""
    names = sorted({n for n in names if n})
    return re.compile(r"(?<![\w$])(?:%s)(?![\w$])" % "|".join(re.escape(n) for n in names)) if names else None


def _drop_named(ctx, tid, names, why):
    """(0.11.5) 작업 tid 의 살아 있는 sLLM 수정 가운데 이름(names)을 건드린 것만 되돌린다. 이슈는 그 수정이 덮은 줄의 것만 수동 검토로(reject_edits).
    같은 작업에 든 다른 요청·규칙의 수정과 그 줄의 결과는 그대로 둔다. 돌려주는 값: 되돌린 수 수"""
    rx = _name_rx(names)
    if rx is None:
        return 0
    rows = ctx.store.q("SELECT id, before, after FROM edits WHERE origin='llm' AND ref=? AND status IN (?,?,?,?,'held')", ("task%d" % tid,) + _LIVE)
    hit = [(r["id"], why) for r in rows if rx.search(r["before"] or "") or rx.search(r["after"] or "")]
    reject_edits(ctx, hit)
    if hit and len(hit) == len(rows):
        ctx.store.x("UPDATE tasks SET status='cancelled', note=? WHERE id=? AND status IN ('done','pending','retry')", (why[:200], tid))
    return len(hit)


def _cset_fail(ctx, cs, why):
    """변경 묶음 하나를 실패로 하고 그 묶음의 수정을 되돌린다.
      전파 작업(영향받는 곳을 맞추려고 보낸 작업): 그 작업의 수정을 모두 되돌린다(그 일만 하는 작업이다)
      요청·규칙 작업(묶음을 연 작업): 바뀐 선언의 이름을 건드린 수정만 되돌린다(0.11.5). 같은 작업의 다른 수정과 그 줄의 결과는 둔다"""
    st, c = ctx.store, ctx._csets.get(cs)
    if not c or c["failed"]:
        return
    c["failed"] = why
    names = set(c.get("names") or ()) | {q["ch"]["name"].split("::")[-1] for q in c.get("changes") or []}
    note = "영향 전파 실패로 수정을 넣지 않음(변경 묶음 #%d): %s. 이 수정은 선언을 바꿔 다른 곳을 함께 고쳐야 한다" % (cs, why)
    n = 0
    tasks = getattr(ctx, "_all_tasks", None) or {}
    for tid in sorted(c["tasks"]):
        t = tasks.get(tid) or {}
        if t.get("depth") or not names:                        # 전파 작업(또는 이름을 모름): 통째로
            n += _reject_task_edits(ctx, tid, "변경 묶음 #%d 실패: %s" % (cs, why), held=True)
            st.x("UPDATE tasks SET status='cancelled', note=? WHERE id=? AND status IN ('done','pending','retry')", ("변경 묶음 #%d 실패" % cs, tid))
            if not t.get("depth"):
                for iid in t.get("issue_ids") or []:
                    st.x("UPDATE issues SET status='manual', note=? WHERE id=?", (note[:600], iid))
        else:
            n += _drop_named(ctx, tid, names, note)
    st.x("UPDATE issues SET status='skipped', note=? WHERE source='impact' AND rule_id=? AND status IN ('open','fixed','manual','pending')",
         ("영향 전파 취소(변경 묶음 #%d 실패)" % cs, "IMPACT-%d" % cs))
    st.commit()
    LOG6.warn("변경 묶음 #%d 실패(%s). 전파 작업의 수정과, 요청 작업에서 %s 를 건드린 수정 %d건을 되돌립니다(같은 작업의 다른 수정은 둠)"
              % (cs, why, ", ".join(sorted(names)) or "선언", n))


def _cset_settle(ctx, final=False):
    """작업이 끝난 변경 묶음을 정리한다. 묶음의 작업 하나라도 고치지 못했으면 묶음 전체를 실패로 한다.
    final 이면(sLLM 단계의 끝) 대기로 남은 작업이 있는 묶음의 수정은 이번 결과에서 뺀다(held. 재처리에서 그 주제를 고르면 되살린다)."""
    st = ctx.store
    for cs, c in list(ctx._csets.items()):
        if c["failed"]:
            continue
        stat = {r["id"]: r["status"] for r in st.q("SELECT id, status FROM tasks WHERE id IN (%s)" % ",".join(str(x) for x in c["tasks"]))}
        bad = [tid for tid, s in stat.items() if s in ("manual", "cancelled")]
        if bad:
            note = st.one("SELECT note FROM tasks WHERE id=?", (bad[0],)) or ""
            _cset_fail(ctx, cs, "전파 작업 %d건을 고치지 못함(%s)" % (len(bad), note[:80]))
        elif final and any(s == "waiting" for s in stat.values()):
            refs = ["task%d" % x for x in sorted(c["tasks"])]
            st.x("UPDATE edits SET status='held' WHERE origin='llm' AND status='accepted' AND ref IN (%s)" % ",".join("?" * len(refs)), refs)
            st.set_meta("impact_held", sorted(set(st.get_meta("impact_held", []) or []) | set(refs)))   # 병합 단계가 다시 뺀다(_impact_hold)
            LOG6.info("변경 묶음 #%d: 전파 작업이 대기로 남아 이 묶음의 수정을 이번 결과에 넣지 않습니다(재처리에서 고르면 되살림)" % cs)
    st.commit()


def _merged_spans(ctx, rel):
    """병합 본문과, 살아 있는 수정마다 병합 본문에서의 범위. 돌려주는 값: (Doc, 본문, [(수정 행, 시작, 끝)])"""
    d = get_doc(ctx, rel)
    e0 = live_edits(ctx, rel, "snapshot")
    text1, bad0 = apply_edits(d.text, e0)
    e1 = [] if bad0 else live_edits(ctx, rel, "post_rule")
    spans0, delta = [], 0
    for e in e0:
        a = e["start"] + delta
        spans0.append([e, a, a + len(e["after"])])
        delta += len(e["after"]) - (e["end"] - e["start"])
    out, last, spans1, shift = [], 0, [], []
    for e in e1:
        if e["start"] < last or text1[e["start"]:e["end"]] != e["before"]:
            continue
        out.append(text1[last:e["start"]])
        a = sum(len(x) for x in out)
        out.append(e["after"])
        spans1.append([e, a, a + len(e["after"])])
        shift.append((e["start"], e["end"], len(e["after"]) - (e["end"] - e["start"])))
        last = e["end"]
    out.append(text1[last:])
    for sp in spans0:                                          # 규칙 수정의 범위를 sLLM 수정 뒤의 본문으로 옮긴다
        add = sum(dl for s0, e0_, dl in shift if e0_ <= sp[1])
        sp[1] += add
        sp[2] += add
    return d, "".join(out), [tuple(x) for x in spans0 + spans1]


HEADER_CHECK_SOURCES = 2       # 헤더를 고친 수정은 그 헤더를 include 하는 소스 몇 개로 컴파일해 본다(고정)
_SRC_EXTS = (".c", ".cc", ".cpp", ".cxx")
_HDR_EXTS = (".h", ".hh", ".hpp", ".hxx", ".inl", ".inc")
_NAME_SKIP = set("int char short long unsigned signed float double void bool const volatile static extern inline struct class union enum "
                 "typedef return if else for while do switch case sizeof size_t wchar_t BOOL DWORD WORD BYTE LPSTR LPCSTR LPTSTR LPCTSTR "
                 "TCHAR UINT ULONG HANDLE std operator function argument arguments to of in from the a an".split())


def _header_includers(ctx, rel, n=HEADER_CHECK_SOURCES):
    """헤더 rel 을 직접 또는 다른 헤더를 거쳐 include 하는 소스 파일을 가까운 것부터 n 개(깊이 -> 같은 폴더 -> 경로 순). n 이 None 이면 모두"""
    cache = getattr(ctx, "_includers", None)
    if cache is None:
        cache = ctx._includers = {}
    key = (rel, n)
    if key not in cache:
        hits = []
        for r in ctx.store.q("SELECT path FROM files ORDER BY path"):
            s = r["path"]
            if os.path.splitext(s)[1].lower() not in _SRC_EXTS:
                continue
            dep = _inc_reach(ctx, s).get(rel)
            if dep:
                hits.append((dep, 0 if os.path.dirname(s) == os.path.dirname(rel) else 1, s))
        cache[key] = [s for _d, _w, s in (sorted(hits) if n is None else sorted(hits)[:n])]
    return cache[key]


def _diag_rel(root, src_abs, f, lower):
    """컴파일러가 낸 진단의 파일 경로를 패키지 안 경로로 바꾼다. 검사 폴더(root) 밖이면 None"""
    if not f:
        return None
    p = os.path.normpath(f if os.path.isabs(f) else os.path.join(os.path.dirname(src_abs), f))
    r = os.path.normpath(root)
    if not os.path.normcase(p).startswith(os.path.normcase(r) + os.sep):
        return None
    rel = norm_rel(os.path.relpath(p, r))
    return lower.get(rel.lower(), rel)


def _quoted_names(msg):
    """오류 글이 따옴표로 가리키는 이름들(함수, 변수, 타입). 흔한 타입과 키워드는 뺀다"""
    out = set()
    for q in re.findall(r"[\'‘“\"`]([^\'’”\"`]{1,200})[\'’”\"]", msg):
        out |= {w for w in re.findall(r"[A-Za-z_]\w*", q) if len(w) >= 2 and w not in _NAME_SKIP}
    return out


def _precheck_units(ctx, rels):
    """컴파일할 소스와, 그 소스로 확인하는 파일. 소스는 자기 자신으로, 헤더는 include 하는 소스로 본다.
    돌려주는 값: (OrderedDict{소스: [확인하는 파일]}, [include 하는 소스를 찾지 못한 헤더])"""
    units, orphan = OrderedDict(), []
    for rel in rels:
        ext = os.path.splitext(rel)[1].lower()
        if ext in _SRC_EXTS:
            units.setdefault(rel, []).append(rel)
        elif ext in _HDR_EXTS:
            srcs = _header_includers(ctx, rel)
            if not srcs:
                orphan.append(rel)
            for s in srcs:
                units.setdefault(s, []).append(rel)
    return units, orphan


def _precheck_compile(ctx, rels):
    """병합 결과를 work/precheck 에 쓰고 컴파일해 새 오류를 모은다. 헤더는 그 헤더를 include 하는 소스(HEADER_CHECK_SOURCES 개까지)로 본다.
    돌려주는 값: ({파일: (결과, 설명)}, [(오류가 난 파일(패키지 밖이면 None), 줄, 글, 컴파일한 소스, 오류 키)], 원인 가리기에 쓸 정보)"""
    root = ctx.p("work", "precheck")
    if not os.path.isdir(root):
        shutil.copytree(ctx.p("snapshot"), root)
    touched = getattr(ctx, "_pre_written", None)
    if touched is None:
        touched = ctx._pre_written = set()
    for r in ctx.store.q("SELECT DISTINCT path FROM edits WHERE status IN (?,?,?,?,'rejected')", _LIVE):
        rel = r["path"]
        d, text, _bad = build_merged(ctx, rel)
        if text != d.text or rel in touched:
            write_bytes(os.path.join(root, *rel.split("/")), encode_work(d, text))
            touched.add(rel)
    units, orphan = _precheck_units(ctx, rels)
    by_rel = {h: (None, "이 헤더를 include 하는 소스를 찾지 못해 컴파일로 확인하지 못함") for h in orphan}
    if not units:
        return by_rel, [], None
    plans = []
    for src in units:
        p = _compile_plan(ctx, src)
        p["after"] = ("work", "precheck")
        p["before_cache"] = ctx._cl_before
        plans.append(p)
    get_vs_env(ctx.tools, plans[0]["arch"])
    with ThreadPoolExecutor(max_workers=min(compile_workers(ctx), len(plans))) as ex:
        res = list(ex.map(lambda p: _compile_run(ctx, p), plans))
    lower = {r["path"].lower(): r["path"] for r in ctx.store.q("SELECT path FROM files")}
    errs, seen, counts = [], set(), {}
    for p, (ok, note) in zip(plans, res):
        src_abs = os.path.join(root, *p["rel"].split("/"))
        cnt = counts[p["rel"]] = {}                            # 소스마다 새 오류(파일, 코드, 글)의 수. 원인을 가릴 때 견준다(_isolate)
        for x in p.get("new_diags") or []:
            f = _diag_rel(root, src_abs, x.get("file") or "", lower)
            key = (f, x["code"], x["msg"])
            cnt[key] = cnt.get(key, 0) + 1
            k = (f, x["line"], x["code"], x["msg"])
            if k in seen:
                continue                                       # 같은 헤더의 오류가 include 하는 소스마다 되풀이된다
            seen.add(k)
            errs.append((f, x["line"], "%s %s" % (x["code"], x["msg"][:160]), p["rel"], key))
        for rel in units[p["rel"]]:
            cur = (ok, note + ("" if rel == p["rel"] else " (%s 로 컴파일)" % p["rel"]))
            prev = by_rel.get(rel)                             # 합치기: 하나라도 새 오류면 False, 그다음 검사 못 함(None), 모두 통과면 True
            if prev is None or (prev[0] is not False and (ok is False or (ok is None and prev[0] is True))):
                by_rel[rel] = cur
    return by_rel, errs, {"root": root, "lower": lower, "counts": counts}


ISOLATE_MAX_CANDIDATES = 4     # 컴파일 오류의 원인 후보 수정을 하나씩 빼고 다시 컴파일해 원인을 가린다. 오류 하나에 볼 후보 수(고정)
ISOLATE_MAX_COMPILES = 20      # 수정 뒤 검사 한 차례에서 원인을 가리려고 더 하는 컴파일의 상한(고정)


def _attach_errors(text2, spans, errs):
    """오류(줄, 글)마다 원인 후보 수정을 찾는다. 수정 범위의 앞뒤 1줄 안이면 그 수정, 아니면 같은 함수 안의 수정.
    돌려주는 값: [(줄, 글, [후보 수정 행])](후보가 없으면 빈 목록)"""
    ls = _line_starts(text2)
    blocks = block_tree(_apply_brace_macros(mask_preprocessor(mask_code(text2)[0])))[0]
    lines = [(e, bisect.bisect_right(ls, a), bisect.bisect_right(ls, max(a, b - 1))) for e, a, b in spans]
    out = []
    for line, msg in errs:
        hit = [e for e, la, lb in lines if la - 1 <= line <= lb + 1]
        if not hit and 0 < line <= len(ls):
            fi = block_at(blocks, ls[line - 1], kinds=("func",))
            if fi >= 0:
                fb = blocks[fi]
                hit = [e for e, la, lb in lines if fb["head"] <= ls[la - 1] <= fb["close"]]
        out.append((line, msg, hit))
    return out


def _isolate(ctx, info, jobs, stat):
    """오류의 원인을 가린다. 후보 수정 X 하나를 병합 결과에서 되돌려(X 만 뺀다) 그 오류를 낸 소스를 다시 컴파일하고,
    같은 오류(파일, 코드, 글)의 수가 줄면 X 를 원인으로 본다. 둘이 함께 있어야 나는 오류는 어느 쪽을 빼도 줄므로 둘 다 원인이 된다.
    후보가 하나여도 본다(그 하나가 원인이 아닐 수 있다). 어느 후보도 원인이 아니면 후보를 비운다.
    jobs: [[오류 키, 소스, 후보 수정 행 목록, ...]]. 후보를 바꿔 쓴다. 다시 컴파일하지 못하면(상한, 컴파일 못 함) 그대로 둔다."""
    root, lower, base = info["root"], info["lower"], info["counts"]
    cache, merged = {}, {}
    for job in jobs:
        key, src, cands = job[0], job[1], job[2]
        if not (1 <= len(cands) <= ISOLATE_MAX_CANDIDATES) or src not in base:
            continue
        blamed, done = [], True
        for e in cands:
            ck = (src, e["id"])
            if ck not in cache:
                if stat["isolate_runs"] >= ISOLATE_MAX_COMPILES:
                    done = False
                    break
                rel = e["path"]
                if rel not in merged:
                    merged[rel] = _merged_spans(ctx, rel)
                d, text2, spans = merged[rel]
                sp = [x for x in spans if x[0]["id"] == e["id"]]
                if not sp:
                    done = False
                    break
                _e, a, b = sp[0]
                path = os.path.join(root, *rel.split("/"))
                write_bytes(path, encode_work(d, text2[:a] + e["before"] + text2[b:]))   # X 만 되돌린 본문
                try:
                    p = _compile_plan(ctx, src)
                    p["after"], p["before_cache"] = ("work", "precheck"), ctx._cl_before
                    ok, _note = _compile_run(ctx, p)
                finally:
                    write_bytes(path, encode_work(d, text2))   # 병합 결과로 되돌린다
                stat["isolate_runs"] += 1
                cnt = None
                if ok is not None:
                    cnt = {}
                    sa = os.path.join(root, *src.split("/"))
                    for x in p.get("new_diags") or []:
                        k = (_diag_rel(root, sa, x.get("file") or "", lower), x["code"], x["msg"])
                        cnt[k] = cnt.get(k, 0) + 1
                cache[ck] = cnt
            cnt = cache[ck]
            if cnt is None:
                done = False
                break
            if cnt.get(key, 0) < base[src].get(key, 0):
                blamed.append(e)
        if done and len(blamed) < len(cands):
            stat["isolate_fixed"] += 1
            job[2] = blamed                                    # 원인만 남긴다(하나도 아니면 빈 목록: 다른 후보를 찾는다)


def _attach_all(ctx, errs, info=None):
    """컴파일 오류를 그 오류를 낸 수정에 붙인다. 고친 파일에 난 오류만 붙인다(고치지 않은 파일에 난 오류는 사이드이펙트라 --impact 가 정한다).
      1) 오류가 난 파일의 수정: 가까운 줄, 같은 함수(_attach_errors)
      2) 후보를 하나씩 빼고 다시 컴파일해 원인만 남긴다(_isolate)
      3) 후보가 없거나 1·2에서 원인이 아니었으면: 오류 글이 따옴표로 가리키는 이름이 바뀐 줄에 든 수정(같은 파일과 그 파일이 include 로 닿는 파일의 수정.
         함수 머리, 선언을 바꿔 다른 함수에 난 오류). 이것도 2)로 가린다
    errs: [(파일, 줄, 글, 소스, 오류 키)]. 돌려주는 값: ({수정 id: [오류 글]}, [(파일, 줄, 글)] 붙이지 못한 오류, [(파일, 줄, 글)] 고치지 않은 파일에 난 오류)"""
    st = ctx.store
    live = {r["path"] for r in st.q("SELECT DISTINCT path FROM edits WHERE status IN (?,?,?,?)", _LIVE)}
    out, loose, side, cache, by_file, jobs = {}, [], [], {}, OrderedDict(), []

    def spans_of(rel):
        if rel not in cache:
            _d, text2, spans = _merged_spans(ctx, rel)
            ls = _line_starts(text2)
            rows = []
            for e, a, b in spans:                              # 수정마다 바뀐 곳이 든 줄 전체의 이름(+ 바꾸기 전 글의 이름)
                la = ls[bisect.bisect_right(ls, a) - 1]
                lb = text2.find("\n", max(a, b - 1))
                rows.append((e, set(re.findall(r"[A-Za-z_]\w*", text2[la:lb if lb >= 0 else len(text2)] + " " + e["before"]))))
            cache[rel] = (text2, spans, rows)
        return cache[rel]
    for f, line, msg, src, key in errs:
        by_file.setdefault(f, []).append((line, msg, src, key))
    for f, items in by_file.items():
        if f is None or f not in live:
            (loose if f is None else side).extend((f, ln, m) for ln, m, _s, _k in items)
            continue
        text2, spans, _rows = spans_of(f)
        per = _attach_errors(text2, spans, [(ln, m) for ln, m, _s, _k in items])
        reach = _inc_reach(ctx, f)
        for (line, msg, hit), (_ln, _m, src, key) in zip(per, items):
            names, alt = _quoted_names(msg), []
            for rel in sorted(live):
                if names and rel in reach:
                    alt += [e for e, ids in spans_of(rel)[2] if names & ids and e["id"] not in {x["id"] for x in hit}]
            jobs.append([key, src, hit or alt, f, line, msg, alt if hit else []])
    if info:
        _isolate(ctx, info, jobs, ctx._post_stat)
        again = [j for j in jobs if not j[2] and j[6]]         # 가까운 줄·같은 함수의 후보가 원인이 아니었다: 이름으로 찾은 후보를 본다
        for j in again:
            j[2], j[6] = j[6], []
        _isolate(ctx, info, again, ctx._post_stat)
    for key, src, hit, f, line, msg, _alt in jobs:
        if not hit:
            loose.append((f, line, msg))
        for e in hit:
            out.setdefault(e["id"], []).append("%s%d줄: %s" % ("" if e["path"] == f else f + " ", line, msg))
    return out, loose, side


def _review_chunks(text2, spans, rel):
    """재검토할 수정을 가까운 것끼리 묶는다. 돌려주는 값: [(시작 줄, 끝 줄, [(수정 행, 시작, 끝)])]"""
    ls = _line_starts(text2)
    items = sorted(spans, key=lambda x: x[1])
    out, cur = [], []
    for it in items:
        la, lb = bisect.bisect_right(ls, it[1]), bisect.bisect_right(ls, max(it[1], it[2] - 1))
        if cur and (len(cur) >= REVIEW_MAX_EDITS or lb + REVIEW_CTX_LINES - cur[0][0] > REVIEW_MAX_LINES or la - cur[-1][1] > 2 * REVIEW_CTX_LINES):
            out.append(cur)
            cur = []
        cur.append((la, lb, it))
    if cur:
        out.append(cur)
    return [(max(1, c[0][0] - REVIEW_CTX_LINES), min(len(ls), max(x[1] for x in c) + REVIEW_CTX_LINES), [x[2] for x in c]) for c in out]


def _edit_guide(ctx, e, all_tasks):
    """재검토 물음에 붙일 수정의 지침(한 줄)"""
    if e["origin"] == "llm":
        t = all_tasks.get(int(e["ref"][4:])) if (e["ref"] or "").startswith("task") and e["ref"][4:].isdigit() else None
        g = " ".join((t["fmt"]["guidance"] if t else "").split())
        return g[:400] or "sLLM 수정"
    ids = [x for x in (e["issue_ids"] or "").split(",") if x]
    if ids:
        r = ctx.store.q("SELECT rule_id, title FROM issues WHERE id=?", (int(ids[0]),))
        if r:
            return ("%s: %s" % (r[0]["rule_id"], r[0]["title"]))[:300]
    return "규칙 수정"


def _post_review(ctx, rel, all_tasks, only_llm_refs=None):
    """sLLM 재검토(빌드로 확인할 수 없는 파일). 돌려주는 값: ({수정 id: [사유]}, 보낸 호출 수, 못 한 까닭)"""
    st, llm = ctx.store, ctx.cfg["llm"]
    d, text2, spans = _merged_spans(ctx, rel)
    if not REVIEW_RULE_EDITS:
        spans = [x for x in spans if x[0]["origin"] == "llm"]
    if only_llm_refs is not None:
        spans = [x for x in spans if x[0]["origin"] != "llm" or x[0]["ref"] in only_llm_refs]
        spans = [x for x in spans if x[0]["origin"] == "llm" or not ctx._reviewed_rule.get(x[0]["id"])]
    if not spans:
        return {}, 0, ""
    ls = _line_starts(text2)
    env_txt = "\n".join("- " + s for s in env_summary_lines(ctx.env))
    jobs = []
    for la, lb, items in _review_chunks(text2, spans, rel):
        code = "\n".join("%d %s" % (k, text2[ls[k - 1]:(ls[k] - 1 if k < len(ls) else len(text2))]) for k in range(la, lb + 1))
        rows = []
        for k, (e, a, b) in enumerate(items, 1):
            ea, eb = bisect.bisect_right(ls, a), bisect.bisect_right(ls, max(a, b - 1))
            la2 = ls[ea - 1]                                   # 바뀐 곳이 든 줄 전체를 보여 준다(바뀐 글만으로는 판단하기 어렵다)
            lb2 = ls[eb] - 1 if eb < len(ls) else len(text2)
            after_lines = text2[la2:lb2]
            before_lines = text2[la2:a] + e["before"] + text2[b:lb2]
            rows.append("R%d (%d~%d줄, %s) 지침: %s\n변경 전:\n%s\n변경 후:\n%s" % (
                k, ea, eb, {"llm": "sLLM 수정", "rule": "규칙 수정", "request": "요청사항 수정"}.get(e["origin"], e["origin"]),
                _edit_guide(ctx, e, all_tasks), before_lines[:800] or "(없음)", after_lines[:800] or "(지움)"))
        prompt = REVIEW_USER.format(env=env_txt, edits="\n\n".join(rows), path=rel, start_line=la, end_line=lb, code=code)
        if not fits_limit(llm, count_tokens(llm, REVIEW_SYSTEM + prompt)):
            continue                                           # 한도를 넘는 묶음은 재검토하지 않는다(보고서에 남는다)
        jobs.append((prompt, items))
    max_calls, found, n_call, why = int(ctx.opts.get("max_calls") or 0), {}, 0, ""
    todo = []
    for prompt, items in jobs:
        key = sha256_bytes(("review\0" + llm["model"] + "\0" + REVIEW_SYSTEM + "\0" + prompt).encode("utf-8"))
        cached = st.one("SELECT response FROM llm_cache WHERE key=?", (key,))
        if cached is None and max_calls and ctx.llm_calls >= max_calls:
            why = "호출 예산(--max-calls %d)을 다 써서 재검토하지 못한 묶음이 있음" % max_calls
            continue
        if cached is None:
            ctx.llm_calls += 1
            n_call += 1
        todo.append((prompt, items, key, cached))
    if todo:
        LOG6.info("%s: 수정 %d건을 %d번에 나눠 sLLM 이 재검토합니다(새 호출 %d건)" % (rel, sum(len(j[1]) for j in todo), len(todo), n_call))

    def call(job):
        prompt, items, key, cached = job
        return cached if cached is not None else llm_chat(llm, REVIEW_SYSTEM, prompt)
    with ThreadPoolExecutor(max_workers=max(1, int(llm["max_parallel"]))) as ex:
        res = list(ex.map(call, todo))
    for (prompt, items, key, cached), r in zip(todo, res):
        k = ctx._review_no = getattr(ctx, "_review_no", 0) + 1
        write_text(ctx.p("logs", "llm", "review%04d_prompt.txt" % k), REVIEW_SYSTEM + "\n\n=====\n\n" + prompt)
        if cached is not None:
            content = cached
        else:
            ok, content = r[0], r[1]
            if not ok:
                write_text(ctx.p("logs", "llm", "review%04d_response.txt" % k), "호출 실패: " + str(content))
                why = why or "재검토 호출이 실패한 묶음이 있음"
                continue
            st.x("INSERT OR REPLACE INTO llm_cache(key,response) VALUES(?,?)", (key, content))
        write_text(ctx.p("logs", "llm", "review%04d_response.txt" % k), content)
        for m in re.finditer(r"(?m)^\s*R(\d+)\s*[:：]\s*(OK|ERROR)\b[ \t:：-]*(.*)$", content):
            i = int(m.group(1)) - 1
            if 0 <= i < len(items) and m.group(2) == "ERROR":
                found.setdefault(items[i][0]["id"], []).append("sLLM 재검토: " + (m.group(3).strip()[:200] or "사유 없음"))
        for e, _a, _b in items:
            if e["origin"] != "llm":
                ctx._reviewed_rule[e["id"]] = True
            ctx._review_done.add(e["id"])
    st.commit()
    return found, n_call, why


def _post_keep_rest(ctx, t, errs_by_edit, msgs, why):
    """(0.12.2, A-2) 재시도 뒤에도 검사에 걸린 작업: 걸린 수정(원인)과, 그것이 건드린 '머리가 바뀐 함수'의 같은 작업 수정만 뺀다.
    남는 수정이 있으면 작업은 받은 것으로 두고(검증 단계가 다시 컴파일한다) True. 남는 것이 없거나 원인을 모르면 False(예전처럼 작업 전체를 뺀다).
    원인이 그 작업이 연 변경 묶음의 이름을 건드렸을 때만 묶음을 실패로 한다."""
    st, tid = ctx.store, t["id"]
    cause = [r["id"] for r in st.q("SELECT id FROM edits WHERE origin='llm' AND ref=? AND status IN (?,?,?,?)", ("task%d" % tid,) + _LIVE) if r["id"] in errs_by_edit]
    if not cause:
        return False
    total = st.one("SELECT COUNT(*) FROM edits WHERE origin='llm' AND ref=? AND status IN (?,?,?,?)", ("task%d" % tid,) + _LIVE) or 0
    if len(cause) >= total:
        return False
    iface = _s8_iface_names(ctx)
    names = set()
    for r in st.q("SELECT before, after FROM edits WHERE id IN (%s)" % ",".join(str(int(x)) for x in cause)):
        both = (r["before"] or "") + "\n" + (r["after"] or "")
        names |= {n for n in iface if re.search(r"(?<![\w$])%s(?![\w$])" % re.escape(n), both)}
    note = "수정 뒤 검사 실패(%s): %s. 원인 수정만 뺌(같은 작업의 나머지 수정은 검증 단계가 다시 컴파일로 확인)" % (why, "; ".join(msgs))
    reject_edits(ctx, [(eid, note[:600]) for eid in cause])
    if names:
        _drop_named(ctx, tid, names, note)
    cs = t.get("cset")
    if cs and cs in ctx._csets and names & (set(ctx._csets[cs].get("names") or ()) | {q["ch"]["name"].split("::")[-1] for q in ctx._csets[cs].get("changes") or []}):
        _cset_fail(ctx, cs, "수정 뒤 검사 실패(작업 %d)" % tid)
    left = st.one("SELECT COUNT(*) FROM edits WHERE origin='llm' AND ref=? AND status IN (?,?,?,?)", ("task%d" % tid,) + _LIVE) or 0
    if not left:
        st.x("UPDATE tasks SET status='manual', note=? WHERE id=?", ("수정 뒤 검사 실패", tid))
        return True
    for r in st.q("SELECT id, note FROM edits WHERE origin='llm' AND ref=? AND status IN (?,?,?,?)", ("task%d" % tid,) + _LIVE):
        st.x("UPDATE edits SET review=1, note=? WHERE id=?", (((r["note"] or "") + "; " if r["note"] else "") + "같은 작업의 다른 수정이 검사에 걸려 빠짐", r["id"]))
    st.x("UPDATE tasks SET status='done', note=? WHERE id=?", ("수정 뒤 검사에서 일부를 뺌(원인 %d건, 남은 %d건)" % (len(cause), left), tid))
    LOG6.warn("작업 %d (%s): 재시도 뒤에도 검사에 걸린 수정 %d건만 빼고 나머지 %d건은 둡니다(검증 단계가 다시 컴파일)" % (tid, t["path"], len(cause), left))
    return True


def _post_check(ctx, all_tasks):
    """수정 뒤 검사(고정 로직). 이번에 끝난 sLLM 작업의 수정을 병합한 결과로 검사하고, 걸린 작업은 오류를 붙여 다시 보낸다.
    검사: 컴파일할 수 있는 파일은 cl 로(새 오류만), 할 수 없는 파일은 --post-check true 일 때 sLLM 재검토로.
    돌려주는 값: 다시 보낼 작업 목록(재시도는 작업마다 POST_RETRY_ROUNDS 번까지)"""
    st = ctx.store
    done = [t for tid, t in all_tasks.items() if tid not in ctx._post_checked
            and st.one("SELECT status FROM tasks WHERE id=?", (tid,)) == "done"]
    for t in done:
        ctx._post_checked.add(t["id"])
    first = not ctx._post_first_done
    ctx._post_first_done = True
    refs = {"task%d" % t["id"] for t in done}
    rels = sorted({r["path"] for r in st.q("SELECT DISTINCT path, ref FROM edits WHERE origin='llm' AND status IN (?,?,?,?)", _LIVE) if r["ref"] in refs})
    if first and post_check_on(ctx):                           # 재검토는 수정 범위 모두(규칙, 요청사항 수정도)를 본다. 처음 한 번
        rels = sorted(set(rels) | {r["path"] for r in st.q("SELECT DISTINCT path FROM edits WHERE status IN (?,?,?,?)", _LIVE)})
    if not rels:
        return []
    use_cl = ctx.grade == "나" and ctx.cfg["compile"]["mode"] != "off"
    errs_by_edit, stat = {}, ctx._post_stat
    cl_res = {}
    if use_cl:
        try:
            cl_res, cl_errs, cl_info = _precheck_compile(ctx, rels)
            got, loose, side = _attach_all(ctx, cl_errs, cl_info)   # 고친 파일에 난 오류를 그 오류를 낸 수정에 붙인다(후보가 여럿이면 빼고 다시 컴파일해 가린다)
            for eid, msgs in got.items():
                errs_by_edit.setdefault(eid, []).extend("컴파일 " + m for m in msgs)
            stat["loose"] += len(loose)
            stat["loose_list"].extend(loose)
            stat["side_list"].extend(side)
        except Exception as ex:
            LOG6.warn("수정 뒤 컴파일 사전 검사를 하지 못함(%s)" % ex)
    for rel in rels:
        ok, note = cl_res.get(rel, (None, ""))
        if ok is not None:
            stat["cl_last"][rel] = ok                          # 파일마다 마지막 검사 결과로 센다(재시도 뒤 다시 검사하면 덮어쓴다)
            stat["cl_pass"] = sum(1 for v in stat["cl_last"].values() if v)
            stat["cl_fail"] = len(stat["cl_last"]) - stat["cl_pass"]
        if ok is True:
            for e, _a, _b in _merged_spans(ctx, rel)[2]:
                if e["origin"] == "llm" and e["ref"] in refs:
                    ctx._edit_level[e["id"]] = "컴파일 사전 검사 통과" + ("" if os.path.splitext(rel)[1].lower() in _SRC_EXTS else "(include 하는 소스로)")
            continue
        if ok is False:
            continue
        if post_check_on(ctx):                                 # 빌드로 확인할 수 없는 파일: sLLM 재검토
            found, n_call, why = _post_review(ctx, rel, all_tasks, None if first else refs)
            stat["review_calls"] += n_call
            stat["review_set"].add(rel)
            stat["review_files"] = len(stat["review_set"])
            if why:
                stat["review_skip"].append("%s: %s" % (rel, why))
            for eid, msgs in found.items():
                errs_by_edit.setdefault(eid, []).extend(msgs)
            for eid in ctx._review_done:
                ctx._edit_level.setdefault(eid, "sLLM 재검토")
    if not errs_by_edit:
        return []
    retry, by_task = [], {}
    for eid, msgs in errs_by_edit.items():
        row = st.q("SELECT id, origin, ref, issue_ids, note FROM edits WHERE id=?", (eid,))
        if not row:
            continue
        e = row[0]
        if e["origin"] != "llm":                               # 규칙·요청사항 수정: 같은 입력이면 같은 결과라 다시 시킬 수 없다. 의견을 남긴다
            stat["rule_flag"] += 1
            note = (e["note"] or "")
            if "sLLM 재검토 의견" not in note:
                st.x("UPDATE edits SET review=1, note=? WHERE id=?", ((note + "; " if note else "") + "sLLM 재검토 의견: " + "; ".join(msgs)[:300], eid))
            for iid in (e["issue_ids"] or "").split(","):
                if iid:
                    st.x("UPDATE issues SET status='manual', note=? WHERE id=?",
                         (("규칙(요청사항) 수정은 넣었고, 수정 뒤 검사에서 문제가 지적됨: " + "; ".join(msgs))[:600], int(iid)))
            continue
        if (e["ref"] or "").startswith("task") and e["ref"][4:].isdigit():
            by_task.setdefault(int(e["ref"][4:]), []).extend(msgs)
    for tid, msgs in by_task.items():
        t = all_tasks.get(tid)
        msgs = list(OrderedDict.fromkeys(msgs))[:6]
        if t is None:
            continue
        refs_t = ["task%d" % tid]
        if t.get("group") or t.get("post_round", 0) >= POST_RETRY_ROUNDS:
            why = ("분할 조각이라 다시 고치게 하지 않음" if t.get("group") else
                   "재시도 뒤에도 검사에서 걸림. 1차: %s" % "; ".join(t.get("post_err") or [])[:200])
            if use_cl and not t.get("group") and not t.get("depth") and _post_keep_rest(ctx, t, errs_by_edit, msgs, why):
                stat["failed"] += 1
                stat["kept_rest"] = stat.get("kept_rest", 0) + 1
                continue                                       # (0.12.2, A-2) 원인과 같은 이름 수정만 뺐다. 나머지는 검증 단계(S8)가 다시 컴파일로 본다
            _reject_task_edits(ctx, tid, "수정 뒤 검사 실패: %s (%s)" % ("; ".join(msgs), why))
            _mark_manual(ctx, t["issue_ids"], ("수정 뒤 검사 실패(%s): %s" % (why, "; ".join(msgs)))[:600])
            st.x("UPDATE tasks SET status='manual', note=? WHERE id=?", ("수정 뒤 검사 실패", tid))
            stat["failed"] += 1
            if t.get("cset"):
                _cset_fail(ctx, t["cset"], "수정 뒤 검사 실패(작업 %d)" % tid)
            continue
        prev = [(" ".join(r["before"].split())[:200], " ".join(r["after"].split())[:200]) for r in
                st.q("SELECT before, after FROM edits WHERE origin='llm' AND ref=? AND status IN (?,?,?,?) ORDER BY start", (refs_t[0],) + _LIVE)]
        _reject_task_edits(ctx, tid, "수정 뒤 검사에서 걸려 다시 고치게 함: %s" % "; ".join(msgs))
        cs = t.get("cset")
        if cs and cs == tid and cs in ctx._csets:              # 처음 수정을 다시 고친다: 그 수정으로 한 전파를 거두고, 새 답으로 다시 판정한다
            others = [x for x in ctx._csets[cs]["tasks"] if x != tid]
            if others:
                for x in others:                                # (0.12.3, A-6) 같은 도우미로 뺀다
                    _reject_task_edits(ctx, x, "처음 수정을 다시 고치게 해 전파를 거둠(변경 묶음 #%d)" % cs)
                for x in ctx._csets[cs]["tasks"]:
                    if x != tid:
                        st.x("UPDATE tasks SET status='cancelled', note=? WHERE id=?", ("처음 수정의 재시도로 거둠", x))
            st.x("UPDATE issues SET status='skipped', note=? WHERE source='impact' AND rule_id=?", ("처음 수정의 재시도로 거둠", "IMPACT-%d" % cs))
            ctx._csets.pop(cs, None)
            t["cset"] = None
        for iid in t["issue_ids"]:
            st.x("UPDATE issues SET status='open' WHERE id=?", (iid,))
        st.x("UPDATE tasks SET status='retry', note=? WHERE id=?", ("수정 뒤 검사 실패로 재시도", tid))
        t["post_round"] = t.get("post_round", 0) + 1
        t["post_err"] = msgs
        t["feedback"] = ""
        t["post_fb"] = ("- 이 작업의 이전 수정을 병합한 뒤 검사에서 문제가 나왔다. 이전 수정은 넣지 않았다(코드 조각은 원래 코드다):\n"
                         + "\n".join("  - 이전 수정: %s  ->  %s" % (b or "(없음)", a or "(지움)") for b, a in prev[:4])
                         + "\n" + "\n".join("  - 문제: " + m for m in msgs)
                         + "\n- 원래 지침대로 다시 고친다. 이 문제만 생기지 않게 하고, 원래 코드의 동작과 지침에 없는 줄은 바꾸지 않는다. "
                           "그렇게 고칠 수 없으면 NO_CHANGE")
        t["attempts"] = 0
        ctx._post_checked.discard(tid)
        retry.append(t)
        stat["retried"] += 1
    st.commit()
    if retry:
        LOG6.info("수정 뒤 검사: 걸린 sLLM 작업 %d건을 오류를 붙여 다시 보냅니다(재시도 %d회까지)" % (len(retry), POST_RETRY_ROUNDS))
    return retry


def _s6_next(ctx, all_tasks, phase):
    """sLLM 단계의 한 차례가 끝난 뒤: 변경 묶음을 정리하고, 전파할 것이 있으면 전파 작업을, 없으면 수정 뒤 검사의 재시도 작업을 돌려준다."""
    _cset_settle(ctx)
    if ctx._prop_queue:
        new = _impact_plan(ctx, all_tasks)
        if new:
            return new
    try:                                                       # (0.12.2, 13) 수정 뒤 검사(컴파일) 앞에 새 이름의 include 를 넣는다
        _auto_includes(ctx)
    except Exception as ex:
        LOG6.warn("새 이름의 include 를 정하지 못함(%s: %s)" % (type(ex).__name__, ex))
    retry = _post_check(ctx, all_tasks)
    if retry:
        return retry
    return _scope_ask(ctx, all_tasks)                          # (0.11.4, A1 다) 같은 요청의 다른 범위를 한 번 더 묻는다(propagate)


def _impact_hold(ctx):
    """병합 단계의 처음에 부른다: 전파가 대기로 남은 변경 묶음의 수정을 이번 결과에서 다시 뺀다(병합 단계가 held 를 되살리므로)."""
    refs = ctx.store.get_meta("impact_held", []) or []
    if refs:
        ctx.store.x("UPDATE edits SET status='held' WHERE origin='llm' AND status='accepted' AND ref IN (%s)" % ",".join("?" * len(refs)), refs)


def _impact_reset(ctx):
    """sLLM 단계에 들어올 때 영향도와 수정 뒤 검사의 상태를 비운다. S6 의 단계 상태는 모두 여기서 만든다(0.12.3, A-7).
      _prop_queue, _csets, _impact_guide, _site_depth   영향 전파와 변경 묶음(0.11.0)
      _impacts, _post_checked, _post_first_done, _post_stat, _cl_before, _edit_level, _reviewed_rule, _review_done   수정 뒤 검사(0.11.0)
      _arity_rejected   인자 수 정합 검사(0.11.2)    _fgrp, _fgrp_dropped   같은 요청의 같은 이름(0.11.3)
      _scope_q, _scope_asked, _scope_reasked   같은 요청의 다른 범위 확인(0.11.4, 0.11.5)
    파일·이름마다 한 번 구해 두는 표(_fproj, _incl_by, _virt, _ovl_tab 등)는 실행 동안 바뀌지 않아 여기서 비우지 않는다."""
    ctx.store.set_meta("impact_held", [])
    ctx.store.set_meta("overload_items", [])                 # (0.11.1) 겹지정 항목(보고서)
    ctx._arity_rejected = []
    ctx._fgrp, ctx._fgrp_dropped = OrderedDict(), []           # (0.11.3) 요청별 같은 이름 함수
    ctx._scope_q, ctx._scope_asked, ctx._scope_reasked = [], False, False   # (0.11.4) 같은 요청의 다른 범위 확인
    ctx._prop_queue, ctx._csets, ctx._impact_guide, ctx._site_depth = [], {}, {}, {}
    ctx._impacts, ctx._post_checked, ctx._post_first_done = [], set(), False
    ctx._cl_before, ctx._edit_level, ctx._reviewed_rule, ctx._review_done = {}, {}, {}, set()
    ctx._post_stat = {"cl_pass": 0, "cl_fail": 0, "loose": 0, "review_calls": 0, "review_files": 0, "review_set": set(), "review_skip": [],
                      "rule_flag": 0, "retried": 0, "failed": 0, "loose_list": [], "side_list": [], "isolate_runs": 0, "isolate_fixed": 0, "cl_last": {}}


def _impact_finish(ctx):
    """sLLM 단계의 끝: 규칙 수정의 영향을 보태고, 수정마다 확인 수준을 적고, out/impact.md 와 요약을 낸다."""
    st = ctx.store
    try:
        _impact_static(ctx)
    except Exception as ex:
        LOG6.warn("규칙 수정의 영향 판정 실패(%s)" % ex)
    for eid, lv in ctx._edit_level.items():
        row = st.q("SELECT note, status FROM edits WHERE id=?", (eid,))
        if row and row[0]["status"] in _LIVE and lv not in (row[0]["note"] or ""):
            st.x("UPDATE edits SET note=? WHERE id=?", (((row[0]["note"] or "") + "; " if row[0]["note"] else "") + "확인: " + lv, eid))
    n_retry_ok = 0
    for t in getattr(ctx, "_all_tasks", {}).values():
        if t.get("post_round") and st.one("SELECT status FROM tasks WHERE id=?", (t["id"],)) == "done":
            n_retry_ok += 1
            for r in st.q("SELECT id, note FROM edits WHERE origin='llm' AND ref=? AND status IN (?,?,?,?)", ("task%d" % t["id"],) + _LIVE):
                if "재시도로 고침" not in (r["note"] or ""):
                    st.x("UPDATE edits SET note=? WHERE id=?", (((r["note"] or "") + "; " if r["note"] else "") + "수정 뒤 검사에서 걸려 재시도로 고침", r["id"]))
    rows = ctx._impacts or []
    mode = impact_mode(ctx)
    L = ["# 수정의 영향도", "", "- 모드(--impact): %s" % mode,
         "- 판정: 수정 전후의 선언(함수 머리, 전역 변수, 매크로, typedef, 구조체·클래스)을 견준다. 함수 본문 안의 수정은 인터페이스를 바꾸지 않는 것으로 본다",
         "- 영향받는 곳: 같은 이름을 쓰는 곳(글자 수준). 자유 함수는 범위 안만 본다(static 은 그 파일, 그 밖은 그 파일이 드는 프로젝트. 0.11.3). "
         "범위 안에 같은 이름이 여럿이거나 소속을 모르는 것, 이름이 아닌 길로 불리는 것은 '판정 못 함'에 적는다",
         "- 한도: 깊이 %d, 변경 묶음당 파일 %d개·영향받는 곳 %d곳·전파 작업 %d건" % (IMPACT_MAX_DEPTH, IMPACT_MAX_FILES, IMPACT_MAX_SITES, IMPACT_MAX_TASKS), ""]
    if rows:
        L += _table(["파일:줄", "출처", "종류", "이름", "전", "후", "영향받는 곳", "막은 까닭·판정 못 함", "처리"], [
            ("%s:%d" % (r["rel"], r["line"]), "%s %s" % (r["origin"], r["ref"]), IMPACT_KINDS.get(r["kind"], r["kind"]), r["name"],
             r["before"][:80], r["after"][:80], "%d곳(파일 %d개%s)" % (r["n_sites"], len(r["files"]), (": " + ", ".join(r["files"][:3])) if r["files"] else ""),
             "; ".join(r["why"])[:200] or "-", r["action"]) for r in rows])
    else:
        L.append("인터페이스를 바꾼 수정이 없다.")
    sc_rows, sc_seen = [], set()
    for r in rows:
        if r.get("scope") and (r["rel"], r["name"], r["scope"]) not in sc_seen:
            sc_seen.add((r["rel"], r["name"], r["scope"]))
            sc_rows.append(("%s:%d" % (r["rel"], r["line"]), r["name"], r["scope"],
                            ", ".join("%s:%d" % x for x in r["others"][:4]) + (" 외 %d" % (len(r["others"]) - 4) if len(r["others"]) > 4 else "") or "-"))
    if sc_rows:
        L += ["", "## 함수의 범위와 같은 이름의 다른 함수(0.11.3)", "",
              "바뀐 자유 함수가 닿는 범위다. 다른 범위의 같은 이름(다른 파일의 static, 다른 프로젝트의 함수)은 다른 함수라 고치지 않았다.", ""]
        L += _table(["파일:줄", "이름", "범위", "고치지 않은 같은 이름의 정의"], sc_rows)
    if getattr(ctx, "_fgrp_dropped", None):
        L += ["", "## 같은 요청의 같은 이름 함수를 함께 뺀 것(propagate)", ""] + ["- " + w[:300] for w in ctx._fgrp_dropped[:20]]
    L += _scope_report_lines(ctx)
    cs = [(k, c) for k, c in sorted(ctx._csets.items())]
    out_files = sorted({r["path"] for r in st.q("SELECT DISTINCT e.path FROM edits e WHERE e.origin='llm' AND e.status IN (?,?,?,?)", _LIVE)
                        if _out_of_scope(ctx, r["path"])})
    if out_files:
        L += ["", "## 처리 범위(--only, --exclude) 밖인데 영향 전파로 바꾼 파일", "",
              "처리 범위 안의 수정이 바꾼 선언에 맞추는 줄만 고쳤다. 이 파일의 다른 탐지 결과는 처리하지 않았다.", ""]
        L += ["- `%s`" % x for x in out_files]
    if cs:
        L += ["", "## 변경 묶음(영향 전파)", ""] + _table(["묶음", "처음 작업", "작업 수", "영향받는 곳", "파일", "결과"], [
            ("#%d" % k, "task%d" % c["seed"], len(c["tasks"]), c["sites"], len(c["files"]), ("실패: " + c["failed"]) if c["failed"] else "받음")
            for k, c in cs])
    ps = ctx._post_stat
    L += ["", "## 수정 뒤 검사", "",
          "- 컴파일 사전 검사: 통과 %d파일, 새 오류 %d파일(헤더는 include 하는 소스 %d개까지로 컴파일). 어느 수정에도 붙이지 못한 오류 %d건은 검증 단계가 처리"
          % (ps["cl_pass"], ps["cl_fail"], HEADER_CHECK_SOURCES, ps["loose"]),
          "- 원인 가리기: 원인 후보 수정이 여럿인 오류 %d건을 원인만 남게 좁힘(후보를 하나씩 빼고 다시 컴파일 %d회. 상한 %d회)"
          % (ps["isolate_fixed"], ps["isolate_runs"], ISOLATE_MAX_COMPILES),
          "- sLLM 재검토(--post-check %s): %d파일, 호출 %d회%s" % ("true" if post_check_on(ctx) else "false", ps["review_files"], ps["review_calls"],
                                                          ("; " + "; ".join(ps["review_skip"][:3])) if ps["review_skip"] else ""),
          "- 재시도(고정 %d회): 보낸 작업 %d건, 재시도로 고친 것 %d건, 재시도 뒤에도 실패한 것 %d건(그 가운데 원인 수정만 빼고 나머지를 둔 것 %d건)"
          % (POST_RETRY_ROUNDS, ps["retried"], n_retry_ok, ps["failed"], ps.get("kept_rest", 0)),
          "- 규칙·요청사항 수정에 문제가 지적된 것: %d건(수정은 넣고 수동 검토로)" % ps["rule_flag"],
          "- 인자 수 정합 검사(0.11.2): 맞지 않아 뺀 sLLM 수정 %d건" % len(getattr(ctx, "_arity_rejected", []) or [])]
    for w in (getattr(ctx, "_arity_rejected", []) or [])[:20]:
        L.append("  - " + w[:300])
    if ps["loose_list"]:
        L += ["", "### 어느 수정에도 붙이지 못한 새 컴파일 오류", ""] + ["- %s %d줄: %s" % (f or "(패키지 밖)", ln, m) for f, ln, m in ps["loose_list"][:20]]
    if ps["side_list"]:
        L += ["", "### 고치지 않은 파일에 난 새 컴파일 오류(사이드이펙트. --impact %s 가 정함)" % mode, ""] + [
            "- %s %d줄: %s" % (f, ln, m) for f, ln, m in ps["side_list"][:20]]
    write_text(ctx.p("out", "impact.md"), "\n".join(L) + "\n")
    st.set_meta("impact_summary", {"mode": mode, "changes": len(rows), "out_files": out_files, "blocked": sum(1 for r in rows if r["action"].startswith("기각")),
                                   "csets": len(cs), "cset_failed": sum(1 for _k, c in cs if c["failed"]), "post": dict(ps, retry_ok=n_retry_ok,
                                   review_skip=len(ps["review_skip"]), review_set=sorted(ps["review_set"]), cl_last=len(ps["cl_last"]), loose_list=len(ps["loose_list"]),
                                   side_list=len(ps["side_list"])), "post_check": post_check_on(ctx)})
    st.commit()
    if rows or cs or ps["retried"] or ps["review_files"]:
        LOG6.info("영향도: 인터페이스를 바꾼 수정 %d건(막음 %d건), 변경 묶음 %d개(실패 %d개). 수정 뒤 검사: 재시도 %d건, 재시도로 고침 %d건, 실패 %d건. out/impact.md"
                  % (len(rows), sum(1 for r in rows if r["action"].startswith("기각")), len(cs), sum(1 for _k, c in cs if c["failed"]),
                     ps["retried"], n_retry_ok, ps["failed"]))


def _impact_report_lines(ctx):
    """보고서에 붙일 영향도와 수정 뒤 검사의 요약"""
    s = ctx.store.get_meta("impact_summary", None)
    if not s:
        return []
    p = s["post"]
    L = _auto_include_lines(ctx) + ["", "### 수정의 영향도와 수정 뒤 검사", "",
            "- 영향도(--impact %s): 인터페이스(함수 머리, 전역, 매크로, 구조체)를 바꾼 수정 %d건, 막은 것 %d건, 변경 묶음 %d개(실패 %d개). `impact.md`"
            % (s["mode"], s["changes"], s["blocked"], s["csets"], s["cset_failed"])]
    if s.get("out_files"):
        L.append("- **처리 범위 밖인데 영향 전파로 바꾼 파일 %d개**: %s" % (len(s["out_files"]), ", ".join(s["out_files"][:5])))
    return L + [
            "- 수정 뒤 검사: 컴파일 사전 검사 통과 %d파일·새 오류 %d파일, sLLM 재검토 %d파일(호출 %d회, --post-check %s)"
            % (p["cl_pass"], p["cl_fail"], p["review_files"], p["review_calls"], "true" if s["post_check"] else "false"),
            "- 재시도(고정 %d회): 보낸 작업 %d건, 고친 것 %d건, 재시도 뒤에도 실패해 뺀 것 %d건. 규칙·요청사항 수정에 지적된 것 %d건"
            % (POST_RETRY_ROUNDS, p["retried"], p["retry_ok"], p["failed"], p["rule_flag"])]


def s6_llm(ctx):
    """sLLM 단계. 본체(_s6_core)를 영향도와 수정 뒤 검사의 준비와 마무리로 감싼다(0.11.0)."""
    _impact_reset(ctx)
    retry = bool(getattr(ctx, "retry", None))
    if not retry:
        ctx.store.x("DELETE FROM issues WHERE source='impact'")   # 영향 전파의 이슈는 이 단계가 다시 만든다
    try:
        if not retry:
            _s6_core(ctx)
            _s6_finalize(ctx)
        elif _retry_phase_b(ctx):                              # (0.14.0) 재처리: 기준 실행의 결과는 그대로 두고, 고른 주제의 곳만 코멘트를 붙여 다시 묻는다
            _s6_core(ctx, keep=True)
            _s6_finalize(ctx)
        try:                                                   # (0.12.2, 13) 수정이 새로 쓴 이름의 include
            n_inc = _auto_includes(ctx)
            if n_inc:
                LOG6.info("새 이름의 include: 표준 C 헤더 %d개를 넣었습니다(그 이름을 쓴 수정과 한 묶음)" % n_inc)
        except Exception as ex:
            LOG6.warn("새 이름의 include 를 정하지 못함(%s: %s)" % (type(ex).__name__, ex))
    finally:
        try:
            _impact_finish(ctx)
        except Exception as ex:
            LOG6.warn("영향도와 수정 뒤 검사의 요약을 내지 못함(%s)" % ex)


# ---- (0.12.2, 13) 수정이 새로 쓰게 된 이름의 include ----------------------------------------------------------
# 넣는 헤더는 표준 C 헤더로 한정한다(C 표준 7.1.2: 어떤 순서로 몇 번 include 해도 같다. assert.h 는 NDEBUG 때문에 뺀다).
# SDK 헤더(windows.h, winsock2.h, ws2tcpip.h 등)는 순서를 보장할 수 없어 넣지 않고 수동 검토로 남긴다.
AUTO_INC_ALLOW = frozenset("""ctype.h errno.h float.h limits.h locale.h math.h setjmp.h signal.h stdarg.h stddef.h stdio.h stdlib.h
string.h time.h wchar.h wctype.h stdint.h inttypes.h""".split())
_STD_NAME_HDR = {}
for _h, _ns in (("stddef.h", "size_t ptrdiff_t offsetof max_align_t"),
                ("string.h", "memcpy_s memmove_s strcpy_s strncpy_s strcat_s strncat_s strtok_s strnlen strnlen_s strerror_s _strdup _stricmp "
                             "_strnicmp _strlwr_s _strupr_s _strset_s _strnset_s memcpy memmove memset memcmp memchr strcpy strncpy strcat strncat strlen "
                             "strcmp strncmp strchr strrchr strstr strtok strerror strspn strcspn strpbrk"),
                ("stdio.h", "sprintf_s _snprintf_s vsprintf_s _vsnprintf_s sscanf_s fscanf_s scanf_s fopen_s freopen_s tmpnam_s gets_s printf_s "
                            "fprintf_s _fileno sprintf snprintf vsprintf printf fprintf fopen fclose fgets fputs fread fwrite sscanf FILE"),
                ("stdlib.h", "_itoa_s _ltoa_s _ultoa_s _i64toa_s _ui64toa_s _itow_s getenv_s _dupenv_s _splitpath_s _makepath_s mbstowcs_s "
                             "wcstombs_s _ecvt_s _fcvt_s _gcvt_s qsort_s atoi atol atof strtol strtoul strtod malloc calloc realloc free exit abort "
                             "qsort bsearch rand srand abs labs div_t"),
                ("time.h", "localtime_s gmtime_s ctime_s asctime_s _localtime64_s _gmtime64_s time_t clock_t mktime strftime difftime clock"),
                ("wchar.h", "wcscpy_s wcscat_s wcsncpy_s wcsncat_s wcstok_s swprintf_s _wcsdup wcslen wcscpy wcscat wcscmp wint_t mbstate_t"),
                ("ws2tcpip.h", "inet_pton inet_ntop InetPton InetNtop getaddrinfo freeaddrinfo getnameinfo")):
    for _n in _ns.split():
        _STD_NAME_HDR.setdefault(_n, _h)
_STD_NAME_ALSO = {"size_t": ("stdio.h", "stdlib.h", "string.h", "time.h", "wchar.h"),   # C 표준이 이 헤더들에서도 정의하는 이름
                  "wchar_t": ("stdlib.h", "wchar.h")}
AUTO_INC_SYSTEM = ("너는 C/C++ 의 include 를 고른다. 주어진 이름들의 선언이 들어 있는 헤더를 고른다. "
                   "답은 'INCLUDE: <헤더이름>' 줄들, 또는 필요 없거나 확실하지 않으면 'NONE' 한 줄만 쓴다. 설명은 쓰지 않는다.")


def _new_names(ctx, rel):
    """(0.12.2) rel 의 살아 있는 수정이 새로 쓰게 된 바깥 이름(함수 호출, 선언의 타입). 원래 파일과 include 로 닿는 패키지 파일 어디에도 없는 이름만.
    돌려주는 값: {이름: [그 이름을 쓴 수정 id]}"""
    d = get_doc(ctx, rel)
    seen_txt = d.code
    for p in _inc_reach(ctx, rel):
        if p != rel:
            try:
                seen_txt += "\n" + get_doc(ctx, p).code
            except Exception:
                pass
    known = set(re.findall(r"[A-Za-z_]\w*", seen_txt))
    asked = set()
    for a in (ctx.request.get("asks_raw") or []):              # 사용자가 요청문에 쓴 이름은 사용자가 정한 것이다(묻지 않는다)
        asked |= set(re.findall(r"[A-Za-z_]\w*", a.get("text") or ""))
    out = OrderedDict()
    for e in ctx.store.q("SELECT id, before, after FROM edits WHERE path=? AND status IN (?,?,?,?)", (rel,) + _LIVE):
        mk = mask_code(e["after"] or "")[0]
        names = set(re.findall(r"(?<![\w.>:])([A-Za-z_]\w*)\s*\(", mk))
        names |= set(re.findall(r"(?:^|(?<=[(,;{]))\s*(?:const\s+)?([A-Za-z_]\w*)\s*[*&]?\s+[*&]?\s*[A-Za-z_]\w*\s*(?=[=;,)\[])", mk, re.M))
        prev = set(re.findall(r"[A-Za-z_]\w*", e["before"] or "")) & known
        for n in names:
            if n in known or n in _CPP_WORDS or n in _OVL_SKIP or (n in _NAME_SKIP and n not in _STD_NAME_HDR):
                continue                                       # size_t 같은 표준 타입은 _NAME_SKIP 에 있어도 본다
            if n not in _STD_NAME_HDR and (n in asked or any(len(p) >= 4 and (n.startswith(p) or n.lstrip("_").startswith(p.lstrip("_"))) for p in prev)):
                continue                                       # 바뀌기 전 이름을 늘인 이름(SetWindowLong -> SetWindowLongPtr)은 같은 헤더, 요청문의 이름은 사용자가 정함
            out.setdefault(n, []).append(e["id"])
    return out, known


def _inc_has(ctx, rel, hdr):
    """rel(과 include 로 닿는 패키지 파일)에 hdr 의 include 가 이미 있는가(<cstring> 같은 C++ 이름도 본다)"""
    base = hdr[:-2] if hdr.endswith(".h") else hdr
    rx = re.compile(r'(?m)^\s*#\s*include\s*[<"](?:%s|c%s)[>"]' % (re.escape(hdr), re.escape(base)))
    for p in _inc_reach(ctx, rel):                             # 이번 실행의 다른 수정이 이미 넣었다(이 파일이나 include 로 닿는 헤더에. offsetof 의 stddef.h 등)
        for e in ctx.store.q("SELECT after FROM edits WHERE path=? AND status IN (?,?,?,?)", (p,) + _LIVE):
            if rx.search(e["after"] or ""):
                return True
    for p in _inc_reach(ctx, rel):
        try:
            if rx.search(get_doc(ctx, p).text):
                return True
        except Exception:
            continue
    return False


def _auto_inc_llm(ctx, rel, names, d, merged):
    """(0.12.2) 표에 없는 새 이름의 헤더를 sLLM 에 묻는다(파일 하나에 한 번). 돌려주는 값: [헤더] 또는 None(묻지 못함)"""
    llm = ctx.cfg["llm"]
    if not llm.get("endpoint") or ctx.opts.get("no_llm"):
        return None
    max_calls = int(ctx.opts.get("max_calls") or 0)
    incs = [m.group(2) for m in _INC_RE.finditer(d.text)]
    diff = "".join(difflib.unified_diff(d.text.splitlines(True), merged.splitlines(True), n=1))[:6000]
    prompt = ("[파일] %s\n[지금 include]\n%s\n[새로 쓰인 이름]\n%s\n[바뀐 곳(diff)]\n%s\n이 이름들의 선언이 든 헤더를 고른다."
              % (rel, "\n".join("- " + x for x in incs) or "(없음)", ", ".join(sorted(names)), diff))
    key = sha256_bytes(("autoinc\0" + llm["model"] + "\0" + AUTO_INC_SYSTEM + "\0" + prompt).encode("utf-8"))
    cached = ctx.store.one("SELECT response FROM llm_cache WHERE key=?", (key,))
    if cached is None:
        if max_calls and ctx.llm_calls >= max_calls:
            return None
        ctx.llm_calls += 1
        ok, content, _ms, _info = llm_chat(llm, AUTO_INC_SYSTEM, prompt)
        if not ok:
            return None
        ctx.store.x("INSERT OR REPLACE INTO llm_cache(key,response) VALUES(?,?)", (key, content))
    else:
        content = cached
    k = ctx._autoinc_no = getattr(ctx, "_autoinc_no", 0) + 1
    write_text(ctx.p("logs", "llm", "autoinc%04d_prompt.txt" % k), AUTO_INC_SYSTEM + "\n\n=====\n\n" + prompt)
    write_text(ctx.p("logs", "llm", "autoinc%04d_response.txt" % k), content)
    return [m.group(1).strip().lower() for m in re.finditer(r"(?m)^\s*INCLUDE\s*:\s*<([^<>\s]+)>\s*$", content)]


def _auto_includes(ctx, only=None):
    """(0.12.2, 13) sLLM 단계의 끝: 수정이 새로 쓰게 된 이름의 선언이 그 파일에서 보이지 않으면 표준 C 헤더를 include 한다.
    1) 이름 -> 헤더 표(_STD_NAME_HDR) 2) 표에 없는 이름은 파일마다 한 번 sLLM 에 묻는다(답은 허용 목록 안의 헤더만)
    넣는 자리는 규칙이 정한다(#if 밖의 마지막 #include 다음 줄). 넣기 전에 이름 겹침을 본다. include 는 그 이름을 쓴 수정과 한 묶음이다
    (그 수정이 모두 빠지면 함께 뺀다: _auto_include_prune). SDK 헤더는 넣지 않고 수동 검토로 둔다. 돌려주는 값: 넣은 수"""
    st = ctx.store
    rows = st.get_meta("auto_includes", []) or []
    n_add = 0
    sql_i = ("INSERT INTO issues(path,start,end,line,source,rule_id,tier,llm,title,detail,after,review,status,note) "
             "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)")
    sql_e = "INSERT INTO edits(path,base,start,end,before,after,origin,ref,issue_ids,review,status,note) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)"
    for r in st.q("SELECT DISTINCT path FROM edits WHERE status IN (?,?,?,?) ORDER BY path", _LIVE):
        rel = r["path"]
        if only is not None and rel not in only:
            continue
        try:
            nn, known = _new_names(ctx, rel)
        except Exception as ex:
            LOG6.debug("%s: 새 이름을 찾지 못함(%s)" % (rel, ex))
            continue
        if not nn:
            continue
        want, unknown = OrderedDict(), []
        for n, deps in nn.items():
            h = _STD_NAME_HDR.get(n)
            if h:
                want.setdefault(h, ([], []))
                want[h][0].append(n)
                want[h][1].extend(deps)
            else:
                unknown.append(n)
        for h in list(want):                                   # 원래 코드가 그 헤더의 다른 이름을 이미 썼다(strcpy -> strcpy_s): 그 헤더는 보인다
            if any(n2 in known for n2, h2 in _STD_NAME_HDR.items() if h2 == h):
                want.pop(h)
        d = get_doc(ctx, rel)
        if unknown and not (ctx.grade == "나" and ctx.cfg["compile"]["mode"] != "off"):   # 빌드 환경이면 컴파일이 정한다(묻지 않는다)
            _dd, merged, _b = build_merged(ctx, rel)
            got = _auto_inc_llm(ctx, rel, unknown, d, merged)
            for h in got or []:
                deps = [i for n in unknown for i in nn[n]]
                want.setdefault(h, ([], []))
                want[h][0].extend(unknown)
                want[h][1].extend(deps)
        fn0 = st.one("SELECT MIN(sig_start) FROM functions WHERE path=?", (rel,))
        for h, (names, deps) in want.items():
            if _inc_has(ctx, rel, h):
                continue
            if all(any(_inc_has(ctx, rel, h2) for h2 in _STD_NAME_ALSO.get(n, ())) for n in names):
                continue                                       # size_t 는 string.h 등에도 있다: 이미 include 된 표준 헤더로 보인다
            line0 = d.line_of(fn0) if fn0 is not None else 1
            if st.one("SELECT COUNT(*) FROM issues WHERE path=? AND rule_id='AUTO-INCLUDE' AND status='manual' AND detail=?", (rel, ", ".join(names)[:300])):
                continue                                       # 앞 차례에 이미 수동 검토로 남겼다
            if h not in AUTO_INC_ALLOW:
                st.x(sql_i, (rel, 0, 0, line0, "request", "AUTO-INCLUDE", "T3", 0, "새 이름의 헤더", ", ".join(names)[:300], None, 0, "manual",
                             ("수정이 새로 쓴 %s 의 선언은 %s 에 있다. 표준 C 헤더가 아니어서(순서를 보장할 수 없어) 자동으로 넣지 않음. 필요하면 사람이 넣는다"
                              % (", ".join(names), h))[:600]))
                continue
            clash = _std_name_clash(ctx, rel, h)
            ip = _sx_include_at(d, fn0 if fn0 is not None else len(d.text))
            if ip is None and rel.lower().endswith(_HEADER_EXT):    # include 가 하나도 없는 헤더: #pragma once 나 include 가드(#ifndef X / #define X) 다음 줄
                gm = re.match(r"(?:\s*(?://[^\n]*|/\*.*?\*/))*\s*(?:#\s*pragma\s+once[^\n]*\n|#\s*ifndef\s+(\w+)[^\n]*\n\s*#\s*define\s+\1\b[^\n]*\n)", d.text, re.S)
                ip = gm.end() if gm else None
            ip1 = shift_pos(ip, live_edits(ctx, rel, "snapshot")) if ip is not None else None
            if clash or ip1 is None or any(e["start"] < ip1 < e["end"] for e in live_edits(ctx, rel, "post_rule")):
                st.x(sql_i, (rel, 0, 0, line0, "request", "AUTO-INCLUDE", "T3", 0, "새 이름의 헤더", ", ".join(names)[:300], None, 0, "manual",
                             ("수정이 새로 쓴 %s 를 쓰려면 %s 가 필요한데 넣지 않음: %s" % (", ".join(names), h,
                              ("이 파일이 직접 정의한 %s 와 겹칠 수 있음" % ", ".join(clash)) if clash else "include 를 넣을 자리를 찾지 못함(#if 밖의 #include 줄이 없음)"))[:600]))
                continue
            note = "자동 include: %s 를 쓰려고 %s 를 include(표준 C 헤더)" % (", ".join(sorted(set(names))), h)
            cur = st.x(sql_i, (rel, ip, ip, d.line_of(ip), "request", "AUTO-INCLUDE", "T1", 0, "새 이름의 헤더를 include", h, None, 0, "open", note[:300]))
            ce = st.x(sql_e, (rel, "post_rule", ip1, ip1, "", "#include <%s>\n" % h, "request", "AUTO-INCLUDE", str(cur.lastrowid), 1, "accepted", note[:300]))
            rows.append({"eid": ce.lastrowid, "rel": rel, "hdr": h, "names": sorted(set(names)), "deps": sorted(set(deps))})
            n_add += 1
            LOG6.info("%s: %s" % (rel, note))
    st.set_meta("auto_includes", rows)
    st.commit()
    return n_add


def _auto_include_prune(ctx):
    """(0.12.2) 자동으로 넣은 include 가운데 그것을 필요로 한 수정이 모두 빠진 것을 뺀다. 돌려주는 값: 바뀐 파일 목록"""
    st, out = ctx.store, set()
    for x in st.get_meta("auto_includes", []) or []:
        row = st.q("SELECT status FROM edits WHERE id=?", (x["eid"],))
        if not row or row[0]["status"] not in _LIVE:
            continue
        live = st.one("SELECT COUNT(*) FROM edits WHERE id IN (%s) AND status IN (?,?,?,?)" % ",".join(str(int(i)) for i in x["deps"] or [0]), _LIVE)
        if not live:
            reject_edits(ctx, [(x["eid"], "자동 include: 그 헤더를 필요로 한 수정이 모두 빠져 함께 뺌")])
            out.add(x["rel"])
    st.commit()
    return sorted(out)


def _auto_include_lines(ctx):
    """보고서에 붙일 자동 include 의 요약"""
    rows = ctx.store.get_meta("auto_includes", []) or []
    if not rows:
        return []
    L = ["", "### 자동으로 넣은 include(표준 C 헤더)", "", "| 파일 | 헤더 | 쓰려는 이름 | 상태 |", "|---|---|---|---|"]
    for x in rows:
        stt = ctx.store.one("SELECT status FROM edits WHERE id=?", (x["eid"],)) or "?"
        L.append("| %s | %s | %s | %s |" % (x["rel"], x["hdr"], ", ".join(x["names"])[:80], "넣음" if stt in _LIVE else "뺌(필요로 한 수정이 빠짐)"))
    return L


for _n, _h in _STD_NAME_HDR.items():                           # 이름 겹침 검사의 표(_std_name_clash)에도 같은 이름을 쓴다
    if _h in AUTO_INC_ALLOW:
        _STD_HDR_NAMES[_h] = tuple(sorted(set(_STD_HDR_NAMES.get(_h, ())) | {_n}))


S6_FINALIZE_ROUNDS = 5         # S6 끝의 정리(1-b, 인자 수 정합)를 번갈아 도는 차례의 상한(고정)


def _s6_finalize(ctx):
    """(0.12.0) S6 의 모든 요청이 끝난 뒤의 정리. 차례는 정해져 있다.
      1) 범위 확인 물음의 답(propagate, A1 다)
      2) 같은 요청의 같은 이름 함수: 함께 들어가거나 함께 빠진다(propagate, 1-b 나)
      3) 인자 수 정합 검사: 선언과 호출이 함께 들어가거나 함께 빠진다(0.11.2)
    3 이 수정을 빼면 2 의 결과가 달라질 수 있어(R2) 2·3 을 바뀐 것이 없을 때까지 번갈아 돈다. 각 정리의 실패는 기록하고 다음으로 간다."""
    if impact_mode(ctx) == "propagate":
        try:
            _scope_settle(ctx)
        except Exception as ex:
            LOG6.warn("같은 요청의 다른 범위 확인을 정리하지 못함(%s: %s)" % (type(ex).__name__, ex))
    seen = set()
    for rnd in range(S6_FINALIZE_ROUNDS):
        if rnd:
            LOG6.info("S6 끝 정리 %d차: 정합 검사가 뺀 수정이 있어 같은 요청의 묶음을 다시 봅니다" % (rnd + 1))
        n_fg = n_ar = 0
        try:
            before = len(getattr(ctx, "_fgrp_dropped", []) or [])
            _fgrp_settle(ctx)
            n_fg = len(getattr(ctx, "_fgrp_dropped", []) or []) - before
            if n_fg:
                LOG6.warn("같은 요청의 같은 이름 함수: 묶음 %d개의 변경을 함께 뺐습니다(사유는 수동 검토 목록)" % n_fg)
        except Exception as ex:
            LOG6.warn("같은 요청의 같은 이름 함수 묶음을 정하지 못함(%s: %s)" % (type(ex).__name__, ex))
        try:
            n_ar = _arity_settle(ctx)
            if n_ar:
                LOG6.warn("인자 수 정합 검사: 수정 %d건을 뺐습니다(사유는 수동 검토 목록)" % n_ar)
        except Exception as ex:
            LOG6.warn("인자 수 정합 검사를 하지 못함(%s: %s)" % (type(ex).__name__, ex))
        live = frozenset(r["id"] for r in ctx.store.q("SELECT id FROM edits WHERE origin='llm' AND status IN (?,?,?,?)", _LIVE))
        if not n_ar or live in seen:
            break                                              # 정합 검사가 뺀 것이 없으면 1-b 의 결과도 그대로다
        seen.add(live)


def _s6_core(ctx, keep=False):
    """keep(0.14.0, 재처리의 차례 B): 앞 차례의 작업과 수정을 그대로 두고, 지금 열린 이슈(고른 주제의 곳)만 새 작업으로 보낸다"""
    st, llm = ctx.store, ctx.cfg["llm"]
    ctx.system_prompt = _load_prompt("system.txt", SYSTEM_PROMPT)
    ctx.user_template = _load_prompt("user.txt", USER_TEMPLATE)
    if keep:
        _retry_s6_setup(ctx, phase_b=True)
        _s6_core_send(ctx, keep=True, reuse_calib=True)
        return
    for tbl in ("tasks", "llm_calls"):
        st.x("DELETE FROM %s" % tbl)
    st.x("DELETE FROM edits WHERE origin='llm'")
    # 재처리(0.14.0): 이 단계는 sLLM 수정 레코드를 지우고 처음부터 다시 만든다. 기준 실행에서 받은 응답은 캐시(llm_cache)에
    # 남아 있어 다시 보내지 않는다. 그래서 대기 이슈뿐 아니라 지난번에 sLLM 수정으로 '고침'이 된 이슈도 함께 다시 연다.
    # (재처리 실행은 이 함수를 keep 으로 부른다. 기준 실행의 결과는 그대로 두고 고른 주제의 곳만 코멘트와 지난번 실패 사유를 붙여 묻는다)
    n_back = st.one("SELECT COUNT(*) FROM issues WHERE tier='T3' AND llm=1 AND status='pending'") or 0
    n_redo = st.one("SELECT COUNT(*) FROM issues WHERE tier='T3' AND llm=1 AND status='fixed'") or 0
    st.x("UPDATE issues SET status='open', note='' WHERE status='pending'")
    st.x("UPDATE issues SET status='open' WHERE tier='T3' AND llm=1 AND status='fixed'")
    st.x("UPDATE edits SET status='accepted' WHERE status='held'")   # 대기 때문에 빼 두었던 요청의 수정을 다시 넣는다(조각의 기준 본문이 병합 때와 같아야 한다)
    if n_back or n_redo:
        LOG6.info("재처리: 대기로 남았던 이슈 %d건을 다시 엽니다. 지난번에 고친 %d건은 받아 둔 응답을 다시 씁니다(호출하지 않음)" % (n_back, n_redo))
    _retry_s6_setup(ctx)                          # (0.14.0) 재처리가 아닌 실행: 코멘트 없음
    st.set_meta("llm_pending", 0)
    _s6_core_send(ctx, reuse_calib=bool(n_back or n_redo))


def _s6_core_send(ctx, keep=False, reuse_calib=False):
    """(0.14.0) _s6_core 의 본체: 열린 이슈로 작업을 만들어 보내고 받는다. keep 이면 앞 차례의 작업 목록(ctx._all_tasks)에 이어 붙인다"""
    st, llm = ctx.store, ctx.cfg["llm"]
    n_off = 0
    if compat_level(ctx) < 3:                     # 1, 2단계: 환경 호환성 항목은 기계적 변경까지만 한다. 규칙의 sLLM 대상은 보내지 않는다
        n_off = st.one("SELECT COUNT(*) FROM issues WHERE source='rule' AND tier='T3' AND llm=1 AND status='open'") or 0
        if n_off:
            st.x("UPDATE issues SET status='manual', note=? WHERE source='rule' AND tier='T3' AND llm=1 AND status='open'",
                 ("환경 호환성 항목을 sLLM 에 보내지 않음(--compat-llm %d. 3 을 주면 보낸다)" % compat_level(ctx),))
            LOG6.info("환경 호환성 규칙의 sLLM 대상 %d건은 보내지 않고 수동 검토로 둡니다(--compat-llm %d. 3 을 주면 보냅니다)" % (n_off, compat_level(ctx)))
    st.set_meta("no_call_reasons", [])
    n_open = st.one("SELECT COUNT(*) FROM issues WHERE tier='T3' AND llm=1 AND status='open'")
    if not n_open:
        _explain_no_calls(ctx, n_off)
        return
    skip = ""
    if ctx.opts.get("no_llm"):
        skip = "sLLM 단계를 건너뜀(--no-llm)"
    elif not llm.get("endpoint"):
        skip = "sLLM 주소 미설정"
    if skip:
        soft = [r["id"] for r in RULES if r.get("soft")]
        if soft:                                  # (0.10.3) 남은 사용 중단 경고 줄: 고치지 않아도 설정으로 경고가 꺼진다. 수동 검토 목록을 채우지 않는다
            st.x("UPDATE issues SET status='skipped', note=? WHERE source='rule' AND tier='T3' AND llm=1 AND status='open' AND rule_id IN (%s)"
                 % ",".join("?" * len(soft)), ("보내지 않음: %s. 고치지 않아도 경고는 설정으로 꺼진다" % skip,) + tuple(soft))
            n_open = st.one("SELECT COUNT(*) FROM issues WHERE tier='T3' AND llm=1 AND status='open'") or 0
        LOG6.warn("%s. 대상 이슈 %d건을 수동 검토로 보냅니다" % (skip, n_open))
        st.x("UPDATE issues SET status='manual', note=? WHERE tier='T3' AND llm=1 AND status='open'", (skip,))
        st.commit()
        return

    # --- 한도 확인: 서버가 알려 주는 값이 설정보다 작으면 서버 값을 쓴다 ---
    cfg_limit = llm["max_total_tokens"]
    srv_limit, srv_models = llm_probe(llm)
    if srv_models and llm["model"] not in srv_models:
        LOG6.warn("서버의 모델 목록에 설정한 모델 이름(%s)이 없습니다. 서버 목록: %s" % (llm["model"], ", ".join(srv_models[:5])))
    if srv_limit and srv_limit < llm["max_total_tokens"]:
        LOG6.info("서버가 알려 준 토큰 한도 %d 을(를) 씁니다(설정값 %d)" % (srv_limit, llm["max_total_tokens"]))
        llm["max_total_tokens"] = srv_limit
    info = llm.get("_server_info") or {}          # 서버가 알려 준 허용 동시 수, 예약량, 출력 상한(있을 때만)
    if info.get("max_parallel") and info["max_parallel"] < llm["max_parallel"]:
        LOG6.info("서버가 알려 준 허용 동시 수 %d 을(를) 씁니다(설정값 %d)" % (info["max_parallel"], llm["max_parallel"]))
        llm["max_parallel"] = max(1, info["max_parallel"])
    if info.get("reserve_tokens", 0) > int(llm.get("server_prompt_reserve_tokens", 0) or 0):
        LOG6.info("서버가 알려 준 예약량 %d토큰을 씁니다" % info["reserve_tokens"])
        llm["server_prompt_reserve_tokens"] = info["reserve_tokens"]
    if info.get("max_output_tokens") and info["max_output_tokens"] < llm["max_output_tokens"]:
        llm["max_output_tokens"] = info["max_output_tokens"]
    saved = st.get_meta("llm_tokens", None)       # 이어서 실행할 때: 앞에서 배운 보정값을 다시 쓴다
    if saved and saved.get("model") == llm["model"]:
        llm["_tok_hist"] = [tuple(x) for x in saved.get("hist") or []]
        llm["_tok_floor"] = [tuple(x) for x in saved.get("floor") or []]
        a, b = _refit_tokens(llm)
        llm["_ratio"], llm["_overhead"] = round(a, 4), int(b)

    # 이어서 실행할 때는 처음 계획할 때의 추정값으로 나눈다. 분할 순차의 조각 경계가 지난번과 같아야 받아 둔 응답을
    # 캐시에서 다시 쓸 수 있다(경계가 달라지면 요청문이 달라져 다시 보내게 된다). 계획이 끝나면 배운 보정값으로 되돌린다
    learned = (llm.get("_ratio"), llm.get("_overhead"))
    pc = st.get_meta("plan_calib", None) if reuse_calib else None   # (0.14.0) 재처리는 늘 기준 실행의 계획 보정값으로 나눈다
    if pc and pc.get("model") == llm["model"]:
        for k, v in (("_ratio", pc.get("ratio")), ("_overhead", pc.get("overhead"))):
            if v is None:
                llm.pop(k, None)
            else:
                llm[k] = v
    else:
        pc = None
        st.set_meta("plan_calib", {"model": llm["model"], "ratio": learned[0], "overhead": learned[1]})
    tasks = plan_tasks(ctx)
    if pc:
        for k, v in (("_ratio", learned[0]), ("_overhead", learned[1])):
            if v is not None:
                llm[k] = v
    LOG6.info("sLLM 작업 %d건 (이슈 %d건), 동시 요청 %d, 한도 %d토큰(출력 상한 %d, 서버 몫 %d)"
              % (len(tasks), n_open, llm["max_parallel"], llm["max_total_tokens"], llm["max_output_tokens"],
                 overhead_tokens(llm)))
    os.makedirs(ctx.p("logs", "llm"), exist_ok=True)
    pending, conn_fail, any_ok, n_replan, n_reject = tasks, 0, False, 0, 0
    max_calls = int(ctx.opts.get("max_calls") or 0)        # 이번 실행에서 보낼 호출 수의 예산(0 이면 제한 없음)
    waiting, busy_streak, stop_why = [], 0, ""            # 대기로 남길 작업, 연속 과부하 횟수, 보내기를 멈춘 이유
    groups = {}                                   # 분할 묶음: 묶음 번호 -> 조각 작업 목록
    for t in tasks:
        if t.get("group"):
            groups.setdefault(t["group"], []).append(t)
    seen_groups, cancelled = set(groups), {}      # cancelled: 묶음 번호 -> 실패한 조각 번호
    round_no = 0
    all_tasks = ctx._all_tasks = dict(getattr(ctx, "_all_tasks", None) or {}) if keep else {}   # (0.11.0) 이번 단계의 모든 작업(전파·재시도 작업도 여기에 든다)
    all_tasks.update({t["id"]: t for t in tasks})
    phase = 0
    while True:
        while pending:
            round_no += 1
            head = {}                                 # 분할 묶음마다 지금 보낼 차례인 조각 번호
            for t in pending:
                if t.get("group"):
                    head[t["group"]] = min(head.get(t["group"], t["part"]), t["part"])
            ready = [t for t in pending if not t.get("group") or t["part"] == head[t["group"]]]
            if round_no == 1 and len(ready) > 1 and llm.get("calibrate_first", True) and not llm.get("_tok_hist"):
                # 첫 요청 1건(가장 큰 것)으로 실제 토큰 수를 확인한 뒤 나머지를 보낸다. 추정이 어긋나 있을 때
                # 여러 건이 한꺼번에 거절되는 것을 막는다
                ready = [max(ready, key=lambda x: x.get("est_in", 0))]
                LOG6.info("첫 요청 1건으로 실제 토큰 수를 확인한 뒤 나머지를 보냅니다(작업 %d)" % ready[0]["id"])
            ready_ids = {t["id"] for t in ready}
            swap, drop, failed = {}, set(), []        # 다시 계획한 결과 / 사라지는 옛 작업 / 더 줄일 수 없는 작업

            def over_limit(t, why, split=False):
                """작업 t 를 더 작게 다시 계획한다. 다시 계획했으면 1, 못 했으면 0(수동 검토로 보낸다)."""
                t["over"] += 1
                res = _replan(ctx, t, groups, why, split) if t["over"] <= 2 else None
                if res is None:
                    failed.append((t, ("다시 계획 2회 뒤에도 한도에 걸림(%s)" if t["over"] > 2 else "더 작게 나눌 수 없음(%s)") % why))
                    return 0
                swap[t["id"]] = res[0]
                drop.update(res[1])
                seen_groups.update(x["group"] for x in res[0] if x.get("group"))
                LOG6.info("작업 %d (%s %d~%d줄): %s. 같은 요청을 다시 보내지 않고 작업 %d개로 다시 계획합니다(%s)"
                          % (t["id"], t["path"], t["la"], t["lb"], why, len(res[0]),
                             ", ".join("%d~%d줄" % (x["la"], x["lb"]) for x in res[0][:4]) + (" ..." if len(res[0]) > 4 else "")))
                return 1

            send, jobs = [], []
            for t in ready:
                if t.get("group"):
                    t["ledger"] = _group_ledger(ctx, groups[t["group"]], t)
                t["prompt"] = _task_prompt(ctx, t)
                need = count_tokens(llm, ctx.system_prompt + t["prompt"])
                if not fits_limit(llm, need):
                    # 보정값이 바뀌었거나 덧붙인 내용(정의 보강, 기각 사유)이 늘어 한도를 넘게 됐다. 보내기 전에 줄인다
                    n_replan += over_limit(t, "보내기 전 확인에서 한도 초과(입력 %d토큰 추정)" % need)
                    continue
                t["attempts"] += 1
                t["sends"] = t.get("sends", 0) + 1               # (0.14.4) 보낸 차례. 정의 보강은 시도 수를 늘리지 않으므로 이름이 겹치지 않게 넣는다
                t["key"] = sha256_bytes((llm["model"] + "\0" + ctx.system_prompt + "\0" + t["prompt"]).encode("utf-8"))
                t["cached"] = st.one("SELECT response FROM llm_cache WHERE key=?", (t["key"],))
                write_text(ctx.p("logs", "llm", "task%04d_s%02d_a%d_prompt.txt" % (t["id"], t["sends"], t["attempts"])),
                           ctx.system_prompt + "\n\n=====\n\n" + t["prompt"])
                send.append(t)
                if t["cached"] is None:
                    jobs.append(t)
            held = []
            if max_calls:
                room = max_calls - ctx.llm_calls
                if room < len(jobs):                  # 예산이 모자란다. 넘치는 작업은 이번에 보내지 않는다
                    held = jobs[max(0, room):]
                    jobs = jobs[:max(0, room)]
                    hold_ids = {t["id"] for t in held}
                    send = [t for t in send if t["id"] not in hold_ids]
                    for t in held:
                        t["attempts"] -= 1            # 보내지 않았으므로 시도 횟수에서 뺀다
                    stop_why = "호출 예산(--max-calls %d)을 다 씀" % max_calls
            LOG6.info("%d차 요청: 작업 %d건 (캐시 재사용 %d건, 다음 차례를 기다리는 작업 %d건)"
                      % (round_no, len(send), len(send) - len(jobs), len(pending) - len(ready)))
            ctx.llm_calls += len(jobs)
            results = {}
            if jobs:
                # (0.10.7) 응답을 받는 대로 센다. 예전에는 한 차수의 응답이 모두 올 때까지 로그가 없어 멈춘 것처럼 보였고,
                # 그 사이에 실행을 끊으면 받은 답을 모두 잃었다. 받은 답은 바로 캐시에 넣어 이어서 실행할 때 다시 부르지 않게 한다
                t_round = t_log = time.time()
                n_got = n_bad = 0
                every = max(1, int(ctx.cfg["limits"].get("progress_every", 10) or 10))
                gap = max(5, int(ctx.cfg["limits"].get("progress_sec", 60) or 60))
                with ThreadPoolExecutor(max_workers=max(1, int(llm["max_parallel"]))) as ex:
                    futs = {ex.submit(llm_chat, llm, ctx.system_prompt, t["prompt"]): t for t in jobs}
                    for fu in as_completed(futs):
                        t = futs[fu]
                        try:
                            res = fu.result()
                        except Exception as e:                 # 호출 함수가 예외로 끝났다: 그 작업만 실패로 친다
                            res = (False, "호출 중 오류(%s: %s)" % (type(e).__name__, e), 0, {})
                        results[t["id"]] = res
                        n_got += 1
                        n_bad += 0 if res[0] else 1
                        if res[0] and (res[3] or {}).get("finish") != "length":
                            st.x("INSERT OR REPLACE INTO llm_cache(key,response) VALUES(?,?)", (t["key"], res[1]))
                        now = time.time()
                        if n_got == len(jobs) or n_got % every == 0 or now - t_log >= gap:
                            st.commit()
                            t_log = now
                            el = now - t_round
                            left = el / n_got * (len(jobs) - n_got)
                            LOG6.info("%d차 요청 진행: %d/%d건 응답(실패 %d건), 경과 %d분 %d초%s" % (
                                round_no, n_got, len(jobs), n_bad, el // 60, el % 60,
                                (", 남은 예상 약 %d분" % max(1, round(left / 60.0))) if n_got < len(jobs) else ". 받은 답을 검사합니다"))
            retry_ids = set()

            def record(t, rfile, ms, ok, note, info, kind):
                st.x("INSERT INTO llm_calls(task_id,attempt,prompt_file,response_file,est_in,ms,ok,note,tok_in,tok_out,kind) "
                     "VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                     (t["id"], t["attempts"], rfile.replace("response", "prompt"), rfile, t.get("est_in", 0), ms, int(ok),
                      note, info.get("in") or info.get("asked_in"), info.get("out"), kind))

            for t in send:
                ok, content, ms, info = (True, t["cached"], 0, {}) if t["cached"] is not None else results[t["id"]]
                rfile = "task%04d_s%02d_a%d_response.txt" % (t["id"], t.get("sends", 1), t["attempts"])
                write_text(ctx.p("logs", "llm", rfile), content)
                raw = est_tokens(ctx.system_prompt + t["prompt"])
                kind = info.get("kind", "")
                if not ok and kind == "over_limit":
                    # 서버가 토큰 한도 초과로 거절했다. 서버가 알려 준 수치로 보정하고 더 작게 다시 계획한다
                    n_reject += 1
                    if info.get("limit") and info["limit"] < llm["max_total_tokens"]:
                        LOG6.warn("서버의 토큰 한도가 설정보다 작습니다. 서버 값을 씁니다: %d -> %d" % (llm["max_total_tokens"], info["limit"]))
                        llm["max_total_tokens"] = info["limit"]
                    if info.get("asked_in"):
                        learn_tokens(llm, raw, info["asked_in"])
                    else:
                        learn_tokens(llm, raw, llm["max_total_tokens"] - llm["max_output_tokens"] + 1, floor=True)
                    record(t, rfile, ms, False, "토큰 한도 초과로 거절됨", info, "over_limit")
                    n_replan += over_limit(t, "서버가 토큰 한도 초과로 거절")
                    continue
                if ok:
                    learn_tokens(llm, raw, info.get("in"))
                    busy_streak = 0
                if not ok and kind == "busy":
                    # 서버가 끝까지 바쁘다고 답했다(일일 한도 소진 포함). 이 작업은 실패가 아니라 대기다
                    record(t, rfile, ms, False, "서버 과부하로 보내지 못함(대기)", info, "busy")
                    t["attempts"] -= 1
                    waiting.append(t)
                    busy_streak += 1
                    continue
                if ok and info.get("finish") == "length":
                    # 응답이 출력 상한에서 잘렸다. 같은 요청을 다시 보내도 또 잘리므로 수정 지점을 나눠 다시 계획한다
                    any_ok = True
                    record(t, rfile, ms, True, "응답이 출력 상한에서 잘림", info, "truncated")
                    n_replan += over_limit(t, "응답이 출력 상한에서 잘림", split=True)
                    continue
                verdict, note = _handle_response(ctx, t, ok, content, kind)
                record(t, rfile, ms, ok, note, info, kind)
                if ok and t["cached"] is None:
                    st.x("INSERT OR REPLACE INTO llm_cache(key,response) VALUES(?,?)", (t["key"], content))
                    any_ok = True
                if not ok:
                    conn_fail += 1
                if verdict == "재요청" and t["attempts"] > llm["retries"]:
                    verdict = "수동(재요청 한도 초과)"
                tag = (" [분할 %d/%d]" % (t["part"], t["parts"])) if t.get("group") else ""
                LOG6.info("작업 %d%s (%s %d~%d줄) %d차: %s%s" % (t["id"], tag, t["path"], t["la"], t["lb"], t["attempts"],
                                                            verdict, (" - " + note) if note else ""))
                LOG6.trace("C22", "작업=%d%s 시도=%d q=%s 받아둔답=%s ms=%s 성공=%s 끝=%s 판정=%s 사유=%s 물음파일=%s 답파일=%s 재처리=%s 수정뒤검사차례=%s" % (
                    t["id"], tag, t["attempts"], _qh(t["prompt"]), t["cached"] is not None, ms, ok, info.get("finish", ""), verdict,
                    _tv(note or "", 500), rfile.replace("response", "prompt"), rfile, bool(t.get("retry_b")), t.get("post_round") or 0))
                _TRACE.add("verdict", (verdict.split("(")[0], note or ""))
                if verdict == "수용":
                    st.x("UPDATE tasks SET status='done', attempts=?, note=? WHERE id=?", (t["attempts"], note, t["id"]))
                elif verdict == "재요청":
                    retry_ids.add(t["id"])
                elif verdict == "설정해결":                              # (0.11.4) 이슈는 _handle_response 가 '설정으로 해결'로 적었다
                    st.x("UPDATE tasks SET status='skipped', attempts=?, note=? WHERE id=?", (t["attempts"], note, t["id"]))
                elif verdict == "보류":                                  # (0.14.3) 이슈는 _handle_response 가 '보류'로 적었다(수동 검토)
                    st.x("UPDATE tasks SET status='manual', attempts=?, note=? WHERE id=?", (t["attempts"], note, t["id"]))
                    if t.get("group"):
                        cancelled[t["group"]] = t["part"]
                elif verdict == "변경없음" and t.get("group"):
                    # 분할 조각에서 "수정 불필요": 이 조각의 이슈만 사람이 확인하고, 묶음의 나머지 조각은 계속 간다
                    _mark_manual(ctx, [x for x in t["issue_ids"] if x not in (t.get("hold_done") or ())], note)
                    st.x("UPDATE tasks SET status='manual', attempts=?, note=? WHERE id=?", (t["attempts"], note, t["id"]))
                else:
                    # 모델이 수정 불필요로 답했거나 끝내 고치지 못했다. 고치지 않아도 되는 대상이면 수동 검토로 올리지 않는다
                    if verdict == "변경없음" and t.get("forced"):    # (0.11.0) 정의 없이 물은 작업의 '고치지 않음'은 정의가 없어서일 수 있다. 건너뜀으로 두지 않는다
                        note = "정의(%s)를 찾지 못한 채 물었고 sLLM 이 고치지 않음(--force-fix). 사람이 확인해야 함" % ", ".join(t["forced"])
                    if t.get("post_round"):                         # (0.11.0) 수정 뒤 검사에서 걸려 다시 물은 작업: 첫 수정은 뺐고 고친 답이 없다. 건너뜀으로 두지 않는다
                        note = ("수정 뒤 검사에서 걸려 다시 물었으나 고치지 못함(%s). 1차 수정의 문제: %s"
                                % (note or verdict, "; ".join(t.get("post_err") or [])))[:500]
                        ctx._post_stat["failed"] += 1
                    _mark_unchanged(ctx, [x for x in t["issue_ids"] if x not in (t.get("hold_done") or ())], "sLLM 수정 실패: " + (note or verdict),
                                    failed=(verdict != "변경없음" or bool(t.get("forced")) or bool(t.get("post_round"))))
                    st.x("UPDATE tasks SET status='manual', attempts=?, note=? WHERE id=?", (t["attempts"], note or verdict, t["id"]))
                    if t.get("group"):
                        cancelled[t["group"]] = t["part"]
            for t, why in failed:
                _mark_manual(ctx, t["issue_ids"], "토큰 한도: " + why)
                st.x("UPDATE tasks SET status='manual', attempts=?, note=? WHERE id=?", (t["attempts"], why, t["id"]))
                LOG6.warn("작업 %d (%s %d~%d줄): %s. 수동 검토로 보냅니다" % (t["id"], t["path"], t["la"], t["lb"], why))
                if t.get("group"):
                    cancelled[t["group"]] = t["part"]
            # 실패한 분할 묶음은 전부 취소한다. 한 함수 안에서 일부만 바뀌어 이름과 타입이 어긋나는 것을 막는다
            for g, bad_part in list(cancelled.items()):
                members = groups.pop(g, None)
                if not members:
                    continue
                n_cancel = 0
                for x in members:                               # (0.12.3, A-6) 같은 도우미로 뺀다(S6 안이라 살아 있는 수정은 accepted 뿐이다)
                    n_cancel += _reject_task_edits(ctx, x["id"], "분할 순차 취소: 같은 구간의 다른 조각이 실패함")
                for x in members:
                    if x["part"] != bad_part:
                        _mark_manual(ctx, x["issue_ids"], "분할 순차 취소: 같은 구간의 조각 %d/%d 이(가) 실패함" % (bad_part, x["parts"]))
                        st.x("UPDATE tasks SET status='cancelled', note=? WHERE id=?", ("조각 %d 실패로 취소" % bad_part, x["id"]))
                LOG6.warn("%s: 분할 조각 %d/%d 실패. 이 구간에서 수용했던 수정 %d건을 모두 취소하고 수동 검토로 보냅니다"
                          % (members[0]["path"], bad_part, members[0]["parts"], n_cancel))
            st.commit()
            st.set_meta("llm_tokens", {"model": llm["model"], "hist": llm.get("_tok_hist") or [],
                                       "floor": llm.get("_tok_floor") or []})
            wait_ids = {t["id"] for t in waiting}
            rest = []
            for t in pending:
                if t["id"] in swap:
                    rest.extend(swap[t["id"]])        # 다시 계획한 작업이 옛 작업의 자리를 잇는다
                elif t["id"] in drop or t.get("group") in cancelled or t["id"] in wait_ids:
                    continue
                elif t["id"] in retry_ids or t["id"] not in ready_ids or t in held:
                    rest.append(t)
            if busy_streak >= 3 and not stop_why:
                stop_why = "서버가 계속 바쁘다고 답함(과부하 또는 사용 한도)"
            if stop_why:
                # 더 보내지 않는다. 남은 작업은 대기로 저장한다. 끝난 뒤 retry_list.md 의 F1(보내지 못함)로 오른다
                waiting.extend(rest)
                rest = []
            if conn_fail >= 3 and not any_ok:
                LOG6.error("sLLM 서버 호출이 연속으로 실패했습니다. 주소와 서버 상태를 확인하세요: %s" % llm["endpoint"])
                for t in rest:
                    _mark_manual(ctx, t["issue_ids"], "sLLM 서버 호출 실패")
                    st.x("UPDATE tasks SET status='manual', note='sLLM 서버 호출 실패' WHERE id=?", (t["id"],))
                st.commit()
                break
            pending = rest
            for _t in rest:
                all_tasks[_t["id"]] = _t
        # (0.11.0) 한 차례가 끝났다: 변경 묶음 정리 -> 영향 전파 작업 -> 수정 뒤 검사의 재시도 작업. 새 작업이 없으면 끝
        if waiting or stop_why or (conn_fail >= 3 and not any_ok):
            break
        phase += 1
        try:
            pending = _s6_next(ctx, all_tasks, phase)
        except Exception:
            LOG6.exception("영향 전파와 수정 뒤 검사를 하지 못함. 지금까지 받은 수정으로 계속합니다")
            pending = []
        if not pending:
            break
        for _t in pending:
            all_tasks[_t["id"]] = _t
            if _t.get("group"):
                groups.setdefault(_t["group"], [])
                if _t not in groups[_t["group"]]:
                    groups[_t["group"]].append(_t)
                seen_groups.add(_t["group"])
    if waiting:
        n_wait_issues = 0
        for t in waiting:
            st.x("UPDATE tasks SET status='waiting', note=? WHERE id=?", (stop_why or "대기", t["id"]))
            for iid in t["issue_ids"]:
                st.x("UPDATE issues SET status='pending', note=? WHERE id=? AND status='open'", ("sLLM 에 보내지 못함(대기): " + (stop_why or ""), iid))
                n_wait_issues += 1
        # 분할 순차 구간의 뒤 조각이 대기로 남았으면, 이미 수용한 앞 조각의 수정도 이번 결과에서 뺀다.
        # 한 구간이 반만 바뀐 결과를 내지 않기 위한 것이다. 응답은 캐시에 남아 있어 이어서 실행할 때 호출 없이 되살아난다
        wait_ids = {t["id"] for t in waiting}
        for g in sorted({t["group"] for t in waiting if t.get("group")}):
            done_parts = [x for x in (groups.get(g) or []) if x["id"] not in wait_ids]
            if not done_parts:
                continue
            refs = ["task%d" % x["id"] for x in done_parts]
            st.x("DELETE FROM edits WHERE origin='llm' AND status='accepted' AND ref IN (%s)" % ",".join("?" * len(refs)), refs)
            for x in done_parts:
                for iid in x["issue_ids"]:
                    st.x("UPDATE issues SET status='pending', note='같은 구간의 뒤 조각이 sLLM 대기 중' WHERE id=? AND status='open'", (iid,))
                    n_wait_issues += 1
            LOG6.info("%s: 분할 구간의 뒤 조각이 대기 중이어서 앞 조각 %d개의 수정을 이번 결과에 넣지 않습니다" % (done_parts[0]["path"], len(done_parts)))
        st.commit()
        st.set_meta("llm_pending", n_wait_issues)
        LOG6.warn("%s. 작업 %d건(이슈 %d건)을 대기로 남깁니다. 끝난 뒤 out/retry_list.md 에서 골라 --retry 로 보낼 수 있습니다"
                  % (stop_why or "보내지 못한 작업이 있음", len(waiting), n_wait_issues))
    try:
        _cset_settle(ctx, final=True)                          # (0.11.0) 끝나지 않은 변경 묶음: 실패면 되돌리고, 대기면 이번 결과에서 뺀다
    except Exception as ex:
        LOG6.warn("변경 묶음을 정리하지 못함(%s)" % ex)
    st.set_meta("chunk_groups", {"total": len(seen_groups), "cancelled": len(cancelled),
                                 "parts": st.one("SELECT COUNT(*) FROM tasks WHERE grp>0 AND status!='replanned'") or 0})
    st.set_meta("llm_stats", {"ratio": round(float(llm.get("_ratio", 1.0)), 3), "overhead": overhead_tokens(llm),
                              "samples": len(llm.get("_tok_hist") or []), "replans": n_replan, "rejects": n_reject,
                              "limit": llm["max_total_tokens"], "limit_config": cfg_limit})
    ts = {r["status"]: r["n"] for r in st.q("SELECT status, COUNT(*) AS n FROM tasks GROUP BY status")}
    LOG6.info("sLLM 수정 완료: 수용 %d건, 수동 검토 %d건, 취소 %d건 (분할 묶음 %d개 중 취소 %d개)"
              % (ts.get("done", 0), ts.get("manual", 0), ts.get("cancelled", 0), len(seen_groups), len(cancelled)))
    LOG6.info("토큰 한도 대응: 서버 거절 %d회, 다시 계획 %d회, 추정 보정 비율 %.2f, 서버 몫 %d토큰, 적용 한도 %d"
              % (n_reject, n_replan, float(llm.get("_ratio", 1.0)), overhead_tokens(llm), llm["max_total_tokens"]))


# ---- 수용 검사 추가(0.8.0): 새 이름, 선언 변화, 크기 인자, 변경 범위, 중복 선언 ------------------------
# 목적: 수정 블록이 형식과 위치는 맞아도 "조각 밖"을 깨뜨리는 경우를 컴파일러 없이 잡는다(15_구분별... 7절 E2~E4, E8, E9).
#   새 이름   : REPLACE 에 조각, 참고, 지침, 패키지 어디에도 없는 이름이 생겼는가(기본은 기각하지 않고 검토 메모만 남긴다)
#   선언 변화 : 선언을 없앴는데 그 이름이 다른 곳에서 쓰이는가 / 새 선언의 이름이 이미 선언돼 있는가(기각)
#   크기 인자 : 새로 쓴 sizeof(이름), _countof(이름) 의 이름이 포인터인가(확정이면 기각, 불확실하면 메모)
#   변경 범위 : ① 함수 안  ② 파일 안(static)  ③ 파일 밖에 영향(헤더, 전역, 외부 함수 머리). 기록만 한다
#   중복 선언 : 병합 직전에, 수정으로 생긴 선언이 같은 블록에서 두 번 선언되는지 본다(뒤 수정을 기각)
# 한계: 글자 기준의 근사다. 타입 이름과 변수 이름을 완전히 가르지 못한다. 실제 모델의 응답으로는 확인하지 못했다.
_CPP_WORDS = frozenset("""alignas alignof and asm auto bool break case catch char char16_t char32_t class const constexpr
const_cast continue decltype default delete do double dynamic_cast else enum explicit export extern false float for friend
goto if inline int long mutable namespace new noexcept not nullptr operator or private protected public register
reinterpret_cast return short signed sizeof static static_assert static_cast struct switch template this thread_local throw
true try typedef typeid typename union unsigned using virtual void volatile wchar_t while xor override final
__int8 __int16 __int32 __int64 __cdecl __stdcall __fastcall __declspec __inline __forceinline""".split())
_STD_NAMES = frozenset("""NULL TRUE FALSE BOOL BYTE WORD DWORD UINT INT LONG ULONG LPSTR LPCSTR LPWSTR LPCWSTR LPTSTR LPCTSTR TCHAR
WCHAR CHAR HANDLE HWND HRESULT LPVOID VOID SIZE_T size_t ssize_t ptrdiff_t errno_t rsize_t intptr_t uintptr_t INT_PTR UINT_PTR
LONG_PTR ULONG_PTR DWORD_PTR int8_t int16_t int32_t int64_t uint8_t uint16_t uint32_t uint64_t std string wstring
stdin stdout stderr errno EOF _TRUNCATE _countof ARRAYSIZE _T TEXT L strlen wcslen strnlen memset memcpy memmove memcmp
c_str size length data begin end empty npos
printf fprintf sprintf snprintf _snprintf vsnprintf _vsnprintf sprintf_s _snprintf_s vsprintf_s _vsnprintf_s swprintf_s
scanf sscanf scanf_s sscanf_s fscanf fscanf_s fgets fputs puts gets_s fopen fopen_s _wfopen_s fclose fread fwrite
strcpy strcpy_s strncpy strncpy_s strcat strcat_s strncat strncat_s strtok strtok_s strcmp strncmp _stricmp _strnicmp
strchr strrchr strstr _strdup wcscpy_s wcsncpy_s wcscat_s wcsncat_s _wcsdup memcpy_s memmove_s
_itoa_s _ltoa_s _ultoa_s _i64toa_s _ui64toa_s _itow_s _ltow_s _strlwr_s _strupr_s _wcslwr_s _wcsupr_s _mktemp_s
_ecvt_s _fcvt_s _gcvt_s atoi atol atof strtol strtoul strtod malloc calloc realloc free
localtime_s gmtime_s ctime_s asctime_s _localtime64_s getenv_s _dupenv_s
inet_ntop inet_pton InetNtop InetPton getaddrinfo freeaddrinfo addrinfo AF_INET AF_INET6 INET_ADDRSTRLEN
VerifyVersionInfo VerSetConditionMask OSVERSIONINFOEX IsWindowsVersionOrGreater IsWindows7OrGreater IsWindows8OrGreater
IsWindows10OrGreater""".split())
_HEADER_EXT = (".h", ".hpp", ".hxx", ".hh", ".inl")
_SIZE_OF_RE = re.compile(r"\b(?:sizeof|_countof|ARRAYSIZE|_ARRAYSIZE)\s*\(\s*([A-Za-z_]\w*)\s*\)")
_GRADE_TAG = {1: "범위① 함수 안", 2: "범위② 파일 안(static)", 3: "범위③ 파일 밖에 영향"}


def _decl_names(code):
    """마스킹한 코드 조각에서 선언된 이름을 뽑는다. 돌려주는 값: {이름: 이름 뒤의 [..] 글자}
    문장 단위(; { } 로 나눔)로 선언 정규식(decl_regex)을 맞춰 본다. for 의 머리 안 선언은 보지 않는다."""
    out = {}
    for stmt in re.split(r"[;{}]", code):
        if not stmt.strip():
            continue
        for n in set(re.findall(r"[A-Za-z_]\w*", stmt)):
            if n in _CPP_WORDS or n in out:
                continue
            m = decl_regex(n).match(stmt)
            if m:
                out[n] = m.group(1) or ""
    return out


def _code_names(ctx):
    """패키지의 소스 코드에 실제로 나오는 이름 전부(주석과 문자열 안은 뺀다). 처음 필요할 때 한 번 만든다.
    요청문 분석에서 "이 이름이 코드에 있는가"를 볼 때 쓴다."""
    if ctx._code_names is None:
        s = set()
        for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
            try:
                s.update(re.findall(r"[A-Za-z_]\w*", get_doc(ctx, r["path"]).code))
            except Exception:                              # 읽지 못한 파일은 건너뛴다(이 색인은 보조 정보다)
                continue
        ctx._code_names = s
    return ctx._code_names


def _package_names(ctx):
    """새 이름 검사에서 '아는 이름'으로 칠 것: 코드의 이름, 규칙 지침에 나오는 이름, 공통 요청에 나오는 이름."""
    if ctx._names is None:
        s = set(_code_names(ctx))
        for r in ctx.rule_by_id.values():
            s.update(re.findall(r"[A-Za-z_]\w*", "%s %s %s" % (r.get("guidance") or "", r.get("title") or "", r.get("llm_guidance") or "")))
        for line in ctx.request.get("common") or []:
            s.update(re.findall(r"[A-Za-z_]\w*", str(line)))
        ctx._names = s
    return ctx._names


# 실제로 있는 보안 CRT 함수(_s 로 끝나는 이름). 수정에 새로 생긴 _s 호출이 이 목록에도, 패키지에도 없으면 없는 함수로 보고 기각한다.
# (0.9.1 까지는 메모만 남겼다. 실제 코드에서 strncat 을 _strncat_s 로 바꾼 수정이 그대로 들어갔다)
_CRT_S_NAMES = frozenset("""strcpy_s strncpy_s strcat_s strncat_s strtok_s strerror_s _strerror_s strnlen_s _strlwr_s _strupr_s _strnset_s
_strset_s _strdate_s _strtime_s wcscpy_s wcsncpy_s wcscat_s wcsncat_s wcstok_s _wcslwr_s _wcsupr_s _wcsnset_s _wcsset_s wcsnlen_s
_wcserror_s __wcserror_s _wstrdate_s _wstrtime_s _mbscpy_s _mbsncpy_s _mbscat_s _mbsncat_s _mbstok_s _mbslwr_s _mbsupr_s _mbsnbcpy_s
_mbsnbcat_s _mbsset_s _mbsnset_s _mbsnbset_s _mbccpy_s sprintf_s swprintf_s _snprintf_s _snwprintf_s vsprintf_s vswprintf_s
_vsnprintf_s _vsnwprintf_s vsnprintf_s printf_s wprintf_s fprintf_s fwprintf_s vprintf_s vfprintf_s vwprintf_s vfwprintf_s _cprintf_s
_cwprintf_s _vcprintf_s _vcwprintf_s scanf_s wscanf_s sscanf_s swscanf_s fscanf_s fwscanf_s _cscanf_s _cwscanf_s _snscanf_s _snwscanf_s
vscanf_s vsscanf_s vfscanf_s gets_s _getws_s _cgets_s _cgetws_s fopen_s _wfopen_s freopen_s _wfreopen_s tmpfile_s tmpnam_s _wtmpnam_s
fread_s _sopen_s _wsopen_s _mktemp_s _wmktemp_s _umask_s _chsize_s _access_s _waccess_s memcpy_s memmove_s wmemcpy_s wmemmove_s
_itoa_s _ltoa_s _ultoa_s _i64toa_s _ui64toa_s _itow_s _ltow_s _ultow_s _i64tow_s _ui64tow_s _ecvt_s _fcvt_s _gcvt_s mbstowcs_s wcstombs_s
mbsrtowcs_s wcsrtombs_s wctomb_s wcrtomb_s localtime_s _localtime32_s _localtime64_s gmtime_s _gmtime32_s _gmtime64_s ctime_s _ctime32_s
_ctime64_s _wctime_s _wctime32_s _wctime64_s asctime_s _wasctime_s getenv_s _wgetenv_s _dupenv_s _wdupenv_s _putenv_s _wputenv_s
_searchenv_s _wsearchenv_s _splitpath_s _wsplitpath_s _makepath_s _wmakepath_s rand_s qsort_s bsearch_s _lfind_s _lsearch_s _controlfp_s
_tcscpy_s _tcsncpy_s _tcscat_s _tcsncat_s _tcstok_s _tcslwr_s _tcsupr_s _tcserror_s _stprintf_s _sntprintf_s _vstprintf_s _vsntprintf_s
_tprintf_s _ftprintf_s _stscanf_s _ftscanf_s _tscanf_s _tfopen_s _tfreopen_s _tsplitpath_s _tmakepath_s _itot_s _ltot_s _ultot_s
_i64tot_s _ui64tot_s _tgetenv_s _tdupenv_s _tputenv_s _tsearchenv_s _tctime_s _tasctime_s _tstrdate_s _tstrtime_s _getts_s _tmktemp_s
_tsopen_s _taccess_s""".split())
def _unknown_secure_names(ctx, edits):
    """수정에 새로 생긴 '_s 로 끝나는 함수 호출' 가운데 조각, 패키지, C 런타임 어디에도 없는 이름을 찾는다. 돌려주는 값: 기각 사유 목록
    없는 함수를 부르면 컴파일되지 않는다. 설정 limits.new_name_check 가 off 면 보지 않고, limits.known_names 에 적은 이름은 통과시킨다."""
    lim = ctx.cfg["limits"]
    if str(lim.get("new_name_check", "mark")) == "off":
        return []
    bad, known = [], set(str(x) for x in (lim.get("known_names") or []))
    for e in edits:
        na, nb = mask_code(e["after"])[0], mask_code(e["before"])[0]
        old = set(re.findall(r"[A-Za-z_]\w*", nb))
        for n in re.findall(r"(?<![\w.>:])([A-Za-z_]\w*_s)\s*\(", na):
            if n in old or n in bad or n in _STD_NAMES or n in _CRT_S_NAMES or n in known or n in _package_names(ctx):
                continue
            bad.append(n)
    if not bad:
        return []
    return ["없는 함수 이름을 썼다: %s. 조각, 패키지, C 런타임 어디에도 없는 이름이다. 보안 CRT 함수의 이름은 옛 이름 뒤에 _s 만 붙인 것이다"
            "(strncat -> strncat_s. 앞에 밑줄을 더하지 않는다). 확실하지 않으면 그 줄은 고치지 않는다" % ", ".join(bad[:4])]


def _edit_grade(rel, blocks1, e):
    """수정 하나가 미치는 범위의 등급(요구사항 E2). 1: 함수 본문 안, 2: 파일 안(static 선언·static 함수 머리), 3: 파일 밖에 영향"""
    if rel.lower().endswith(_HEADER_EXT):
        return 3
    fi = block_at(blocks1, e["start"], kinds=("func",))
    if fi >= 0 and e["end"] <= blocks1[fi]["close"]:
        return 1
    return 2 if re.match(r"\s*static\b", e["before"]) else 3


def _edit_checks(ctx, t, edits):
    """수정 블록들의 추가 검사. 돌려주는 값: (기각 사유 목록, {수정의 순번: 메모 목록})
    기각 사유가 있으면 부르는 쪽이 그 사유를 붙여 다시 요청한다. 메모는 수정 레코드에 남아 보고서의 검토 목록에 나온다."""
    aux = (t.get("plan") or {}).get("aux")
    reasons, notes = [], {}
    reasons += _unknown_secure_names(ctx, edits)      # 없는 _s 함수 이름을 썼는가
    if not aux:
        return reasons, notes
    lim = ctx.cfg["limits"]
    mode = str(lim.get("new_name_check", "mark"))
    struct1, blocks1, big, rel = aux["struct1"], aux["blocks1"], (t["plan"].get("big") or ()), t["path"]
    allowed = None
    for k, e in enumerate(edits):
        memo = []
        nb, na = mask_code(e["before"])[0], mask_code(e["after"])[0]
        db, da = _decl_names(nb), _decl_names(na)
        fi = block_at(blocks1, e["start"], kinds=("func",))
        ids_a = set(re.findall(r"[A-Za-z_]\w*", na))
        if fi >= 0 and lim.get("decl_change_check", True):
            fb = blocks1[fi]
            for n in sorted(set(db) - set(da)):           # 없어졌거나 이름이 바뀐 선언
                rx = re.compile(r"\b%s\b" % re.escape(n))
                if n in ids_a or rx.search(struct1, fb["open"], e["start"]) or rx.search(struct1, e["end"], fb["close"]):
                    reasons.append("선언을 없앤 이름 %s 이(가) 다른 줄에서 쓰인다. 선언을 지우거나 이름을 바꾸지 않는다" % n)
            for n in sorted(set(da) - set(db)):           # 새로 생긴 선언
                r = find_decl(struct1, e["start"], n, big)
                if r and r["kind"] in ("local", "param"):
                    reasons.append("새로 선언한 이름 %s 은(는) 이 함수에 이미 선언돼 있다(%s). 있는 변수를 쓰거나 다른 이름을 쓴다"
                                   % (n, " ".join(r["text"].split())[:60]))
        if lim.get("size_arg_check", True):
            fresh = collections.Counter(_SIZE_OF_RE.findall(na)) - collections.Counter(_SIZE_OF_RE.findall(nb))
            for n in sorted(fresh):
                if n in _CPP_WORDS or n in _STD_NAMES:
                    continue
                if n in da:                               # 이 수정 안에서 새로 선언한 이름
                    if not da[n] and re.search(r"\*\s*(?:const\s+)?%s\b" % re.escape(n), na):
                        reasons.append("sizeof(%s) 를 크기로 썼는데 %s 은(는) 포인터다. 버퍼의 실제 크기를 쓴다" % (n, n))
                    continue
                r = lookup_decl(ctx, rel, struct1, e["end"], n, big) if fi >= 0 else None
                if not r:
                    if n not in _class_index(ctx):         # 타입 이름이면 sizeof(타입)이다. 볼 것이 없다
                        memo.append("sizeof(%s): 선언을 찾지 못해 배열인지 확인하지 못함" % n)
                    continue
                ptr = bool(r.get("is_pointer")) or (r["kind"] == "param" and bool(r.get("is_array")))
                if ptr and r.get("certain"):
                    reasons.append("sizeof(%s) 를 크기로 썼는데 %s 은(는) 포인터다(%s). 포인터의 크기는 버퍼의 크기가 아니다. "
                                   "버퍼 크기를 알 수 없으면 NO_CHANGE 를 쓴다" % (n, n, " ".join(str(r.get("text") or "").split())[:60]))
                elif ptr or not r.get("certain"):
                    memo.append("sizeof(%s): 배열인지 확정하지 못함(%s)" % (n, r["kind"]))
        if mode != "off":
            cand = ids_a - set(re.findall(r"[A-Za-z_]\w*", nb)) - set(da)
            if cand:
                if allowed is None:
                    allowed = set(_package_names(ctx))
                    for txt in (t["view"], t["fmt"].get("context", ""), t["fmt"].get("guidance", ""), t["fmt"].get("targets", ""), t.get("extra", "")):
                        allowed.update(re.findall(r"[A-Za-z_]\w*", txt or ""))
                    allowed.update(str(x) for x in (lim.get("known_names") or []))
                new = sorted(n for n in cand if n not in allowed and n not in _CPP_WORDS and n not in _STD_NAMES)
                if new and mode == "reject":
                    reasons.append("조각과 패키지 어디에도 없는 이름을 썼다: %s. 있는 이름만 쓴다" % ", ".join(new[:6]))
                elif new:
                    memo.append("조각과 패키지에 없던 이름: %s" % ", ".join(new[:6]))
        memo.insert(0, _GRADE_TAG[_edit_grade(rel, blocks1, e)])
        notes[k] = memo
    return reasons, notes


def _dup_decl_check(ctx):
    """병합(S7) 직전에 부른다. sLLM 수정으로 새로 생긴 선언이 같은 블록에서 두 번 선언되면 그 수정을 기각한다(요구사항 E8).
    원래 코드의 선언과 겹치면 그 수정을, 두 수정이 같은 이름을 선언하면 뒤 수정을 기각한다. 돌려주는 값: 기각한 수정 수"""
    st, n_rej = ctx.store, 0
    for row in st.q("SELECT DISTINCT path FROM edits WHERE origin='llm' AND base='post_rule' AND status IN (?,?,?,?) ORDER BY path", _LIVE):
        rel = row["path"]
        _d, text1, bad = build_merged(ctx, rel, use_llm=False)
        if bad:
            continue                                      # 규칙 수정이 어긋난 파일은 병합 단계가 따로 처리한다
        out, last, placed = [], 0, []
        for e in live_edits(ctx, rel, "post_rule"):
            if e["start"] < last or text1[e["start"]:e["end"]] != e["before"]:
                continue                                  # 겹치거나 원문이 다른 수정은 병합 단계가 기각한다
            added = set(_decl_names(mask_code(e["after"])[0])) - set(_decl_names(mask_code(e["before"])[0]))
            out.append(text1[last:e["start"]])
            pos2 = sum(len(x) for x in out)
            out.append(e["after"])
            last = e["end"]
            if added:
                placed.append((e["id"], pos2, e["after"], added))
        if not placed:
            continue
        out.append(text1[last:])
        text2 = "".join(out)
        struct2 = mask_preprocessor(mask_code(text2)[0])
        blocks2 = block_tree(_apply_brace_macros(struct2))[0]
        groups = {}                                       # (블록 번호, 이름) -> 그 이름을 선언한 수정 번호들(위치 순서)
        for eid, pos2, after, added in placed:
            for n in sorted(added):
                m = re.search(r"\b%s\b" % re.escape(n), mask_code(after)[0])
                bi = block_at(blocks2, pos2 + (m.start() if m else 0))
                groups.setdefault((bi, n), []).append(eid)
        rej = {}
        for (bi, n), eids in sorted(groups.items()):
            if bi < 0:
                continue
            b = blocks2[bi]
            inner = list(struct2[b["open"] + 1:b["close"]])
            for c in blocks2:                             # 안쪽 블록의 내용은 가린다(다른 범위다)
                if c["parent"] == bi and c["close"] > c["open"]:
                    for i in range(c["open"] + 1 - b["open"] - 1, c["close"] - b["open"] - 1):
                        if 0 <= i < len(inner) and inner[i] != "\n":
                            inner[i] = " "
            rx = decl_regex(n)
            total = sum(1 for stmt in re.split(r"[;{}]", "".join(inner)) if stmt.strip() and rx.match(stmt))
            if total < 2:
                continue
            existing = total - len(eids)
            for eid in (eids if existing >= 1 else eids[1:]):
                rej.setdefault(eid, "같은 블록에 %s 이(가) 두 번 선언됨(중복 선언)" % n)
        if rej:
            reject_edits(ctx, sorted(rej.items()))
            n_rej += len(rej)
            for eid, why in sorted(rej.items()):
                LOG7.warn("%s: 수정 레코드 %d 제외(%s)" % (rel, eid, why))
    if n_rej:
        st.commit()
    return n_rej


_FORCED_NOTE = ("// %s: 이 이름의 정의는 패키지 안에서 찾을 수 없다. 이 이름의 타입, 크기, 필드에 기대는 수정(sizeof, _countof, "
                "필드 접근, 캐스팅, 이 타입의 변수 선언)은 하지 않는다. 그런 수정 없이는 고칠 수 없으면 NO_CHANGE 로 답한다. %s 의 정의를 다시 요청하지 않는다")


def _forced_hits(rx, text, what):
    """_forced_check 의 꼴이 나온 곳. 캐스팅은 괄호 앞이 이름이나 닫는 괄호면 뺀다(if (p), f(p) 는 캐스팅이 아니다)"""
    out = []
    for m in re.finditer(rx, text):
        if what == "캐스팅":
            k = m.start() - 1
            while k >= 0 and text[k] in " \t\r\n":
                k -= 1
            if k >= 0 and (text[k].isalnum() or text[k] in "_)]"):
                continue
        out.append(m.start())
    return out


def _forced_check(t, edits):
    """(0.11.0) 정의 없이 다시 물은 작업(--force-fix true)의 수정 블록 가운데, 정의를 모르는 이름에 크기·필드·캐스팅을 새로 붙인 것을 찾는다.
    돌려주는 값: [(블록 번호, 사유)]. 원래 코드에 있던 같은 꼴은 세지 않는다(새로 생긴 것만 본다)."""
    out = []
    for k, e in enumerate(edits):
        before, after = mask_code(e["before"])[0], mask_code(e["after"])[0]
        for n in t.get("forced") or ():
            q = re.escape(n)
            for what, rx in (("sizeof", r"\b(?:sizeof|_countof|ARRAYSIZE)\s*\(?\s*%s\b" % q),
                             ("필드 접근", r"(?<![\w.>])%s\s*(?:\[[^\]]*\]\s*)*(?:\.|->)\s*[A-Za-z_]" % q),
                             ("캐스팅", r"\(\s*(?:const\s+)?(?:struct\s+)?%s\s*\*?\s*\)\s*[A-Za-z_(&*]" % q),
                             ("타입 선언", r"(?<![\w.>:])(?:const\s+)?(?:struct\s+)?%s\s*\*?\s+[A-Za-z_]\w*\s*[;=\[,)]" % q)):
                if len(_forced_hits(rx, after, what)) > len(_forced_hits(rx, before, what)):
                    out.append((k, "정의를 모르는 %s 에 %s 을(를) 새로 썼다" % (n, what)))
                    break
    return out


_OVL_SKIP = frozenset("if for while switch return sizeof catch defined else do case new delete throw operator typeid static_cast dynamic_cast "
                      "const_cast reinterpret_cast alignof decltype".split())


def _overload_table(ctx):
    """(0.11.1) 패키지의 자유 함수(클래스 밖) 선언·정의를 이름마다 모은다: {이름: [(최소 인자 수, 최대 인자 수, 선언 글, 파일, 줄, 인자 타입)]}.
    기본 인자가 있으면 최소·최대가 다르다. 패키지 전체에서 인자 타입이 둘 이상이거나 기본 인자가 있는 이름만 남긴다(호출마다 그 파일에서 보이는 선언으로 다시 거른다).
    파일 하나의 선언은 _decl_rows 가 찾는다(0.12.0: 같은 코드를 두 벌 두지 않는다). 처음 필요할 때 한 번 만든다."""
    if getattr(ctx, "_ovl_tab", None) is not None:
        return ctx._ovl_tab
    tab = {}
    for r in ctx.store.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
        try:
            d = get_doc(ctx, r["path"])
        except Exception:
            continue
        for name, lo, hi, types, sig, line, _unspec in _decl_rows(d):
            tab.setdefault(name, []).append((lo, hi, sig, r["path"], line, types))
    for name, rows in tab.items():                             # 다른 파일의 같은 타입 선언은 기본 인자의 범위를 함께 쓴다(헤더의 선언, 소스의 정의)
        for k, x in enumerate(rows):
            lo = min(y[0] for y in rows if y[5] == x[5])
            rows[k] = (lo,) + x[1:]
    ctx._ovl_tab = {n: v for n, v in tab.items() if len({x[5] for x in v}) > 1 or any(x[0] != x[1] for x in v)}
    return ctx._ovl_tab


def _ovl_ptype(p):
    """인자 선언 하나의 타입(기본값과 이름을 뗀 글)"""
    t = " ".join(p.split("=")[0].split())
    t = re.sub(r"\s*\[[^\]]*\]\s*$", "*", t)
    m = re.match(r"^(.*?[\w*&>])\s*\b([A-Za-z_]\w*)$", t)
    if m and re.search(r"[A-Za-z_]", m.group(1)) and m.group(1).strip() not in ("unsigned", "signed", "const", "struct"):
        t = m.group(1)
    return t.replace(" *", "*").replace(" &", "&").strip()


def _calls_of(text, name):
    """text 안의 자유 함수 호출 name(...) 들의 (인자 수, 호출 글). 멤버 호출(. -> ::)과 선언은 빼다"""
    mk = mask_code(text)[0]
    out = []
    for m in re.finditer(r"(?<![\w.>:])%s\s*\(" % re.escape(name), mk):
        pre = mk[:m.start()].rstrip()
        if re.search(r"(?:\b(?:void|int|char|long|short|unsigned|signed|float|double|bool|BOOL|static|extern|inline)|[*&])$", pre):
            continue
        op = m.end() - 1
        cl = _match_fwd(mk, op, "(", ")", 20000)
        if cl < 0:
            continue
        inner = mk[op + 1:cl].strip()
        n = 0 if not inner else len(_sx_split(mk, op + 1, cl))
        out.append((n, " ".join(text[m.start():cl + 1].split())[:120]))
    return out


def _req_says(ctx, t, call_text):
    """(0.12.2, A-1) 작업 t 의 요청(ASK-…)의 원문에 바뀐 뒤의 호출 꼴이 그대로(띄어쓰기는 보지 않음) 있는가"""
    want = re.sub(r"\s+", "", call_text or "")
    if len(want) < 4:
        return False
    rids = {r["rule_id"] for r in ctx.store.q("SELECT rule_id FROM issues WHERE id IN (%s)" % ",".join(str(int(x)) for x in t.get("issue_ids") or [0]))
            if (r["rule_id"] or "").startswith("ASK-")}
    asks = {"-".join(x.split("-")[:2]) for x in rids}
    for a in (ctx.request.get("asks_raw") or []):
        if a.get("id") in asks and want in re.sub(r"\s+", "", a.get("text") or ""):
            return True
    return False


def _overload_check(ctx, t, e):
    """(0.11.1) sLLM 이 고친 호출의 인자 수가 바뀌어 다른 겹지정(또는 기본 인자 범위가 다른 선언)에 묶이는지 본다.
    돌려주는 값: (기각 사유 또는 "", 보고서에 모을 항목 목록). 인자 수가 같은 겹지정은 인자의 종류(문자열 리터럴, 수 리터럴, 0, 주소)로 가른다(0.11.4).
    종류로도 가르지 못하면(변수를 넘김) 확인 필요로만 적는다."""
    tab = _overload_table(ctx)
    if not tab:
        return "", []
    why, items = "", []
    line = bisect.bisect_right(t["ls1"], e["start"])
    reach = _inc_reach(ctx, t["path"])
    plan = t.get("plan") or {}
    big = plan.get("big") or ()                                # (0.13.0, 40) 큰 초기화 표는 건너뛰고 찾는다
    s1 = [(plan.get("aux") or {}).get("struct1")]
    vk = {}

    def struct1():                                             # (0.13.0, 38) 참고 재료가 없는 작업(전파 작업 등)은 그 작업의 본문으로 만든다
        if s1[0] is None and t.get("text1"):
            s1[0] = mask_preprocessor(mask_code(t["text1"])[0])
        return s1[0]

    def typeof(nm):                                            # (0.12.3, C-12) 이 수정 자리에서 보이는 지역 변수·인자의 종류(못 찾으면 None)
        if nm not in vk:
            try:
                vk[nm] = _var_kind(find_decl(struct1(), e["start"], nm, big)) if struct1() is not None else None
            except Exception:
                vk[nm] = None
        return vk[nm]
    for name, sigs0 in tab.items():
        if name not in e["before"] and name not in e["after"]:
            continue
        seen_sig, sigs = set(), []
        for x in sigs0:                                        # 이 파일에서 보이는 선언만(같은 파일, include 로 닿는 헤더). 다른 프로젝트의 같은 이름은 섞지 않는다
            if x[3] in reach and x[5] not in seen_sig:
                seen_sig.add(x[5])
                sigs.append(x)
        if len(sigs) < 2 and not any(x[0] != x[1] for x in sigs):
            continue
        cb, ca = _calls_of(e["before"], name), _calls_of(e["after"], name)
        if len(cb) != len(ca):
            continue
        for (nb, tb), (na, ta) in zip(cb, ca):
            if tb == ta:
                continue
            mb0 = [s for s in sigs if s[0] <= nb <= s[1]]
            ma0 = [s for s in sigs if s[0] <= na <= s[1]]
            mb = _kind_bind(tb, nb, sigs, typeof=typeof) or mb0  # (0.11.4) 인자의 종류(문자열, 수, 0, 주소)로 더 가른다. 가르지 못하면 인자 수로
            ma = _kind_bind(ta, na, sigs, typeof=typeof) or ma0  # (0.12.3, C-12) 맨 이름 인자는 그 지역 변수·인자의 선언으로
            if _req_says(ctx, t, ta) and [s[2] for s in ma] != [s[2] for s in mb]:   # (0.12.2, A-1) 요청 원문이 이 호출 꼴을 바란다
                items.append({"path": t["path"], "line": line, "name": name, "before": tb, "after": ta,
                              "was": "; ".join(s[2] for s in mb) or "(맞는 선언 없음)", "now": "; ".join(s[2] for s in ma),
                              "action": "받음(요청 원문에 이 호출이 있음: 요청대로 다른 선언을 부름)"})
            elif nb == na and len(mb0) > 1 and len(mb) == 1 and len(ma) == 1 and mb[0][5] != ma[0][5]:
                items.append({"path": t["path"], "line": line, "name": name, "before": tb, "after": ta, "was": mb[0][2], "now": ma[0][2],
                              "action": "받지 않음(수동 검토. 인자의 종류로 묶이는 선언이 바뀜)"})
                why = why or ("호출 %s 가 인자의 종류(문자열·수)가 바뀌어 다른 선언 %s 에 묶인다(원래 %s). 그 함수를 부르려는 것이 아니면 고치지 않는다"
                              % (ta, ma[0][2], mb[0][2]))
            elif nb == na and len(mb0) > 1 and len(mb) == 1 and len(ma) == 1:
                pass                                           # 인자의 종류로 같은 선언에 묶임을 확인했다
            elif nb != na and ma and [s[2] for s in ma] != [s[2] for s in mb]:
                items.append({"path": t["path"], "line": line, "name": name, "before": tb, "after": ta,
                              "was": "; ".join(s[2] for s in mb) or "(맞는 선언 없음)", "now": "; ".join(s[2] for s in ma),
                              "action": "받지 않음(수동 검토)"})
                why = why or ("호출 %s 가 인자 수가 바뀌어 다른 선언 %s 에 묶인다(원래 %s). 그 함수를 부르려는 것이 아니면 고치지 않는다"
                              % (ta, "; ".join(s[2] for s in ma), "; ".join(s[2] for s in mb) or "맞는 선언 없음"))
            elif nb == na and len(mb0) > 1:
                items.append({"path": t["path"], "line": line, "name": name, "before": tb, "after": ta,
                              "was": "; ".join(s[2] for s in mb), "now": "; ".join(s[2] for s in ma),
                              "action": "받음(인자 수가 같은 겹지정. 타입으로 묶이는 선언이 바뀌었는지 확인 필요)"})
                _case39(ctx, t, e, line, tb, ta, nb, sigs, typeof, struct1, big)
    return why, items


def _case39(ctx, t, e, line, tb, ta, n, sigs, typeof, struct1, big):
    """(0.13.0, 39) 겹지정 '확인 필요'의 인자가 멤버·전역 변수라 종류를 정하지 않은 자리를 확인 사례로 남긴다.
    멤버·전역의 선언까지 봤다면 내렸을 판단도 적는다(결정을 돕는 자료일 뿐 동작은 바꾸지 않는다)."""
    seen = ctx.__dict__.setdefault("_case39_seen", set())
    if (t["path"], line, ta) in seen or struct1() is None:
        return
    found = {}
    for a in _call_args(tb) + _call_args(ta):
        a0 = " ".join((a or "").split())
        if not re.fullmatch(r"[A-Za-z_]\w*", a0) or a0 in found or typeof(a0):
            continue
        try:
            info = lookup_decl(ctx, t["path"], struct1(), e["start"], a0, big)
        except Exception:
            info = None
        if info and info.get("kind") in ("member", "global"):
            found[a0] = (info, _var_kind(dict(info, kind="local")))
    if not found:
        return
    seen.add((t["path"], line, ta))
    ext = lambda nm: (found[nm][1] if nm in found else None) or typeof(nm)
    wb, wa = _kind_bind(tb, n, sigs, typeof=ext), _kind_bind(ta, n, sigs, typeof=ext)
    if len(wb) == 1 and len(wa) == 1:
        guess = "같은 선언(%s)에 묶임 -> 그대로 받음" % wa[0][2] if wb[0][5] == wa[0][5] else \
            "다른 선언에 묶임(%s -> %s) -> 수동 검토로 돌림" % (wb[0][2], wa[0][2])
    else:
        guess = "그래도 가리지 못함 -> 지금처럼 확인 필요"
    LOG6.case(39, "%s:%d 호출 '%s' -> '%s': 인자 %s 는 멤버·전역이라 종류를 정하지 않고 '확인 필요'로 받음. 멤버·전역까지 봤다면: %s"
              % (t["path"], line, tb[:80], ta[:80],
                 "; ".join("%s=%s[%s]" % (nm, (f[0].get("text") or "")[:80], f[1] or "종류 모름") for nm, f in found.items()), guess))


def _overload_note(ctx, items):
    """겹지정 항목을 보고서용으로 모은다(같은 자리·같은 결과는 한 번)"""
    if not items:
        return
    st = ctx.store
    cur = st.get_meta("overload_items", []) or []
    keys = {(x["path"], x["line"], x["after"]) for x in cur}
    for x in items:
        if (x["path"], x["line"], x["after"]) not in keys:
            cur.append(x)
            keys.add((x["path"], x["line"], x["after"]))
    st.set_meta("overload_items", cur)


def _overload_report_lines(ctx):
    items = ctx.store.get_meta("overload_items", []) or []
    if not items:
        return []
    L = ["", "### 겹지정(오버로드): 묶이는 선언이 바뀔 수 있는 호출", "",
         "sLLM 이 고친 호출의 인자 수가 바뀌어 다른 선언에 묶이면 받지 않고 수동 검토로 둔다(컴파일은 되지만 다른 함수를 부른다). "
         "인자 수가 같은 겹지정은 리터럴의 종류와 지역 변수·함수 인자의 선언으로 가르고, 그래도 가리지 못하면(멤버·전역 변수, 식) 확인 필요로만 적는다. "
         "자유 함수(클래스 밖)만 본다.", "",
         "| 파일:줄 | 함수 | 전 | 후 | 원래 맞는 선언 | 바뀐 뒤 맞는 선언 | 처리 |", "|---|---|---|---|---|---|---|"]
    for x in items[:200]:
        L.append("| %s:%d | %s | `%s` | `%s` | %s | %s | %s |" % (x["path"], x["line"], x["name"], x["before"].replace("|", "\\|"),
                                                          x["after"].replace("|", "\\|"), x["was"].replace("|", "\\|"),
                                                          x["now"].replace("|", "\\|"), x["action"]))
    return L


ARITY_MAX_ROUNDS = 5           # 인자 수 정합 검사: 맞지 않는 수정을 빼고 다시 보는 차례 수(고정)
_DECL_RX = re.compile(r"(?<![\w.>:~])([A-Za-z_]\w*)\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)\s*(?:const\s*)?(?=;|\{|:|throw\b)")
_DECL_RX_PART = re.compile(r"(?<![\w.>:~])([A-Za-z_]\w*)\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)\s*(?:const\s*)?(?=\s*(?:;|\{|:|throw\b|$))")


def _decl_types_in(text, name):
    """수정 글(text)에 든 name 의 선언·정의 머리들의 인자 타입 목록(정의의 { 가 다음 줄에 있어도 찾는다)"""
    mk, out = mask_code(text)[0], []
    for dm in _DECL_RX_PART.finditer(mk):
        if dm.group(1) == name and _decl_head_ok(mk, dm):
            ps = text[dm.start(2):dm.end(2)].strip()
            out.append(tuple(_ovl_ptype(p) for p in ([] if ps in ("", "void") else [ps[a:b] for a, b in _sx_split(ps, 0, len(ps))])))
    return out


def _same_fn_scope(ctx, rel, e):
    """(0.12.0) 파일 rel 의 호출이 수정 e 가 바꾼 함수를 부를 수 있는가. static 정의는 그 파일 안, 그 밖은 같은 프로젝트(링크 단위).
    소속을 모르면 부를 수 있다고 본다(넓게 보는 쪽이 안전하다: 0.11.x 와 같음)"""
    if e["path"] != rel and re.search(r"\bstatic\b", e["after"]) and not e["path"].lower().endswith(_HEADER_EXT):
        return False
    pa, pb = _file_projects(ctx, rel), _file_projects(ctx, e["path"])
    return pa is None or pb is None or bool(pa & pb)


def _decl_head_ok(mk, m):
    """_DECL_RX 의 찾음 m 이 선언·정의의 머리인가(앞에 타입이 있다). 호출(return f(x);, x = f(y);)은 아니다"""
    pre = mk[max(0, m.start() - 60):m.start()].rstrip()
    return bool(re.search(r"(?:[A-Za-z_]\w*|[*&>])$", pre)) and not re.search(r"(?:\breturn|\belse|\bcase|[=,(!?:]|\bnew|\bdelete)\s*$", pre)


def _decl_rows(d):
    """(0.11.1) 문서 d 의 자유 함수(클래스 밖) 선언·정의: [(이름, 최소 인자 수, 최대 인자 수, 인자 타입, 선언 글, 줄, 인자 미지정)].
    인자 미지정: C 의 f() (인자를 정하지 않은 선언). 같은 문서에서 같은 이름·같은 인자 타입은 한 줄로(기본 인자는 넓은 쪽)."""
    if not d.ok:
        return []
    s, blocks, out = d.struct, d.get_blocks(), OrderedDict()
    for m in _DECL_RX.finditer(s):
        name = m.group(1)
        if name in _OVL_SKIP or name in _CPP_WORDS:
            continue
        if not _decl_head_ok(s, m):
            continue                                           # 앞에 타입이 없다: 호출이거나 식이다
        bi, inside = block_at(blocks, m.start()), False
        while bi >= 0:
            b = blocks[bi]
            if b["kind"] == "func" or (b["kind"] == "container" and re.search(r"\b(?:class|struct|union)\b", s[b["head"]:b["open"]])):
                inside = True
                break
            bi = b["parent"]
        if inside:
            continue
        ps = m.group(2).strip()
        unspec = ps == "" and d.rel.lower().endswith((".c", ".h"))
        if ps in ("", "void"):
            lo = hi = 0
            parts = []
        else:
            parts = [ps[a:b].strip() for a, b in _sx_split(ps, 0, len(ps))]
            hi = 99 if any(p == "..." for p in parts) else len(parts)
            lo = len([p for p in parts if "=" not in p and p != "..."])
        types = tuple(_ovl_ptype(p) for p in parts)
        key = (name, types)
        sig = " ".join(d.text[m.start():m.end()].split())[:120]
        if key in out:
            x = out[key]
            out[key] = (name, min(x[1], lo), max(x[2], hi), types, x[4] if "=" in x[4] else sig, x[5], x[6] and unspec)
        else:
            out[key] = (name, lo, hi, types, sig, d.line_of(m.start()), unspec)
    return list(out.values())


def _arity_settle(ctx):
    """(0.11.2) 인자 수 정합 검사. 컴파일러 없이도 도는 마지막 검사다(S6 끝).
      1) sLLM 이 고친 호출의 인자 수가 그 파일에서 보이는 선언(병합 결과) 어디에도 맞지 않으면 그 수정을 뺀다
      2) 1 이 없을 때: 선언이 바뀐 함수의 호출 가운데 바뀐 선언에 맞지 않는 것이 남아 있으면, 그 선언을 바꾼 sLLM 수정을 뺀다
         (다음 차례에 그 선언에 맞춰 고친 호출이 1 에 걸려 함께 빠진다: 선언과 호출이 함께 들어가거나 함께 빠진다)
      1-2 와 2 는 --impact propagate 일 때만 한다. report·limit 은 인터페이스 변경을 받고 영향받는 곳을 impact.md 에 적어 사람에게 넘기는 방식이라
      선언의 수정을 빼지 않는다(1 은 어느 방식에서나 한다: 어디에도 맞지 않는 호출은 그 자체로 틀린 수정이다)
    자유 함수(클래스 밖)만 본다. 패키지에 선언이 없는 함수(CRT, API)는 보지 않는다. 돌려주는 값: 뺀 수정 수"""
    st, total = ctx.store, 0
    prop = impact_mode(ctx) == "propagate"
    for rnd in range(ARITY_MAX_ROUNDS):
        live = st.q("SELECT id, path, before, after FROM edits WHERE origin='llm' AND status IN (?,?,?,?)", _LIVE)
        if not live:
            return total
        live_paths = {r["path"] for r in st.q("SELECT DISTINCT path FROM edits WHERE status IN (?,?,?,?)", _LIVE)}
        docs, rows_m, rows_s = {}, {}, {}

        def mdoc(rel):
            if rel not in docs:
                d0 = get_doc(ctx, rel)
                if rel in live_paths:
                    _d, text, _bad = build_merged(ctx, rel)
                    docs[rel] = make_doc(rel, encode_work(d0, text))
                else:
                    docs[rel] = d0
            return docs[rel]

        def visible(rel, name, merged=True):
            out = []
            for h in _inc_reach(ctx, rel):
                try:
                    tab = rows_m.setdefault(h, _decl_rows(mdoc(h))) if merged else rows_s.setdefault(h, _decl_rows(get_doc(ctx, h)))
                except Exception:
                    continue
                out += [x for x in tab if x[0] == name and not any((y[1], y[2], y[3]) == (x[1], x[2], x[3]) for y in out)]
            return out
        viol = OrderedDict()
        for e in live:                                         # 1) 고친 호출
            names = set(re.findall(r"(?<![\w.>:])([A-Za-z_]\w*)\s*\(", mask_code(e["after"])[0]))
            for name in sorted(names):
                if name in _OVL_SKIP or name in _CPP_WORDS:
                    continue
                ca, cb = _calls_of(e["after"], name), _calls_of(e["before"], name)
                new = [c for c in ca if c not in cb]
                if not new:
                    continue
                rows = visible(e["path"], name)
                if not rows or (any(x[6] for x in rows) and e["path"].lower().endswith(".c")):
                    continue
                bad = [c for c in new if not any(x[1] <= c[0] <= x[2] for x in rows)]
                bad_k = [c for c in new if c not in bad and not _kind_bind(c[1], c[0], rows, ti=3, lo=1, hi=2)]   # (0.11.4) 인자 수는 맞는데 종류가 어긋남
                if bad:
                    viol[e["id"]] = ("인자 수 정합 검사: 호출 %s 의 인자 수(%d)에 맞는 선언이 없다(보이는 선언: %s)"
                                     % (bad[0][1], bad[0][0], "; ".join(x[4] for x in rows[:3])))
                elif bad_k:
                    viol[e["id"]] = ("인자 수 정합 검사: 호출 %s 의 인자 종류(문자열·수)에 맞는 선언이 없다(보이는 선언: %s)"
                                     % (bad_k[0][1], "; ".join(x[4] for x in rows[:3])))
                    break
        if prop and not viol:                                           # 1-2) 선언·정의의 한쪽만 바뀜: 바꾸기 전 꼴의 선언이 이어진 파일에 아직 있다(링크가 깨진다)
            for e in live:
                for name in sorted(set(re.findall(r"(?<![\w.>:])([A-Za-z_]\w*)\s*\(", mask_code(e["after"])[0]))):
                    if name in _OVL_SKIP or name in _CPP_WORDS:
                        continue
                    tb, ta = _decl_types_in(e["before"], name), _decl_types_in(e["after"], name)
                    if not tb or not ta or tb == ta:
                        continue
                    old_t = set(tb) - set(ta)
                    reach_e = set(_inc_reach(ctx, e["path"]))
                    for r in st.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
                        x = r["path"]
                        if x == e["path"] or not (x in reach_e or e["path"] in _inc_reach(ctx, x)):
                            continue
                        try:
                            rows = [y for y in _decl_rows(mdoc(x)) if y[0] == name]
                        except Exception:
                            continue
                        left = [y for y in rows if y[3] in old_t]
                        if left:
                            viol[e["id"]] = ("인자 수 정합 검사: %s 의 선언·정의 가운데 이것만 바뀌었다. %s 에는 바꾸기 전의 선언 %s 이(가) 남아 있다(선언과 정의가 맞지 않으면 링크가 깨진다)"
                                             % (name, x, left[0][4]))
                            break
                    if e["id"] in viol:
                        break
        if prop and not viol:                                           # 2) 선언이 바뀐 함수의 바뀌지 않은 호출
            changed = {}
            for rel in sorted(live_paths):
                try:
                    a = {(x[0], x[1], x[2], x[3]) for x in _decl_rows(get_doc(ctx, rel))}
                    b = {(x[0], x[1], x[2], x[3]) for x in _decl_rows(mdoc(rel))}
                except Exception:
                    continue
                for x in a ^ b:
                    changed.setdefault(x[0], set()).add(rel)
            for name in sorted(changed):
                for r in st.q("SELECT path FROM files WHERE kind='source' ORDER BY path"):
                    rel = r["path"]
                    try:
                        d = mdoc(rel)
                    except Exception:
                        continue
                    if name not in d.struct:
                        continue
                    rows = visible(rel, name)
                    if not rows or (any(x[6] for x in rows) and rel.lower().endswith(".c")):
                        continue
                    for n, txt in _calls_of(d.text, name):
                        if not any(x[1] <= n <= x[2] for x in rows):
                            for e in live:                     # 그 이름의 선언을 바꾼 sLLM 수정(이 호출과 같은 함수인 것만. 0.12.0)
                                if name in e["after"] and _decl_types_in(e["after"], name) \
                                        and _calls_of(e["before"], name) == _calls_of(e["after"], name) and _same_fn_scope(ctx, rel, e):
                                    viol.setdefault(e["id"], "인자 수 정합 검사: %s 의 선언을 바꿨는데 바뀐 선언에 맞지 않는 호출이 남는다(%s %s). "
                                                             "선언과 호출이 함께 바뀌지 않아 선언의 수정을 뺀다" % (name, rel, txt))
                            break
                    if any(True for _ in viol):
                        break
        if not viol:
            return total
        LOG6.warn("인자 수 정합 검사(%d차): 맞지 않는 수정 %d건을 뺍니다: %s" % (rnd + 1, len(viol), "; ".join(list(viol.values())[:2])))
        reject_edits(ctx, list(viol.items()))
        total += len(viol)
        ctx._arity_rejected = getattr(ctx, "_arity_rejected", []) + list(viol.values())
    return total


def _impact_site_ok(ch, after):
    """(0.11.2) 영향받는 곳에 이미 들어간 다른 수정이 바뀐 선언에 맞는가(함수: 그 수정 안의 호출이 모두 새 선언의 인자 수에 맞다)"""
    if ch.get("kind") != "func":
        return False
    name = ch.get("name") or ""
    m = re.search(r"\b%s\s*\(([^()]*(?:\([^()]*\)[^()]*)*)\)" % re.escape(name), ch.get("after") or "")
    if not m:
        return False
    ps = m.group(1).strip()
    if ps in ("", "void"):
        lo = hi = 0
    else:
        parts = [ps[a:b].strip() for a, b in _sx_split(ps, 0, len(ps))]
        hi = 99 if "..." in parts else len(parts)
        lo = len([p for p in parts if "=" not in p and p != "..."])
    want = tuple(_ovl_ptype(p) for p in ([] if ps in ("", "void") else [ps[a:b] for a, b in _sx_split(ps, 0, len(ps))]))
    got = _decl_types_in(after, name)                          # 다른 선언·정의: 같은 인자 타입으로 바뀌었으면 맞춘 것이다
    if got:
        return all(g == want for g in got)
    calls = _calls_of(after, name)
    return bool(calls) and all(lo <= n <= hi and _kind_bind(txt, n, [(lo, hi, want)], ti=2, lo=0, hi=1) for n, txt in calls)   # (0.12.2, A-3) 인자 종류도


def _handle_response(ctx, t, ok, content, kind=""):
    """응답 하나를 처리한다. 돌려주는 값: (판정, 설명). 판정은 수용/재요청/변경없음/수동 중 하나.
    토큰 한도 초과와 잘린 응답은 여기 오기 전에 s6_llm 이 다시 계획한다."""
    st, llm = ctx.store, ctx.cfg["llm"]
    t["last_content"] = content if ok else ""
    if not ok:
        if kind == "bad_request":
            return "수동", "서버가 요청을 거절함(다시 보내도 같으므로 재요청하지 않음): %s" % content[:200]
        return "재요청", "호출 실패: %s" % content[:200]
    blocks = _SR_RE.findall(content)
    holds = [h.strip() for h in _HOLD_RE.findall(content or "") if h.strip()]   # (0.14.4) 근거 부족: NO_CHANGE 와 따로 적는다
    t["model_hold"] = holds
    if not blocks and holds:
        msg = "보류(근거 부족, 모델 판단): " + "; ".join(holds)[:400]
        for _l, i in t["plan"]["members"]:
            st.x("UPDATE issues SET status='manual', note=? WHERE id=?", (_hold_note(ctx, i, [msg]), i["id"]))
        LOG6.trace("C48", "모델보류 작업=%d 사유=%s" % (t["id"], _tv(msg, 400)))
        return "보류", "모델이 근거 부족으로 보류함: %s" % "; ".join(holds)[:200]
    if not blocks:
        m = _NEED_RE.search(content)
        if m:
            if t["ctx_rounds"] >= llm["need_context_rounds"]:
                return "수동", "추가 정의 요청 횟수 초과(%s)" % m.group(1)
            snippet = _need_decl_snippet(ctx, t, m.group(1)) or find_symbol_snippet(ctx, m.group(1), t.get("path"))   # (0.14.4) 변수는 그 자리의 선언부터
            LOG6.trace("C47", "정의요청 작업=%d 이름=%s 찾음=%s 앞=%s" % (t["id"], m.group(1), bool(snippet), _tv((snippet or "")[:200], 220)))
            if not snippet:
                name = m.group(1).split("::")[-1].strip()
                forced = t.setdefault("forced", [])
                if not force_fix_on(ctx):
                    return "수동", "요청한 정의를 찾지 못함(%s). --force-fix true 를 주면 이 이름에 기대지 않는 수정만 하라고 다시 묻는다" % m.group(1)
                if name in forced:
                    return "수동", "요청한 정의를 찾지 못함(%s). 정의 없이 다시 물었으나 또 정의를 요청함(--force-fix)" % m.group(1)
                forced.append(name)                    # (0.11.0) 정의 없이 다시 묻는다. 받은 수정은 이 이름에 기대지 않는지 본다(_forced_check)
                t["ctx_rounds"] += 1
                t["attempts"] -= 1
                t["extra"] = (t["extra"] + "\n" + _FORCED_NOTE % (name, name)).strip()
                LOG6.info("%s: 요청한 정의 %s 를 찾지 못해 정의 없이 다시 묻습니다(--force-fix true)" % (t["path"], name))
                return "재요청", "정의 없음: %s. 정의 없이 다시 물음(--force-fix true)" % name
            t["ctx_rounds"] += 1
            t["attempts"] -= 1                        # 정의 보강은 실패 횟수로 세지 않는다
            t["extra"] = (t["extra"] + "\n" + snippet).strip()
            return "재요청", "정의 보강: %s" % m.group(1)
        if "NO_CHANGE" in content:
            hold = {k: v for k, v in (t.get("scrt_hold") or {}).items() if k in t["issue_ids"]}
            for iid, why in hold.items():                     # (0.14.4) 근거로 보아 바꾸지 않은 것: 수정 불필요가 아니라 보류
                row = st.q("SELECT * FROM issues WHERE id=?", (iid,))
                st.x("UPDATE issues SET status='manual', note=? WHERE id=?", (_hold_note(ctx, row[0], [why]), iid))
            t["hold_done"] = set(hold)
            if hold and set(hold) >= set(t["issue_ids"]):
                return "보류", "근거로 보아 바꿀 수 없어 모델이 고치지 않음(%d곳 보류)" % len(hold)
            return "변경없음", "sLLM 이 수정 불필요로 판단함. 사람이 확인해야 함"
        t["feedback"] = "- 출력 형식이 맞지 않는다. 수정 블록, NO_CHANGE, NEED_CONTEXT, HOLD 중 하나만 쓴다."
        return "재요청", "형식 오류"
    edits, reasons = [], []
    for bi, (search, replace) in enumerate(blocks, 1):
        e, why = check_block(t, search, replace)
        LOG6.trace("C23", "작업=%d 블록=%d/%d 결과=%s 사유=%s SEARCH앞=%s REPLACE앞=%s" % (
            t["id"], bi, len(blocks), "받음" if e else ("버림(같은 글)" if not why else "기각"), _tv(why or "", 300),
            _tv(search[:160], 180), _tv(replace[:160], 180)))
        if why:
            _TRACE.add("block", why)
        if e:
            edits.append(e)
        elif why:
            reasons.append(why)
    if reasons:
        t["feedback"] = "\n".join("- " + r for r in reasons)
        return "재요청", "수정 블록 기각: " + "; ".join(reasons)
    if not edits:
        return "수동", "수정 블록에 실제 변경이 없음"
    edits.sort(key=lambda e: e["start"])
    for a, b in zip(edits, edits[1:]):
        if b["start"] < a["end"]:
            t["feedback"] = "- 수정 블록끼리 범위가 겹친다."
            return "재요청", "수정 블록끼리 겹침"
    dropped, kept, ovl = [], [], []
    for e in edits:                               # (0.10.3) 보안 함수의 크기 인자와 바꾼 꼴: 걸린 블록만 뺀다
        try:
            why = _sizeof_pointer_check(ctx, t, [e]) + _secure_convert_check(ctx, t, [e])
        except Exception as ex:                   # (0.14.3) 검사를 하지 못한 것은 '사유 없음'이 아니라 보류다
            LOG6.warn("%s: 보안 함수 검사를 하지 못함(%s: %s). 이 수정은 받지 않습니다" % (t["path"], type(ex).__name__, ex))
            why = ["보류(검사를 하지 못함): 보안 함수 검사에서 %s" % type(ex).__name__]
        if not why:                               # (0.11.1) 겹지정: 고친 호출이 다른 선언에 묶이면 받지 않는다(다시 묻지 않고 수동 검토로)
            try:
                ow, items = _overload_check(ctx, t, e)
                _overload_note(ctx, items)
            except Exception as ex:               # (0.14.3) 검사를 하지 못한 것은 받지 않는다
                LOG6.warn("%s: 겹지정 검사를 하지 못함(%s). 이 수정은 받지 않습니다" % (t["path"], ex))
                ow = "보류(검사를 하지 못함): 겹지정 검사에서 %s" % type(ex).__name__
            if ow:
                why = ["겹지정: " + ow]
                ovl.append(e)
        if why:
            dropped.append((e, why[0]))
        else:
            kept.append(e)
    if dropped and not kept and len(ovl) == len(dropped):
        _mark_unchanged(ctx, list(t["issue_ids"]), ("sLLM 의 수정을 받지 않음: " + "; ".join(OrderedDict.fromkeys(w for _e, w in dropped)))[:500], failed=True)
        return "수동", "겹지정: 고친 호출이 다른 선언에 묶여 받지 않음"
    if dropped and not kept and any(_is_hold_reason(w) for _e, w in dropped):
        byi = _drop_why_by_issue(t, dropped)                    # (0.14.3) 곳마다 사유를 나눈다
        mem = [i for _l, i in t["plan"]["members"]]
        held = [i for i in mem if byi.get(i["id"]) and all(_is_hold_reason(w) for w in byi[i["id"]])]
        soft_rest = not int(ctx.cfg["limits"].get("soft_retry", 0) or 0) and all(
            i["source"] != "request" and (ctx.rule_by_id.get(i["rule_id"]) or {}).get("soft") for i in mem if i not in held)
        if held and soft_rest:                                  # 다시 물어도 증명되지 않는 곳과 설정으로 해결되는 곳뿐: 다시 묻지 않는다
            for i in mem:
                if i in held:                                   # 안전성 미입증: 원래 코드를 두고 사람이 본다
                    st.x("UPDATE issues SET status='manual', note=? WHERE id=?", (_hold_note(ctx, i, byi[i["id"]]), i["id"]))
                else:                                           # 확정 결함으로 기각했거나 바꾸지 않은 곳: 설정으로 해결
                    why = "; ".join((byi.get(i["id"]) or ["sLLM 이 이 줄을 바꾸지 않음"])[:2])
                    st.x("UPDATE issues SET status='skipped', note=? WHERE id=?",
                         (("설정으로 해결: sLLM 의 제안을 받지 않았다(%s). 이 줄의 경고는 project_settings.md 의 설정(%s)으로 끈다"
                           % (why, SOFT_SETTING.get(i["rule_id"], "프로젝트 설정")))[:600], i["id"]))
            msg = "; ".join(list(OrderedDict.fromkeys(w for _e, w in dropped if _is_hold_reason(w)))[:2])
            return "보류", "보류 %d곳(안전성 미입증): %s" % (len(held), msg)
    if dropped and not kept:
        if not int(ctx.cfg["limits"].get("soft_retry", 0) or 0) and all(_soft_issue(ctx, i) for _l, i in t["plan"]["members"]):
            msg = "; ".join(list(OrderedDict.fromkeys(w for _e, w in dropped))[:2])
            mem = [i for _l, i in t["plan"]["members"]]
            if all(i["source"] != "request" and (ctx.rule_by_id.get(i["rule_id"]) or {}).get("soft") for i in mem):
                for i in mem:                                  # (0.11.4) 규칙의 줄만: 설정으로 해결(수동 검토 목록에서 따로 적는다)
                    st.x("UPDATE issues SET status='skipped', note=? WHERE id=?",
                         (("설정으로 해결: sLLM 의 제안을 받지 않았다(%s). 이 줄의 경고는 project_settings.md 의 설정(%s)으로 끈다"
                           % (msg, SOFT_SETTING.get(i["rule_id"], "프로젝트 설정")))[:600], i["id"]))
                return "설정해결", "수정 블록을 받지 않음. 설정으로 해결되는 줄이어서 수동 검토에서 뺌: " + msg
            return "수동", "수정 블록을 받지 않음(설정으로도 해결되는 줄이어서 다시 묻지 않음): " + msg
        t["feedback"] = "\n".join("- " + w for _e, w in dropped[:4])
        return "재요청", "수정 블록 기각: " + "; ".join(list(OrderedDict.fromkeys(w for _e, w in dropped))[:2])
    edits = kept
    try:                                          # (0.11.0) 인터페이스 변경 판정(--impact). 받지 않는 블록만 뺀다
        imp_bad, imp_q = _impact_on_accept(ctx, t, edits)
    except Exception as ex:                       # (0.14.3) 검사를 하지 못한 것은 받지 않는다(보류)
        LOG6.warn("%s: 영향도 판정을 하지 못함(%s). 이 수정은 받지 않습니다" % (t["path"], ex))
        return "수동", "보류(검사를 하지 못함): 영향도 판정에서 %s: %s" % (type(ex).__name__, str(ex)[:120])
    if imp_bad and len(imp_bad) == len(edits):
        t["feedback"] = "\n".join("- " + r for r in list(imp_bad.values())[:4])
        return "재요청", "수정 블록 기각(영향도 --impact %s): %s" % (impact_mode(ctx), list(imp_bad.values())[0][:160])
    if imp_bad:
        dropped += [(e, imp_bad[k]) for k, e in enumerate(edits) if k in imp_bad]
        keep_k = [k for k in range(len(edits)) if k not in imp_bad]
        edits = [edits[k] for k in keep_k]
    t["_imp_q"] = [(ch, ev, ln) for k, ch, ev, ln in imp_q if k not in imp_bad]
    if t.get("forced"):                           # (0.11.0) 정의 없이 다시 물은 작업: 그 이름에 기대는 블록은 받지 않는다
        bad = _forced_check(t, edits)
        if bad:
            t["feedback"] = "\n".join("- " + w for _k, w in bad[:4]) + "\n- 그 이름의 정의는 없다. 그 이름에 기대지 않는 수정만 하거나 NO_CHANGE 로 답한다."
            return "재요청", "수정 블록 기각(--force-fix): " + "; ".join(list(OrderedDict.fromkeys(w for _k, w in bad))[:2])
    try:                                          # (0.11.0) 전문 버퍼를 맡긴 작업: 줄 제한, 접근표 대조
        sx_bad, sx_memo = _sx_llm_check(ctx, t, edits)
    except Exception as ex:
        LOG6.warn("%s: 전문 버퍼의 답을 검사하지 못함(%s: %s). 이 답은 받지 않습니다" % (t["path"], type(ex).__name__, ex))
        sx_bad, sx_memo = ["전문 버퍼의 답을 검사하지 못함"], {}
    if sx_bad:
        t["feedback"] = "\n".join("- " + r for r in list(OrderedDict.fromkeys(sx_bad))[:4])
        return "재요청", "수정 블록 기각(전문 버퍼 검증): " + "; ".join(list(OrderedDict.fromkeys(sx_bad))[:2])
    try:
        more, memos = _edit_checks(ctx, t, edits)
    except Exception as e:                        # (0.14.3) 검사를 하지 못한 것은 받지 않는다(보류)
        LOG6.warn("%s: 추가 수용 검사를 하지 못함(%s). 이 수정은 받지 않습니다" % (t["path"], e))
        return "수동", "보류(검사를 하지 못함): 추가 수용 검사에서 %s: %s" % (type(e).__name__, str(e)[:120])
    for k, v in sx_memo.items():
        memos[k] = list(v) + list(memos.get(k) or [])
    if more:
        t["feedback"] = "\n".join("- " + r for r in more)
        return "재요청", "수정 블록 기각: " + "; ".join(more)
    # 수정 대상 줄마다 그 줄을 실제로 바꾼 수정 블록이 있는지 본다. 없는 지점은 "수정됨"으로 치지 않는다
    spans = [(bisect.bisect_right(t["ls1"], e["start"]), bisect.bisect_right(t["ls1"], max(e["start"], e["end"] - 1)))
             for e in edits]
    missed = [i["id"] for line, i in t["plan"]["members"] if not any(a <= line <= b for a, b in spans)]
    if len(missed) == len(t["issue_ids"]):
        t["feedback"] = "- 수정 블록이 [수정 대상 줄]을 바꾸지 않았다. 대상 줄을 SEARCH 에 넣어 고친다."
        return "재요청", "수정 블록이 대상 줄을 건드리지 않음"
    drop_ids = []
    if dropped:                                   # 뺀 블록이 고치려던 지점: 사유와 함께 수동 검토로 남긴다
        dsp = [(bisect.bisect_right(t["ls1"], e["start"]), bisect.bisect_right(t["ls1"], max(e["start"], e["end"] - 1))) for e, _w in dropped]
        drop_ids = [i["id"] for line, i in t["plan"]["members"] if i["id"] in missed and any(a <= line <= b for a, b in dsp)]
        if drop_ids:                                  # (0.14.3) 곳마다 그 곳을 덮은 블록의 사유만 적는다
            byi = _drop_why_by_issue(t, dropped)
            for iid in drop_ids:
                ws = byi.get(iid) or [w for _e, w in dropped]
                if all(_is_hold_reason(w) for w in ws):         # 안전성 미입증: 보류
                    row = st.q("SELECT * FROM issues WHERE id=?", (iid,))
                    st.x("UPDATE issues SET status='manual', note=? WHERE id=?", (_hold_note(ctx, row[0], ws), iid))
                else:
                    _mark_unchanged(ctx, [iid], ("sLLM 의 수정을 받지 않음: " + "; ".join(ws))[:500], failed=True)
    if [x for x in missed if x not in drop_ids]:
        left = [x for x in missed if x not in drop_ids]
        tool = {x: (t.get("scrt_hold") or {})[x] for x in left if x in (t.get("scrt_hold") or {})}
        for iid, why in tool.items():                  # (0.14.4) 도구가 근거로 보아 바꾸지 않는다고 판정한 줄
            row = st.q("SELECT * FROM issues WHERE id=?", (iid,))
            st.x("UPDATE issues SET status='manual', note=? WHERE id=?", (_hold_note(ctx, row[0], [why]), iid))
        left = [x for x in left if x not in tool]
        if left and t.get("model_hold"):               # (0.14.4) 모델이 근거 부족으로 보류한 곳(블록이 없는 대상 줄)
            msg = "보류(근거 부족, 모델 판단): " + "; ".join(t["model_hold"])[:400]
            for iid in left:
                row = st.q("SELECT * FROM issues WHERE id=?", (iid,))
                st.x("UPDATE issues SET status='manual', note=? WHERE id=?", (_hold_note(ctx, row[0], [msg]), iid))
        elif left:
            _mark_unchanged(ctx, left, "sLLM 응답에 이 지점의 수정이 없음. 사람이 확인해야 함")
    ids = ",".join(str(x) for x in t["issue_ids"] if x not in missed)
    _impact_commit(ctx, t, t.pop("_imp_q", None))           # (0.11.0) 받은 수정의 전파를 예약한다
    for k, e in enumerate(edits):
        memo = ([("분할 순차 %d/%d" % (t["part"], t["parts"]))] if t.get("group") else []) + list(memos.get(k) or [])
        if t.get("forced"):
            memo.append("근거 없이 강제 수정(정의를 찾지 못함: %s). 이 이름의 타입과 크기를 확인한다" % ", ".join(t["forced"]))
        es, ee, bf, eids = e["start"], e["end"], e["before"], ids
        repl = []
        if t.get("view_edits"):                               # (0.14.1) 재처리: 고친 뒤 본문의 위치 -> 규칙 수정 반영 본문의 위치
            es, ee = _view_unshift(es, t["view_edits"]), _view_unshift(ee, t["view_edits"])
            if es is None or ee is None:                       # 블록 검사가 겹침을 막으므로 오지 않는다. 오면 이 블록만 버린다
                LOG6.warn("%s: 재처리 수정의 위치를 되돌리지 못해 이 블록을 버립니다(%d~%d)" % (t["path"], e["start"], e["end"]))
                continue
            memo.append("재처리: 기준 실행의 수정 위에서 고침")
            repl = [b for b in t["view_edits"] if b["id"] in (e.get("replaces") or [])]
            if repl:                                           # (0.14.2) 기준 수정을 덮는 수정: 반영 전 본문의 글로 적고, 덮은 수정의 이슈도 함께 진다
                bf = (t.get("view_post") or "")[es:ee]
                if not t.get("view_post") or apply_edits(bf, [dict(b, start=b["start"] - es, end=b["end"] - es) for b in repl])[0] != e["before"]:
                    LOG6.warn("%s: 재처리 수정이 덮는 기준 수정의 글이 맞지 않아 이 블록을 버립니다" % t["path"])
                    continue
                extra = [x for b in repl for x in str(st.one("SELECT issue_ids FROM edits WHERE id=?", (b["id"],)) or "").split(",") if x.strip()]
                eids = ",".join(OrderedDict.fromkeys([x for x in ids.split(",") if x] + extra))
                memo.append("기준 실행의 수정 #%s 를 덮어 합침" % ", #".join(str(b["id"]) for b in repl))
        cur = st.x("INSERT INTO edits(path,base,start,end,before,after,origin,ref,issue_ids,review,status,note) "
                   "VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                   (t["path"], "post_rule", es, ee, bf, e["after"], "llm", "task%d" % t["id"],
                    eids, 1, "accepted", "; ".join(memo)))
        LOG6.trace("C24", "수정=%d 작업=%d 파일=%s 위치=%d~%d 이슈=%s 기준수정반영=%s 덮음=%s 앞=%s 뒤=%s" % (
            cur.lastrowid, t["id"], t["path"], es, ee, eids, bool(t.get("view_edits")), ",".join(str(b["id"]) for b in repl) or "-",
            _tv(bf[:200], 220), _tv(e["after"][:200], 220)))
        if repl:
            _retry_replace(ctx, cur.lastrowid, [b["id"] for b in repl])
    return "수용", "수정 블록 %d개%s" % (len(edits), (", 고치지 않은 지점 %d곳은 수동 검토로" % len(missed)) if missed else "")


# ============================================================================
# [S7 병합]  수정 레코드를 적용해 결과 파일을 만든다
# 목적: 파일을 쓰는 유일한 단계다. 스냅샷 + 수정 레코드 -> work/merged, out/changed.
#       원본의 인코딩/BOM/줄끝을 그대로 따르고, 큰 초기화 목록이 그대로인지 확인한다.
# 산출: work/merged/, out/changed/, edits 상태(applied), files 상태(병합됨)
# ============================================================================
LOG7 = Log("S7.병합")


def build_merged(ctx, rel, use_llm=True, use_other=True):
    """파일 하나의 병합 결과 본문을 만든다(파일은 쓰지 않는다).
    돌려주는 값: (Doc, 병합 본문, 적용 못 한 (id, 사유) 목록)"""
    d = get_doc(ctx, rel)
    e0 = live_edits(ctx, rel, "snapshot") if use_other else []
    text1, bad0 = apply_edits(d.text, e0)
    e1 = live_edits(ctx, rel, "post_rule") if use_llm else []
    if bad0 and e1:
        # 규칙 수정이 빠지면 sLLM 수정의 위치 기준이 달라지므로 함께 뺀다
        bad0 += [(e["id"], "기준이 되는 규칙 수정이 적용되지 않음") for e in e1]
        e1 = []
    text2, bad1 = apply_edits(text1, e1)
    return d, text2, bad0 + bad1


def write_merged(ctx, rel, d, text):
    """병합 본문을 파일로 쓴다. 본문이 원본과 같으면 산출 폴더에서 지운다."""
    changed = ctx.p("out", "changed", *rel.split("/"))
    merged = ctx.p("work", "merged", *rel.split("/"))
    if text == d.text:
        for p in (changed,):
            if os.path.isfile(p):
                os.remove(p)
        if os.path.isfile(merged):
            write_bytes(merged, read_bytes(ctx.snap(rel)))
        return False
    data = encode_work(d, text)
    write_bytes(merged, data)
    write_bytes(changed, data)
    return True


def s7_merge(ctx):
    st = ctx.store
    # 이어서 실행할 때 이 단계에 다시 들어온다. 지난번에 정한 결과 상태를 처음 값(대상, 읽기전용)으로 돌려놓고 다시 정한다
    st.x("UPDATE files SET status=CASE WHEN roundtrip=1 THEN '대상' ELSE '읽기전용' END, verify_level='' "
         "WHERE kind='source' AND status IN ('병합됨','변경됨','부분수정','수동검토','변경없음','변경없음(읽기전용)')")
    st.x("UPDATE edits SET status='accepted' WHERE status IN ('applied','verified','static_ok','held')")   # 기각된 것은 그대로 둔다
    _requests_finalize(ctx)                                 # 계약 요청: sLLM 에 맡긴 사용처가 실패했으면 여기서 정리한다
    _impact_hold(ctx)                                       # (0.11.0) 전파가 대기로 남은 변경 묶음의 수정은 이번 결과에서 뺀다
    try:
        n_dup = _dup_decl_check(ctx)                        # sLLM 수정끼리, 또는 원래 코드와 같은 이름을 두 번 선언하는지 본다
    except Exception as e:
        LOG7.warn("중복 선언 검사를 하지 못함(%s)" % e)
        n_dup = 0
    if n_dup:
        LOG7.warn("중복 선언으로 sLLM 수정 %d건을 뺐습니다(해당 이슈는 수동 검토)" % n_dup)
    for sub in (("out", "changed"), ("work", "merged")):
        shutil.rmtree(ctx.p(*sub), ignore_errors=True)
    if ctx.grade == "나":
        shutil.copytree(ctx.p("snapshot"), ctx.p("work", "merged"))      # 컴파일 검사에 헤더가 필요하다
        LOG7.info("컴파일 검사용으로 스냅샷 전체를 work/merged 에 복사")
    paths = [r["path"] for r in st.q("SELECT DISTINCT path FROM edits WHERE status IN (?,?,?,?) ORDER BY path", _LIVE)]
    n_changed = 0
    for rel in paths:
        d, text, bad = build_merged(ctx, rel)
        if bad:
            reject_edits(ctx, bad)
            for eid, why in bad:
                LOG7.warn("%s: 수정 레코드 %d 제외(%s)" % (rel, eid, why))
            d, text, bad = build_merged(ctx, rel)
        for b in st.q("SELECT start, end, length FROM big_inits WHERE path=?", (rel,)):
            if d.text[b["start"]:b["end"]] not in text:
                LOG7.error("%s: 큰 초기화 목록(%d자)이 병합 결과에서 달라졌습니다. 이 파일의 수정을 모두 취소합니다"
                           % (rel, b["length"]))
                reject_edits(ctx, [(e["id"], "큰 초기화 목록이 달라짐") for e in
                                   st.q("SELECT id FROM edits WHERE path=? AND status IN (?,?,?,?)", (rel,) + _LIVE)])
                d, text, bad = build_merged(ctx, rel)
                break
        if write_merged(ctx, rel, d, text):
            n_changed += 1
            st.x("UPDATE edits SET status='applied' WHERE path=? AND status='accepted'", (rel,))
            st.x("UPDATE files SET status='병합됨' WHERE path=?", (rel,))
            LOG7.debug("병합: %s" % rel)
    st.commit()
    LOG7.info("결과 파일 %d개 생성 (수정 레코드가 있던 파일 %d개)" % (n_changed, len(paths)))


# ============================================================================
# [S8 검증]  결과 파일 검증과 되돌림
# 목적: 병합 결과가 새 문제를 만들지 않았는지 원본과 비교해 확인한다(차등 검증).
#   L0 괄호 짝, #if/#endif 균형이 원본과 같은가
#   L1 새로 추가된 include 가 찾을 수 있는 파일인가
#   L2 자동 치환 규칙(T1)을 다시 돌렸을 때 남은 것이 없는가
#   L3 (환경 등급 '나') cl /Zs 로 검사했을 때 원본에 없던 오류가 생기지 않았는가
# 불합격 시: sLLM 수정만 빼고 다시 병합 -> 그래도 불합격이면 그 파일의 수정을 모두 뺀다.
# 산출: verifications, edits 상태(verified/rejected), issues 상태(fixed/manual), files 상태
# 한계: L0~L2 통과는 "컴파일된다"는 뜻이 아니다(02_검토방안 10.4).
# ============================================================================
LOG8 = Log("S8.검증")


def verify_static(ctx, d, text):
    """L0~L2. 돌려주는 값: (통과 여부, [(수준, 결과, 설명)])"""
    res = []
    code, _s = mask_code(text)
    struct = mask_preprocessor(code)
    ok0 = True
    if balance_of(struct) != balance_of(d.struct):
        ok0 = False
        res.append(("L0", "불합격", "괄호 짝이 원본과 달라짐 %s -> %s" % (balance_of(d.struct), balance_of(struct))))
    if pp_balance_of(code) != pp_balance_of(d.code):
        ok0 = False
        res.append(("L0", "불합격", "#if/#endif 균형이 원본과 달라짐"))
    if d.parse_ok and not analyze_structure(struct)[2]:
        ok0 = False
        res.append(("L0", "불합격", "원본에서는 맞던 괄호 구조가 깨짐"))
    if ok0:
        res.append(("L0", "통과", ""))
    old_inc = {d.text[m.start(2):m.end(2)] for m in _INC_RE.finditer(d.code)}
    tree = {os.path.basename(r["path"]).lower() for r in ctx.store.q("SELECT path FROM files")}
    new_inc = []
    for m in _INC_RE.finditer(code):
        h = text[m.start(2):m.end(2)]
        if h not in old_inc and m.group(1) == '"' and os.path.basename(norm_rel(h)).lower() not in tree:
            new_inc.append(h)
    ok1 = not new_inc
    res.append(("L1", "통과" if ok1 else "불합격", "" if ok1 else "새로 추가된 include 를 찾을 수 없음: %s" % ", ".join(new_inc)))
    d2 = make_doc(d.rel, encode_work(d, text))
    left = []
    for rule in ctx.rules:
        if rule["tier"] == "T1":
            n = len(rule_hits(rule, d2, ctx.env))
            if n:                                              # (0.12.2) 검증이 일부러 뺀 규칙 수정의 자리는 다시 탐지돼도 된다(빼서 원본으로 돌아간 곳)
                n -= min(n, ctx.store.one("SELECT COUNT(*) FROM edits WHERE path=? AND origin='rule' AND ref=? AND status='rejected' "
                                          "AND (note LIKE '검증 불합격%' OR note LIKE '검증:%')", (d.rel, rule["id"])) or 0)
            if n:
                left.append("%s %d곳" % (rule["id"], n))
    ok2 = not left
    res.append(("L2", "통과" if ok2 else "불합격", "" if ok2 else "자동 치환 규칙이 다시 탐지됨: " + ", ".join(left)))
    return ok0 and ok1 and ok2, res


def _compile_flags(ctx, rel):
    """rel 이 속한(또는 가장 가까운) 프로젝트의 구성에서 cl 옵션을 만든다. 여러 프로젝트가 실으면 첫 프로젝트(나머지는 _compile_plan 의 alts)."""
    projects = ctx.store.get_meta("projects", {})
    best, best_dir = None, ""
    own = _project_of(ctx).get(norm_rel(rel).lower())          # (0.10.8) 이 파일을 실은 프로젝트(항목 경로를 패키지의 파일에 맞춰 찾은 것)
    if own in projects:
        return pick_config(projects[own]), os.path.dirname(own)
    for pf, proj in projects.items():
        pdir = os.path.dirname(pf)
        files = {norm_rel(os.path.normpath(os.path.join(pdir, f))).lower() for f in proj.get("files", [])}
        if rel.lower() in files:
            best, best_dir = proj, pdir
            break
        if best is None:
            best, best_dir = proj, pdir
    cfg = pick_config(best) if best else None
    return cfg, best_dir


def compile_workers(ctx):
    """컴파일 검사 동시 수. 설정(limits.compile_parallel)이 0 이면 CPU 수에 맞춘다(한 개는 남기고, 최대 8)."""
    n = int(ctx.cfg["limits"].get("compile_parallel", 0) or 0)
    if n <= 0:
        n = min(8, (os.cpu_count() or 2) - 1)
    return max(1, n)


def _compile_plan(ctx, rel):
    """rel 의 컴파일 검사에 쓸 값을 모은다. 저장소를 읽으므로 주 스레드에서 부른다.
    (0.13.1, 45) 소스를 다른 프로젝트도 실으면 그 프로젝트들의 설정(alts)도 담는다. 검사는 프로젝트마다 한다(include 경로와 정의가 다를 수 있다)."""
    cfg, pdir = _compile_flags(ctx, rel)
    projects = ctx.store.get_meta("projects", {}) or {}
    alts = []
    if not rel.lower().endswith(_HEADER_EXT):
        for pf in (_projects_all(ctx).get(norm_rel(rel).lower()) or [])[1:]:
            if pf in projects:
                alts.append({"cfg": pick_config(projects[pf]), "pdir": os.path.dirname(pf), "proj": pf})
    return {"rel": rel, "cfg": cfg, "pdir": pdir, "alts": alts, "arch": "x64" if ctx.env["platform"] == "x64" else "x86"}


def _compile_run(ctx, plan):
    """L3: 병합 결과와 스냅샷을 각각 cl /Zs 로 검사해 새로 생긴 오류만 본다.
    돌려주는 값: (True 통과 / False 새 오류 있음 / None 검사하지 못함, 설명)
    저장소를 쓰지 않으므로 병렬 스레드에서 불러도 된다."""
    ok, note = _compile_run1(ctx, plan, plan["cfg"], plan["pdir"], plan["rel"], "")
    for alt in plan.get("alts") or []:                         # (0.13.1, 45) 같은 소스를 실은 다른 프로젝트의 설정으로도 검사한다
        if ok is not True:
            break
        name = posixpath.splitext(posixpath.basename(norm_rel(alt["proj"])))[0]
        ok2, note2 = _compile_run1(ctx, plan, alt["cfg"], alt["pdir"], (plan["rel"], alt["pdir"]), "@" + name)
        if ok2 is not True:
            return ok2, "%s(프로젝트 %s 의 설정으로 검사)" % (note2, alt["proj"])
        note += "; 프로젝트 %s: %s" % (alt["proj"], note2)
    return ok, note


def _cc_load(ctx):
    """(0.14.0) 같은 입력의 컴파일 결과 기록(compile_cache.json). 모든 실행이 적고, 재처리 실행만 다시 쓴다(원본이 바뀌었으면 쓰지 않음)"""
    p = ctx.p("compile_cache.json")
    data = {}
    if os.path.isfile(p):
        try:
            data = json.loads(read_bytes(p).decode("utf-8"))
        except Exception as ex:
            LOGA.warn("컴파일 결과 기록을 읽지 못해 새로 만듭니다(%s)" % ex)
    ctx._cc = {"lock": threading.Lock(), "data": data, "dirty": False, "files": {}, "reuse": True}   # (0.14.2) 처음 실행에서도 다시 쓴다


def _cc_save(ctx):
    cc = getattr(ctx, "_cc", None)
    if not cc or not cc["dirty"]:
        return
    with cc["lock"]:
        text = json.dumps(cc["data"], ensure_ascii=False)
        cc["dirty"] = False
    write_text(ctx.p("compile_cache.json"), text)


_CC_INC = re.compile(r'^[ \t]*#[ \t]*include[ \t]*[<"]([^>"\r\n]+)[>"]', re.M)


def _cc_file(cc, fp):
    """파일의 해시와 include 글 목록(파일 시각과 크기가 같으면 다시 읽지 않는다)"""
    try:
        stt = os.stat(fp)
    except OSError:
        return None, None
    k = (fp, stt.st_mtime_ns, stt.st_size)
    fixed = cc.get("fixed") or ()                              # (0.14.2) 시각·크기로 기억하는 것은 바뀌지 않는 폴더(스냅샷, 원본)의 파일만.
    if not any(os.path.normcase(fp).startswith(f) for f in fixed):   # 작업 폴더의 파일은 같은 시각·크기로 다시 쓰일 수 있어 늘 읽는다
        k = None
    with cc["lock"]:
        v = cc["files"].get(k) if k else None
    if v is None:
        data = read_bytes(fp)
        v = (sha256_bytes(data), sorted({norm_rel(x).strip() for x in _CC_INC.findall(data.decode("latin-1"))}))
        if k:
            with cc["lock"]:
                cc["files"][k] = v
    return v


def _cc_key(ctx, root, rel, flags, arch):
    """컴파일 한 번의 입력 키: 도구, 대상, 옵션(실행 폴더 경로는 뺌), 소스와 include 로 닿는 패키지 파일의 내용.
    파일의 include 글이 스냅샷 때와 다르면(수정이 include 를 더함) 닿는 파일을 확신할 수 없어 기록하지 않는다(None)"""
    cc = getattr(ctx, "_cc", None)
    if cc is None:
        return None
    if "fixed" not in cc:
        cc["fixed"] = tuple(os.path.normcase(os.path.abspath(p)) + os.sep for p in (ctx.p("snapshot"), ctx.package) if p)
    try:
        t = _inc_table(ctx)
        roots = sorted({root, os.path.normpath(root), os.path.abspath(root)}, key=len, reverse=True)

        def norm_flag(f):                                      # (0.14.2) 컴파일 폴더(precheck, merged, snapshot)는 키에서 뺀다. 같은 글이면 같은 결과
            f = str(f)
            for r in roots:
                f = f.replace(r, "<ROOT>")
            return f.replace(ctx.run_dir, "<RUN>")
        head = [json.dumps(ctx.tools or {}, sort_keys=True, ensure_ascii=False), arch, rel,
                "\x1f".join(norm_flag(f) for f in flags)]
        dirs = _inc_dirs(ctx, rel)
        todo = sorted(_inc_reach(ctx, rel))
        seen, parts = set(todo), []
        while todo:
            p = todo.pop(0)
            fp = os.path.join(root, *p.split("/"))
            if not os.path.isfile(fp):
                fp = os.path.join(ctx.package, *p.split("/"))
            h, incs = _cc_file(cc, fp)
            if h is None:
                return None
            snap = {norm_rel(x).strip() for x in t["inc"].get(p, ())}
            for x in sorted(set(incs) - snap):                 # (0.14.1) 수정이 더한 include: 패키지 안의 헤더면 그 헤더(와 그 너머)도 키에 넣는다.
                for q in _inc_resolve(ctx, p, x, dirs):         # 패키지 밖(<stddef.h> 같은 표준 헤더)은 도구 키가 덮는다. 뺀 include 는 키가 넓을 뿐 틀리지 않는다
                    if q not in seen:
                        seen.add(q)
                        todo.append(q)
            parts.append(p + "=" + h)
        return sha256_bytes("\n".join(head + sorted(parts)).encode("utf-8"))
    except Exception:
        return None


def _cc_get(ctx, key):
    cc = getattr(ctx, "_cc", None)
    if not key or not cc or not cc["reuse"]:
        return None
    with cc["lock"]:
        v = cc["data"].get(key)
    return v if v and v.get("v") == 2 else None                # 0.14.0~0.14.1 의 기록(경로가 그 폴더 그대로)은 쓰지 않는다


def _trace_cl(ctx, kind, rel, where, pdir, tag, hit, key, ran, diags, sec, flags):
    """(0.14.2) C31: 컴파일 한 번(기록을 다시 썼는지, 진단 건수와 앞 3개)"""
    try:
        errs = [x for x in diags or [] if x.get("kind") != "warning"]
        LOGB.trace("C31", "%s 파일=%s 폴더=%s 프로젝트=%s%s 기록=%s 키=%s 실행=%s 초=%.2f 오류=%d 경고=%d 앞=%s 옵션=%s" % (
            kind, rel, where, pdir or "-", tag, "다시씀" if hit else "새로함", (key or "-")[:10], ran, sec, len(errs),
            len(diags or []) - len(errs), _tv(["%s:%s %s %s" % (os.path.basename(x.get("file") or ""), x.get("line"), x.get("code"), x.get("msg", "")[:80])
                                               for x in errs[:3]], 500), _tv(" ".join(str(f) for f in flags), 600)))
        _TRACE.add("cl", {"hit": hit, "ran": ran, "sec": sec, "codes": [x.get("code") for x in errs]})
    except Exception:
        pass


def _cc_rel_diags(diags, root, src_abs):
    """(0.14.2) 진단의 파일 경로를 컴파일 폴더 기준(<ROOT>/…)으로 바꾼다. 다른 폴더(precheck, merged, 기준 실행)에서 다시 쓸 수 있게"""
    r = os.path.normcase(os.path.normpath(root))
    out = []
    for x in diags or []:
        x = dict(x)
        f = x.get("file") or ""
        if f:
            p = os.path.normpath(f if os.path.isabs(f) else os.path.join(os.path.dirname(src_abs), f))
            if os.path.normcase(p).startswith(r + os.sep):
                x["file"] = "<ROOT>/" + norm_rel(os.path.relpath(p, os.path.normpath(root)))
        out.append(x)
    return out


def _cc_abs_diags(diags, root):
    """(0.14.2) 기록의 <ROOT>/… 경로를 지금 컴파일 폴더의 경로로 되돌린다"""
    out = []
    for x in diags or []:
        x = dict(x)
        f = x.get("file") or ""
        if f.startswith("<ROOT>/"):
            x["file"] = os.path.join(root, *f[len("<ROOT>/"):].split("/"))
        out.append(x)
    return out


def _cc_put(ctx, key, ran, diags, raw):
    cc = getattr(ctx, "_cc", None)
    if not key or not cc:
        return
    try:
        v = json.loads(json.dumps({"ran": bool(ran), "diags": diags, "raw": (raw or "")[:20000], "v": 2}, ensure_ascii=False))
    except (TypeError, ValueError):
        return
    with cc["lock"]:
        cc["data"][key] = v
        cc["dirty"] = True


def _compile_run1(ctx, plan, cfg, pdir, cache_key, tag):
    """(0.13.1) 프로젝트 하나의 설정(cfg, pdir)으로 원본과 수정본을 컴파일해 새 오류를 본다. 돌려주는 값은 _compile_run 과 같다."""
    rel = plan["rel"]
    tmo = ctx.cfg["limits"]["compile_timeout_sec"]

    def run(base):
        root = ctx.p(*base)
        orig_proj = os.path.join(ctx.package, *pdir.split("/")) if pdir else ctx.package
        orig_src = os.path.dirname(os.path.join(ctx.package, *rel.split("/")))
        flags = cl_flags_for(ctx.env, cfg, os.path.join(root, *pdir.split("/")) if pdir else root, orig_proj, (orig_src,))
        src = os.path.join(root, *rel.split("/"))
        key = _cc_key(ctx, root, rel, flags, plan["arch"])     # (0.14.0) 같은 입력(도구, 옵션, 소스와 닿는 헤더의 내용)이면 같은 결과
        hit = _cc_get(ctx, key)
        t0 = time.time()
        if hit is not None:
            ran, diags, raw = hit["ran"], _cc_abs_diags(hit["diags"], root), "(같은 입력의 컴파일 결과를 다시 씀)\n" + hit["raw"]
        else:
            ran, diags, raw = run_cl_syntax(ctx.tools, src, os.path.dirname(src), flags, tmo, plan["arch"])
            if ran:
                _cc_put(ctx, key, ran, _cc_rel_diags(diags, root, src), raw)
        _trace_cl(ctx, "검사", rel, base[-1], pdir, tag, hit is not None, key, ran, diags, time.time() - t0, flags)
        write_text(ctx.p("logs", "compile", base[-1], rel.replace("/", "__") + tag + ".log"), raw)
        return ran, [x for x in diags if x["kind"] != "warning"]

    try:
        cache = plan.get("before_cache")                       # (0.11.0) 원본의 컴파일 결과는 한 번만 구한다(수정 뒤 검사에서 여러 번 부른다)
        if cache is not None and cache_key in cache:
            ran_a, before = cache[cache_key]
        else:
            ran_a, before = run(("snapshot",))
            if cache is not None:
                cache[cache_key] = (ran_a, before)
        ran_b, after = run(plan.get("after") or ("work", "merged"))
    except Exception as e:
        return None, "컴파일 검사 중 오류(%s: %s)" % (type(e).__name__, e)
    if not (ran_a and ran_b):
        return None, "컴파일러를 실행하지 못함"
    # 원본이 치명적 오류(열 수 없는 헤더 C1083, 오류 수 초과 C1003 등)로 중단되면 컴파일러는 그 뒤의 줄을 보지 않는다.
    # 그러면 수정 전후의 오류 목록이 똑같아져 "새 오류 없음"이 되지만, 바뀐 줄은 검사되지 않은 것이다. 통과가 아니라 미수행으로 돌려준다
    fatal = [x for x in before if x["kind"] == "fatal error"]
    if fatal:
        return None, ("원본이 치명적 오류로 컴파일이 중단돼 바뀐 줄을 검사하지 못함(%s: %s)"
                      % (fatal[0]["code"], " ".join(fatal[0]["msg"].split())[:120]))
    old = {}
    for x in before:
        old[(x["code"], x["msg"])] = old.get((x["code"], x["msg"]), 0) + 1
    new = []
    for x in after:
        k = (x["code"], x["msg"])
        if old.get(k, 0) > 0:
            old[k] -= 1
        else:
            if tag:                                            # (0.13.1, 45) 다른 프로젝트의 설정에서만 난 오류: 그 프로젝트를 적는다(sLLM 에 다시 물을 때도 간다)
                x = dict(x, msg="(프로젝트 %s 의 설정에서) %s" % (tag[1:], x["msg"]))
            new.append("%s(%d줄) %s" % (x["code"], x["line"], x["msg"][:100]))
            plan.setdefault("new_diags", []).append(x)
    if new:
        return False, "새 컴파일 오류 %d건: %s" % (len(new), " | ".join(new[:3]))
    return True, "오류 %d건 -> %d건(새로 생긴 오류 없음)" % (len(before), len(after))


def verify_compile(ctx, rel):
    """파일 하나의 컴파일 검사(주 스레드용)."""
    return _compile_run(ctx, _compile_plan(ctx, rel))


def _precompile(ctx, paths):
    """변경 파일의 컴파일 검사를 미리 병렬로 돌려 둔다. 돌려주는 값: {파일: (결과, 설명)}
    컴파일러 호출만 스레드에서 하고, 저장소를 읽는 일(_compile_plan)은 주 스레드에서 끝낸다."""
    if not paths:
        return {}
    plans = [_compile_plan(ctx, rel) for rel in paths]
    get_vs_env(ctx.tools, plans[0]["arch"])        # 개발자 환경은 스레드를 띄우기 전에 한 번만 만든다
    n_par = min(compile_workers(ctx), len(plans))
    LOG8.info("컴파일 검사: 변경 파일 %d개, 동시 %d" % (len(plans), n_par))
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=n_par) as ex:
        out = dict(zip(paths, ex.map(lambda p: _compile_run(ctx, p), plans)))
    ctx._pre_plans = dict(zip(paths, plans))                   # (0.12.1) 걸린 파일의 새 오류(new_diags)를 검증 단계가 쓴다
    LOG8.info("컴파일 검사 끝 (%.1f초)" % (time.time() - t0))
    return out


S8_RECHECK_ROUNDS = 5          # (0.12.1) 검증에서 수정을 빼 다른 파일이 바뀌었을 때 다시 검사하는 차례의 상한(고정)
S8_NARROW_TRIES = 3            # (0.12.1) 한 파일에서 원인 수정만 빼 보는 횟수. 넘으면 예전처럼 단계적으로 뺀다(sLLM -> 요청사항 -> 모두)


def _rebase_post_rule(ctx, rel, old_e0):
    """(0.12.2) rel 의 스냅샷 기준 수정 가운데 일부가 빠졌을 때(old_e0: 빠지기 전의 스냅샷 기준 수정들), post_rule 기준 수정(sLLM)의 위치를 새 기준으로 옮긴다.
    post_rule 기준은 '스냅샷 + 스냅샷 기준 수정'의 본문이라, 앞의 수정이 빠지면 뒤의 위치가 어긋난다(옮기지 않으면 그 수정은 조용히 적용되지 않는다).
    빠진 수정의 자리에 걸친 수정은 옮길 수 없어 뺀다. 돌려주는 값: (옮긴 수, 뺀 수)"""
    st = ctx.store
    old = sorted(((e["start"], e["end"], len(e["after"] or ""), e["id"]) for e in old_e0), key=lambda x: (x[0], x[1], x[3]))
    live = {e["id"] for e in live_edits(ctx, rel, "snapshot")}
    if all(x[3] in live for x in old):
        return 0, 0
    gone, delta = [], 0                                        # 빠진 수정이 옛 기준에서 차지한 [ra, rb) 와 그 수정이 늘린 양
    for a, b, la, eid in old:
        if eid not in live:
            gone.append((a + delta, a + delta + la, la - (b - a)))
        delta += la - (b - a)

    def moved_to(s0, t0):
        """옛 기준의 [s0, t0) 를 새 기준으로. 빠진 수정의 자리에 걸치면 None"""
        for ra, rb, _dl in gone:
            if (ra < rb and s0 < rb and ra < t0) or (ra == rb and s0 < ra < t0):
                return None
        ns = s0 - sum(dl for ra, rb, dl in gone if rb <= s0)
        nt = ns if s0 == t0 else t0 - sum(dl for ra, rb, dl in gone if rb < t0)   # 끝 자리에서 되살아난 원문은 수정 뒤에 온다
        return ns, nt
    d = get_doc(ctx, rel)
    text1, _bad = apply_edits(d.text, live_edits(ctx, rel, "snapshot"))
    moved = dropped = 0
    for e in live_edits(ctx, rel, "post_rule"):
        nn = moved_to(e["start"], e["end"])
        na, nb = nn if nn else (None, None)
        if nn is None or nb < na or text1[na:nb] != (e["before"] or ""):
            reject_edits(ctx, [(e["id"], "앞의 규칙·요청사항 수정이 빠져 위치를 옮기지 못해 함께 뺌")])
            dropped += 1
        elif (na, nb) != (e["start"], e["end"]):
            st.x("UPDATE edits SET start=?, end=? WHERE id=?", (na, nb, e["id"]))
            moved += 1
    if moved or dropped:
        LOG8.info("%s: 앞의 규칙·요청사항 수정이 빠져 sLLM 수정 %d건의 위치를 옮겼습니다(옮기지 못해 뺀 것 %d건)" % (rel, moved, dropped))
    return moved, dropped


def _s8_iface_names(ctx):
    """(0.12.1) 이번 실행의 sLLM·요청사항 수정이 머리(선언·정의)를 바꾼 이름. 돌려주는 값: {이름: static 함수인가}"""
    out = {}
    for e in ctx.store.q("SELECT before, after FROM edits WHERE origin IN ('llm','request')"):
        both = (e["before"] or "") + "\n" + (e["after"] or "")
        for n in set(re.findall(r"(?<![\w.>:])([A-Za-z_]\w*)\s*\(", mask_code(both)[0])):
            if n in _OVL_SKIP or n in _CPP_WORDS:
                continue
            tb, ta = _decl_types_in(e["before"] or "", n), _decl_types_in(e["after"] or "", n)
            if (tb or ta) and tb != ta:
                out[n] = out.get(n, False) or bool(re.search(r"\bstatic\b", both))
    return out


def _s8_drop(ctx, ids, why, s8):
    """(0.12.1) 검증 단계에서 수정을 뺀다(H-30). 뺀 수정이 머리가 바뀐 함수의 이름을 건드리면(선언, 정의, 호출)
    같은 범위(static 은 같은 파일, 그 밖은 같은 프로젝트. 소속을 모르면 같은 범위로 본다)의 그 이름 수정도 함께 뺀다.
    수정이 빠진 파일은 병합 결과를 다시 쓰고, 그 파일과 그 헤더를 include 하는 소스를 다시 검사할 목록에 넣는다. 돌려주는 값: 뺀 수정 수"""
    st, iface = ctx.store, s8["iface"]
    todo, seen, out = list(ids), set(), []
    while todo:
        eid = todo.pop()
        if eid in seen:
            continue
        seen.add(eid)
        row = st.q("SELECT id, path, before, after, status FROM edits WHERE id=?", (eid,))
        if not row or row[0]["status"] not in _LIVE:
            continue
        e = row[0]
        out.append(e)
        both = (e["before"] or "") + "\n" + (e["after"] or "")
        for n, is_static in iface.items():
            rx = re.compile(r"(?<![\w$])%s(?![\w$])" % re.escape(n))
            if not rx.search(both):
                continue
            for r in st.q("SELECT id, path, before, after FROM edits WHERE status IN (?,?,?,?)", _LIVE):
                if r["id"] in seen or not (rx.search(r["before"] or "") or rx.search(r["after"] or "")):
                    continue
                if is_static:
                    same = r["path"] == e["path"]
                else:
                    pa, pb = _file_projects(ctx, e["path"]), _file_projects(ctx, r["path"])
                    same = pa is None or pb is None or bool(pa & pb)
                if same:
                    todo.append(r["id"])
    if not out:
        return 0
    first = set(ids)
    files = sorted({e["path"] for e in out})
    old_e0 = {f: [dict(x) for x in live_edits(ctx, f, "snapshot")] for f in files}
    reject_edits(ctx, [(e["id"], (why if e["id"] in first else "검증: 같은 범위의 같은 이름 수정이 빠져 함께 뺌(%s)" % why)[:600]) for e in out])
    for f in files:                                            # (0.12.2) 스냅샷 기준 수정이 빠졌으면 sLLM 수정의 위치를 옮긴다
        _rebase_post_rule(ctx, f, old_e0[f])
    for f in files:
        d, text, _b = build_merged(ctx, f)
        write_merged(ctx, f, d, text)
        s8["dirty"].add(f)
        if f.lower().endswith(_HEADER_EXT):
            s8["dirty"].update(_includers(ctx).get(f, ()))
    for x in list(s8["pre"]):                                  # 미리 한 컴파일 가운데 바뀐 파일을 보는 것(자기, 그 헤더를 include 하는 소스)은 버린다
        if any(f == x or f in _inc_reach(ctx, x) for f in files):
            s8["pre"].pop(x, None)
    n_rel = len([e for e in out if e["id"] not in first])
    s8["related"] += n_rel
    if n_rel:
        LOG8.warn("검증: 뺀 수정과 같은 범위의 같은 이름 수정 %d건도 함께 뺍니다(파일 %s)" % (n_rel, ", ".join(files[:4])))
    return len(out)


def _s8_compile(ctx, rel, is_hdr, s8):
    """(0.12.1) 검증의 컴파일 검사. 돌려주는 값: (True/False/None, 설명, [(파일, 줄, 글, 소스, None)] 새 오류)
    소스는 그 파일을 컴파일한다. 헤더는 그 헤더를 include 하는 소스로 컴파일한다. 빌드 환경이면 모든 소스(limits.header_check_max, 0 이면 모두. H-35)다.
    고치지 않은 소스에 난 새 오류도 실패다(수동 변경 없이 빌드돼야 한다)."""
    root = ctx.p("work", "merged")
    lower = {r["path"].lower(): r["path"] for r in ctx.store.q("SELECT path FROM files")}

    def one(src):
        p = _compile_plan(ctx, src)
        ok, note = _compile_run(ctx, p)
        sa = os.path.join(root, *src.split("/"))
        return ok, note, [(_diag_rel(root, sa, x.get("file") or "", lower), x["line"], "%s %s" % (x["code"], x["msg"]), src, None)
                          for x in p.get("new_diags") or []]
    if not is_hdr:
        if rel in s8["pre"]:
            ok, note = s8["pre"].pop(rel)
            plan = (getattr(ctx, "_pre_plans", None) or {}).get(rel)
            if ok is not False:
                return ok, note, []
            if plan is not None:                               # 미리 한 컴파일의 오류를 쓴다(다시 컴파일하지 않는다)
                sa = os.path.join(root, *rel.split("/"))
                return ok, note, [(_diag_rel(root, sa, x.get("file") or "", lower), x["line"], "%s %s" % (x["code"], x["msg"]), rel, None)
                                  for x in plan.get("new_diags") or []]
        return one(rel)
    try:
        cap = int(ctx.cfg["limits"].get("header_check_max", 0) or 0)
    except (TypeError, ValueError):
        cap = 0
    srcs = _header_includers(ctx, rel, n=cap or None)
    if not srcs:
        return None, "이 헤더를 include 하는 소스를 찾지 못해 컴파일 검사를 하지 못함", []
    errs, notes, ran = [], [], 0
    for s in srcs:
        ok, note, ers = one(s)
        if ok is None:
            notes.append("%s: %s" % (s, note))
            continue
        ran += 1
        errs += ers
    if errs:
        return False, "새 컴파일 오류 %d건(include 하는 소스 %d개로 컴파일): %s" % (len(errs), len(srcs), " | ".join(
            "%s %d줄 %s" % (f or "?", ln, m[:100]) for f, ln, m, _s, _k in errs[:3])), errs
    if not ran:
        return None, "; ".join(notes)[:300], []
    return True, "새 오류 없음(include 하는 소스 %d개로 컴파일)" % len(srcs), []


def _s8_causes(ctx, errs):
    """(0.12.1, H-29) 새 컴파일 오류의 원인 수정. 고친 파일의 오류는 가까운 줄·같은 함수·따옴표 이름으로(_attach_all),
    고치지 않은 파일의 오류는 따옴표 이름이 든, 그 파일이 include 로 닿는 파일의 수정으로. 돌려주는 값: 수정 id 집합(못 찾으면 비어 있음)"""
    out, loose, side = _attach_all(ctx, errs)
    ids = set(out)
    for f, _ln, msg in side + loose:
        names = _quoted_names(msg)
        if not names or not f:
            continue
        reach = _inc_reach(ctx, f)
        for r in ctx.store.q("SELECT id, path, before, after FROM edits WHERE status IN (?,?,?,?)", _LIVE):
            if r["path"] in reach and names & set(re.findall(r"[A-Za-z_]\w*", (r["before"] or "") + " " + (r["after"] or ""))):
                ids.add(r["id"])
    return ids


def _layout_drop_ids(ctx, rel):
    """(0.12.3, H-28) 배치 검사에서 불합격한 구조체의 offsetof 치환 수정. 구조체를 가리지 못했으면 그 파일의 offsetof 치환 전부.
    stddef.h 를 넣은 수정은 남는 offsetof 치환이 없을 때만 함께 뺀다(남는 치환이 그 include 를 쓴다)."""
    st = ctx.store
    rows = st.q("SELECT id, after, note FROM edits WHERE path=? AND origin IN ('request','llm') AND status IN (?,?,?,?) AND note LIKE 'offsetof 치환%'",
                (rel,) + _LIVE)
    fail = (getattr(ctx, "_layout_fail", None) or {}).get(rel)
    if not fail:
        return [r["id"] for r in rows]
    inc = {r["id"] for r in rows if "stddef.h" in (r["note"] or "") and "#include" in (r["after"] or "")}
    rx = re.compile(r"\boffsetof\s*\(\s*(?:%s)\s*,|\(\(\s*(?:%s)\s*\*\s*\)\s*0\s*\)" % ("|".join(map(re.escape, fail)), "|".join(map(re.escape, fail))))
    drop = [r["id"] for r in rows if r["id"] not in inc and rx.search(r["after"] or "")]
    rest = [r["id"] for r in rows if r["id"] not in inc and r["id"] not in drop]
    if not drop:
        return []                                              # 그 구조체의 치환은 이미 빠졌다(다시 검사의 옛 검사 줄): 뺄 것이 없다
    LOG8.info("%s: 배치 검사에서 불합격한 구조체 %s 의 offsetof 치환 %d건만 뺍니다(다른 구조체의 %d건은 컴파일러가 확인했으므로 둠)"
              % (rel, ", ".join(fail), len(drop), len(rest)))
    return drop + ([] if rest else sorted(inc))


def _s8_file(ctx, rel, s8):
    """(0.12.1) 파일 하나의 검증. 검사에 걸리면 원인 수정만 빼 보고(H-29), 그래도 안 되면 예전처럼 단계적으로 뺀다.
    빼는 것은 모두 _s8_drop 을 거친다(같은 범위의 같은 이름 수정도 함께. H-30). 돌려주는 값: "pass" / "partial" / "revert" """
    st, use_cl, layout = ctx.store, s8["use_cl"], s8["layout"]
    is_src = os.path.splitext(rel)[1].lower() in (".c", ".cc", ".cpp", ".cxx")
    is_hdr = os.path.splitext(rel)[1].lower() in _HDR_EXTS
    d, text, _bad = build_merged(ctx, rel)
    write_merged(ctx, rel, d, text)                            # 다른 파일의 검증이 이 파일의 수정을 뺐을 수 있다
    stage = "전체" if not s8["round"] else "다시 검사(%d차)" % (s8["round"] + 1)
    n_off = st.one("SELECT COUNT(*) FROM edits WHERE path=? AND origin IN ('request','llm') AND status IN (?,?,?,?) AND note LIKE 'offsetof 치환%'",
                   (rel,) + _LIVE) if layout.get(rel) else 0
    if n_off:                                                  # (0.11.0) offsetof 치환: 컴파일러가 본 위치·크기가 분석 값과 같은지
        if use_cl:
            ok_l, note_l = _layout_probe(ctx, rel, text, layout[rel])
        else:
            ok_l, note_l = None, "컴파일러가 없어 배치를 컴파일로 확인하지 못함(구조 분석의 계산만)"
        st.x("INSERT INTO verifications(path,level,result,detail) VALUES(?,?,?,?)",
             (rel, "배치", {True: "통과", False: "불합격", None: "미수행"}[ok_l], note_l))
        c36 = (st.get_meta("case36", {}) or {}).get(rel)
        if c36:                                                # (0.13.0, 36) 매크로를 펼쳐 센 커서가 있는 파일: 배치 검사 결과를 사례에 덧붙인다
            LOG8.case(36, "%s: 매크로를 펼쳐 센 곳 %d곳(%s)의 배치 검사 %s(%s)%s"
                      % (rel, len(c36), ", ".join(c36)[:200], {True: "통과", False: "불합격", None: "미수행"}[ok_l], note_l,
                         " -> 컴파일로 확인하지 못함. 사람이 확인해야 한다" if ok_l is None else ""))
        if ok_l is False:
            ids = _layout_drop_ids(ctx, rel)                  # (0.12.3, H-28) 불합격한 구조체의 치환만(가리지 못하면 파일 전체)
            fail = (getattr(ctx, "_layout_fail", None) or {}).get(rel)
            if fail:                                          # 다시 검사할 때는 뺀 구조체의 검사 줄을 쓰지 않는다
                layout[rel] = [c for c in layout[rel] if c[0] not in fail]
            LOG8.warn("%s: 배치 검사 불합격(%s). offsetof 치환 %d건을 빼고 다시 병합합니다" % (rel, note_l, len(ids)))
            old_e0 = [dict(x) for x in live_edits(ctx, rel, "snapshot")]
            reject_edits(ctx, [(i, "배치 검사 불합격: " + note_l) for i in ids])
            _rebase_post_rule(ctx, rel, old_e0)                # (0.12.2) offsetof(요청사항) 수정이 빠지면 뒤의 sLLM 수정의 위치를 옮긴다
            d, text, _bad = build_merged(ctx, rel)
            write_merged(ctx, rel, d, text)
            left = st.one("SELECT COUNT(*) FROM edits WHERE path=? AND origin IN ('request','llm') AND status IN (?,?,?,?) AND note LIKE 'offsetof 치환%'",
                          (rel,) + _LIVE)
            if fail and left and layout[rel]:                  # (0.13.0, H-28) 남은 구조체로 한 번 더: 글이 바뀌었으므로 다시 컴파일해 확인한다
                ok2, note2 = _layout_probe(ctx, rel, text, layout[rel])
                st.x("INSERT INTO verifications(path,level,result,detail) VALUES(?,?,?,?)",
                     (rel, "배치", {True: "통과", False: "불합격", None: "미수행"}[ok2], "남은 구조체 다시 검사: " + note2))
                LOG8.info("%s: 불합격한 구조체를 뺀 뒤 남은 offsetof 치환 %d건의 배치 검사: %s" % (rel, left, {True: "통과", False: "불합격", None: "미수행"}[ok2]))
                if ok2 is not True:                            # 다시 검사도 통과하지 못하면 예전처럼 그 파일의 치환을 모두 뺀다
                    ctx._layout_fail[rel] = None
                    ids2 = _layout_drop_ids(ctx, rel)
                    old_e0 = [dict(x) for x in live_edits(ctx, rel, "snapshot")]
                    reject_edits(ctx, [(i, "배치 다시 검사 불합격: " + note2) for i in ids2])
                    _rebase_post_rule(ctx, rel, old_e0)
                    d, text, _bad = build_merged(ctx, rel)
                    write_merged(ctx, rel, d, text)
    narrow, failed_here = 0, False
    while True:
        ok, res = verify_static(ctx, d, text)
        level = "L2" if ok else ""
        errs = []
        if ok and use_cl and (is_src or is_hdr):
            c_ok, c_note, errs = _s8_compile(ctx, rel, is_hdr, s8)
            if c_ok is None:
                res.append(("L3", "미수행", c_note))
            elif c_ok:
                res.append(("L3", "통과", c_note))
                level = "L3"
            else:
                res.append(("L3", "불합격", c_note))
                ok = False
        for lv, result, detail in res:
            st.x("INSERT INTO verifications(path,level,result,detail) VALUES(?,?,?,?)", (rel, lv, "%s(%s)" % (result, stage), detail))
        if ok:
            break
        failed_here = True
        why = "; ".join("%s %s" % (lv, dt) for lv, rs, dt in res if rs == "불합격")
        dropped = False
        if errs and narrow < S8_NARROW_TRIES:                  # (0.12.1, H-29) 원인 수정만 빼 본다
            narrow += 1
            ids = _s8_causes(ctx, errs)
            if ids:
                LOG8.warn("%s: 검증 불합격(%s). 원인으로 가린 수정 %d건만 빼고 다시 검사합니다" % (rel, why[:200], len(ids)))
                if _s8_drop(ctx, ids, "검증 불합격(원인 수정): " + why, s8):
                    stage, dropped = "원인 수정 제외", True
        if not dropped:
            for origin, label in (("llm", "sLLM 수정 제외"), ("request", "요청사항 수정 제외"), (None, "모든 수정 제외")):
                if origin:
                    ids = [e["id"] for e in st.q("SELECT id FROM edits WHERE path=? AND origin=? AND status IN (?,?,?,?)", (rel, origin) + _LIVE)]
                else:
                    ids = [e["id"] for e in st.q("SELECT id FROM edits WHERE path=? AND status IN (?,?,?,?)", (rel,) + _LIVE)]
                if ids:
                    LOG8.warn("%s: 검증 불합격(%s). %s: 수정 %d건을 빼고 다시 병합합니다" % (rel, why, label, len(ids)))
                    _s8_drop(ctx, ids, "검증 불합격: " + why, s8)
                    stage, dropped = label, True
                    break
        if not dropped:
            break
        d, text, _bad = build_merged(ctx, rel)
        write_merged(ctx, rel, d, text)
        if text == d.text:
            break                                              # 이 파일의 수정이 모두 빠졌다
    s8["dirty"].discard(rel)
    if text == d.text:
        st.x("UPDATE files SET status='수동검토', verify_level='', note=? WHERE path=?",
             ("검증 불합격으로 수정을 모두 취소함" if failed_here else "다른 파일의 검증에서 같은 이름의 수정을 함께 빼 이 파일의 수정이 모두 빠짐", rel))
        return "revert"
    st.x("UPDATE edits SET status=? WHERE path=? AND status='applied'", ("verified" if level == "L3" else "static_ok", rel))   # (0.14.3) 컴파일 통과만 verified
    for e in st.q("SELECT issue_ids FROM edits WHERE path=? AND status IN ('verified','static_ok')", (rel,)):
        for iid in (e["issue_ids"] or "").split(","):
            if iid:
                st.x("UPDATE issues SET status='fixed' WHERE id=? AND status IN ('open','fixed')", (int(iid),))
    n_manual = st.one("SELECT COUNT(*) FROM issues WHERE path=? AND status='manual'", (rel,))
    st.x("UPDATE files SET status=?, verify_level=? WHERE path=?", ("부분수정" if n_manual else "변경됨", level, rel))
    LOG8.info("%s: %s (검증 %s%s)" % (rel, "부분수정" if n_manual else "변경됨", level, ", 수동 검토 %d건 남음" % n_manual if n_manual else ""))
    return "partial" if n_manual else "pass"


def s8_verify(ctx):
    """검증 단계. 바뀐 파일마다 정적 검사와 컴파일 검사(빌드 환경)를 하고, 걸리면 수정을 빼서 통과하는 결과를 남긴다.
    (0.12.1) 한 파일에서 뺀 수정이 다른 파일에 영향을 주면(선언과 호출, 헤더와 그 헤더를 include 하는 소스) 그 파일을 다시 검사한다.
    바뀐 것이 없을 때까지(최대 S8_RECHECK_ROUNDS 차례). 목표: 사람이 손대지 않아도 빌드되는 결과"""
    st = ctx.store
    st.x("DELETE FROM verifications")
    use_cl = ctx.grade == "나" and ctx.cfg["compile"]["mode"] != "off"
    paths = [r["path"] for r in st.q("SELECT path FROM files WHERE status='병합됨' ORDER BY path")]
    is_src = lambda rel: os.path.splitext(rel)[1].lower() in (".c", ".cc", ".cpp", ".cxx")
    s8 = {"use_cl": use_cl, "pre": _precompile(ctx, [rel for rel in paths if is_src(rel)]) if use_cl else {},
          "layout": st.get_meta("sx_layout_checks", {}) or {}, "dirty": set(), "round": 0, "iface": _s8_iface_names(ctx), "related": 0}
    result, pset, todo = {}, set(paths), list(paths)
    for rnd in range(S8_RECHECK_ROUNDS):
        s8["round"] = rnd
        for rel in todo:
            result[rel] = _s8_file(ctx, rel, s8)
        todo = sorted((set(x for x in s8["dirty"] if x in pset) | set(x for x in _auto_include_prune(ctx) if x in pset)))
        s8["dirty"].clear()
        if not todo:
            break
        LOG8.info("검증: 다른 파일에서 수정을 빼 영향받은 파일 %d개를 다시 검사합니다(%d차): %s" % (len(todo), rnd + 2, ", ".join(todo[:4])))
    else:
        if todo:
            LOG8.warn("검증: 다시 검사가 %d차례에 닿아 멈춥니다. 남은 파일: %s" % (S8_RECHECK_ROUNDS, ", ".join(todo[:4])))
    n_pass = sum(1 for v in result.values() if v == "pass")
    n_partial = sum(1 for v in result.values() if v == "partial")
    n_revert = sum(1 for v in result.values() if v == "revert")
    st.set_meta("s8_recheck", {"related": s8["related"]})
    st.x("UPDATE files SET status='수동검토' WHERE status IN ('대상','읽기전용') AND path IN "
         "(SELECT DISTINCT path FROM issues WHERE status='manual')")
    st.x("UPDATE files SET status='변경없음' WHERE status='대상'")
    st.x("UPDATE files SET status='변경없음(읽기전용)' WHERE status='읽기전용'")
    st.commit()
    LOG8.info("검증 결과: 변경됨 %d, 부분수정 %d, 수정 취소 %d (검증 수준: %s)%s"
              % (n_pass, n_partial, n_revert, "L0~L3" if use_cl else "L0~L2",
                 (". 같은 범위의 같은 이름이어서 함께 뺀 수정 %d건" % s8["related"]) if s8["related"] else ""))
    blocked = [r["path"] for r in st.q("SELECT DISTINCT path FROM verifications WHERE level='L3' AND result LIKE '미수행%' "
                                       "AND detail LIKE '원본이 치명적 오류로%' ORDER BY path")]
    st.set_meta("compile_blocked", blocked)
    if blocked:
        LOG8.warn("컴파일 검사를 하지 못한 변경 파일 %d개: 원본이 치명적 오류(열 수 없는 헤더 등)로 중단됩니다. 이 파일들의 검증 수준은 L2 입니다. "
                  "include 경로를 맞춘 뒤 다시 돌려야 컴파일 검사가 됩니다. 예: %s" % (len(blocked), ", ".join(blocked[:3])))
    _requests_check(ctx)                                    # 계약 요청의 잔여 재탐지(E4)



# ============================================================================
# [S9 산출]  diff, 보고서, 매니페스트, 수동 검토 목록
# 목적: 결과를 사람이 확인할 수 있는 문서로 낸다. diff 는 sLLM 출력이 아니라
#       스냅샷과 결과 본문을 직접 비교해 만든다.
# 산출: out/diff/, out/report.md, manifest.csv, manual_review.md,
#       project_settings.md, build_guide.md
# ============================================================================
LOG9 = Log("S9.산출")


def _table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(md_escape(c) for c in r) + " |" for r in rows]
    return out


def prompt_version(ctx):
    """프롬프트의 판(요구사항 B7). 내장 프롬프트나 교체 파일의 내용이 바뀌면 달라지는 8자리 값이다."""
    text = (getattr(ctx, "system_prompt", None) or SYSTEM_PROMPT) + "\n" + (getattr(ctx, "user_template", None) or USER_TEMPLATE)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:8]


def _extra_report_lines(ctx):
    """보고서 7절 뒤에 붙는 부분: 변경 계약(E3, E4, E6), 빌드 로그에서 넣은 이슈(F8), 예외로 건너뛴 탐지(C11),
    규칙 후보(C12). 해당하는 것이 없으면 그 부분은 내지 않는다."""
    st, L = ctx.store, _safe_lines(ctx, "보고서의 요청문 처리 추적", _ask_trace_report_lines, ctx)
    L += _safe_lines(ctx, "보고서의 영향도 요약", _impact_report_lines, ctx)
    L += _safe_lines(ctx, "보고서의 겹지정", _overload_report_lines, ctx)
    cons = st.get_meta("contracts", []) or []
    if cons:
        L += ["", "### 변경 계약(요청사항)", "", "요청사항으로 바뀌는 선언과 그 사용처의 처리 결과다. 컴파일러 없이 글자로 분석한 "
              "근사이므로, 수동 검토로 남은 사용처는 사람이 확인해야 한다.", ""]
        for c in cons:
            left = st.one("SELECT COUNT(*) FROM issues WHERE source='request' AND rule_id=? AND status IN ('manual','open')",
                          (c["id"],)) or 0
            kept = st.one("SELECT COUNT(*) FROM issues WHERE source='request' AND rule_id=? AND status='skipped' "
                          "AND note LIKE 'sLLM 이 고치지 않음%'", (c["id"],)) or 0
            L.append("- **%s** (%s, 대상 `%s`): %s. 수동 검토로 남은 사용처 %d건%s"
                     % (c["id"], c["type"], c["target"], ", ".join("%s %d" % kv for kv in c["counts"].items()) or "-", left,
                        (", sLLM 이 고칠 필요가 없다고 본 곳 %d건" % kept) if kept else ""))
            if c.get("rename"):
                L.append("  - 이름 대응: " + ", ".join("`%s` → `%s`" % kv for kv in list(c["rename"].items())[:30]))
            if c.get("applied") is False:
                L.append("  - **적용하지 않음**. 이유: " + " / ".join(c.get("reasons") or ["(기록 없음)"]))
            elif c.get("held"):
                L.append("  - **대기 중**: sLLM 에 보내지 못한 사용처 %d곳이 남아, 이 요청의 수정은 이번 결과에 넣지 않았다. "
                         "이어서 실행하면 다시 넣는다" % c["held"])
            elif c.get("type") == "array_to_struct" and left:
                L.append("  - **미완료**: 사용처 %d곳이 옛 꼴로 남았다. 그곳을 고치기 전에는 컴파일되지 않는다" % left)
            if c.get("broken"):
                L.append("  - **결과가 어긋남**: %s. 결과물이 컴파일되지 않을 수 있다" % c["broken"])
            for w in c.get("warnings") or []:
                L.append("  - 알아 둘 것: " + w)
            if c.get("note"):
                L.append("  - " + c["note"])
            if c.get("definition_after"):
                L += ["  - 새 정의:", "", "```cpp", c["definition_after"], "```", ""]
    sxc = [c for c in cons if c.get("type") in ("buffer_fields", "record_group") and c.get("sx")]
    if sxc:
        L += ["", "### 구조 분석(전문 버퍼의 필드 접근, 지역 병렬 배열의 묶음)", "",
              "전문 처리 문장과 병렬 배열 묶음을 따로 센다. 위치와 길이를 확정한 것은 규칙으로 바꾸고, 전문 버퍼에서 확정하지 못한 자리는 sLLM 에 수정을 요청한다"
              "(요청의 llm: off 나 --no-llm 이면 보내지 않는다). 규칙은 버퍼와 전문 길이, 송수신 호출을 건드리지 않는다. "
              "글자 수준의 분석이므로 바꾼 곳은 모두 검토 대상이다. 문장별 표는 out/struct_scan.md 에 있다.", ""]
        fmt = lambda box: ", ".join("%s %d" % (k.strip(), v) for k, v in (box or {}).items()) or "없음"
        rows = []
        for c in sxc:
            live = st.one("SELECT COUNT(*) FROM edits WHERE origin='request' AND ref=? AND status IN (?,?,?,?)", (c["id"],) + _LIVE) or 0
            rej = st.one("SELECT COUNT(*) FROM edits WHERE origin='request' AND ref=? AND status='rejected'", (c["id"],)) or 0
            rows.append((c["id"], "전문 처리 문장" if c["type"] == "buffer_fields" else "병렬 배열 묶음", fmt(c["sx"]["base"]), fmt(c["sx"]["target"]),
                         fmt(c["sx"]["done"]), "%d곳" % int(c["sx"].get("llm") or 0), "수정 레코드 %d건%s" % (live, (", 병합·검증에서 빠짐 %d건" % rej) if rej else ""), fmt(c["sx"]["left"])))
        L += _table(["요청", "구분", "기준(코드에서 탐지)", "요청 대상", "규칙으로 바꿈", "sLLM 요청", "실제 반영", "미처리"], rows)
        where = [(c["id"], w) for c in sxc for w in c["sx"]["where"]]
        if where:
            L += ["", "미처리 위치(파일:줄, 사유):", ""] + ["- %s: %s" % x for x in where[:60]]
            if len(where) > 60:
                L.append("- 그 밖 %d곳은 out/struct_scan.md 와 manual_review.md 에 있다" % (len(where) - 60))
    cf = st.get_meta("scrt_stat", None)
    if cf:
        cs = {r["status"]: r["n"] for r in st.q("SELECT status, COUNT(*) AS n FROM issues WHERE rule_id=? GROUP BY status", (_SCRT_RULE,))}
        n_no = sum((cf.get("why") or {}).values())
        L += ["", "### 보안 CRT 함수의 기계적 변환(--compat-llm 2 이상, 규칙 %s)" % _SCRT_RULE, "",
              "- 보안 CRT 경고에 걸린 줄 %d곳 가운데 조건에 맞는 %d곳을 규칙으로 바꿨다(호출 %d건: 적용 %d, 적용하지 않음 %d). sLLM 은 쓰지 않았다."
              % (cf.get("seen", 0), cf.get("seen", 0) - n_no, sum(cs.values()), cs.get("fixed", 0), sum(cs.values()) - cs.get("fixed", 0)),
              "- 바꾸는 조건: 문장 하나로 쓰인 strcpy, strcat, sprintf 호출이고 첫 인자가 같은 함수의 1차원 char 지역 배열이다. "
              "바꾼 꼴은 `함수_s(배열, sizeof(배열), 나머지 인자 그대로)` 하나다.",
              "- 바꾼 곳은 버퍼가 모자랄 때의 동작이 달라진다(옛 함수는 넘쳐 썼고, 보안 함수는 프로그램을 끝낸다). Debug 빌드에서는 문자열 뒤의 "
              "남는 자리가 0xFE 로 채워진다. 버퍼 전체를 넘겨 쓰는 자체 함수가 있으면 설정 limits.scrt_raw_calls 에 그 이름을 적어 대상에서 뺀다. 모두 검토 대상이다.",
              "- 이 변환만 끄려면 `--disable-rule %s` 를 준다." % _SCRT_RULE,
              "- 바꾸지 않은 %d곳은 설정(_CRT_SECURE_NO_WARNINGS)으로 경고가 꺼지므로 빌드에는 지장이 없다. %s 2단계가 바꾸지 않은 사유:"
              % (n_no, "3단계이므로 이 줄들은 sLLM 대상이다(보낸 수와 결과는 처리 단계별 집계의 3단계)." if compat_level(ctx) >= 3 else "--compat-llm 3 이면 sLLM 에 보낸다.")]
        if cf.get("why"):
            L += [""] + _table(["바꾸지 않은 사유", "줄 수", "예"], [
                (_SCRT_WHY.get(k, k), n, " / ".join((cf.get("samples") or {}).get(k, [])[:2])) for k, n in cf["why"].items()])
    n_skip = st.get_meta("skipped_hits", 0) or 0
    if n_skip:
        L += ["", "### 예외로 건너뛴 탐지", "", "- %d곳(예외 파일의 skip 항목, 소스의 `vupdate:skip` 표식)" % n_skip]
    need = max(2, int(ctx.cfg["limits"].get("rule_candidate_min", 3)))
    groups = OrderedDict()
    for r in st.q("SELECT before, after, issue_ids FROM edits WHERE origin='llm' AND status='accepted' ORDER BY id"):
        key = (" ".join(r["before"].split()), " ".join(r["after"].split()))
        if key[0] == key[1] or len(key[0]) > 160 or len(key[1]) > 240:
            continue
        g = groups.setdefault(key, {"n": 0, "rules": set()})
        g["n"] += 1
        ids = [x for x in str(r["issue_ids"] or "").split(",") if x.strip().isdigit()]
        if ids:
            g["rules"].add(st.one("SELECT rule_id FROM issues WHERE id=?", (int(ids[0]),)) or "")
    rows = sorted(((g["n"], k[0], k[1], ", ".join(sorted(x for x in g["rules"] if x))) for k, g in groups.items() if g["n"] >= need),
                  key=lambda x: -x[0])[:20]
    if rows:
        L += ["", "### 규칙 후보(sLLM 이 같은 수정을 반복한 것)", "",
              "같은 수정이 %d번 이상 나온 것이다. `config/rules.json` 에 규칙으로 옮기면 다음부터 sLLM 없이 처리된다." % need, ""]
        L += _table(["횟수", "변경 전", "변경 후", "규칙"],
                    [(n, "`%s`" % b.replace("|", "\\|"), "`%s`" % a.replace("|", "\\|"), rule) for n, b, a, rule in rows])
    return L


def s9_report(ctx):
    st, env = ctx.store, ctx.env
    out = ctx.p("out")
    _safe_lines(ctx, "요청문 처리 추적 파일", _write_ask_trace, ctx, True)    # 요청문 -> 의도 -> 대상·수정 요청·미수정(최종 건수)
    _safe_lines(ctx, "집계 로그", _log_tallies, ctx)                           # 처리 단계별, 의도별 집계를 실행 로그에 적는다
    shutil.rmtree(os.path.join(out, "diff"), ignore_errors=True)

    # --- diff ---
    patch, changed = [], st.q("SELECT path, status, verify_level FROM files WHERE status IN ('변경됨','부분수정') ORDER BY path")
    for r in changed:
        d, text, _bad = build_merged(ctx, r["path"])
        lines = []
        for ln in difflib.unified_diff(d.text.splitlines(keepends=True), text.splitlines(keepends=True),
                                       fromfile="a/" + r["path"], tofile="b/" + r["path"], n=3):
            lines.append(ln if ln.endswith("\n") else ln + "\n\\ No newline at end of file\n")
        body = "".join(lines)
        write_text(os.path.join(out, "diff", r["path"].replace("/", "__") + ".diff"), body)
        patch.append(body)
    if patch:
        write_text(os.path.join(out, "diff", "all.patch"), "".join(patch))
    LOG9.info("diff %d개 작성" % len(patch))

    # --- 매니페스트(전체 파일의 처리 상태) ---
    n_issue = {r["path"]: r["n"] for r in st.q("SELECT path, COUNT(*) AS n FROM issues GROUP BY path")}
    n_edit = {r["path"]: r["n"] for r in st.q("SELECT path, COUNT(*) AS n FROM edits WHERE status IN ('verified','static_ok') GROUP BY path")}
    mpath = os.path.join(out, "manifest.csv")
    os.makedirs(out, exist_ok=True)
    with open(mpath, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["경로", "종류", "크기", "인코딩", "줄끝", "상태", "검증수준", "이슈수", "적용수정수", "비고"])
        for r in st.q("SELECT * FROM files ORDER BY path"):
            w.writerow([r["path"], r["kind"], r["size"], r["encoding"] or "", r["eol"] or "", r["status"],
                        r["verify_level"] or "", n_issue.get(r["path"], 0), n_edit.get(r["path"], 0), r["note"] or ""])
    LOG9.info("매니페스트 작성: %s" % mpath)

    # --- 수동 검토 목록 ---
    manual_all = st.q("SELECT * FROM issues WHERE status IN ('manual','open') AND tier!='T0' ORDER BY path, line")
    holds = [r for r in manual_all if (r["note"] or "").startswith(("보류(", "sLLM 수정 실패: 보류("))]
    manual = [r for r in manual_all if r not in holds]
    L = ["# 수동 검토 목록", "", "자동으로 고치지 못했거나 사람이 확인해야 하는 항목이다. 총 %d건(아래 표 %d건, 보류 %d건)."
         % (len(manual_all), len(manual), len(holds)), ""]
    if manual:
        L += _table(["파일", "줄", "규칙/요청", "내용", "탐지된 코드", "사유"],
                    [(r["path"] or "-", r["line"], r["rule_id"], r["title"], (r["detail"] or "")[:100],
                      r["note"] or ("미처리" if r["status"] == "open" else "")) for r in manual])
    if holds:                                                  # (0.14.3) 바꿔도 동작이 같다고 증명하지 못해 원래 코드를 그대로 둔 줄
        L += ["", "## 보류: 안전성을 증명하지 못해 원래 코드를 그대로 둔 줄(%d건)" % len(holds), "",
              "바꾸려면 쓸 내용의 최대 길이와 NUL 이 배열에 들어간다는 근거(입력의 최대 길이, 값의 범위)가 필요하다. 근거가 있으면 사람이 고친다. "
              "'원래 코드가 넘침 의심'은 지금 코드에도 넘침이 있을 수 있는 줄이다. '검사를 하지 못함'은 도구의 검사가 실패한 줄이다(알려 주세요).", ""]
        L += _table(["파일", "줄", "규칙/요청", "탐지된 코드", "사유"], [(r["path"] or "-", r["line"], r["rule_id"], (r["detail"] or "")[:100], r["note"]) for r in holds])
    setl = st.q("SELECT * FROM issues WHERE status='skipped' AND note LIKE '설정으로 해결:%' ORDER BY path, line")
    if setl:                                                   # (0.11.4) 수동 검토에서 뺀 '설정으로 해결' 줄
        L += ["", "## 설정으로 해결되는 줄(수동 검토에서 뺌, %d건)" % len(setl), "",
              "sLLM 의 수정 제안을 받지 않았지만, 이 줄의 경고는 project_settings.md 의 설정으로 끈다. 설정을 넣지 않으면 경고(SDL 이면 오류)가 남는다.", ""]
        L += _table(["파일", "줄", "규칙", "탐지된 코드", "사유"], [(r["path"], r["line"], r["rule_id"], (r["detail"] or "")[:100], r["note"]) for r in setl])
    rej = st.q("SELECT * FROM edits WHERE status='rejected' ORDER BY path, start")
    if rej:
        L += ["", "## 기각된 수정", ""] + _table(["파일", "출처", "근거", "변경 전", "변경 후", "사유"], [
            (r["path"], r["origin"], r["ref"], r["before"][:60], r["after"][:60], r["note"]) for r in rej])
    write_text(os.path.join(out, "manual_review.md"), "\n".join(L) + "\n")

    # --- 프로젝트 설정 변경 목록 ---
    settings = st.get_meta("settings", [])
    bins = st.q("SELECT path, size FROM files WHERE kind='binary' AND (path LIKE '%.lib' OR path LIKE '%.dll') ORDER BY path")
    L = ["# 프로젝트 설정 변경 목록", "", "프로젝트 파일은 이 도구가 고치지 않는다. Visual Studio 에서 변환한 뒤 아래를 적용한다.", "",
         "## 1. 대상 환경", ""] + ["- " + s for s in env_summary_lines(env)] + ["", "## 2. 코드 변경 없이 설정으로 해결하는 항목", ""]
    L += _table(["규칙", "내용", "해당 파일 수", "설정"], [(s["rule_id"], s["title"], s["files"], s["setting"]) for s in settings]) \
        if settings else ["해당 없음."]
    L += ["", "## 3. 재빌드 또는 교체를 확인할 바이너리", "",
          "이전 툴셋으로 만든 .lib/.dll 은 새 툴셋과 호환이 보장되지 않는다. 소스 수정으로는 해결되지 않는다.", ""]
    L += _table(["파일", "크기"], [(b["path"], b["size"]) for b in bins]) if bins else ["패키지 안에 .lib/.dll 이 없다."]
    notes = st.get_meta("project_notes", []) or []
    L += ["", "## 4. 프로젝트 파일 점검", "",
          "프로젝트 파일(.vcproj, .vcxproj)의 설정 가운데 버전 전환에서 문제가 되는 것이다. 소스가 아니라 프로젝트 속성에서 "
          "처리한다. .vcxproj 가 가져오는 .props 파일의 설정은 읽지 않는다.", ""]
    L += _table(["프로젝트", "구성", "항목", "영향과 조치"],
                [(n["project"], ", ".join(n["configs"]), n["item"], n["note"]) for n in notes]) if notes else ["해당 없음."]
    write_text(os.path.join(out, "project_settings.md"), "\n".join(L) + "\n")

    # --- 빌드 환경용 절차서 ---
    G = ["# 빌드 환경에서 할 일", "",
         "1. 원본 패키지를 복사한다. 변환은 되돌릴 수 없으므로 복사본에서 한다.",
         "2. `out/changed/` 의 파일을 복사본의 같은 위치에 덮어쓴다.",
         "3. 복사본의 .sln 을 대상 Visual Studio 로 열어 프로젝트를 변환한다. 변환 보고서(UpgradeLog.htm)를 보관한다.",
         "4. `project_settings.md` 의 설정을 프로젝트 속성에 적용한다.",
         "5. 빌드하고 오류 로그를 파일로 남긴다. 개발자 PowerShell 에서:",
         "", "```", "msbuild 솔루션이름.sln /p:Configuration=Release /p:Platform=Win32 /fl", "```", "",
         "6. 오류가 나면 msbuild.log 와 `manual_review.md` 를 함께 보고 남은 항목을 처리한다(빌드 로그를 읽어 분류하는 기능은 0.9.0 에서 뺐다).",
         "7. 링크 오류와 실행 시 동작은 이 도구의 검증 범위 밖이다. 직접 확인한다.", ""]
    write_text(os.path.join(out, "build_guide.md"), "\n".join(G))

    # --- 보고서 ---
    fstat = st.q("SELECT status, COUNT(*) AS n FROM files GROUP BY status ORDER BY status")
    istat = st.q("SELECT tier, status, COUNT(*) AS n FROM issues GROUP BY tier, status ORDER BY tier, status")
    estat = st.q("SELECT origin, status, COUNT(*) AS n FROM edits GROUP BY origin, status ORDER BY origin, status")
    rstat = st.q("SELECT rule_id, tier, COUNT(*) AS n, SUM(status='fixed') AS fixed, SUM(status='manual') AS manual, "
                 "SUM(status='absorbed') AS absorbed FROM issues GROUP BY rule_id, tier ORDER BY tier, rule_id")
    calls = st.q("SELECT COUNT(*) AS n, COALESCE(SUM(est_in),0) AS tok, COALESCE(SUM(ms),0) AS ms, "
                 "COALESCE(SUM(ok=0),0) AS fail, SUM(tok_in) AS tin, SUM(tok_out) AS tout, "
                 "COALESCE(SUM(kind='over_limit'),0) AS n_over, COALESCE(SUM(kind='truncated'),0) AS n_trunc "
                 "FROM llm_calls")[0]
    lstat = st.get_meta("llm_stats", None) or {}
    o = ctx.opts
    opt_lines = ["호출자: %s" % (o.get("caller") or "-")]
    if o.get("only") or o.get("exclude"):
        opt_lines.append("처리 범위: only=%s, exclude=%s. 범위 밖 파일은 탐지와 수정을 하지 않았다(범위 안팎에 걸친 "
                         "변경의 일관성은 확인하지 않는다)" % (", ".join(o.get("only") or []) or "(전체)",
                                                    ", ".join(o.get("exclude") or []) or "(없음)"))
    bks = st.get_meta("backup_stat", None) or {}
    if bks.get("mode") == "keep" and bks.get("seen"):
        opt_lines.append("백업으로 보이는 파일 %d개(소스 %d개)도 그대로 처리했다(--backups keep)" % (bks["seen"], bks.get("seen_source", 0)))
    elif bks.get("files") or bks.get("kept"):
        opt_lines.append("백업으로 보이는 파일 %d개(소스 %d개, 폴더 %d곳 포함)를 처리 대상에서 뺐다(--backups skip, 기본). 읽지 않았으므로 탐지와 수정, 구조 분석에 "
                         "들지 않는다. 이름은 백업 같지만 쓰이고 있어 처리한 파일 %d개. 목록과 까닭: `backup_excluded.md`. 빼지 않으려면 --backups keep"
                         % (bks["files"], bks["source"], len(bks.get("dirs") or []), len(bks.get("kept") or [])))
    opt_lines.append("환경 호환성 항목의 처리 깊이(--compat-llm): %d단계. %s" % (compat_level(ctx), {
        1: "기계적 변경만 했다(기본). 규칙의 수정과 설정 처리까지다",
        2: "1 에 더해, 선언을 읽어 판정하는 기계적 변환(지역 배열에 쓰는 보안 CRT 호출)까지 했다. sLLM 에는 보내지 않았다",
        3: "2 의 기계적 변경 뒤에, 규칙이 고치지 못한 항목(고치지 않으면 컴파일되지 않는 것)을 sLLM 에 보냈다"}[compat_level(ctx)]))
    for key, text in (("no_llm", "sLLM 을 쓰지 않음(--no-llm). sLLM 대상 이슈는 수동 검토로 보냈다"),
                      ("no_compile", "컴파일 검사를 하지 않음(--no-compile)")):
        if o.get(key):
            opt_lines.append(text)
    tstat = st.q("SELECT status, COUNT(*) AS n FROM tasks GROUP BY status")
    cg = st.get_meta("chunk_groups", None) or {}
    done = st.get_meta("stages_done", [])
    grade_txt = {"가": "컴파일 검사 불가. 알려진 패턴의 처리와 새 구문 오류가 없음까지만 확인했다. 컴파일과 링크 성공은 보장하지 않는다.",
                 "나": "파일 단위 컴파일 검사 가능. 변경 파일에서 새 컴파일 오류가 없음을 확인했다. 링크 성공은 보장하지 않는다."}
    R = ["# 버전 업데이트 처리 보고서", "",
         "- 패키지: `%s`" % ctx.package, "- 실행 폴더: `%s`" % ctx.run_dir,
         "- 작성 시각: %s" % time.strftime("%Y-%m-%d %H:%M:%S"), "- 도구 버전: %s %s" % (APP, VERSION),
         "- 수행한 단계: %s%s" % (", ".join(done + (["S9"] if "S9" not in done else [])), " (탐지만 수행)" if ctx.dry_run else "")]
    n_wait = st.one("SELECT COUNT(*) FROM issues WHERE status='pending'") or 0
    if n_wait:
        R += ["", "> **아직 끝나지 않은 실행이다.** sLLM 에 보내지 못한 이슈 %d건이 대기로 남았다(호출 예산 또는 서버 한도). "
              "이 보고서와 결과 파일은 지금까지 받은 응답만 반영한다. 남은 것은 `out/retry_list.md` 의 F1 에서 골라 `run --retry \"%s\"` 로 보낸다" % (n_wait, ctx.run_dir)]
    no_call = st.get_meta("no_call_reasons", []) or []
    if no_call:
        R += ["", "> **sLLM 에 수정 요청을 한 건도 보내지 않았다.** 이유:"] + [">", ] + ["> - " + w for w in no_call]
    blocked = st.get_meta("compile_blocked", []) or []
    if blocked:
        R += ["", "> **컴파일 검사를 하지 못한 변경 파일이 %d개 있다.** 원본이 치명적 오류(열 수 없는 헤더 등)로 컴파일이 중단돼, "
              "바뀐 줄까지 검사하지 못했다. 이 파일들의 검증 수준은 L2(정적 검사)다. 프로젝트의 include 경로가 잡히도록 한 뒤 다시 돌려야 한다. "
              "파일별 오류는 `logs/compile/` 에 있다. 예: %s" % (len(blocked), ", ".join("`%s`" % x for x in blocked[:5]))]
    R += ["", "## 1. 적용한 환경값", ""] + ["- " + s for s in env_summary_lines(env)]
    R += ["", "실행 옵션:", ""] + ["- " + s for s in opt_lines]
    if ctx.request.get("common"):
        R += ["", "공통 요청(sLLM 에 보내는 모든 조각에 붙였다. 규칙 수정에는 영향이 없다):", ""] + [
            "- " + s for s in ctx.request["common"]]
    R += ["", "규칙 %d개 중 이 환경값에서 켜진 것 %d개." % (len(ctx.rule_by_id), len(ctx.rules))]
    if ctx.rules_off:
        R += ["", "꺼진 규칙(이 환경값에는 해당하지 않아 탐지하지 않았다):", ""] + _table(["규칙", "내용", "꺼진 이유"], ctx.rules_off)
    cov = coverage_summary()
    R += ["", "알려진 변경 항목 %d건의 처리 방식: %s. 목록은 `vupdate rules --coverage`."
          % (sum(cov.values()), ", ".join("%s %d건" % kv for kv in cov.items()))]
    R += ["", "## 2. 환경 등급과 보장 범위", "", "- 환경 등급: **%s**" % ctx.grade] + (_safe_lines(ctx, "보고서의 보장 범위", _guarantee_lines, ctx, grade_txt) or [
        "- 보장 범위의 문장을 만들지 못했다(오류). 파일별 검증 수준은 3절과 manifest.csv 에 있다."]) + [
          "- 상세는 `preflight.md` 참조.", "", "## 3. 파일 처리 결과", ""]
    R += _table(["상태", "파일 수"], [(r["status"], r["n"]) for r in fstat])
    R += ["", "## 4. 이슈(탐지 결과)", ""] + _table(["규칙/요청", "단계", "탐지", "수정됨", "설정 흡수", "수동 검토"], [
        (r["rule_id"], r["tier"], r["n"], r["fixed"] or 0, r["absorbed"] or 0, r["manual"] or 0) for r in rstat])
    R += ["", "단계별 상태:", ""] + _table(["단계", "상태", "건수"], [(r["tier"], r["status"], r["n"]) for r in istat])
    R += _safe_lines(ctx, "보고서의 처리 단계별 집계", _stage_report_lines, ctx)
    _est = {"verified": "verified(컴파일 통과)", "static_ok": "static_ok(정적 검사만, 컴파일 미수행)"}
    R += ["", "## 5. 수정 레코드", ""] + (_table(["출처", "상태", "건수"], [(r["origin"], _est.get(r["status"], r["status"]), r["n"]) for r in estat])
                                       if estat else ["없음."])
    R += ["", "## 6. sLLM 사용", "", "- 호출 %d회(실패 %d회), 소요 %.1f초" % (calls["n"], calls["fail"], calls["ms"] / 1000.0),
          "- 프롬프트 판: %s (내장 프롬프트나 교체 파일의 내용이 바뀌면 달라진다)" % prompt_version(ctx),
          "- 입력 토큰: 추정 합계 %d, 서버가 알려 준 실제 합계 %s (출력 %s)"
          % (calls["tok"], calls["tin"] if calls["tin"] is not None else "알 수 없음(서버가 알려 주지 않음)",
             calls["tout"] if calls["tout"] is not None else "알 수 없음"),
          "- 토큰 한도: 적용한 값 %s(설정값 %s). 서버가 한도 초과로 거절 %d회, 응답이 출력 상한에서 잘림 %d회, "
          "더 작게 다시 계획 %d회" % (lstat.get("limit", "-"), lstat.get("limit_config", "-"), calls["n_over"], calls["n_trunc"],
                             lstat.get("replans", 0)),
          "- 토큰 추정 보정: 비율 %s, 서버 몫 %s토큰 (서버 실제 값 표본 %d개. 0개면 보정하지 못하고 추정치로만 판단한 것이다)"
          % (lstat.get("ratio", "-"), lstat.get("overhead", "-"), lstat.get("samples", 0)),
          "- 작업 상태: %s" % (", ".join("%s %d건" % (r["status"], r["n"]) for r in tstat) or "작업 없음"),
          "- 분할 순차(한 번에 보낼 수 없어 나눠 처리한 구간): %d개, 조각 %d개, 그중 취소된 구간 %d개. "
          "이 경로의 수정은 모두 검토 대상이다" % (cg.get("total", 0), cg.get("parts", 0), cg.get("cancelled", 0)),
          "- 요청과 응답 원문: `logs/llm/`", "", "## 7. 변경 파일", "",
          "- 검증 수준: L3 = 컴파일 검사 통과(새 컴파일 오류 없음. 수정 상태 verified), L2 = 정적 검사만 통과(괄호·구문 수준. 컴파일 검사 미수행. "
          "수정 상태 static_ok). **어느 것도 동작(실행 결과)을 확인한 것은 아니다.** 동작은 실제 빌드와 시험으로 확인한다.", ""]
    R += _table(["파일", "상태", "검증 수준", "적용된 수정"], [
        (r["path"], r["status"], r["verify_level"] or "-", n_edit.get(r["path"], 0)) for r in changed]) if changed else ["없음."]
    review = st.q("SELECT e.path, e.origin, e.ref, e.before, e.after, e.note FROM edits e WHERE e.status IN ('verified','static_ok') AND e.review=1 ORDER BY e.path, e.start")
    if review:
        g3 = sum(1 for r in review if r["origin"] == "llm" and "범위③" in (r["note"] or ""))
        g2 = sum(1 for r in review if r["origin"] == "llm" and "범위②" in (r["note"] or ""))
        g1 = sum(1 for r in review if r["origin"] == "llm" and "범위①" in (r["note"] or ""))
        gf = sum(1 for r in review if "근거 없이 강제 수정" in (r["note"] or ""))
        R += ["", "### 적용했지만 사람이 확인해야 하는 수정", "",
              "sLLM 수정의 변경 범위: 함수 안 %d건, 파일 안(static) %d건, 파일 밖에 영향(헤더·전역·외부 함수 머리) %d건. "
              "범위③은 다른 파일의 빌드에 영향을 줄 수 있으므로 먼저 본다." % (g1, g2, g3)]
        if gf:
            R += ["", "**근거 없이 강제 수정한 것 %d건(--force-fix true).** 모델이 요청한 정의를 찾지 못한 채 고친 것이다. "
                  "'확인할 점'에 적힌 이름의 타입과 크기를 확인한다." % gf]
        R += [""] + _table(
                  ["파일", "출처", "근거", "변경 전", "변경 후", "확인할 점"], [
            (r["path"], r["origin"], r["ref"], r["before"][:70], r["after"][:70], r["note"] or "") for r in review])
    n_manual = st.one("SELECT COUNT(*) FROM issues WHERE status IN ('manual','open') AND tier!='T0'")
    R += _extra_report_lines(ctx)
    R += _safe_lines(ctx, "재처리 목록(retry_list.md)", _retry_write, ctx) or []      # (0.14.0) 실패 주제 목록과 재처리 결과
    R += ["", "## 8. 남은 일", "", "- 수동 검토 %d건: `manual_review.md`" % n_manual,
          "- 다시 처리할 수 있는 실패 주제 %d개: `retry_list.md`(고른 뒤 `run --retry \"%s\"`)" % (len(st.get_meta("retry_topics", []) or []), ctx.run_dir),
          "- 프로젝트 설정 변경: `project_settings.md`", "- 실제 빌드 절차: `build_guide.md`",
          "", "## 9. 이 버전(%s)이 하지 않는 것" % VERSION, "",
          "- 프로젝트 변환과 전체 빌드, .rc/.idl/.def 의 규칙 탐지",
          "- DB, HMI 도구에 따른 내장 규칙(값은 프롬프트와 보고서에 전달된다)",
          "- 컴파일러 수준의 영향범위 분석(구조체 변경, 배열·표 변환의 사용처 분류는 글자 기준의 근사다)",
          "- 평면 배열(레코드 간격)의 구조체 변환, 열 타입을 바꿀 때의 값 범위 검사",
          "- 전문 버퍼를 구조체 변수로 통째로 바꾸는 일, 파일 범위 배열과 멤버 배열의 묶음, 포인터를 커서로 쓰거나 보조 함수가 위치를 올리는 전문 조립의 분석",
          "- 빌드 오류 로그의 분류와 되먹임, 링크 오류와 프로젝트 설정 오류의 수정",
          "- 토큰 수를 보내기 전에 정확히 세는 것(추정한 뒤 서버의 실제 값으로 보정한다)", ""]
    write_text(os.path.join(out, "report.md"), "\n".join(R))
    LOG9.info("보고서 작성: %s" % os.path.join(out, "report.md"))


# ============================================================================
# [M10b 재처리]  (0.14.0) 끝난 실행의 실패만 다시 처리한다(--retry)
# 목적: 실행이 끝나면 실패한 것(F1~F5)을 주제로 묶어 out/retry_list.md 에 낸다. 사람은 주제마다 '- 다시: 예'와 코멘트를 적는다.
#       --retry 는 기준 실행을 새 폴더(_r1, _r2 …)에 복사한다. 기준 실행의 수정과 상태는 그대로 둔다(고르지 않은 것은 바뀌지 않는다).
#       S5 는 고른 F5 요청만 바꾼 요청문으로 다시 분석하고, S6 은 고른 주제의 곳만 코멘트와 지난번 실패 사유를 붙여 묻는다.
#       S7(병합)·S8(검증)·S9(산출)는 전체를 다시 한다. 같은 입력의 컴파일 결과는 기록에서 다시 쓴다.
#   주제: 요청의 의도 하나(req), 요청문 하나(ask, F5), 규칙과 파일 하나(rule). 같은 요청의 다른 곳이 함께 빠지는 일(전부 아니면 전부)이
#         있어, 곳(site)마다가 아니라 주제마다 고른다. 코멘트는 그 주제의 실패한 곳의 물음에만 붙는다.
# ============================================================================
RETRY_KEEP_STAGES = ("S0", "S1", "S2", "S3", "S4")       # 재처리에서 기준 실행의 결과를 그대로 쓰는 단계
RETRY_OPTS_OK = ("max_calls", "max_parallel", "compile_parallel", "vs_path", "sdk_path",
                 "impact", "force_fix")                       # (0.14.2) 설정 때문에 막힌 곳(F6)을 다른 설정으로 다시 묻는다. 기준 결과에는 쓰지 않는다   # 재처리에서 바꿀 수 있는 옵션
RETRY_IGNORED_ARGS = (("package", "--package"), ("request", "--request"), ("ask", "--ask"), ("ask_file", "--ask-file"),
                      ("profile", "--profile"), ("only", "--only"), ("exclude", "--exclude"), ("exceptions", "--exceptions"),
                      ("disable_rule", "--disable-rule"), ("out", "--out"), ("dry_run", "--dry-run"))
RETRY_CATS = OrderedDict([("F1", "보내지 못함"), ("F2", "sLLM 수정 실패"), ("F3", "검사에서 빠짐"), ("F4", "묶여서 빠짐"),
                          ("F5", "요청을 이해하지 못함"), ("F6", "설정 때문에 막힘")])
RETRY_F6_MARK = (("영향도 --impact limit", "impact"), ("--force-fix true 를 주면", "force_fix"))   # (0.14.2) 설정 때문에 막힌 사유와 그 설정
RETRY_EXCLUDE = ("보류(", "컴파일 오류 없이",                       # 가상 함수·콜백의 머리 변경(C-31·32): 사람이 판단한다
                 "보내지 않음(--compat-llm", "--no-llm", "sLLM 주소 미설정", "지원하지 않는 요청 유형", "사람이 확인함")
RETRY_F4_MARK = ("함께 뺌", "함께 뺀", "변경 묶음", "같은 요청의 다른", "분할 순차", "같은 구간", "영향 전파")   # 다른 곳의 실패로 함께 빠짐
RETRY_F3_MARK = ("수정 뒤 검사", "검증", "배치 검사", "컴파일", "정합 검사")                                  # 검사가 뺌
RETRY_F5_TITLES = ("요청을 분석하지 못함", "요청의 대상을 찾지 못함", "요청을 처리하지 못함")
RETRY_COMMENT_MAX = 500
RETRY_MOVED = "SNAPSHOT_REMOVED.txt"                        # (0.14.2) 51: 재처리가 끝나 기준 폴더의 스냅샷을 지웠다는 표시(다음 폴더 경로)
RETRY_DIFF_VALS = {"예": True, "네": True, "y": True, "yes": True, "o": True, "true": True, "1": True,
                   "": False, "아니오": False, "아니요": False, "n": False, "no": False, "x": False, "false": False, "0": False}
LOGR = Log("M10b.재처리")


def _retry_site_key(r):
    """이슈 하나(곳)의 키. 재처리 실행에서 S5 가 요청의 이슈를 다시 만들어도 같은 키가 된다(번호는 달라진다)"""
    return json.dumps([r["source"], r["rule_id"], r["path"] or "", int(r["line"] or 0)], ensure_ascii=False)


def _retry_classify(r):
    """실패한 이슈의 구분(F1~F5). 다시 해도 결과가 같은 것(사람이 판단할 것, 설정으로 끈 것, 정보가 없는 것)은 None"""
    note = r["note"] or ""
    if r["status"] == "pending":
        return "F1"
    if r["status"] != "manual" or r["source"] not in ("rule", "request"):
        return None
    if any(m in note for m in RETRY_EXCLUDE):
        return None
    if any(m in note for m, _o in RETRY_F6_MARK):          # (0.14.2) 설정 때문에 막힘: 설정을 바꾸거나 코멘트로 다른 방법을 적어 다시 묻는다
        return "F6"
    if not r["llm"]:
        if r["source"] == "request" and (r["title"] or "") in RETRY_F5_TITLES:
            return "F5"
        return None                                            # 규칙만으로 판단하고 sLLM 에 보내지 않는 것(커서 위치를 모름 등)
    if any(m in note for m in RETRY_F4_MARK):
        return "F4"
    if any(m in note for m in RETRY_F3_MARK):
        return "F3"
    return "F2"


def _retry_topic_key(r, cat):
    if cat == "F5":
        m = re.match(r"(ASK-\d+)", r["rule_id"] or "")
        return ["ask", m.group(1) if m else (r["rule_id"] or "")]
    if r["source"] == "request":
        return ["req", r["rule_id"] or ""]
    return ["rule", r["rule_id"] or "", r["path"] or ""]


def _retry_topics(ctx):
    """지금 상태의 실패를 주제로 묶는다. 사람이 '확인함'으로 둔 주제는 뺀다. 돌려주는 값: [주제]"""
    st = ctx.store
    confirmed = set(st.get_meta("retry_confirmed", []) or [])
    carry = st.get_meta("retry_carry", {}) or {}
    carry_diff = st.get_meta("retry_carry_diff", {}) or {}
    asks = {a["id"]: a.get("text") or "" for a in ctx.request.get("asks_raw") or []}
    instr = {}
    for rec in st.get_meta("ask_plan", []) or []:
        for it in rec.get("intents") or []:
            instr[it.get("id")] = it.get("instruction") or ""
    groups = OrderedDict()
    absent_list = []
    held = set()
    for e in st.q("SELECT issue_ids FROM edits WHERE status='held'"):      # 대기 묶음 때문에 이번 결과에서 뺀 수정: 그 곳도 '보내지 못함'이다
        held |= {int(x) for x in str(e["issue_ids"] or "").split(",") if x.strip().isdigit()}
    rows = st.q("SELECT id, source, rule_id, path, line, llm, title, status, note FROM issues "
                "WHERE (status IN ('manual','pending') OR (status='fixed' AND source IN ('rule','request'))) AND tier!='T0' ORDER BY source, rule_id, path, line")
    tried = {k for t in st.get_meta("retry_selected", []) or [] for k in t.get("sites") or []} if getattr(ctx, "retry", None) else set()
    if tried:                                                  # 재처리에서 다시 했는데 sLLM 이 고치지 않은 곳(skipped)도 다시 오른다(F2)
        rows = list(rows) + [r for r in st.q("SELECT id, source, rule_id, path, line, llm, title, status, note FROM issues "
                                             "WHERE status='skipped' AND source IN ('rule','request')") if _retry_site_key(r) in tried]
    for r in rows:
        if r["status"] == "fixed" and r["id"] not in held:
            continue
        cat = "F1" if r["status"] == "fixed" else "F2" if r["status"] == "skipped" else _retry_classify(r)
        LOGR.trace("C40", "이슈=%d %s:%d 규칙=%s 상태=%s llm=%s 구분=%s 사유=%s" % (
            r["id"], r["path"] or "-", r["line"] or 0, r["rule_id"], r["status"], r["llm"], cat or "오르지않음", _tv(r["note"] or "", 240)))
        if not cat:
            continue
        key = json.dumps(_retry_topic_key(r, cat), ensure_ascii=False)
        if key in confirmed:
            continue
        g = groups.setdefault(key, {"key": key, "cats": [], "sites": []})
        if cat not in g["cats"]:
            g["cats"].append(cat)
        g["sites"].append({"key": _retry_site_key(r), "path": r["path"] or "", "line": int(r["line"] or 0), "cat": cat,
                           "status": r["status"], "note": (r["note"] or "")[:400]})
    out = []
    order = list(RETRY_CATS)
    for g in sorted(groups.values(), key=lambda g: (min(order.index(c) for c in g["cats"]), g["key"])):
        k = json.loads(g["key"])
        if k[0] == "ask":
            title, ask_text = "요청 %s" % k[1], asks.get(k[1], "")
        elif k[0] == "req":
            base_id = re.sub(r"-buf$", "", k[1])
            title, ask_text = "요청 %s: %s" % (k[1], instr.get(base_id) or instr.get(k[1]) or ""), ""
        else:
            rule = (getattr(ctx, "rule_by_id", None) or {}).get(k[1]) or {}
            title, ask_text = "규칙 %s: %s (%s)" % (k[1], rule.get("title") or "", k[2]), ""
        g["cats"].sort(key=order.index)
        if k[0] == "ask":                                      # (0.14.2) 48: 요청문의 이름이 패키지에 아예 없는가 / 53: 재처리로 할 수 없는가
            hint, absent = _retry_name_hint(ctx, g, ask_text)
            LOGR.trace("C43", "주제키=%s 대상없음=%s 참고=%s" % (g["key"], ",".join(absent) or "-", _tv(hint or "-", 300)))
            if absent:
                absent_list.append({"key": g["key"], "title": title.rstrip(": "), "ask_text": ask_text, "names": absent})
                continue
            if hint:
                g["hint"] = hint
            if any("재처리에서는 구조 분석" in (x["note"] or "") for x in g["sites"]):
                g["norerun"] = True
        g.update(id="T-%03d" % (len(out) + 1), title=title.rstrip(": "), ask_text=ask_text, comment=carry.get(g["key"], ""),
                 diff=bool(carry_diff.get(g["key"])))
        out.append(g)
    ctx._retry_absent = absent_list
    return out


def _retry_ident_index(ctx):
    """(0.14.2) 패키지 파일의 이름(낱말) -> 처음 나온 곳 '경로:줄'. 한 번 만든다"""
    idx = getattr(ctx, "_ident_idx", None)
    if idx is None:
        idx = ctx._ident_idx = {}
        for r in ctx.store.q("SELECT path FROM files ORDER BY path"):
            fp = ctx.p("snapshot", *r["path"].split("/"))
            if not os.path.isfile(fp):
                fp = os.path.join(ctx.package, *r["path"].split("/"))
            try:
                text = read_bytes(fp).decode("latin-1")
            except OSError:
                continue
            for m in re.finditer(r"[A-Za-z_][A-Za-z0-9_]{2,}", text):
                if m.group(0) not in idx:
                    idx[m.group(0)] = "%s:%d" % (r["path"], text.count("\n", 0, m.start()) + 1)
    return idx


_NAME_GONE = re.compile(r"모델이 낸 이름\(([^)]*)\)이 코드에 없음")


def _retry_name_hint(ctx, g, ask_text):
    """(0.14.2) F5 '모델이 낸 이름이 코드에 없음'. 이름이 요청문에 그대로 있고 패키지의 어느 파일에도 그 낱말이 없으면 대상 없음.
    돌려주는 값: (F5 에 붙일 참고 글, 대상 없음이면 그 이름 목록)"""
    names = []
    for x in g["sites"]:
        m = _NAME_GONE.search(x["note"] or "")
        if not m:
            return "", []                                      # 다른 사유가 섞이면 따로 다루지 않는다
        names += [n.strip() for n in m.group(1).split(",") if n.strip()]
    names = list(OrderedDict.fromkeys(names))
    if not names or not all(re.fullmatch(r"[A-Za-z_]\w*", n) and re.search(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(n), ask_text or "")
                            for n in names):
        return "", []
    idx = _retry_ident_index(ctx)
    parts = []
    for n in names:
        if n in idx:                                           # 글자는 있다: 대상으로 찾지 못한 것(제외한 파일, 주석, 매크로로 만든 이름 등)
            parts.append("'%s' 는 %s 에 있으나 대상으로 찾지 못함(제외한 파일, 주석, 매크로로 만든 이름 등)" % (n, idx[n]))
            continue
        low = {}
        for k in idx:
            low.setdefault(k.lower(), k)
        near = difflib.get_close_matches(n.lower(), list(low), n=3, cutoff=0.8)   # 오타·대소문자: 비슷한 이름
        if near:
            parts.append("'%s' 는 없고 비슷한 이름 %s 가 있음" % (n, ", ".join("%s(%s)" % (low[x], idx[low[x]]) for x in near)))
    if not parts:
        return "", names                                       # 비슷한 이름도 없다: 이 패키지에 대상 없음
    return "; ".join(parts), []


def _retry_list_text(ctx, topics):
    """out/retry_list.md 의 글. 도구는 '### T-번호' 줄, '- 다시:' 줄, '- 코멘트:' 줄(과 그 아래 이어지는 줄)만 읽는다"""
    L = ["# 재처리 목록", "",
         "- 실행: `%s`" % ctx.run_dir,
         "- 쓰는 법: 다시 할 주제의 `- 다시:` 뒤에 `예` 를 적는다. 사람이 확인을 마쳐 다음 목록에서 뺄 주제는 `확인함`. 비워 두면 하지 않는다.",
         "- 코멘트는 자연어로 %d자까지 적는다. 그 주제의 실패한 곳을 다시 물을 때 sLLM 에 그대로 전한다(지난번 실패 사유도 함께 간다)." % RETRY_COMMENT_MAX,
         "- F5(요청을 이해하지 못함)는 코멘트가 곧 바꾼 요청문이다. 코멘트가 없으면 다시 하지 않는다.",
         "- 다시 물을 때 코드 조각은 이 실행에서 고친 뒤의 모습이다(이미 고친 줄은 그대로 두고 실패한 곳만 고치게 한다). "
         "다시 물은 답이 실패하면 이 실행의 결과가 그대로 남는다.",
         "- `- diff 함께:` 를 `예` 로 하면 그 조각에서 이미 바꾼 줄(전→후)도 참고로 함께 보낸다. `아니오`(기본)는 고친 뒤의 코드만 보낸다. F5 에는 쓰지 않는다.",
         "- 그다음: `vupdate run --retry \"%s\"`. 결과는 새 실행 폴더에 나온다. 다음 재처리는 그 새 폴더로 한다(밀어내기). "
         "끝난 실행은 snapshot, work 를 지우므로, 재처리는 원본 패키지에서 스냅샷을 다시 만든다. 원본이 이 실행 뒤에 바뀌었으면 재처리할 수 없다." % ctx.run_dir,
         "- 구분: " + ", ".join("%s %s" % kv for kv in RETRY_CATS.items()), ""]
    if not topics:
        L += ["다시 처리할 실패가 없다.", ""]
    for t in topics:
        L += ["### %s  [%s]  %s" % (t["id"], ", ".join("%s %s" % (c, RETRY_CATS[c]) for c in t["cats"]), t["title"])]
        if t.get("hint"):
            L.append("- 참고: %s" % t["hint"])
        if t.get("ask_text"):
            L.append("- 원래 요청: %s" % " ".join(t["ask_text"].split()))
        where = ["%s:%d" % (x["path"], x["line"]) if x["path"] else "(파일 없음)" for x in t["sites"]]
        L.append("- 실패한 곳(%d): %s" % (len(where), ", ".join(where[:12]) + (" …" if len(where) > 12 else "")))
        seen = []
        for x in t["sites"]:
            n = " ".join((x["note"] or "").split())[:220]
            if n and n not in seen:
                seen.append(n)
        for n in seen[:3]:
            L.append("- 사유: %s" % n)
        if t.get("norerun"):                                   # (0.14.2) 53: 재처리로 할 수 없다. 칸을 두지 않는다
            L += ["- 재처리 불가: 이 요청은 구조 분석(전문 버퍼·병렬 배열)이 필요해 재처리로 할 수 없다. 요청문을 고쳐 새로 실행한다", ""]
            continue
        if "F6" in t["cats"]:                                  # (0.14.2) 50: 설정 때문에 막힘
            opts = [o for mk, o in RETRY_F6_MARK if any(mk in (x["note"] or "") for x in t["sites"])]
            how = " / ".join("--impact propagate" if o == "impact" else "--force-fix true" for o in OrderedDict.fromkeys(opts))
            L.append("- 안내: 설정 때문에 막혔다. '- 다시: 예' 로 두고 재처리할 때 %s 를 주면 이 주제의 곳만 그 설정으로 다시 묻는다"
                     "(기준 실행의 결과는 그대로). 설정을 그대로 두고 코멘트로 다른 방법을 적어도 된다" % how)
        L += ["- 다시: "] + ([] if "F5" in t["cats"] else ["- diff 함께: %s" % ("예" if t.get("diff") else "아니오")]) \
            + ["- 코멘트: %s" % (t.get("comment") or ""), ""]
    ab = getattr(ctx, "_retry_absent", None) or []
    if ab:                                                     # (0.14.2) 48: 참고만. '### T-' 가 아니라 도구가 읽지 않는다
        L += ["## 참고: 이 패키지에 대상이 없는 요청(재처리하지 않는다)", ""]
        for a in ab:
            L.append("- %s: 요청문에 적힌 %s 가 이 패키지의 어느 파일에도 없다. 원래 요청: %s"
                     % (a["title"], ", ".join(a["names"]), " ".join((a["ask_text"] or "").split())[:200]))
        L.append("")
    return "\n".join(L) + "\n"


def _retry_parse(path, topics):
    """고친 목록을 읽는다. 돌려주는 값: {주제 번호: (yes|no|confirm, 코멘트, diff 함께)}. 틀린 줄은 줄 번호와 까닭을 알리고 멈춘다"""
    if not os.path.isfile(path):
        raise UserInputError("재처리 목록이 없습니다: %s" % path)
    ids = {t["id"] for t in topics}
    vals = {"예": "yes", "네": "yes", "y": "yes", "yes": "yes", "o": "yes",
            "": "no", "아니오": "no", "아니요": "no", "n": "no", "no": "no", "x": "no", "확인함": "confirm", "확인": "confirm"}
    marks, cur, field = {}, None, None
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        lines = f.read().splitlines()
    for no, raw in enumerate(lines, 1):
        line = raw.rstrip()
        m = re.match(r"^###\s+(T-\d+)\b", line)
        if m:
            cur, field = m.group(1), None
            if cur not in ids:
                raise UserInputError("재처리 목록 %d줄: 기준 실행에 없는 주제 번호입니다: %s" % (no, cur))
            marks[cur] = ["no", "", False]
            continue
        if line.startswith("#"):
            cur, field = None, None
            continue
        if cur is None:
            continue
        m = re.match(r"^-\s*다시\s*:(.*)$", line)
        if m:
            v = m.group(1).strip().lower()
            if v not in vals:
                raise UserInputError("재처리 목록 %d줄: '- 다시:' 뒤에는 예, 아니오, 확인함 가운데 하나를 적습니다: %s" % (no, m.group(1).strip()))
            marks[cur][0], field = vals[v], None
            continue
        m = re.match(r"^-\s*(?:diff\s*함께|diff_trans_yn)\s*:(.*)$", line, re.I)     # (0.14.1) 이미 바꾼 줄(전→후)을 함께 보낼지
        if m:
            v = m.group(1).strip().lower()
            if v not in RETRY_DIFF_VALS:
                raise UserInputError("재처리 목록 %d줄: '- diff 함께:' 뒤에는 예 나 아니오 를 적습니다: %s" % (no, m.group(1).strip()))
            marks[cur][2], field = RETRY_DIFF_VALS[v], None
            continue
        m = re.match(r"^-\s*코멘트\s*:(.*)$", line)
        if m:
            marks[cur][1], field = m.group(1).strip(), "comment"
            continue
        if line.startswith("- "):
            field = None
            continue
        if field == "comment" and line.strip():               # 코멘트가 여러 줄이면 이어 붙인다
            marks[cur][1] = (marks[cur][1] + " " + line.strip()).strip()
    for k, (_v, c, _d) in marks.items():
        if len(c) > RETRY_COMMENT_MAX:
            raise UserInputError("재처리 목록의 %s: 코멘트가 %d자입니다. %d자까지 적습니다" % (k, len(c), RETRY_COMMENT_MAX))
    return {k: (v[0], v[1], v[2]) for k, v in marks.items()}


def _retry_ro_meta(db, key, default=None):
    con = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
    try:
        row = con.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    finally:
        con.close()
    return json.loads(row[0]) if row else default


def _retry_open_base(base, list_path):
    """기준 실행이 재처리할 수 있는 실행인지 보고(끝남, 같은 판, 탐지만 한 실행이 아님), 목록을 읽는다. 새 폴더를 만들기 전에 부른다"""
    info_path, db = os.path.join(base, "run.json"), os.path.join(base, "state.db")
    if not (os.path.isfile(info_path) and os.path.isfile(db)):
        raise UserInputError("재처리할 실행 폴더가 아닙니다(run.json 이나 state.db 가 없음): %s" % base)
    info = load_json(info_path, "실행 정보")
    bv, mv = str(info.get("version") or "0").split(".")[:2], VERSION.split(".")[:2]
    if bv != mv:
        raise UserInputError("기준 실행의 판(%s)이 이 도구(%s)와 달라 재처리할 수 없습니다. 이 판으로 새로 실행하세요" % (info.get("version"), VERSION))
    if info.get("dry_run"):
        raise UserInputError("탐지만 한 실행(--dry-run)은 재처리할 수 없습니다: %s" % base)
    done = _retry_ro_meta(db, "stages_done", []) or []
    mv = os.path.join(base, RETRY_MOVED)
    if os.path.isfile(mv):                                     # (0.14.2) 51: 뒤의 재처리가 이 폴더를 밀어냈다
        nxt = read_bytes(mv).decode("utf-8", "replace").strip().splitlines()[0]
        raise UserInputError("이 실행은 뒤의 재처리로 넘어갔습니다. 가장 마지막 실행 폴더로 재처리하세요: %s (이 폴더: %s)" % (nxt, base))
    if "S9" not in done or (_retry_ro_meta(db, "failed_stage", "") or ""):
        raise UserInputError("끝나지 않은 실행은 재처리할 수 없습니다(끝난 단계: %s). 원인을 고친 뒤 새로 실행하세요: %s"
                             % (", ".join(done) or "없음", base))
    topics = _retry_ro_meta(db, "retry_topics", []) or []
    lp = os.path.abspath(list_path) if list_path else os.path.join(base, "out", "retry_list.md")
    if not os.path.isdir(os.path.join(base, "snapshot")):      # (0.14.2) 끝난 실행은 스냅샷을 지운다. 원본 패키지가 그때와 같아야 다시 만들 수 있다
        bad = _retry_orig_diff(db, info.get("package") or "")
        if bad:
            raise UserInputError("원본 패키지가 기준 실행 뒤에 바뀌어 재처리할 수 없습니다(스냅샷을 지운 실행은 원본에서 다시 만든다). "
                                 "바뀐 파일 %d개: %s%s. 새로 실행하세요" % (len(bad), ", ".join(bad[:10]), " …" if len(bad) > 10 else ""))
    marks = _retry_parse(lp, topics)
    sel, conf = [], []
    for t in topics:
        v, c, df = marks.get(t["id"], ("no", "", False))
        t = dict(t, comment=c, mark=v, diff=bool(df) and "F5" not in t["cats"])
        if v == "yes" and t.get("norerun"):
            LOGR.warn("%s: 구조 분석이 필요한 요청이라 재처리로 할 수 없어 다시 하지 않습니다. 요청문을 고쳐 새로 실행하세요" % t["id"])
            v = "no"
        if v == "yes" and "F5" in t["cats"] and not c:
            LOGR.warn("%s(F5 요청을 이해하지 못함): 코멘트(바꾼 요청문)가 없어 다시 하지 않습니다. 같은 요청문은 같은 결과가 납니다" % t["id"])
            v = "no"
        (sel if v == "yes" else conf if v == "confirm" else []).append(t)
    if not sel and not conf:
        raise UserInputError("재처리 목록에서 '- 다시: 예' 나 '확인함' 으로 고른 주제가 없습니다: %s" % lp)
    LOGR.info("재처리 기준: %s (주제 %d개 가운데 다시 %d개, 확인함 %d개). 목록: %s" % (base, len(topics), len(sel), len(conf), lp))
    return {"base": base, "info": info, "topics": topics, "marks": marks, "sel": sel, "conf": conf, "list": lp}


def _retry_warn_ignored(args):
    for attr, flag in RETRY_IGNORED_ARGS:
        v = getattr(args, attr, None)
        if v:
            LOGR.warn("재처리에서는 %s 를 쓰지 않습니다. 기준 실행의 값을 씁니다" % flag)


def _retry_new_dir(base):
    """기준 폴더 옆에 새 폴더(이름_r1, _r2 …)를 만든다. 이미 있으면 다음 번호. 재처리의 재처리도 같은 이름 줄기를 잇는다"""
    parent, stem = os.path.dirname(base), re.sub(r"_r\d+$", "", os.path.basename(base))
    for n in range(1, 1000):
        d = os.path.join(parent, "%s_r%d" % (stem, n))
        try:
            os.mkdir(d)
            return d
        except FileExistsError:
            continue
    raise RuntimeError("재처리 폴더를 만들지 못함: %s" % base)


def _retry_push(ctx):
    """(0.14.2) 51: 재처리가 끝나면 기준 폴더의 스냅샷을 지운다. 결과(out, state.db, 로그)는 남긴다(사람이 비교한다).
    기준 폴더에는 다음 폴더를 적은 표시 파일을 둔다. 다음 재처리는 이 새 폴더로 한다. 디스크 정리는 사람이 한다"""
    base = ctx.store.get_meta("retry_base", "") or ""
    snap = os.path.join(base, "snapshot")
    if not base or os.path.normcase(os.path.abspath(base)) == os.path.normcase(os.path.abspath(ctx.run_dir)):
        return
    if not os.path.isfile(os.path.join(base, "run.json")):
        return                                                 # 실행 폴더가 아닌 곳은 건드리지 않는다
    try:
        write_text(os.path.join(base, RETRY_MOVED), ctx.run_dir + "\n이 실행은 위 재처리로 넘어갔다. 다음 재처리는 위 폴더로 한다.\n")
        if os.path.isdir(snap):                                # keep_work 로 남겨 둔 스냅샷
            shutil.rmtree(snap)
        LOGM.info("재처리: 기준 폴더를 밀어냈습니다. 다음 재처리는 이 폴더로 합니다: %s" % ctx.run_dir)
        LOGM.trace("C44", "밀어내기 기준=%s 다음=%s" % (base, ctx.run_dir))
    except OSError as ex:
        LOGM.warn("재처리: 기준 폴더의 스냅샷을 지우지 못했습니다(%s). 직접 지워도 됩니다: %s" % (ex, snap))


def _retry_orig_files(db):
    """(0.14.2) 기준 실행이 스냅샷에 복사한 파일(해시를 적어 둔 것): [(경로, 해시)]"""
    con = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
    try:
        return [(r[0], r[1]) for r in con.execute("SELECT path, sha256 FROM files WHERE sha256 IS NOT NULL AND sha256!=''")]
    finally:
        con.close()


def _retry_orig_diff(db, package):
    """(0.14.2) 원본 패키지의 파일이 기준 실행 때와 다른 것(없어짐 포함)의 경로 목록"""
    bad = []
    for rel, h in _retry_orig_files(db):
        fp = os.path.join(package, *rel.split("/"))
        try:
            if sha256_bytes(read_bytes(fp)) != h:
                bad.append(rel)
        except OSError:
            bad.append(rel + "(없음)")
    return bad


def _retry_copy_base(base, new, package=""):
    """기준 실행의 스냅샷, 상태(state.db), 컴파일 기록을 새 폴더로 복사한다. 결과(out), 작업 폴더(work), 로그는 새로 만든다.
    (0.14.2) 기준 폴더에 스냅샷이 없으면(끝난 실행은 지운다) 원본 패키지에서 같은 파일을 다시 복사한다(해시를 확인한다)"""
    if os.path.isdir(os.path.join(base, "snapshot")):
        shutil.copytree(os.path.join(base, "snapshot"), os.path.join(new, "snapshot"))
    else:
        bad = []
        for rel, h in _retry_orig_files(os.path.join(base, "state.db")):
            data = read_bytes(os.path.join(package, *rel.split("/")))
            if sha256_bytes(data) != h:
                bad.append(rel)
            write_bytes(os.path.join(new, "snapshot", *rel.split("/")), data)
        if bad:                                                # 확인과 복사 사이에 바뀐 경우
            raise UserInputError("원본 패키지가 기준 실행 뒤에 바뀌어 재처리할 수 없습니다: %s. 새로 실행하세요" % ", ".join(bad[:10]))
    for f in ("state.db", "compile_cache.json"):
        if os.path.isfile(os.path.join(base, f)):
            shutil.copy2(os.path.join(base, f), os.path.join(new, f))


def _retry_site_why(x):
    """(0.14.1) 그 곳의 지난번 실패 사유(곳마다 따로. 보내지 못한 곳(F1)은 없다: 물음에 붙여도 쓸모가 없다)"""
    if x.get("cat") == "F1":
        return ""
    return " ".join((x.get("note") or "").split())[:300]


def _retry_prepare(ctx, ri):
    """재처리 실행의 준비: 원본이 바뀌었는지 보고, 고른 주제를 다시 열고, 코멘트(곳마다)와 막을 실패를 meta 에 적는다.
    F5 는 그 요청문을 코멘트로 바꾼다(S5 가 그 요청만 새로 분석한다. 다른 요청은 받아 둔 분석을 쓴다)."""
    st = ctx.store
    changed = []
    for r in st.q("SELECT path, sha256 FROM files WHERE sha256 IS NOT NULL AND sha256!=''"):   # 해시를 적어 둔 파일(백업으로 뺀 것은 없음)
        fp = os.path.join(ctx.package, *r["path"].split("/"))
        try:
            h = sha256_bytes(read_bytes(fp))
        except OSError:
            h = ""
        if h != (r["sha256"] or ""):
            changed.append(r["path"])
    st.set_meta("retry_orig_changed", changed)
    if changed:
        LOGR.warn("원본 패키지가 기준 실행 뒤에 바뀐 파일 %d개: %s. 결과는 기준 실행 때의 원본(스냅샷)으로 만든다. "
                  "결과를 원본에 덮어쓰면 그 사이에 고친 내용이 사라질 수 있다. 컴파일 결과도 다시 쓰지 않는다"
                  % (len(changed), ", ".join(changed[:10]) + (" …" if len(changed) > 10 else "")))
        if getattr(ctx, "_cc", None):
            ctx._cc["reuse"] = False
    st.x("UPDATE files SET status=CASE WHEN roundtrip=1 THEN '대상' ELSE '읽기전용' END, verify_level='' "
         "WHERE kind='source' AND status IN ('병합됨','변경됨','부분수정','수동검토','변경없음','변경없음(읽기전용)')")   # S5 가 보는 처음 상태로
    st.set_meta("retry_base", ri["base"])
    st.set_meta("retry_confirmed", sorted(set(st.get_meta("retry_confirmed", []) or []) | {t["key"] for t in ri["conf"]}))
    carry, carry_diff = {}, {}
    for t in ri["topics"]:                                     # 코멘트와 diff 함께는 다음 목록으로 옮긴다(다시 쓰지 않아도 되게)
        _v, c, df = ri["marks"].get(t["id"], ("", "", False))
        if c:
            carry[t["key"]] = c
        if df and "F5" not in t["cats"]:
            carry_diff[t["key"]] = True
    st.set_meta("retry_carry", carry)
    st.set_meta("retry_carry_diff", carry_diff)
    hints = {}
    for t in ri["sel"]:
        if "F5" in t["cats"]:
            aid = json.loads(t["key"])[1]
            for a in ctx.request.get("asks_raw") or []:
                if a["id"] == aid:
                    a.setdefault("text_before", a["text"])
                    a["text"] = t["comment"]
                    LOGR.info("%s: 요청 %s 를 바꾼 요청문으로 다시 분석합니다: %s" % (t["id"], aid, t["comment"][:120]))
            continue
        bopts = (ri.get("info") or {}).get("opts") or {}
        for x in t["sites"]:                                   # (0.14.1) 곳마다: 주제의 코멘트, 그 곳의 사유, diff 함께
            why = _retry_site_why(x)
            for mk, opt in RETRY_F6_MARK:                      # (0.14.2) 막은 설정을 이번에 바꿨으면 지난 사유(선언을 바꾸지 말 것 등)는 붙이지 않는다
                if mk in (x.get("note") or "") and ctx.opts.get(opt) not in (None, bopts.get(opt)):
                    why = "지난번에는 설정(--%s %s) 때문에 이 수정을 받지 않았다. 이번에는 --%s %s 로 묻는다" % (
                        opt.replace("_", "-"), bopts.get(opt) or "기본값", opt.replace("_", "-"), ctx.opts.get(opt))
            h = {"comment": t["comment"] or "", "why": why, "diff": bool(t.get("diff")), "topic": t["id"]}
            LOGR.trace("C41", "주제=%s 곳=%s 코멘트=%s diff함께=%s 사유=%s" % (t["id"], x["key"], _tv(h["comment"], 200), h["diff"], _tv(why, 300)))
            if h["comment"] or h["why"] or h["diff"]:
                hints[x["key"]] = h
    st.set_meta("retry_hints", hints)
    st.set_meta("retry_selected", [{"id": t["id"], "key": t["key"], "cats": t["cats"], "title": t["title"], "comment": t["comment"],
                                    "diff": bool(t.get("diff")), "sites": [x["key"] for x in t["sites"]],
                                    "phase_b": "F5" not in t["cats"]} for t in ri["sel"]])
    st.commit()
    LOGR.info("재처리 준비: 다시 할 주제 %d개(곳 %d). 나머지는 기준 실행의 결과(수정과 상태)를 그대로 쓴다"
              % (len(ri["sel"]), sum(len(t["sites"]) for t in ri["sel"])))


def _retry_s5(ctx):
    """(0.14.0) 재처리의 S5: 기준 실행의 요청 분석 결과(의도, 조건, 배열 요청)를 다시 싣는다. 고른 F5 요청은 바꾼 요청문으로 다시 분석하고
    대상을 다시 찾는다(그 요청이 전에 만든 이슈와 수정은 뺀다). 다른 요청의 결과는 그대로 둔다.
    새 분석이 전문 버퍼·병렬 배열(구조 분석)을 내면 재처리에서는 하지 않고 알린다(새로 실행한다)."""
    st, req = ctx.store, ctx.request
    state = st.get_meta("ask_state", None) or {}
    base_asks, base_feats, base_common = list(state.get("asks") or []), list(state.get("features") or []), list(state.get("common") or [])
    fixed = list(req["common_base"] if req.get("common_base") is not None else (req.get("common") or []))

    def load(asks, feats, common):
        req["asks"] = list(asks)
        own = [f for f in req.get("features") or [] if not f.get("_auto")]
        have = {f.get("id") for f in own}
        req["features"] = own + [f for f in feats if f.get("id") not in have]
        req["common"] = fixed + [c for c in common if c not in fixed]

    sel = [t for t in st.get_meta("retry_selected", []) or [] if "F5" in t["cats"]]
    if not sel:
        load(base_asks, base_feats, base_common)
        LOGR.info("재처리 S5: 요청 분석은 기준 실행의 결과를 씁니다(다시 분석할 요청 없음)")
        return
    aids = [json.loads(t["key"])[1] for t in sel]

    def mine(rid):
        return any(rid == a or str(rid or "").startswith(a + "-") for a in aids)

    ids = {r["id"] for r in st.q("SELECT id, rule_id FROM issues WHERE source='request'") if mine(r["rule_id"])}
    if ids:
        for e in st.q("SELECT id, issue_ids FROM edits WHERE origin='llm' AND status IN (?,?,?,?,?)", _LIVE + ("held",)):
            if {int(x) for x in str(e["issue_ids"] or "").split(",") if x.strip().isdigit()} & ids:
                st.x("UPDATE edits SET status='rejected', note='재처리: 요청을 바꾼 요청문으로 다시 분석함' WHERE id=?", (e["id"],))
        st.x("DELETE FROM issues WHERE id IN (%s)" % ",".join(str(i) for i in ids))
    for r in st.q("SELECT id, ref FROM edits WHERE origin='request'"):
        if mine(r["ref"]):
            st.x("DELETE FROM edits WHERE id=?", (r["id"],))
    files = [r["path"] for r in st.q("SELECT path FROM files WHERE kind='source' AND status='대상' ORDER BY path")]
    raws = list(req.get("asks_raw") or [])
    req["asks_raw"] = [a for a in raws if a["id"] in aids]
    try:
        notes, plan = _analyze_asks(ctx, files)              # req 의 asks·features·common 은 이 요청들의 것만 남는다
        new_state = st.get_meta("ask_state", {}) or {}
        contracts = list(notes)
        for ft in [f for f in req.get("features") or [] if f.get("_auto")]:
            if ft["type"] == "array_to_struct":
                contracts.append(_request_safe(ctx, ft, _array_request, ctx, ft))
            else:
                LOGR.warn("재처리 S5: 바꾼 요청 %s 의 의도 %s(%s)는 구조 분석이 필요해 재처리에서 하지 않습니다. 새로 실행하세요"
                          % (ft.get("ask") or ", ".join(aids), ft.get("id"), ft["type"]))
                _ask_unresolved(ctx, ft.get("id") or aids[0], "요청을 처리하지 못함", ft.get("text") or "",
                                "재처리에서는 구조 분석(%s)을 하지 않음. 새로 실행해야 한다" % ft["type"])
        contracts += _user_asks(ctx, files)                  # 이 요청의 의도만(req 의 asks 가 그것뿐)
    finally:
        req["asks_raw"] = raws
    asks = [a for a in base_asks if not mine(a.get("id"))] + list(req.get("asks") or [])
    feats = [f for f in base_feats if not mine(f.get("id"))] + list(new_state.get("features") or [])
    common = base_common + [c for c in new_state.get("common") or [] if c not in base_common]
    load(asks, feats, common)
    st.set_meta("ask_state", {"asks": asks, "features": feats, "common": common})
    old_plan = [r for r in st.get_meta("ask_plan", []) or [] if r.get("id") not in aids]
    old_con = [c for c in st.get_meta("contracts", []) or [] if not mine(c.get("id"))]
    plan_all = sorted(old_plan + plan, key=lambda r: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", str(r.get("id")))])
    _safe_lines(ctx, "요청문 분석 결과(ask_plan.json)", _write_ask_plan, ctx, plan_all, old_con + contracts)
    st.set_meta("contracts", old_con + contracts)
    st.commit()
    LOGR.info("재처리 S5: 요청 %s 를 바꾼 요청문으로 다시 분석했습니다(뺀 이슈 %d건, 새 의도 %d개)"
              % (", ".join(aids), len(ids), len(req.get("asks") or []) - len([a for a in base_asks if not mine(a.get("id"))])))


def _retry_s6_setup(ctx, phase_b=False):
    """S6 의 처음: 재처리 차례 B 면 지금 이슈 번호로 코멘트(곳마다)를 맞춘다(재처리의 S5 가 F5 요청의 이슈를 다시 만들어 번호가 바뀔 수 있다)"""
    ctx._retry_hint_of, ctx._retry_phase_b = {}, bool(phase_b)
    if not (phase_b and getattr(ctx, "retry", None)):
        return
    hints = ctx.store.get_meta("retry_hints", {}) or {}
    for r in ctx.store.q("SELECT id, source, rule_id, path, line FROM issues"):
        k = _retry_site_key(r)
        if k in hints:
            ctx._retry_hint_of[r["id"]] = hints[k]


def _retry_phase_b(ctx):
    """(0.14.0, 0.14.1) 재처리의 sLLM 단계를 준비한다. 기준 실행의 결과(수정과 상태)는 그대로 두고, 고른 주제의 곳만 다시 연다.
      - 기준 실행의 수정은 빼지 않는다. 조각을 그 수정을 반영한 본문으로 만들어(plan_tasks) 실패한 곳만 고치게 한다.
        그래서 다시 물은 답이 실패하거나 고치지 않아도 기준 결과가 그대로 남는다.
      - 대기로 빼 두었던 수정(held)은 되살린다(그 곳은 다시 묻지 않는다). 아직 대기인 곳이 있으면 병합 단계가 다시 뺀다.
      - 고른 곳이 기준 실행의 살아 있는 수정 범위 안에 있으면(드묾) 고친 코드 위에서 물을 수 없다. 그 수정만 빼고 다시 묻는다.
        그 수정을 함께 쓰던 다른 규칙·요청의 곳도 다시 연다. 전파의 곳(impact)은 전파가 다시 만든다.
      - F5 로 다시 분석한 요청의 곳은 재처리의 S5 가 열린 이슈로 만들어 두었다.
    돌려주는 값: 보낼 열린 이슈가 있는가"""
    st = ctx.store
    keys = {k for t in st.get_meta("retry_selected", []) or [] if t.get("phase_b") for k in t["sites"]}
    n_unhold = st.x("UPDATE edits SET status='accepted' WHERE status='held'").rowcount
    rows = [r for r in st.q("SELECT id, source, rule_id, path, line, start, status FROM issues WHERE status IN ('manual','skipped','open','pending')")
            if _retry_site_key(r) in keys]
    ids = {r["id"] for r in rows}
    for r in rows:
        LOGR.trace("C42", "다시엶 이슈=%d %s:%d 규칙=%s 전상태=%s" % (r["id"], r["path"] or "-", r["line"] or 0, r["rule_id"], r["status"]))
    more, n_rej = set(), 0                                     # (0.14.2) 기준 실행의 수정은 빼지 않는다. 고친 줄 안의 곳은 그 고친 줄 위에서 묻는다(plan_tasks)
    ctx._retry_repl = {}
    if more:
        q = ",".join(str(i) for i in more)
        st.x("UPDATE issues SET status='skipped', note='재처리: 전파를 다시 함' WHERE source='impact' AND id IN (%s)" % q)
        st.x("UPDATE issues SET status='open', note='' WHERE source!='impact' AND status='fixed' AND id IN (%s)" % q)
    if ids:
        st.x("UPDATE issues SET status='open', note='' WHERE id IN (%s)" % ",".join(str(i) for i in ids))
    st.commit()
    n_open = st.one("SELECT COUNT(*) FROM issues WHERE tier='T3' AND llm=1 AND status='open'") or 0
    LOGR.info("재처리 sLLM 단계: 고른 주제의 곳 %d곳을 다시 엽니다. 기준 실행의 수정은 그대로 두고 그 수정을 반영한 코드로 묻습니다"
              "(되살린 대기 수정 %d건). 보낼 열린 이슈 %d건" % (len(ids), n_unhold, n_open))
    return bool(n_open)


def _view_spans(vE):
    """(0.14.1) 조각에 반영한 기준 실행의 수정들이 고친 뒤 본문에서 차지하는 범위 [(시작, 끝)]"""
    out, delta = [], 0
    for b in vE:
        vs = b["start"] + delta
        out.append((vs, vs + len(b["after"])))
        delta += len(b["after"]) - (b["end"] - b["start"])
    return out


def _view_pos_in(pos, vE):
    """(0.14.2) 규칙 수정 반영 본문의 위치 -> 고친 뒤 본문의 위치. 기준 실행이 고친 범위 안이면 그 고친 글의 같은 번째 줄로 옮긴다"""
    delta = 0
    for b in vE:
        if b["end"] <= pos:
            delta += len(b["after"]) - (b["end"] - b["start"])
            continue
        if b["start"] < pos:
            k = b["before"][:pos - b["start"]].count("\n")
            lines = b["after"].split("\n")
            return b["start"] + delta + sum(len(x) + 1 for x in lines[:min(k, len(lines) - 1)])
        break
    return pos + delta


def _task_target_spans(task):
    """(0.14.2) 작업의 [수정 대상 줄]이 고친 뒤 본문에서 차지하는 범위 [(시작, 끝)]"""
    ls1, n = task["ls1"], len(task["text1"])
    return [(ls1[line - 1], ls1[line] if line < len(ls1) else n) for line, _i in task["plan"]["members"]]


def _retry_replace(ctx, new_id, old_ids):
    """(0.14.2) 재처리 수정 new_id 가 기준 수정 old_ids 를 덮어 합쳤다. 기준 수정은 빼 두고, 새 수정이 빠지면 되살릴 수 있게 적는다"""
    st = ctx.store
    m = ctx.__dict__.setdefault("_retry_repl", {})
    for oid in old_ids:
        r = st.q("SELECT status, note, issue_ids FROM edits WHERE id=?", (oid,))
        if not r:
            continue
        iids = [int(x) for x in str(r[0]["issue_ids"] or "").split(",") if x.strip().isdigit()]
        ist = {i: s for i, s in st.q("SELECT id, status FROM issues WHERE id IN (%s)" % ",".join(str(i) for i in iids))} if iids else {}
        m.setdefault(new_id, []).append({"id": oid, "status": r[0]["status"], "note": r[0]["note"] or "", "issues": ist})
        st.x("UPDATE edits SET status='rejected', note=? WHERE id=?", ("재처리: 수정 #%d 에 합침(같은 줄을 다시 고침)" % new_id, oid))
        LOG6.trace("C45", "합침 새수정=%d 기준수정=%d 기준상태=%s 이슈=%s" % (new_id, oid, r[0]["status"], _tv(ist, 200)))
    st.set_meta("retry_replaced", {str(k): v for k, v in m.items()})


def _retry_restore(ctx, gone_ids):
    """(0.14.2) 빠진 수정이 덮었던 기준 수정을 되살린다(상태, 사유, 그 수정의 이슈 상태)"""
    m = getattr(ctx, "_retry_repl", None)
    if not m:
        return
    st = ctx.store
    for gid in gone_ids:
        for o in m.pop(gid, []):
            cur = st.one("SELECT status FROM edits WHERE id=?", (o["id"],))
            if cur != "rejected":
                continue
            st.x("UPDATE edits SET status=?, note=? WHERE id=?", (o["status"], o["note"], o["id"]))
            for iid, s0 in o["issues"].items():
                st.x("UPDATE issues SET status=? WHERE id=? AND status IN ('manual','skipped','open')", (s0, iid))
            LOG6.info("재처리: 수정 #%d 가 빠져, 그것이 덮었던 기준 실행의 수정 #%d 를 되살립니다" % (gid, o["id"]))
            LOG6.trace("C45", "되살림 기준수정=%d 상태=%s 빠진수정=%d 이슈=%s" % (o["id"], o["status"], gid, _tv(o["issues"], 200)))
    st.set_meta("retry_replaced", {str(k): v for k, v in m.items()})


def _view_unshift(pos, vE):
    """(0.14.1) 고친 뒤 본문의 위치 -> 규칙 수정 반영 본문의 위치. 기준 실행이 고친 범위 안이면 None"""
    delta = 0
    for b in vE:
        vs = b["start"] + delta
        ve = vs + len(b["after"])
        if ve <= pos:
            delta += len(b["after"]) - (b["end"] - b["start"])
            continue
        if vs < pos:
            return None
        break
    return pos - delta


def _retry_view_edits(ctx, rel, text_post):
    """(0.14.1) 재처리 차례 B 에서 조각에 반영할 기준 실행의 수정(규칙 수정 반영 본문 기준, 살아 있는 것, 겹치지 않고 글이 맞는 것)"""
    if not (getattr(ctx, "_retry_phase_b", False) and getattr(ctx, "retry", None)):
        return []
    out, last = [], 0
    for e in live_edits(ctx, rel, "post_rule"):
        if e["start"] < last or text_post[e["start"]:e["end"]] != e["before"]:
            continue
        out.append({"id": e["id"], "start": e["start"], "end": e["end"], "before": e["before"], "after": e["after"]})
        last = e["end"]
    return out


def _task_vline(task, line):
    """작업 조각 안의 줄 번호(물음의 [수정 대상 줄]과 같은 셈). 생략 구간이면 None"""
    ls1, segs = task["ls1"], task["segs"]
    tp = ls1[line - 1]
    for v0, t0, n in segs:
        if t0 <= tp <= t0 + n:
            return bisect.bisect_right(_line_starts(task["view"]), v0 + (tp - t0))
    return None


def _retry_view_diff(task, max_items=8, max_lines=6):
    """(0.14.1) 이 조각 안에서 기준 실행이 바꾼 줄(전→후). 줄 번호는 조각 안의 번호"""
    ls1 = task["ls1"]
    a = ls1[task["la"] - 1]
    b = ls1[task["lb"]] if task["lb"] < len(ls1) else len(task["text1"])
    out = []
    for (vs, ve), e in zip(_view_spans(task["view_edits"]), task["view_edits"]):
        if ve < a or vs > b:
            continue
        line = bisect.bisect_right(ls1, vs)
        vl = _task_vline(task, line) if task["la"] <= line <= task["lb"] else None
        if vl is None:
            continue
        before = [x for x in e["before"].splitlines()][:max_lines]
        after = [x for x in e["after"].splitlines()][:max_lines]
        out.append("- %d번째 줄부터\n" % vl + "\n".join(["  전: " + x for x in before] or ["  전: (없음: 새로 넣음)"]) + "\n"
                   + "\n".join(["  후: " + x for x in after] or ["  후: (없음: 지움)"]))
        if len(out) >= max_items:
            break
    return out


def _retry_note(ctx, task):
    """(0.14.0, 0.14.1) 재처리 차례 B 의 물음에 붙이는 글: 조각이 고친 뒤의 모습이라는 것, 이미 바꾼 줄(diff 함께), 코멘트, 그 곳의 실패 사유"""
    if not getattr(ctx, "_retry_phase_b", False):
        return ""
    task["retry_b"] = True                                     # 차례 B 의 수정 블록은 앞뒤의 같은 줄을 떼어 낸다(check_block)
    hm = getattr(ctx, "_retry_hint_of", None) or {}
    hs = [(i, hm[i]) for i in task.get("issue_ids") or [] if i in hm]
    out = ""
    if task.get("view_edits"):
        out += "\n[재처리: 코드 조각] 처음 실행에서 고친 뒤의 코드다(줄 번호도 그 기준). [수정 대상 줄]만 고치고, 이미 고친 줄은 그대로 둔다.\n"
        tl = _task_target_spans(task)
        on = sorted({bisect.bisect_right(task["ls1"], a) for (vs, ve) in _view_spans(task["view_edits"]) for a, b in tl
                     if (vs < b and ve > a) or (vs == ve and a <= vs <= b)})
        if on:                                                 # (0.14.2) 대상 줄이 이미 고친 줄이다(한 줄에 두 요청)
            vls = [_task_vline(task, x) for x in on]
            out += ("[수정 대상 줄] 가운데 %s 은 처음 실행에서 다른 요청이 이미 고친 줄이다. 그 고침은 그대로 지키면서 이 요청에 맞게 더 고친다.\n"
                    % ", ".join("%d번째 줄" % v for v in vls if v))
        if any(h.get("diff") for _i, h in hs):
            dl = _retry_view_diff(task)
            if dl:
                out += "\n[재처리: 처음 실행에서 이 조각에 이미 바꾼 줄] 참고만 한다. 코드 조각은 이미 이렇게 바뀐 모습이다. 다시 고치지 않는다.\n" + "\n".join(dl) + "\n"
    comments = list(OrderedDict.fromkeys(h["comment"] for _i, h in hs if h.get("comment")))
    if comments:
        out += "\n[재처리: 사람의 코멘트] %s\n" % " / ".join(comments)
    line_of = {i["id"]: line for line, i in task["plan"]["members"]}
    whys = []
    for i, h in hs:
        if not h.get("why"):
            continue
        vl = _task_vline(task, line_of[i]) if i in line_of else None
        item = "- %s%s" % (("%d번째 줄: " % vl) if vl else "", h["why"])
        if item not in whys:
            whys.append(item)
    if whys:
        out += "\n[재처리: 지난번에 이 곳이 실패한 까닭] 같은 답을 되풀이하지 말고 아래를 피해서 고친다.\n" + "\n".join(whys[:6]) + "\n"
    return out


def _retry_write(ctx):
    """S9: 실패 주제 목록(meta retry_topics, out/retry_list.md)을 쓰고, 재처리 실행이면 고른 주제의 결과를 보고서 줄로 돌려준다"""
    st = ctx.store
    if ctx.dry_run:                                            # (0.14.2) 54: 탐지만 한 실행은 재처리할 수 없다. 목록을 쓰지 않는다
        st.set_meta("retry_topics", [])
        return ["", "## 재처리", "", "- 탐지만 한 실행(--dry-run)이라 재처리 목록을 만들지 않았다"]
    topics = _retry_topics(ctx)
    st.set_meta("retry_topics", topics)
    st.set_meta("retry_absent", getattr(ctx, "_retry_absent", None) or [])
    write_text(ctx.p("out", "retry_list.md"), _retry_list_text(ctx, topics))
    LOG9.info("재처리 목록: 실패 주제 %d개(%s)" % (len(topics), ", ".join("%s %d" % (c, sum(1 for t in topics if c in t["cats"])) for c in RETRY_CATS)))
    R = ["", "## 재처리", ""]
    if not getattr(ctx, "retry", None):
        R.append("- 다시 처리할 수 있는 실패 주제: %d개. `out/retry_list.md` 에서 고르고 `run --retry` 로 다시 처리한다" % len(topics))
        return R
    sel = st.get_meta("retry_selected", []) or []
    now = {}
    for r in st.q("SELECT source, rule_id, path, line, status, note FROM issues"):
        now[_retry_site_key(r)] = (r["status"], r["note"] or "")
    left = {t["key"] for t in topics}
    R += ["- 기준 실행: `%s`" % (st.get_meta("retry_base", "") or "-"),
          "- 고른 주제 %d개, 확인함 %d개(누적)" % (len(sel), len(st.get_meta("retry_confirmed", []) or []))]
    ch = st.get_meta("retry_orig_changed", []) or []
    if ch:
        R.append("- **원본이 기준 실행 뒤에 바뀐 파일 %d개**: %s. 결과는 기준 실행 때의 원본으로 만들었다. 원본에 덮어쓰기 전에 확인한다"
                 % (len(ch), ", ".join(ch[:10])))
    rows = []
    for t in sel:
        st_now = [now.get(k) for k in t["sites"]]
        bad = [x for x in st_now if x and x[0] in ("manual", "pending")]
        n_fix = sum(1 for x in st_now if x and x[0] == "fixed")
        if "F5" in t["cats"]:
            res = "다시 분석함(새로 실패한 것은 이 목록에 다시 오른다)" if t["key"] not in left else "여전히 실패"
        elif bad:
            res = "여전히 실패(%d/%d곳): %s" % (len(bad), len(st_now), " ".join(bad[0][1].split())[:160])
        elif n_fix == len(st_now):
            res = "고침(%d곳 모두)" % n_fix
        else:
            res = "고침 %d곳, 바뀌지 않음 %d곳(sLLM 이 고칠 필요가 없다고 답함. 다음 목록에 다시 오른다)" % (n_fix, len(st_now) - n_fix)
        how = "-" if "F5" in t["cats"] else ("고친 코드 + 바꾼 줄" if t.get("diff") else "고친 코드")
        rows.append((t["id"], ", ".join(t["cats"]), t["title"][:80], (t["comment"] or "-")[:120], how, res))
    R += [""] + _table(["주제", "구분", "내용", "코멘트", "보낸 조각", "결과"], rows) if rows else ["", "- 고른 주제가 없다(확인함만 적었다)"]
    return R


# ============================================================================
# [M10 실행기]  단계 순서 실행, 재개, 오류 처리
# 목적: S0~S9 를 순서대로 부른다. 단계가 끝날 때마다 상태를 저장해 재개할 수 있게 한다.
#       단계에서 예외가 나면 로그에 [M10.실행기] 줄과 호출 경로 전체를 남기고 멈춘다.
# ============================================================================
LOGM = Log("M10.실행기")
STAGE_FUNCS = {"S0": s0_prepare, "S1": s1_inventory, "S2": s2_detect, "S3": s3_absorb, "S4": s4_apply_rules,
               "S5": s5_impact, "S6": s6_llm, "S7": s7_merge, "S8": s8_verify, "S9": s9_report}


def _finish_cleanup(ctx):
    """(0.14.2) 끝난 실행의 snapshot(원본 사본)과 work(컴파일 검사용 전체 사본)를 지운다. 결과는 out 에 있다.
    재처리는 snapshot 이 없으면 원본 패키지에서 다시 만든다(해시가 같을 때만). 단계 오류로 멈춘 실행은 여기 오지 않는다(남긴다)"""
    if (ctx.cfg.get("limits") or {}).get("keep_work") or os.environ.get("VUPDATE_KEEP_WORK"):
        LOGM.info("설정(limits.keep_work 또는 환경변수 VUPDATE_KEEP_WORK)에 따라 snapshot, work 를 남깁니다: %s" % ctx.run_dir)
        return
    gone = []
    for name in ("work", "snapshot"):
        p = ctx.p(name)
        if not os.path.isdir(p):
            continue
        try:
            shutil.rmtree(p)
            gone.append(name)
        except OSError as ex:
            LOGM.warn("끝난 실행의 %s 폴더를 지우지 못했습니다(%s). 직접 지워도 됩니다: %s" % (name, ex, p))
    if gone:
        LOGM.info("끝난 실행의 %s 폴더를 지웠습니다(결과는 out). 재처리는 원본 패키지에서 스냅샷을 다시 만듭니다" % ", ".join(gone))
        LOGM.trace("C44", "정리 지움=%s 실행=%s" % (",".join(gone), ctx.run_dir))


def _trace_counts(ctx):
    """(0.14.2) 상태 DB 의 건수(이슈·수정 상태별, 작업, sLLM 호출)"""
    st = ctx.store
    try:
        iss = ",".join("%s:%d" % (r[0], r[1]) for r in st.q("SELECT status, COUNT(*) FROM issues GROUP BY status ORDER BY status"))
        eds = ",".join("%s:%d" % (r[0], r[1]) for r in st.q("SELECT status, COUNT(*) FROM edits GROUP BY status ORDER BY status"))
        return "이슈={%s} 수정={%s} 작업=%d 호출=%d" % (iss, eds, st.one("SELECT COUNT(*) FROM tasks") or 0, getattr(ctx, "llm_calls", 0))
    except Exception as ex:
        return "건수를 세지 못함(%s)" % ex


def _trace_env(ctx, plan, skip):
    """(0.14.2) C00: 실행 환경. 실제 시험에서 '내 환경에서는 왜 다르지'를 한 번에 보려고 남긴다"""
    try:
        import locale
        safe = {}
        for k, v in (ctx.cfg or {}).items():
            safe[k] = {kk: ("***" if "key" in kk.lower() and vv else vv) for kk, vv in v.items()} if isinstance(v, dict) else v
        LOGM.trace("C00", "판=%s 파이썬=%s 실행파일=%s 플랫폼=%s 인코딩(파일시스템=%s 기본=%s 콘솔=%s) 현재폴더=%s 앱폴더=%s" % (
            VERSION, sys.version.split()[0], "exe" if getattr(sys, "frozen", False) else "py", sys.platform,
            sys.getfilesystemencoding(), locale.getpreferredencoding(False), getattr(sys.stdout, "encoding", ""), os.getcwd(), app_dir()))
        LOGM.trace("C00", "명령줄=%s" % _tv(sys.argv, 2000))
        LOGM.trace("C00", "패키지=%s 실행폴더=%s 재처리기준=%s 단계=%s 건너뜀=%s 탐지만=%s" % (
            ctx.package, ctx.run_dir, getattr(ctx, "retry", None) and ctx.store.get_meta("retry_base", ""), ",".join(plan), ",".join(sorted(skip)), ctx.dry_run))
        LOGM.trace("C00", "옵션=%s" % _tv(ctx.opts, 4000))
        LOGM.trace("C00", "설정=%s" % _tv(safe, 6000))
        LOGM.trace("C00", "환경값=%s" % _tv(getattr(ctx, "env", {}), 3000))
        req = getattr(ctx, "request", {}) or {}
        LOGM.trace("C00", "요청문=%s 요청파일 의도=%d" % (_tv([a.get("text") for a in req.get("asks_raw") or []], 3000), len(req.get("features") or [])))
    except Exception as ex:
        LOGM.warn("실행 환경을 추적 기록에 남기지 못함(%s)" % ex)


def _trace_finish(ctx, why):
    """(0.14.2) C99: 끝 요약. logs/trace_summary.md 와 logs/db/*.csv(상태 DB 의 표)를 쓴다. 실패해도 실행에는 영향이 없다"""
    try:
        LOGM.trace("C99", "%s %s 체크포인트=%s" % (why, _trace_counts(ctx), _tv(dict(sorted(_TRACE.count.items())), 1000)))
        _trace_dump_db(ctx)
        write_text(ctx.p("logs", "trace_summary.md"), _trace_summary(ctx, why))
    except Exception as ex:
        LOGM.warn("추적 요약을 쓰지 못함(%s)" % ex)


def _trace_dump_db(ctx):
    """상태 DB 의 표를 CSV 로(Windows 에서 sqlite 없이 Excel 로 열 수 있게 UTF-8 BOM). 긴 칸은 4000자에서 자른다"""
    st = ctx.store
    d = ctx.p("logs", "db")
    os.makedirs(d, exist_ok=True)
    for tbl in ("files", "issues", "edits", "tasks", "llm_calls", "verifications", "includes", "meta"):
        try:
            cur = st.con.execute("SELECT * FROM %s" % tbl)
        except Exception:
            continue
        cols = [c[0] for c in cur.description]
        with open(os.path.join(d, tbl + ".csv"), "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            for row in cur:
                w.writerow([(str(x)[:4000] if x is not None else "") for x in row])


def _trace_summary(ctx, why):
    """trace_summary.md: 실제 시험 뒤 먼저 볼 것을 한 장에"""
    st = ctx.store
    S = _TRACE.stat
    L = ["# 추적 요약 (vupdate %s)" % VERSION, "", "- 실행: `%s`" % ctx.run_dir, "- 끝: %s" % why, "- %s" % _trace_counts(ctx),
         "- 체크포인트 줄 수: %s" % ", ".join("%s %d" % kv for kv in sorted(_TRACE.count.items())), ""]
    calls = S.get("llm", [])
    if calls:
        ok = [c for c in calls if c["ok"]]
        ms = sorted(c["ms"] for c in calls)
        L += ["## sLLM 호출", "",
              "- 호출 %d번(성공 %d, 실패 %d). 걸린 시간 ms: 가운데 %d, 90%% %d, 가장 김 %d" % (
                  len(calls), len(ok), len(calls) - len(ok), ms[len(ms) // 2], ms[min(len(ms) - 1, int(len(ms) * 0.9))], ms[-1]),
              "- 끝난 이유: %s" % ", ".join("%s %d" % (k or "-", v) for k, v in collections.Counter(c.get("finish") or "" for c in ok).most_common()),
              "- 실패 종류: %s" % (", ".join("%s %d" % kv for kv in collections.Counter(c.get("kind") or "-" for c in calls if not c["ok"]).most_common()) or "없음"),
              "- 추론 블록(<think>)이 있던 답: %d" % sum(1 for c in ok if c.get("think")),
              "- 서버가 알려 준 토큰: 입력 합 %d, 출력 합 %d" % (sum(c.get("in") or 0 for c in ok), sum(c.get("out") or 0 for c in ok)), ""]
        bad = [c for c in calls if not c["ok"]][:5]
        for c in bad:
            L.append("  - 실패 예: %s" % _tv(c.get("err") or "", 200))
        L.append("")
    tv = S.get("verdict", [])
    if tv:
        L += ["## 작업 판정", "", "- %s" % ", ".join("%s %d" % kv for kv in collections.Counter(x[0] for x in tv).most_common()), ""]
        top = collections.Counter((x[0], x[1][:80]) for x in tv if x[0] != "수용").most_common(15)
        if top:
            L += ["| 판정 | 사유(앞 80자) | 건수 |", "|---|---|---|"]
            for (v, n), c in top:
                L.append("| %s | %s | %d |" % (v, n.replace("|", "/"), c))
            L.append("")
    bl = S.get("block", [])
    if bl:
        L += ["## 받지 않은 수정 블록의 사유", "", "| 사유(앞 80자) | 건수 |", "|---|---|"]
        for n, c in collections.Counter(x[:80] for x in bl).most_common(15):
            L.append("| %s | %d |" % (n.replace("|", "/"), c))
        L.append("")
    cl = S.get("cl", [])
    if cl:
        hit = sum(1 for x in cl if x["hit"])
        L += ["## 컴파일", "", "- %d번(기록 다시 씀 %d, 새로 함 %d). 새로 한 것의 시간 합 %.1f초, 가장 김 %.1f초" % (
            len(cl), hit, len(cl) - hit, sum(x["sec"] for x in cl if not x["hit"]), max([x["sec"] for x in cl if not x["hit"]] or [0])),
            "- 실행하지 못함: %d" % sum(1 for x in cl if not x["ran"]),
            "- 오류 코드 많은 순: %s" % (", ".join("%s %d" % kv for kv in collections.Counter(c for x in cl for c in x["codes"]).most_common(10)) or "없음"), ""]
    rj = S.get("reject", [])
    if rj:
        L += ["## 빠진 수정(누가, 왜)", "", "| 부른 곳 | 사유(앞 80자) | 건수 |", "|---|---|---|"]
        for (w, n), c in collections.Counter((x[0], x[1][:80]) for x in rj).most_common(15):
            L.append("| %s | %s | %d |" % (w, n.replace("|", "/"), c))
        L.append("")
    try:
        rows = st.q("SELECT path, level, result, substr(detail,1,120) d FROM verifications WHERE result NOT LIKE '통과%' ORDER BY path")
        if rows:
            L += ["## 통과하지 못한 검증", "", "| 파일 | 수준 | 결과 | 자세히 |", "|---|---|---|---|"]
            for r in rows[:30]:
                L.append("| %s | %s | %s | %s |" % (r["path"], r["level"], r["result"], (r["d"] or "").replace("|", "/").replace("\n", " ")))
            L.append("")
    except Exception:
        pass
    if _TRACE.count.get("C90"):
        L += ["## 잡힌 예외 %d건" % _TRACE.count["C90"], "", "- trace.log 에서 `[C90]` 을 찾는다(호출 경로가 있다)", ""]
    L += ["## 파일", "", "- `logs/trace.log` 체크포인트 기록, `logs/run.log` 전체 로그, `logs/llm/` 물음과 답 원문, `logs/compile/` 컴파일 출력,",
          "  `logs/db/*.csv` 상태 DB 의 표(issues, edits, tasks, llm_calls, verifications 등), `logs/review_cases.log` 확인 사례", ""]
    return "\n".join(L) + "\n"


def run_pipeline(ctx, plan):
    """S0~S9 를 차례로 돈다. 단계 하나가 끝날 때마다 meta(stages_done)에 적는다(끝난 실행인지를 --retry 가 본다).
    (0.14.0) 재처리 실행(ctx.retry)은 기준 실행의 S0~S4 결과(스냅샷, 탐지, 규칙 수정, 도구)를 그대로 쓰고 S5 부터 돈다.
    기준 실행의 수정과 상태를 그대로 두고, S5 는 고른 F5 요청만 다시 분석하고 S6 은 고른 주제의 곳만 다시 묻는다. S7~S9 는 전체를 다시 한다."""
    st = ctx.store
    names = dict(STAGES)
    skip = set(RETRY_KEEP_STAGES) if getattr(ctx, "retry", None) else set()
    if skip:
        ctx.tools = st.get_meta("tools", {})
        ctx.grade = st.get_meta("grade", "가")
        LOGM.info("재처리: 기준 실행의 %s 결과를 그대로 쓰고 %s 부터 돕니다" % ("~".join([RETRY_KEEP_STAGES[0], RETRY_KEEP_STAGES[-1]]),
                                                                  next(s for s in plan if s not in skip)))
    done = [x for x in plan if x in skip]
    st.set_meta("stages_done", done)
    st.set_meta("failed_stage", "")
    t_all = time.time()
    _trace_env(ctx, plan, skip)
    for sid in plan:
        if sid in skip:
            continue
        LOGM.info("===== %s %s 시작 =====" % (sid, names[sid]))
        LOGM.trace("C10", "단계=%s 시작 %s" % (sid, _trace_counts(ctx)))
        t0 = time.time()
        try:
            STAGE_FUNCS[sid](ctx)
        except UserInputError:
            raise
        except Exception:
            LOGM.exception("단계 %s(%s) 실패. 원인은 아래 호출 경로의 마지막 줄을 본다" % (sid, names[sid]))
            st.set_meta("failed_stage", sid)
            LOGM.trace("C10", "단계=%s 실패 초=%.1f 호출경로=%s" % (sid, time.time() - t0, _tv(traceback.format_exc().strip(), 4000)))
            _trace_finish(ctx, "단계 %s 실패" % sid)
            _cc_save(ctx)
            LOGM.error("중단했습니다. 끝나지 않은 실행은 재처리(--retry)할 수 없습니다. 원인을 고친 뒤 새로 실행합니다")
            return EXIT_FAIL
        if sid not in done:
            done.append(sid)
        st.set_meta("stages_done", done)
        st.set_meta("failed_stage", "")
        _cc_save(ctx)                                          # (0.14.0) 컴파일 결과 기록(재처리에서 다시 쓴다)
        LOGM.trace("C10", "단계=%s 끝 초=%.1f %s" % (sid, time.time() - t0, _trace_counts(ctx)))
        if sid == "S0":
            LOGM.trace("C01", "등급=%s 도구=%s" % (ctx.grade, _tv(ctx.tools or {}, 3000)))
        LOGM.info("===== %s %s 완료 (%.1f초) =====" % (sid, names[sid], time.time() - t0))
    n_manual = st.one("SELECT COUNT(*) FROM issues WHERE status IN ('manual','open') AND tier!='T0'") or 0
    n_changed = st.one("SELECT COUNT(*) FROM files WHERE status IN ('변경됨','부분수정')") or 0
    n_pending = st.one("SELECT COUNT(*) FROM issues WHERE status='pending'") or 0
    _trace_finish(ctx, "끝(%.1f초)" % (time.time() - t_all))
    if ctx.dry_run:
        _finish_cleanup(ctx)
        LOGM.info("탐지만 수행했습니다 (%.1f초): 처리 대상 이슈 %d건. 건수는 out/report.md 4절 참조"
                  % (time.time() - t_all, n_manual))
        LOGM.info("산출물: %s" % ctx.p("out"))
        return EXIT_OK
    LOGM.info("전체 완료 (%.1f초): 변경 파일 %d개, 수동 검토 %d건%s" % (time.time() - t_all, n_changed, n_manual,
                                                           (", 대기 %d건" % n_pending) if n_pending else ""))
    LOGM.info("산출물: %s" % ctx.p("out"))
    LOGM.info("로그: %s" % ctx.p("logs", "run.log"))
    LOGM.info("추적 기록: %s (요약 %s, 표 %s)" % (ctx.p("logs", "trace.log"), ctx.p("logs", "trace_summary.md"), ctx.p("logs", "db")))
    if getattr(ctx, "retry", None):                            # (0.14.2) 51: 끝난 재처리는 기준 폴더의 스냅샷을 지운다(밀어내기)
        _retry_push(ctx)
    _finish_cleanup(ctx)                                       # (0.14.2) 끝난 실행의 snapshot, work 를 지운다
    n_topics = len(st.get_meta("retry_topics", []) or [])
    if n_topics:
        LOGM.info("재처리 목록: %s (실패 주제 %d개). 다시 할 주제에 '- 다시: 예'를 적고 vupdate run --retry \"%s\""
                  % (ctx.p("out", "retry_list.md"), n_topics, ctx.run_dir))
    if _CASES.count:                                           # (0.13.0) 이번 실행에 생긴 확인 사례
        LOGM.info("실제 시험 뒤 확인할 사례: %s (%s)" % (ctx.p("logs", "review_cases.log"),
                                                    ", ".join("[%s] %d건" % (k, v) for k, v in sorted(_CASES.count.items()))))
    if n_pending:
        LOGM.warn("sLLM 에 보내지 못한 이슈 %d건이 대기로 남았습니다. 지금의 결과는 받은 응답까지만 반영한 것입니다. "
                  "retry_list.md 의 F1 에서 골라 --retry \"%s\" 로 보냅니다" % (n_pending, ctx.run_dir))
        return EXIT_PENDING
    return EXIT_REVIEW if n_manual else EXIT_OK


# ============================================================================
# [M12 부가명령]  서버 점검(llmcheck)
# 목적: 단계(S0~S9) 밖에서 쓰는 보조 명령.
#   llmcheck : 실제 sLLM(또는 중계 서버)이 이 도구가 기대하는 대로 답하는지 확인한다.
#              토큰 수를 돌려주는가, 한도 초과를 어떻게 거절하는가, 출력 형식을 지키는가, 동시에 처리하는가.
# (빌드 오류 목록을 분류하던 buildlog 명령과 --build-log 는 0.9.0 에서 뺐다. 0.8.0 에 있다)
# ============================================================================
LOGT = Log("M12.부가명령")


def read_log_text(path):
    """빌드 로그를 읽는다. msbuild 의 파일 로그는 설정에 따라 UTF-8, UTF-16, 시스템 코드 페이지(CP949)다."""
    data = read_bytes(path)
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return data.decode("utf-16", "replace")
    for enc in ("utf-8-sig", "cp949"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


























_CHECK_CODE = "\n".join(["#pragma once", "// 공용 정의", "typedef unsigned char uint8_t;", "typedef unsigned short uint16_t;",
                         "#define IDX_TEMP 0", "extern int g_data[10];"])


def _check_filler(n_tokens):
    """추정 토큰 수가 대략 n_tokens 인 채움 본문(코드 모양)."""
    line = "    value = buffer[index] + offset * scale;  // 채움 줄\n"
    return line * max(1, int(n_tokens / max(1, est_tokens(line) - 8)))


def run_llmcheck(llm, skip_over_limit=False):
    """서버 점검. 돌려주는 값: (점검 줄 목록 [(항목, 판정, 설명)], 설정 제안 목록, 호출 자체가 됐는지)
    판정: 정상 / 주의(동작은 하나 이 도구의 기능 일부가 제한됨) / 실패"""
    rows, tips = [], []
    small = dict(llm, max_output_tokens=16)

    def add(item, verdict, text):
        rows.append((item, verdict, text))
        (LOGT.info if verdict == "정상" else LOGT.warn)("%s: %s - %s" % (item, verdict, text))

    # 1) 모델 목록
    lim, ids = llm_probe(llm)
    if ids:
        add("모델 목록", "정상" if llm["model"] in ids else "주의",
            "서버 모델: %s%s" % (", ".join(ids[:5]), "" if llm["model"] in ids else ". 설정의 모델 이름(%s)이 목록에 없다" % llm["model"]))
    else:
        add("모델 목록", "주의", "서버가 모델 목록(/models)을 주지 않는다. 한도는 설정 파일의 값으로 시작한다")
    if lim:
        add("모델 목록의 토큰 한도", "정상", "서버가 알려 준 한도 %d (설정값 %d). 작은 쪽을 쓴다" % (lim, llm["max_total_tokens"]))
        if lim < llm["max_total_tokens"]:
            tips.append("llm.max_total_tokens 를 %d 로 낮춘다(서버 값)" % lim)
    # 2) 작은 요청
    sys_p, usr_p = "짧게 답한다.", "OK 라고만 답하라."
    ok, content, ms1, info = llm_chat(small, sys_p, usr_p)
    if not ok:
        add("기본 호출", "실패", "%s (종류: %s)" % (content[:300], info.get("kind") or "-"))
        return rows, tips, False
    add("기본 호출", "정상", "응답 %d ms, 내용 %r" % (ms1, content[:40]))
    if info.get("think"):
        add("추론 블록", "주의", "응답에 <think> 블록이 있다. 지우고 쓰지만 출력 토큰을 쓴다. 서버에서 추론 모드를 끄는 것을 권한다")
    e1, a1 = est_tokens(sys_p + usr_p), info.get("in")
    # 3) 중간 크기 요청: 토큰 수를 돌려주는지, 추정과 얼마나 다른지
    usr2 = "아래 코드를 읽고 OK 라고만 답하라.\n" + _check_filler(1500)
    ok2, _c2, _ms2, info2 = llm_chat(small, sys_p, usr2)
    e2, a2 = est_tokens(sys_p + usr2), info2.get("in") if ok2 else None
    if a1 and a2 and e2 > e1:
        ratio = (a2 - a1) / float(e2 - e1)
        fixed = int(round(a1 - ratio * e1))
        add("토큰 수 반환", "정상", "응답에 실제 입력 토큰 수가 온다. 추정 %d -> 실제 %d, 추정 %d -> 실제 %d" % (e1, a1, e2, a2))
        add("추정과의 차이", "정상" if 0.6 <= ratio <= 1.1 else "주의",
            "실제 = 약 %.2f x 추정 + %d토큰. 앞의 수는 토크나이저 차이, 뒤의 수는 요청마다 붙는 고정분(서버 프롬프트, 대화 틀)이다. "
            "실행 중에 자동으로 보정한다%s" % (ratio, fixed, "" if ratio <= 1.1 else ". 추정이 실제보다 작으므로 처음 몇 건은 거절될 수 있다"))
        if fixed >= 200:
            tips.append("llm.server_prompt_reserve_tokens 를 %d 로 둔다(고정분 %d토큰을 넉넉히 올림)" % ((fixed // 500 + 1) * 500, fixed))
    else:
        add("토큰 수 반환", "주의", "응답에 실제 입력 토큰 수(usage.prompt_tokens)가 없다. 추정 보정을 하지 못하고, "
            "한도 초과는 서버의 거절로만 알 수 있다")
    # 4) 출력 형식: 실제 작업 프롬프트로 수정 블록을 받아 본다
    usr4 = USER_TEMPLATE.format(
        env="- VS 제품: 2008 -> 2022", targets="- 3번째 줄 [R-T3-STDINT-TYPEDEF]: typedef unsigned char uint8_t;\n"
        "- 4번째 줄 [R-T3-STDINT-TYPEDEF]: typedef unsigned short uint16_t;",
        guidance="- [R-T3-STDINT-TYPEDEF] stdint 타입 이름의 자체 typedef: 해당 typedef 줄을 바로 위의 "
        "'#if !defined(_MSC_VER) || _MSC_VER < 1600' 줄과 바로 아래의 '#endif' 줄로 감싼다. typedef 줄 자체는 바꾸지 않는다. "
        "연속한 typedef 줄은 한 번에 감싼다.", context="", extra="", feedback="", path="Inc/Common.h", start_line=1,
        end_line=6, code=_CHECK_CODE)
    fmt_cfg = dict(llm, max_output_tokens=min(600, int(llm["max_output_tokens"])))
    ok4, c4, ms4, info4 = llm_chat(fmt_cfg, SYSTEM_PROMPT, usr4)
    if not ok4:
        add("출력 형식", "실패", "작업 프롬프트 호출 실패: %s" % c4[:200])
    else:
        blocks = _SR_RE.findall(c4)
        good = [b for b in blocks if b[0].strip() and b[0] in _CHECK_CODE and "#if" in b[1] and "#endif" in b[1]]
        if good:
            extra = "" if c4.strip().startswith("<<<<<<<") else " 다만 블록 앞에 다른 글이 있다(읽는 데는 지장 없다)"
            add("출력 형식", "정상", "수정 블록 형식을 지켰고 SEARCH 가 원문과 일치한다(%d ms).%s" % (ms4, extra))
        elif blocks:
            add("출력 형식", "주의", "수정 블록은 냈지만 SEARCH 가 원문과 다르거나 지침대로 고치지 않았다. 응답 첫 부분: %r" % c4[:160])
        elif "NO_CHANGE" in c4 or _NEED_RE.search(c4):
            add("출력 형식", "주의", "수정 블록 대신 %r 로 답했다. 고쳐야 하는 조각이었다" % c4.strip()[:60])
        else:
            add("출력 형식", "실패", "정해진 형식이 아니다. 응답 첫 부분: %r" % c4[:160])
        if info4.get("finish") == "length":
            add("출력 길이", "주의", "작은 조각인데도 응답이 출력 상한에서 잘렸다. 추론 모드가 켜져 있는지 확인한다")
        # 5) 같은 입력에 같은 응답인가(응답 재사용의 전제)
        ok5, c5, _ms5, _i5 = llm_chat(fmt_cfg, SYSTEM_PROMPT, usr4)
        if ok5:
            add("같은 입력에 같은 응답", "정상" if c5 == c4 else "주의",
                "두 번 보낸 응답이 같다" if c5 == c4 else "같은 요청의 응답이 달랐다. 다시 실행하면 결과가 달라질 수 있다(서버의 temperature 설정 확인)")
    # 6) 한도 초과: 일부러 넘겨 보내 거절 형식을 확인한다
    if skip_over_limit:
        add("한도 초과 거절", "주의", "점검을 건너뛰었다(--skip-over-limit)")
    else:
        big = "아래 코드를 읽고 OK 라고만 답하라.\n" + _check_filler(int(llm["max_total_tokens"] * 1.25))
        ok6, c6, _ms6, info6 = llm_chat(dict(llm, busy_retries=0), sys_p, big)
        e6 = est_tokens(sys_p + big)
        if not ok6 and info6.get("kind") == "over_limit":
            got = ", ".join(x for x in ("한도 %s" % info6["limit"] if info6.get("limit") else "",
                                        "실제 입력 %s토큰" % info6["asked_in"] if info6.get("asked_in") else "") if x)
            add("한도 초과 거절", "정상" if got else "주의",
                "서버가 거절했고 이 도구가 한도 초과로 알아본다. %s" % (("받은 수치: " + got) if got else
                "다만 수치(한도, 실제 토큰 수)는 읽지 못했다. 줄여서 다시 보내기는 하지만 얼마나 줄일지는 어림한다"))
            if info6.get("limit") and info6["limit"] != llm["max_total_tokens"]:
                tips.append("llm.max_total_tokens 를 %d 로 맞춘다(서버가 거절하며 알려 준 한도)" % info6["limit"])
        elif not ok6:
            add("한도 초과 거절", "주의", "서버가 거절했지만 한도 초과로 알아보지 못했다(종류 %s). 이 상태로는 줄여서 다시 보내지 않고 "
                "수동 검토로 보낸다. 아래 문구를 M06 의 classify_llm_error 에 더해야 한다: %s" % (info6.get("kind") or "-", c6[:300]))
        else:
            add("한도 초과 거절", "주의", "설정 한도(%d)의 1.25배(추정 %d토큰)를 보냈는데 서버가 받아들였다. 서버의 실제 한도가 더 크거나, "
                "앞단이 본문을 잘라 보냈을 수 있다. 잘라 보내는 구성이면 수정 결과를 믿을 수 없으므로 반드시 확인한다"
                % (llm["max_total_tokens"], e6))
    # 7) 동시 요청
    n = max(2, min(8, int(llm["max_parallel"])))
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=n) as ex:
        res = list(ex.map(lambda _k: llm_chat(small, sys_p, usr2), range(n)))
    total = int((time.time() - t0) * 1000)
    n_ok = sum(1 for r in res if r[0])
    one = max(1, _ms2 if ok2 else ms1)
    if n_ok < n:
        kinds = ", ".join(sorted({r[3].get("kind") or "-" for r in res if not r[0]}))
        add("동시 요청 %d건" % n, "주의", "%d건만 성공(실패 종류: %s). 허용 동시 수(llm.max_parallel)를 낮춘다" % (n_ok, kinds))
    else:
        par = total < 0.7 * n * one
        add("동시 요청 %d건" % n, "정상", "모두 성공. 전체 %d ms(1건은 약 %d ms). %s" % (
            total, one, "동시에 처리되는 것으로 보인다" if par else "차례로 처리되는 것으로 보인다. 동시 수를 늘려도 빨라지지 않는다"))
    return rows, tips, True


def cmd_llmcheck(args):
    cfg = load_server_config(getattr(args, "server_config", None))
    llm = cfg["llm"]
    ep = getattr(args, "llm_endpoint", None) or os.environ.get(ENV_LLM_ENDPOINT, "").strip() or llm.get("endpoint")
    if not ep:
        raise UserInputError("sLLM 주소가 없습니다. --llm-endpoint, 환경변수 %s, 서버 설정의 llm.endpoint 중 하나로 주세요."
                             % ENV_LLM_ENDPOINT)
    llm["endpoint"] = ep
    stamp = time.strftime("%Y%m%d_%H%M%S")
    out_dir = os.path.join(os.path.abspath(getattr(args, "out", None) or os.path.join(os.getcwd(), "runs")), "_llmcheck", stamp)
    _SINK.open(os.path.join(out_dir, "llmcheck.log"))
    llm["_caller"] = (getattr(args, "caller", None) or "").strip() or default_caller()
    llm["_run_id"] = "llmcheck/" + stamp
    LOGT.info("서버 점검 시작: %s (모델 %s, 설정 한도 %d, 출력 상한 %d, 허용 동시 수 %d)"
              % (ep, llm["model"], llm["max_total_tokens"], llm["max_output_tokens"], llm["max_parallel"]))
    rows, tips, alive = run_llmcheck(llm, bool(getattr(args, "skip_over_limit", False)))
    L = ["# 서버 점검 결과", "", "- 주소: `%s`" % ep, "- 모델: %s" % llm["model"],
         "- 설정: 토큰 한도 %d, 출력 상한 %d, 허용 동시 수 %d" % (llm["max_total_tokens"], llm["max_output_tokens"], llm["max_parallel"]),
         "- 시각: %s" % time.strftime("%Y-%m-%d %H:%M:%S"), "", "## 1. 점검 항목", ""]
    L += _table(["항목", "판정", "설명"], rows)
    L += ["", "## 2. 설정에 반영할 것", ""] + (["- " + t for t in tips] if tips else ["없음."])
    L += ["", "## 3. 판정의 뜻", "", "- 정상: 이 도구가 기대하는 대로 동작한다.",
          "- 주의: 실행은 되지만 일부 기능이 제한된다. 설명에 적힌 영향을 확인한다.", "- 실패: 이 상태로는 sLLM 단계를 쓸 수 없다.", ""]
    path = os.path.join(out_dir, "llm_check.md")
    write_text(path, "\n".join(L))
    print("")
    print("===== 서버 점검 결과 =====")
    for item, verdict, text in rows:
        print("[%s] %s: %s" % (verdict, item, text))
    for t in tips:
        print("제안: %s" % t)
    LOGT.info("점검 결과 파일: %s" % path)
    if not alive or any(v == "실패" for _i, v, _t in rows):
        return EXIT_FAIL
    return EXIT_REVIEW if any(v == "주의" for _i, v, _t in rows) else EXIT_OK


# ============================================================================
# [M11 명령줄]  run / preflight / status / rules / selftest (llmcheck 는 M12)
# 목적: 사용자가 부르는 진입점. 인자를 검증해 실행 문맥(ctx)을 만들고 실행기를 부른다.
# 종료 코드: 0 완료(수동 검토 없음) / 1 완료(수동 검토 있음) / 2 단계 실패 / 3 입력 오류
#            4 sLLM 에 보내지 못한 작업이 대기로 남음(호출 예산, 서버 한도). retry_list.md 에서 골라 run --retry 로 보낸다
# ============================================================================
LOGA = Log("M11.명령줄")


def _make_ctx(args, need_env=True):
    """run/preflight 공통: 실행 폴더를 만들고 ctx 를 채운다.
    값의 우선순위: 명령줄 > 환경변수 > (재처리할 때) 기준 실행의 값 > 서버 설정 파일 > 내장 기본값.
    (0.14.0) 재처리(--retry)는 기준 실행의 패키지, 환경값, 요청, 옵션을 그대로 쓴다. 바꿀 수 있는 옵션은 RETRY_OPTS_OK 뿐이다."""
    ctx = Ctx()
    LOGA.info("%s %s 시작 (Python %s, %s, %s)" % (APP, VERSION, sys.version.split()[0], sys.platform,
                                              "exe" if getattr(sys, "frozen", False) else "py"))
    retry = getattr(args, "retry", None)
    saved_opts, rinfo = None, None
    ctx.retry = None
    if retry:                                     # (0.14.0) 재처리: 기준 실행을 확인하고 목록을 읽는다(새 폴더를 만들기 전에)
        rinfo = _retry_open_base(os.path.abspath(retry), getattr(args, "retry_list", None))
        info = rinfo["info"]
        ctx.retry = rinfo
        ctx.package, ctx.env, ctx.request = info["package"], info["env"], info["request"]
        ctx.dry_run = False
        saved_opts = info.get("opts") or {}
        saved_ep = str(((info.get("config") or {}).get("llm") or {}).get("endpoint") or "")
        _retry_warn_ignored(args)
    else:
        if not args.package:
            raise UserInputError("--package 로 대상 패키지 폴더를 지정하세요.")
        ctx.package = os.path.abspath(args.package)
        if not os.path.isdir(ctx.package):
            raise UserInputError("패키지 폴더가 없습니다: %s" % ctx.package)
        if need_env:
            ctx.env = build_env(args)
            ctx.request = load_request(args)
        else:
            ctx.env = {"from_vs": 2008, "to_vs": 2022, "from_toolset": "v90", "to_toolset": "v143",
                       "cpp_standard": "c++14", "conformance": "off", "platform": "keep", "charset": "keep",
                       "policy": {"deprecated_warnings": "suppress"}}
        ctx.dry_run = bool(getattr(args, "dry_run", False))
    ctx.opts = collect_opts(args, saved_opts)
    if saved_opts is not None:                    # (0.14.0) 재처리: 바꿀 수 없는 옵션은 기준 실행의 값으로 되돌린다
        for k, v in saved_opts.items():
            if k in ctx.opts and k not in RETRY_OPTS_OK and ctx.opts[k] != v:
                LOGA.warn("재처리에서는 %s 를 바꿀 수 없습니다. 기준 실행의 값(%s)을 씁니다" % (k, v))
                ctx.opts[k] = v
            elif k in ("impact", "force_fix") and ctx.opts.get(k) is not None and ctx.opts.get(k) != v:
                LOGA.info("재처리: --%s 를 %s 로 바꿉니다(기준 실행 %s). 다시 묻는 곳에만 쓰고, 기준 실행의 결과는 그대로 둡니다"
                          % (k.replace("_", "-"), ctx.opts.get(k), v))
    ctx.env["compat"] = ctx.opts["compat_llm"]
    ctx.pkg_name = os.path.basename(ctx.package.rstrip("\\/")) or "package"
    if rinfo:
        ctx.run_dir = _retry_new_dir(rinfo["base"])            # 기준 폴더 옆에 _r1, _r2 …
    else:
        base = os.path.abspath(getattr(args, "out", None) or os.path.join(os.getcwd(), "runs"))
        ctx.run_dir = _new_run_dir(os.path.join(base, ctx.pkg_name), time.strftime("%Y%m%d_%H%M%S"))
    os.makedirs(ctx.run_dir, exist_ok=True)
    if rinfo:
        _retry_copy_base(rinfo["base"], ctx.run_dir, ctx.package)   # 스냅샷(없으면 원본에서 다시), state.db, 컴파일 기록
    _SINK.open(ctx.p("logs", "run.log"))
    _CASES.open(ctx.p("logs", "review_cases.log"))           # (0.13.0) 실제 시험 뒤 확인할 사례
    _TRACE.open(ctx.p("logs", "trace.log"))                    # (0.14.2) 체크포인트 기록
    LOGA.info("실행 폴더: %s" % ctx.run_dir)
    LOGA.info("호출자: %s" % ctx.opts["caller"])

    # --- 서버 설정 + 실행 옵션 ---
    ctx.cfg = load_server_config(getattr(args, "server_config", None))
    if rinfo and isinstance(info.get("config"), dict):    # (0.14.0) 재처리: 기준 실행의 설정을 쓴다(모델, 토큰 한도, 한도들). 물음이 같아야 받아 둔 답을 다시 쓴다
        key, ep0 = ctx.cfg["llm"].get("api_key", ""), ctx.cfg["llm"].get("endpoint", "")
        base_cfg = json.loads(json.dumps(info["config"]))
        for k, v in base_cfg.items():
            if isinstance(v, dict) and isinstance(ctx.cfg.get(k), dict):
                ctx.cfg[k].update(v)
            else:
                ctx.cfg[k] = v
        ctx.cfg["llm"]["api_key"], ctx.cfg["llm"]["endpoint"] = key, ep0     # 비밀값과 주소는 지금의 값(주소는 아래에서 명령줄·환경변수·기준 실행 순)
    llm, lim = ctx.cfg["llm"], ctx.cfg["limits"]
    ep_arg = getattr(args, "llm_endpoint", None)
    ep_env = os.environ.get(ENV_LLM_ENDPOINT, "").strip()
    ep = ep_arg or ep_env or (saved_ep if rinfo else "")
    if ep:
        llm["endpoint"] = ep
        LOGA.info("sLLM 주소: %s (%s)" % (ep, "--llm-endpoint" if ep_arg else ("환경변수 " + ENV_LLM_ENDPOINT) if ep_env else "처음 실행의 값"))
    allowed, want = max(1, int(llm["max_parallel"])), ctx.opts["max_parallel"]
    if want > allowed:
        LOGA.warn("--max-parallel %d 은(는) 서버 설정의 허용 동시 수 %d 을(를) 넘어 %d(으)로 낮춥니다. "
                  "올리려면 서버 설정의 llm.max_parallel 을 바꿉니다" % (want, allowed, allowed))
    llm["max_parallel"] = min(want, allowed) if want else allowed
    if ctx.opts["no_compile"]:
        ctx.cfg["compile"]["mode"] = "off"
    if ctx.opts["compile_parallel"] >= 0:
        lim["compile_parallel"] = ctx.opts["compile_parallel"]
    ctx.opts["vs_path"] = getattr(args, "vs_path", None) or os.environ.get(ENV_VS_PATH, "").strip()
    ctx.opts["sdk_path"] = getattr(args, "sdk_path", None) or os.environ.get(ENV_SDK_PATH, "").strip()
    if not ctx.opts["sdk_path"] and os.environ.get(ENV_SDK_PATH_TYPO, "").strip():
        ctx.opts["sdk_path"] = os.environ[ENV_SDK_PATH_TYPO].strip()
        LOGC.warn("환경변수 %s 의 값을 SDK 경로로 씁니다. 이름이 %s 의 오타로 보입니다. 바른 이름으로 고치세요" % (ENV_SDK_PATH_TYPO, ENV_SDK_PATH))
    ctx.exceptions = load_exceptions(ctx.opts.get("exceptions"))
    set_brace_macros(ctx.exceptions["brace_macros"])
    if ctx.opts["only"] or ctx.opts["exclude"]:
        LOGA.info("처리 범위: only=%s exclude=%s" % (ctx.opts["only"] or "(전체)", ctx.opts["exclude"] or "(없음)"))

    # --- 규칙: 이 환경값에서 켜지는 것만 고른다 ---
    all_rules = load_rules(getattr(args, "rules", None))
    ctx.rule_by_id = {r["id"]: r for r in all_rules}
    ctx.rules, ctx.rules_off = [], []
    off_ids = {x.upper() for x in list(ctx.opts.get("disable_rules") or []) + ctx.exceptions["rules_off"]}
    for r in all_rules:
        on, why = rule_state(r, ctx.env)
        if on and r["id"].upper() in off_ids:
            on, why = False, "실행 옵션(--disable-rule)이나 예외 파일에서 끔"
        if on:
            ctx.rules.append(r)
        else:
            ctx.rules_off.append((r["id"], r["title"], why))
    LOGA.info("규칙 %d개 중 이 환경값에서 켜진 것 %d개" % (len(all_rules), len(ctx.rules)))
    for rid, _title, why in ctx.rules_off:
        LOGA.debug("꺼진 규칙 %s: %s" % (rid, why))
    ctx.store = Store(ctx.p("state.db"))
    _cc_load(ctx)                                 # (0.14.0) 같은 입력의 컴파일 결과 기록
    if rinfo:
        _retry_prepare(ctx, rinfo)                # 고른 주제를 다시 열고, 코멘트와 막을 실패를 meta 에 적는다. F5 는 요청문을 바꾼다
    safe_cfg = json.loads(json.dumps(ctx.cfg))
    safe_cfg["llm"]["api_key"] = "***" if safe_cfg["llm"].get("api_key") else ""
    write_text(ctx.p("run.json"), json.dumps({
        "app": APP, "version": VERSION, "package": ctx.package, "env": ctx.env, "request": ctx.request,
        "dry_run": ctx.dry_run, "opts": ctx.opts, "config": safe_cfg,
        "retry_base": rinfo["base"] if rinfo else "", "retry_list": rinfo["list"] if rinfo else "",
        "started": time.strftime("%Y-%m-%d %H:%M:%S"), "argv": sys.argv[1:]}, ensure_ascii=False, indent=2))
    llm["_caller"] = ctx.opts["caller"]           # 요청 머리말에 실어 보낸다(서버 기록용). 밑줄로 시작하는 값은 실행 중에만 쓴다
    llm["_run_id"] = "%s/%s" % (ctx.pkg_name, os.path.basename(ctx.run_dir))
    return ctx


def cmd_run(args):
    ctx = _make_ctx(args)
    order = [s for s, _n in STAGES]
    if ctx.dry_run:
        plan = ["S0", "S1", "S2", "S9"]
        LOGA.info("탐지만 수행합니다(--dry-run)")
    else:
        plan = order
    try:
        return run_pipeline(ctx, plan)
    finally:
        ctx.store.close()


def cmd_preflight(args):
    ctx = _make_ctx(args, need_env=False)
    try:
        code = run_pipeline(ctx, ["S0", "S1"])
        if code == EXIT_FAIL:
            return code
        path = ctx.p("out", "preflight.md")
        with open(path, "r", encoding="utf-8") as f:
            print("\n" + f.read())
        LOGA.info("환경 점검 결과 파일: %s" % path)
        return EXIT_OK
    finally:
        ctx.store.close()


def cmd_status(args):
    run_dir = os.path.abspath(args.run)
    db = os.path.join(run_dir, "state.db")
    if not os.path.isfile(db):
        raise UserInputError("실행 폴더가 아닙니다(state.db 없음): %s" % run_dir)
    st = Store(db)
    try:
        print("실행 폴더 : %s" % run_dir)
        print("끝난 단계 : %s" % (", ".join(st.get_meta("stages_done", [])) or "없음"))
        print("실패 단계 : %s" % (st.get_meta("failed_stage", "") or "없음"))
        print("환경 등급 : %s" % st.get_meta("grade", "-"))
        print("파일 상태 : " + ", ".join("%s %d" % (r["status"], r["n"]) for r in
                                      st.q("SELECT status, COUNT(*) AS n FROM files GROUP BY status")))
        print("이슈 상태 : " + ", ".join("%s/%s %d" % (r["tier"], r["status"], r["n"]) for r in
                                      st.q("SELECT tier, status, COUNT(*) AS n FROM issues GROUP BY tier, status")))
        print("수정 상태 : " + ", ".join("%s/%s %d" % (r["origin"], r["status"], r["n"]) for r in
                                      st.q("SELECT origin, status, COUNT(*) AS n FROM edits GROUP BY origin, status")))
        n_wait = st.one("SELECT COUNT(*) FROM issues WHERE status='pending'") or 0
        print("대기 이슈 : %d건%s" % (n_wait, ("  (out/retry_list.md 에서 골라 vupdate run --retry \"%s\")" % run_dir) if n_wait else ""))
        if st.get_meta("retry_base", ""):
            print("재처리   : 기준 실행 %s" % st.get_meta("retry_base", ""))
    finally:
        st.close()
    return EXIT_OK


def cmd_rules(args):
    """규칙 목록. --from-vs/--to-vs 를 주면 그 환경값에서 켜지는지와 꺼진 이유도 보여 준다.
    --coverage 를 주면 알려진 변경 항목과 처리 방식의 표(커버리지 표)를 낸다."""
    rules = load_rules(getattr(args, "rules", None))
    if getattr(args, "test", False):
        res = run_rule_tests(rules)
        for rid, no, ok, msg in res:
            print("[%s] %s #%d: %s" % ("통과" if ok else "실패", rid, no, msg))
        tested = len({rid for rid, _n, _o, _m in res})
        print("규칙 %d개 중 시험 예가 있는 규칙 %d개, 시험 예 %d건 중 %d건 통과"
              % (len(rules), tested, len(res), sum(1 for _r, _n, ok, _m in res if ok)))
        return EXIT_OK if all(ok for _r, _n, ok, _m in res) else EXIT_REVIEW
    if getattr(args, "coverage", False):
        print("\n".join(_table(["기준", "분류", "변경 항목", "처리 방식", "규칙 또는 오류 코드", "비고"], coverage_rows(rules))))
        cov = coverage_summary()
        print("")
        print("알려진 변경 항목 %d건: %s" % (sum(cov.values()), ", ".join("%s %d건" % kv for kv in cov.items())))
        print("기준은 문제가 생긴 VS 연도다. x64, 문자셋, 인코딩은 버전과 무관한 축이다.")
        return EXIT_OK
    env = None
    if getattr(args, "from_vs", None) or getattr(args, "to_vs", None):
        env = build_env(args)
    print("%-22s %-3s %-6s %-34s %s" % ("규칙 ID", "단계", "상태" if env else "", "켜지는 조건", "내용"))
    n_on = 0
    for r in rules:
        state, why = "", ""
        if env:
            on, why = rule_state(r, env)
            state = "켜짐" if on else "꺼짐"
            n_on += 1 if on else 0
        how = "" if r["tier"] != "T3" else (" [sLLM]" if r.get("llm") else " [수동]")
        print("%-22s %-3s %-6s %-34s %s%s%s" % (r["id"], r["tier"], state, rule_when_text(r), r["title"], how,
                                              ("  <- " + why) if why else ""))
    if env:
        print("")
        print("규칙 %d개 중 켜짐 %d개 (%s)" % (len(rules), n_on, "; ".join(env_summary_lines(env))))
    return EXIT_OK


# ----------------------------------------------------------------------------
# selftest: 설치 확인용 자체 시험
# 목적: 폐쇄망 PC 에 exe 를 옮긴 뒤 "돌아가는지"를 한 명령으로 확인한다.
#       작은 샘플 패키지(CP949+CRLF, UTF-8, 큰 상수 배열 포함)를 만들고, 내장 모의 sLLM
#       서버를 띄워 S0~S9 를 끝까지 돌린 다음 결과를 검사한다. 실제 sLLM 은 쓰지 않는다.
# ----------------------------------------------------------------------------
def _selftest_make_package(root):
    table = ", ".join("0x%02X" % (i % 256) for i in range(1500))
    main_cpp = "\n".join([
        "// 메인 모듈: 한글 주석 (CP949, CRLF)",
        '#include "stdafx.h"',
        "#include <stdio.h>",
        "#include <string.h>",
        '#include "Common.h"',
        '#include "ExtVendor.h"',
        "",
        "#define snprintf _snprintf",
        '#define FMT "d"',
        "",
        "int g_data[10];",
        "char g_sig[] = { 0x10, 0x80, 0xFF };",
        "",
        "char* CopyName(const char* name)",
        "{",
        "    // strdup( 는 주석 안에서는 바뀌지 않아야 한다",
        "    static const unsigned char table[] = { %s };" % table,
        '    const char* msg = "strdup( in string";',
        "    char* p = strdup(name);",
        "    char buf[64];",
        '    sprintf(buf, "%"FMT, (int)table[3]);',
        "    strcpy(buf, msg);",
        "    g_data[IDX_TEMP] = 1;",
        "    g_data[IDX_COUNT] = g_data[IDX_TEMP] + 2;",
        "    for (int i = 0; i < 10; i++) { g_data[i] = 0; }",
        "    return p;",
        "}",
        "",
        "std::pair<int, int> MakeIt() { return std::make_pair<int, int>(1, 2); }",
        ""])
    common_h = "\n".join([
        "#pragma once",
        "// 공용 정의 (UTF-8, LF)",
        "typedef unsigned char uint8_t;",
        "typedef unsigned short uint16_t;",
        "#define IDX_TEMP 0",
        "#define IDX_COUNT 1",
        "extern int g_data[10];",
        ""])
    vcproj = "\n".join([
        '<?xml version="1.0" encoding="ks_c_5601-1987"?>',
        '<VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="Sample">',
        ' <Configurations>',
        '  <Configuration Name="Release|Win32" ConfigurationType="1" UseOfMFC="0" CharacterSet="2">',
        '   <Tool Name="VCCLCompilerTool" AdditionalIncludeDirectories="..\\Inc" '
        'PreprocessorDefinitions="WIN32;NDEBUG" RuntimeLibrary="0"/>',
        '   <Tool Name="VCLinkerTool" AdditionalDependencies="vendor.lib"/>',
        '  </Configuration>',
        ' </Configurations>',
        ' <Files><File RelativePath="..\\Src\\Main.cpp"/></Files>',
        '</VisualStudioProject>', ""])
    write_bytes(os.path.join(root, "Src", "Main.cpp"), main_cpp.replace("\n", "\r\n").encode("cp949"))
    write_bytes(os.path.join(root, "Src", "stdafx.h"), b"#pragma once\r\n#include <utility>\r\n")
    write_bytes(os.path.join(root, "Inc", "Common.h"), common_h.encode("utf-8"))
    write_bytes(os.path.join(root, "Proj", "Sample.vcproj"), vcproj.replace("\n", "\r\n").encode("cp949"))
    write_bytes(os.path.join(root, "Lib", "vendor.lib"), b"!<arch>\n\x00\x01\x02binary")
    write_bytes(os.path.join(root, "Res", "App.rc"), b"\xff\xfe" + "// resource\r\n".encode("utf-16-le"))
    return table


def _selftest_mock_server(tok_scale=0.0, tok_extra=0, limit_total=0, limit_numbers=True, busy_first=0, trunc_over=0):
    """모의 sLLM 서버. typedef 줄은 가드로 감싸고, SetWindowLong 줄은 Ptr 판으로 바꾸는 수정 블록을 돌려준다.
    요청문 분석 요청([요청 원문])에는 의도 JSON 을, 배열 요청의 변수 인덱스 줄에는 요소 포인터로 바꾼 수정 블록을 돌려준다.
    조각에 FAILME 가 있으면 형식에 맞지 않는 응답을 낸다(분할 취소 시험용).
    시험용 동작(인자)
      tok_scale, tok_extra : tok_scale 이 0 이 아니면 응답에 실제 입력 토큰 수(추정 x tok_scale + tok_extra)를 담는다.
                             토크나이저 차이와 서버가 덧붙이는 프롬프트를 흉내 낸다
      limit_total          : 입력 + max_tokens 가 이 값을 넘으면 한도 초과 오류(HTTP 400, vLLM 문구)로 거절한다.
                             limit_numbers=False 면 수치 없는 문구로 거절한다
      busy_first           : 처음 이 횟수만큼은 과부하(HTTP 429)로 답한다
      trunc_over           : 조각의 수정 지점이 이 수를 넘으면 응답을 중간에서 자르고 finish_reason=length 로 답한다
    모은 값: prompts(처리한 프롬프트), rejected(한도 초과로 거절한 프롬프트), seen(받은 프롬프트 전부), n_busy"""
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, obj, headers=()):
            data = json.dumps(obj).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            for k, v in headers:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self._send(404, {"error": "not found"})

        def do_POST(self):
            srv = self.server
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))).decode("utf-8"))
            prompt = body["messages"][-1]["content"]
            if srv.busy_left > 0:
                srv.busy_left -= 1
                srv.n_busy += 1
                return self._send(429, {"error": {"message": "server busy"}}, [("Retry-After", "0")])
            srv.seen.append(prompt)
            n_in = None
            if tok_scale:
                n_in = int(est_tokens("".join(m["content"] for m in body["messages"])) * tok_scale) + tok_extra
                n_out = int(body.get("max_tokens") or 0)
                if limit_total and n_in + n_out > limit_total:
                    srv.rejected.append(prompt)
                    msg = ("This model's maximum context length is %d tokens. However, you requested %d tokens "
                           "(%d in the messages, %d in the completion). Please reduce the length of the messages "
                           "or completion." % (limit_total, n_in + n_out, n_in, n_out))
                    if not limit_numbers:
                        msg = "Input is too long: context length exceeded."
                    return self._send(400, {"object": "error", "message": msg, "type": "BadRequestError", "code": 400})
            if "-----BEGIN CODE-----" not in prompt and "[요청 원문]" in prompt:
                # 요청문 분석: [코드에서 확인된 이름]에 실린 이름을 찾을 대상으로 답한다. "주석" 이 든 요청에는 조건 의도를 더한다
                text = prompt.split("[요청 원문]\n", 1)[1].split("\n\n[코드에서 확인된 이름]", 1)[0]
                names = re.findall(r"(?m)^- ([A-Za-z_]\w*) \(", prompt.split("[코드에서 확인된 이름]", 1)[1].split("[할 일]", 1)[0])
                intents = [{"type": "modify", "instruction": text.split(". ")[0].strip(), "names": names, "words": [],
                            "construct": "any", "files": []}]
                if "주석" in text:
                    intents.append({"type": "constraint", "instruction": "주석의 문구는 바꾸지 않는다", "names": [], "words": [],
                                    "construct": "any", "files": []})
                srv.analyses.append(prompt)
                return self._send(200, {"choices": [{"message": {"role": "assistant", "content": json.dumps({"intents": intents}, ensure_ascii=False)},
                                                     "finish_reason": "stop"}]})
            code = prompt.split("-----BEGIN CODE-----\n", 1)[-1].split("\n-----END CODE-----", 1)[0]
            srv.prompts.append(prompt)
            al = [l for l in code.split("\n") if re.search(r"\bg_data\[[a-z]\w*\]", l)] \
                if re.search(r"번째 줄 \[[^\]]+\]: [^\n]*\bg_data\[[a-z]", prompt) else []
            wl = [l for l in code.split("\n") if "SetWindowLong(" in l]
            m = re.search(r"(?:^[ \t]*typedef\b[^\n]*\bu?int(?:8|16|32|64)_t[ \t]*;[ \t]*\n?)+", code, re.M)
            finish = "stop"
            if "FAILME" in code:
                content = "이 조각은 고칠 수 없습니다."        # 형식에 맞지 않는 응답(분할 취소 시험용)
            elif al:                                           # 배열 요청에서 맡은 변수 인덱스 접근: 요소 포인터로 본다
                content = "\n".join("<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE"
                                    % (l, re.sub(r"\bg_data\[([a-z]\w*)\]", r"((int*)&g_data)[\1]", l)) for l in al)
            elif wl:
                content = "\n".join(
                    "<<<<<<< SEARCH\n%s\n=======\n%s\n>>>>>>> REPLACE"
                    % (l, l.replace("SetWindowLong(", "SetWindowLongPtr(").replace("GWL_USERDATA", "GWLP_USERDATA")
                       .replace("(LONG)", "(LONG_PTR)")) for l in wl)
                if trunc_over and len(wl) > trunc_over:
                    content, finish = content[:len(content) // 2], "length"     # 출력 상한에서 잘린 응답
            elif m:
                run = m.group(0).rstrip("\n")
                content = ("<<<<<<< SEARCH\n%s\n=======\n#if !defined(_MSC_VER) || _MSC_VER < 1600\n%s\n#endif\n"
                           ">>>>>>> REPLACE" % (run, run))
            else:
                content = "NO_CHANGE"
            obj = {"choices": [{"message": {"role": "assistant", "content": content}, "finish_reason": finish}]}
            if n_in is not None:
                obj["usage"] = {"prompt_tokens": n_in, "completion_tokens": est_tokens(content)}
            self._send(200, obj)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), Handler)
    srv.prompts, srv.rejected, srv.seen, srv.analyses = [], [], [], []
    srv.busy_left, srv.n_busy = busy_first, 0
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def _new_run_dir(parent, stamp):
    """(0.13.1, 44) 새 실행 폴더를 만든다. 이미 있으면(같은 이름의 패키지를 같은 초에 함께 돌림) _2, _3 … 을 붙여 다시 만든다.
    만드는 일 자체로 확인하므로(있으면 실패) 동시에 돈 두 실행이 한 폴더를 같이 쓰지 않는다."""
    os.makedirs(parent, exist_ok=True)
    for k in range(1, 1000):
        d = os.path.join(parent, stamp if k == 1 else "%s_%d" % (stamp, k))
        try:
            os.mkdir(d)
            return d
        except FileExistsError:
            continue
    raise RuntimeError("실행 폴더를 만들지 못함: %s" % os.path.join(parent, stamp))


def _selftest_ns(work, pkg, url, **over):
    """자체 시험용 실행 인자. 명령줄에서 준 것과 같은 모양이다."""
    ns = argparse.Namespace(package=pkg, request=None, from_vs="2008", to_vs="2022", cpp_standard=None,
                            server_config=None, rules=None, out=os.path.join(work, "runs"), dry_run=False,
                            retry=None, retry_list=None, max_parallel=2, no_compile=False, llm_endpoint=url, compat_llm=3)
    for k, v in over.items():
        setattr(ns, k, v)
    return ns


def _selftest_llm_defaults(ctx, **over):
    """자체 시험은 PC 의 config/server.json 값에 흔들리지 않도록 관련 설정을 고정한다."""
    ctx.cfg["llm"].update(server_prompt_reserve_tokens=0, retries=2, need_context_rounds=2, busy_retries=5,
                          calibrate_first=True, max_total_tokens=24000, max_output_tokens=3000)
    ctx.cfg["llm"].update(over)
    ctx.cfg["limits"].update(big_init_chars=2000, slice_context_lines=25, cluster_gap_lines=30, chunk_enabled=True,
                             chunk_ledger_chars=1500, chunk_head_lines=25, task_max_targets=0, task_max_lines=0, ref_decl=False)


def _selftest_chunk(work, check):
    """분할 순차 시험: 토큰 한도를 일부러 작게 잡아, 한 구간이 여러 조각으로 나뉘어 순서대로 처리되는지 본다.
    WideFn 은 전부 고쳐져야 하고, FailFn 은 한 조각이 실패하므로 구간 전체가 취소돼야 한다."""
    pkg = os.path.join(work, "CHUNK_PKG")
    shutil.rmtree(pkg, ignore_errors=True)
    L = ["// 분할 순차 시험 (CP949, CRLF)", "#include <windows.h>", "", "void WideFn(HWND h, void** p)", "{"]
    for k in range(40):
        L += ["    SetWindowLong(h, GWL_USERDATA, (LONG)p[%d]);" % k, "    Sleep(%d);" % k, "    // 채움 주석 %d" % k]
    L += ["}", ""] + ["// 간격 %d" % k for k in range(40)] + ["void FailFn(HWND h, void** q)", "{"]
    for k in range(20):
        L += ["    SetWindowLong(h, GWL_USERDATA, (LONG)q[%d]);%s" % (k, "  // FAILME" if k == 15 else ""),
              "    Sleep(%d);" % k, "    // 채움 주석 %d" % k]
    L += ["}", ""]
    write_bytes(os.path.join(pkg, "Src", "Wide.cpp"), "\r\n".join(L).encode("cp949"))
    srv = _selftest_mock_server()
    ns = _selftest_ns(work, pkg, "http://127.0.0.1:%d/v1" % srv.server_address[1], platform="x64")
    ctx = _make_ctx(ns)
    _selftest_llm_defaults(ctx, max_total_tokens=4000, max_output_tokens=800)       # 일부러 작게
    ctx.cfg["limits"]["chunk_ledger_chars"] = 400
    try:
        code = run_pipeline(ctx, [s for s, _n in STAGES])
        groups = ctx.store.q("SELECT grp, MAX(parts) AS parts, SUM(status='done') AS done, "
                             "SUM(status='cancelled') AS cancelled FROM tasks WHERE grp>0 GROUP BY grp ORDER BY grp")
    finally:
        ctx.store.close()
        srv.shutdown()
    wp = os.path.join(ctx.run_dir, "out", "changed", "Src", "Wide.cpp")
    raw = read_bytes(wp) if os.path.isfile(wp) else b""
    txt = raw.decode("cp949")
    check("분할 순차: 실행이 단계 실패 없이 끝남", code in (EXIT_OK, EXIT_REVIEW))
    check("분할 순차: 한도를 넘는 두 구간이 각각 여러 조각으로 나뉨",
          len(groups) == 2 and all(g["parts"] >= 2 for g in groups))
    check("분할 순차: 뒤 조각에 앞 조각의 변경 내용이 전달됨",
          any("[앞 조각에서 바꾼 내용]" in p and "SetWindowLongPtr" in p for p in srv.prompts))
    check("분할 순차: WideFn 의 40곳이 모두 고쳐지고 괄호 짝과 CRLF 유지",
          txt.count("SetWindowLongPtr(h, GWLP_USERDATA, (LONG_PTR)p[") == 40 and txt.count("{") == txt.count("}")
          and txt.count("(") == txt.count(")") and "\n" not in txt.replace("\r\n", ""))
    check("분할 순차: 한 조각이 실패한 FailFn 은 구간 전체가 취소됨",
          txt.count("SetWindowLong(h, GWL_USERDATA, (LONG)q[") == 20 and "(LONG_PTR)q[" not in txt
          and len(groups) == 2 and groups[1]["cancelled"] >= 1 and not groups[1]["done"])


def _selftest_rules(work, pkg, check):
    """규칙 선택 시험: 버전 구간에 따라 켜지는 규칙이 달라지는지, 처리 범위(--only)가 지켜지는지 본다."""
    def on(rid, f, t, **kw):
        env = {"from_vs": f, "to_vs": t, "cpp_standard": "c++14" if t >= 2015 else None, "conformance": "off",
               "platform": kw.get("platform", "keep"), "charset": "keep",
               "policy": {"deprecated_warnings": kw.get("deprecated", "suppress")}}
        return rule_state(next(r for r in RULES if r["id"] == rid), env)[0]

    check("규칙 선택: 버전 구간에 따라 켜지는 규칙이 달라짐",
          on("R-T2-MAKE-PAIR", 2008, 2022) and on("R-T2-MAKE-PAIR", 2010, 2022) and not on("R-T2-MAKE-PAIR", 2012, 2022)
          and on("R-T3-STDINT-TYPEDEF", 2008, 2010) and not on("R-T3-STDINT-TYPEDEF", 2010, 2022)
          and on("R-T1-SNPRINTF-MACRO", 2013, 2015) and not on("R-T1-SNPRINTF-MACRO", 2015, 2022)
          and not on("R-T1-SNPRINTF-MACRO", 2008, 2013) and on("R-T0-WINSOCK-DEPR", 2008, 2013)
          and not on("R-T0-WINSOCK-DEPR", 2013, 2022) and on("R-T0-CRT-SECURE", 2015, 2022)
          and on("R-T3-WINDOWLONG", 2019, 2022, platform="x64") and not on("R-T3-WINDOWLONG", 2008, 2022))
    ns = _selftest_ns(work, pkg, "", from_vs="2015", dry_run=True, only=["Src/*"])
    ctx = _make_ctx(ns)
    try:
        code = run_pipeline(ctx, ["S0", "S1", "S2", "S9"])
        found = {r["rule_id"] for r in ctx.store.q("SELECT DISTINCT rule_id FROM issues")}
        scope = {r["path"]: r["status"] for r in ctx.store.q("SELECT path, status FROM files WHERE kind='source'")}
        n_out = ctx.store.one("SELECT COUNT(*) FROM issues WHERE path='Inc/Common.h'")
    finally:
        ctx.store.close()
    check("규칙 선택: 2015 -> 2022 에서는 2015 까지 이미 겪은 문제를 잡지 않음",
          code == EXIT_OK and "R-T0-CRT-SECURE" in found
          and not found & {"R-T2-MAKE-PAIR", "R-T1-SNPRINTF-MACRO", "R-T1-LITERAL-SPACE", "R-T3-NARROWING-CHAR",
                           "R-T3-STDINT-TYPEDEF"})
    check("처리 범위: --only 밖의 파일은 탐지하지 않음",
          scope.get("Inc/Common.h") == "범위제외" and scope.get("Src/Main.cpp") == "대상" and n_out == 0)


def _selftest_limit(work, check):
    """토큰 한도 시험: 서버의 실제 한도가 설정보다 작고, 서버가 세는 토큰 수가 py 의 추정보다 많은 상황을 만든다.
    한도 초과로 거절된 요청을 그대로 다시 보내지 않고, 서버가 알려 준 수치로 줄여서 끝까지 고치는지 본다."""
    pkg = os.path.join(work, "LIMIT_PKG")
    shutil.rmtree(pkg, ignore_errors=True)
    pad = "/* %s */" % ("채움 " * 30)
    L = ["// 토큰 한도 시험 (CP949, CRLF)", "#include <windows.h>", "", "void NearFn(HWND h, void* a, void* b)", "{"]
    L += ["    int n%d = %d; %s" % (k, k, pad) for k in range(30)]
    L += ["    SetWindowLong(h, GWL_USERDATA, (LONG)a);", "    SetWindowLong(h, GWL_USERDATA, (LONG)b);"]
    L += ["    n0 += %d; %s" % (k, pad) for k in range(30)]
    L += ["}", ""] + ["// 간격 %d" % k for k in range(40)] + ["void WideFn(HWND h, void** p)", "{"]
    for k in range(24):
        L += ["    SetWindowLong(h, GWL_USERDATA, (LONG)p[%d]);" % k, "    Sleep(%d); %s" % (k, pad)]
    L += ["}", ""]
    write_bytes(os.path.join(pkg, "Src", "Limit.cpp"), "\r\n".join(L).encode("cp949"))
    srv = _selftest_mock_server(tok_scale=1.2, tok_extra=400, limit_total=5000)
    ctx = _make_ctx(_selftest_ns(work, pkg, "http://127.0.0.1:%d/v1" % srv.server_address[1], platform="x64"))
    _selftest_llm_defaults(ctx, max_total_tokens=7000, max_output_tokens=900)     # 설정 한도가 서버 실제 한도보다 크다
    try:
        code = run_pipeline(ctx, [s for s, _n in STAGES])
        stats = ctx.store.get_meta("llm_stats", {})
        n_over = ctx.store.one("SELECT COUNT(*) FROM llm_calls WHERE kind='over_limit'")
    finally:
        ctx.store.close()
        srv.shutdown()
    wp = os.path.join(ctx.run_dir, "out", "changed", "Src", "Limit.cpp")
    txt = read_bytes(wp).decode("cp949") if os.path.isfile(wp) else ""
    check("토큰 한도: 서버가 한도 초과로 거절한 요청을 그대로 다시 보내지 않음",
          len(srv.rejected) >= 1 and all(srv.seen.count(p) == 1 for p in srv.rejected))
    check("토큰 한도: 서버가 알려 준 한도와 실제 토큰 수를 받아 적용함",
          stats.get("limit") == 5000 and stats.get("limit_config") == 7000
          and (stats.get("ratio", 1.0) > 1.05 or stats.get("overhead", 0) > 100))
    check("토큰 한도: 거절이 반복되지 않고(3회 이하) 줄여서 다시 계획함",
          n_over == len(srv.rejected) <= 3 and stats.get("replans", 0) >= 1)
    check("토큰 한도: 다시 계획한 뒤 26곳이 모두 고쳐지고 괄호 짝과 CRLF 유지",
          code in (EXIT_OK, EXIT_REVIEW) and txt.count("SetWindowLongPtr(h, GWLP_USERDATA, (LONG_PTR)") == 26
          and "SetWindowLong(" not in txt and txt.count("{") == txt.count("}") and txt.count("(") == txt.count(")")
          and "\n" not in txt.replace("\r\n", ""))


def _selftest_busy_trunc(work, check):
    """과부하 응답과 잘린 응답 시험: 429 뒤에는 기다렸다 다시 보내고, 응답이 출력 상한에서 잘리면
    같은 요청을 반복하지 않고 수정 지점을 나눠 다시 보내는지 본다."""
    pkg = os.path.join(work, "TRUNC_PKG")
    shutil.rmtree(pkg, ignore_errors=True)
    L = ["// 잘린 응답 시험", "#include <windows.h>", "", "void ManyFn(HWND h, void** p)", "{"]
    L += ["    SetWindowLong(h, GWL_USERDATA, (LONG)p[%d]);" % k for k in range(12)] + ["}", ""]
    write_bytes(os.path.join(pkg, "Src", "Many.cpp"), "\r\n".join(L).encode("cp949"))
    srv = _selftest_mock_server(busy_first=2, trunc_over=6)
    ctx = _make_ctx(_selftest_ns(work, pkg, "http://127.0.0.1:%d/v1" % srv.server_address[1], platform="x64"))
    _selftest_llm_defaults(ctx)
    try:
        code = run_pipeline(ctx, [s for s, _n in STAGES])
        n_trunc = ctx.store.one("SELECT COUNT(*) FROM llm_calls WHERE kind='truncated'")
        n_done = ctx.store.one("SELECT COUNT(*) FROM tasks WHERE status='done'")
    finally:
        ctx.store.close()
        srv.shutdown()
    wp = os.path.join(ctx.run_dir, "out", "changed", "Src", "Many.cpp")
    txt = read_bytes(wp).decode("cp949") if os.path.isfile(wp) else ""
    fixed = txt.count("SetWindowLongPtr(h, GWLP_USERDATA, (LONG_PTR)p[")
    check("과부하 응답(429) 2회 뒤에 기다렸다 다시 보내 성공함", srv.n_busy == 2 and code == EXIT_OK and fixed == 12)
    check("잘린 응답: 같은 요청을 반복하지 않고 수정 지점을 나눠 다시 보내 12곳을 모두 고침",
          n_trunc == 1 and n_done >= 2 and fixed == 12 and len(set(srv.seen)) == len(srv.seen))


def _selftest_v050(work, check):
    """0.5.0 에서 더한 것의 시험: .vcxproj, 예외 파일과 소스의 표식, 원본 쪽 언어 표준, 고유 매크로."""
    vcx = "\n".join([
        '<Project DefaultTargets="Build" xmlns="http://schemas.microsoft.com/developer/msbuild/2003">',
        ' <ItemGroup Label="ProjectConfigurations">',
        '  <ProjectConfiguration Include="Debug|Win32"><Configuration>Debug</Configuration></ProjectConfiguration>',
        '  <ProjectConfiguration Include="Release|Win32"><Configuration>Release</Configuration></ProjectConfiguration>',
        ' </ItemGroup>',
        ' <PropertyGroup Condition="\'$(Configuration)|$(Platform)\'==\'Release|Win32\'" Label="Configuration">',
        '  <UseOfMfc>Dynamic</UseOfMfc><CharacterSet>MultiByte</CharacterSet><PlatformToolset>v140_xp</PlatformToolset>',
        ' </PropertyGroup>',
        ' <ItemDefinitionGroup Condition="\'$(Configuration)|$(Platform)\'==\'Release|Win32\'">',
        '  <ClCompile><AdditionalIncludeDirectories>..\\Inc;%(AdditionalIncludeDirectories)</AdditionalIncludeDirectories>',
        '   <PreprocessorDefinitions>WIN32;NDEBUG;%(PreprocessorDefinitions)</PreprocessorDefinitions>',
        '   <RuntimeLibrary>MultiThreadedDLL</RuntimeLibrary><TreatWarningAsError>true</TreatWarningAsError></ClCompile>',
        '  <Link><AdditionalDependencies>Vendor.lib;%(AdditionalDependencies)</AdditionalDependencies></Link>',
        ' </ItemDefinitionGroup>',
        ' <ItemGroup><ClCompile Include="..\\Src\\A.cpp" /><ClInclude Include="..\\Src\\A.h" /></ItemGroup>', '</Project>', ""])
    proj = parse_vcxproj(vcx)
    c = pick_config(proj) or {}
    items = [x["item"] for x in project_checks({"Proj/A.vcxproj": proj})]
    check(".vcxproj: 구성별 설정과 소스 목록을 읽고 문제 되는 설정을 알림",
          c.get("name") == "Release|Win32" and c["charset"] == "2" and c["use_mfc"] == "2" and c["runtime"] == "2"
          and c["includes"] == ["..\\Inc"] and c["defines"] == ["WIN32", "NDEBUG"] and c["libs"] == ["Vendor.lib"]
          and proj["files"] == ["Src/A.cpp", "Src/A.h"] and any("경고를 오류로" in x for x in items)
          and any("멀티바이트" in x for x in items) and any("XP" in x for x in items))

    odd = b"int f() {\n    TRY_BEGIN\n        g();\n    }\n    return 1;\n}\nint h() { return 2; }\n"
    before = make_doc("x.cpp", odd)
    set_brace_macros({"open": ["TRY_BEGIN"]})
    try:
        after = make_doc("x.cpp", odd)
    finally:
        set_brace_macros(None)
    check("고유 매크로: 괄호를 숨긴 매크로를 알려 주면 함수 경계를 맞게 읽음",
          len(after.funcs) == 2 and after.parse_ok and (len(before.funcs) != 2 or not before.parse_ok))

    pkg = os.path.join(work, "V050_PKG")
    shutil.rmtree(pkg, ignore_errors=True)
    old = ["#include <utility>", "void f(int a, int b) {", "    std::pair<int,int> p1 = std::make_pair<int, int>(a, b);",
           "    std::pair<int,int> p2 = std::make_pair<int, int>(a, b); // vupdate:skip", "    // vupdate:skip-next R-T2-MAKE-PAIR",
           "    std::pair<int,int> p3 = std::make_pair<int, int>(a, b);", "}", ""]
    write_bytes(os.path.join(pkg, "Src", "Old.cpp"), "\r\n".join(old).encode("cp949"))
    write_bytes(os.path.join(pkg, "Legacy", "Keep.cpp"), "\r\n".join(old[:3] + ["}", ""]).encode("cp949"))
    exc = os.path.join(work, "exceptions.json")
    write_text(exc, json.dumps({"rules_off": ["R-T3-GETVERSIONEX"], "skip": [{"path": "Legacy/*", "rules": ["R-T2-MAKE-PAIR"]}]}))
    ctx = _make_ctx(_selftest_ns(work, pkg, "", exceptions=exc, disable_rule=["R-T3-OSVER-GLOBALS"]))
    _selftest_llm_defaults(ctx)
    try:
        run_pipeline(ctx, [s for s, _n in STAGES])
        tr1 = ctx.rule_by_id["R-T1-TR1-NAMESPACE"]
        e17 = dict(ctx.env, cpp_standard="c++17")
        std_ok = rule_state(tr1, e17)[0] and not rule_state(tr1, dict(e17, from_std="c++17"))[0]
    finally:
        ctx.store.close()
    out = os.path.join(ctx.run_dir, "out")

    def rd(*parts):
        p = os.path.join(out, *parts)
        return read_bytes(p).decode("cp949" if parts[0] == "changed" else "utf-8") if os.path.isfile(p) else ""

    old_c, report = rd("changed", "Src", "Old.cpp"), rd("report.md")
    off = {rid for rid, _t, _w in ctx.rules_off}
    check("예외: 끈 규칙, 제외한 폴더, 소스의 표식(vupdate:skip, skip-next)을 지킴",
          {"R-T3-GETVERSIONEX", "R-T3-OSVER-GLOBALS"} <= off and not os.path.isfile(os.path.join(out, "changed", "Legacy", "Keep.cpp"))
          and old_c.count("make_pair<int, int>") == 2 and "p1 = std::make_pair(a, b)" in old_c and "예외로 건너뛴 탐지" in report)
    check("원본 쪽 언어 표준: 원본도 c++17 이면 c++17 규칙을 끔", std_ok)


def _selftest_v090(work, check):
    """0.9.0 의 시험: 요청문(--ask)을 sLLM 이 의도별로 나누고, 도구가 그 결과로 대상을 찾아 의도별로 수정 요청을 보낸다.
    환경 호환성 항목은 --compat-llm 3 일 때만 sLLM 에 보낸다."""
    pkg = os.path.join(work, "V090_PKG")
    shutil.rmtree(pkg, ignore_errors=True)
    src = ["#include <windows.h>", "#include <stdio.h>", "void A(HWND h, void* p)", "{", "    char buf[80];", "    gets(buf);",
           "    SetWindowLong(h, GWL_USERDATA, (LONG)p);", "}", ""]
    write_bytes(os.path.join(pkg, "Src", "Ui.cpp"), "\r\n".join(src).encode("cp949"))
    srv = _selftest_mock_server()
    ctx = _make_ctx(_selftest_ns(work, pkg, "http://127.0.0.1:%d/v1" % srv.server_address[1], compat_llm=1,
                                 ask=["SetWindowLong 을 SetWindowLongPtr 로 바꾸고 인덱스와 형 변환도 맞춘다. 주석의 문구는 바꾸지 않는다",
                                      "NoSuchName 호출을 모두 지운다"]))
    _selftest_llm_defaults(ctx)
    try:
        run_pipeline(ctx, [s for s, _n in STAGES])
        asks, common = ctx.request.get("asks") or [], ctx.request.get("common") or []
    finally:
        ctx.store.close()
        srv.shutdown()
    out = os.path.join(ctx.run_dir, "out")

    def rd(*parts):
        p = os.path.join(out, *parts)
        return read_bytes(p).decode("cp949" if parts[0] == "changed" else "utf-8") if os.path.isfile(p) else ""

    txt, report, manual, plan = rd("changed", "Src", "Ui.cpp"), rd("report.md"), rd("manual_review.md"), rd("ask_plan.json")
    check("요청문: 원문을 sLLM 에 보내 의도별로 나누고(수정 1, 조건 1), 코드에 있는 이름만 대상으로 삼음",
          len(srv.analyses) == 2 and len(asks) == 1 and asks[0]["targets"] == ["SetWindowLong"] and common == ["주석의 문구는 바꾸지 않는다"]
          and "ASK-1-1" in plan and "ASK-1-2" in plan)
    check("요청문: 찾은 줄을 의도의 요청문과 함께 다시 보내 고침(조건은 모든 수정 요청에 붙음)",
          "SetWindowLongPtr(h, GWLP_USERDATA, (LONG_PTR)p);" in txt and any("사용자 요청: SetWindowLong 을 SetWindowLongPtr 로 바꾸고" in p
          and "[공통 요청]" in p and "주석의 문구" in p for p in srv.prompts))
    check("요청문: 대상을 찾지 못한 요청은 이유와 함께 수동 검토로 남김", "요청의 대상을 찾지 못함" in manual and "ASK-2" in plan)
    check("환경 호환성: --compat-llm 1(기본)이면 규칙의 sLLM 대상(gets)을 보내지 않고 수동 검토로 둠",
          "gets(buf);" in txt and "R-T3-GETS-REMOVED" in manual and "--compat-llm 1" in manual and "1단계" in report)


def _selftest_v040(work, check):
    """0.4.0 에서 더한 것의 시험: 새 규칙, 공통 요청, 프로젝트 점검, 고치지 않은 지점의 처리, 서버 점검(llmcheck)."""
    pkg = os.path.join(work, "V040_PKG")
    shutil.rmtree(pkg, ignore_errors=True)
    src = ["// 0.4.0 규칙 시험 (CP949, CRLF)", "#define WINVER 0x0400", "#define for if (0) {} else for",
           "#define round(x) floor((x) + 0.5)", "#include <windows.h>",
           "struct timespec { long tv_sec; long tv_nsec; };", "int Calc(HWND h, void* p)", "{", "    auto int n = 0;",
           "    char buf[80];", "    gets(buf);", "    SetWindowLong(h, GWL_USERDATA, (LONG)p);", "    return n;", "}", ""]
    write_bytes(os.path.join(pkg, "Src", "New.cpp"), "\r\n".join(src).encode("cp949"))
    vcproj = "\n".join([
        '<?xml version="1.0" encoding="ks_c_5601-1987"?>',
        '<VisualStudioProject ProjectType="Visual C++" Version="9.00" Name="New">', ' <Configurations>',
        '  <Configuration Name="Release|Win32" ConfigurationType="1" UseOfMFC="2" CharacterSet="2">',
        '   <Tool Name="VCCLCompilerTool" WarnAsError="true" TreatWChar_tAsBuiltInType="false" '
        'ForceConformanceInForLoopScope="false" RuntimeLibrary="2"/>', '  </Configuration>', ' </Configurations>',
        ' <Files><File RelativePath="..\\Src\\New.cpp"/></Files>', '</VisualStudioProject>', ""])
    write_bytes(os.path.join(pkg, "Proj", "New.vcproj"), vcproj.replace("\n", "\r\n").encode("cp949"))
    req = os.path.join(work, "request_common.json")
    write_text(req, json.dumps({"common": ["주석의 문구는 바꾸지 않는다"], "features": []}, ensure_ascii=False))
    srv = _selftest_mock_server()
    ctx = _make_ctx(_selftest_ns(work, pkg, "http://127.0.0.1:%d/v1" % srv.server_address[1], platform="x64", request=req))
    _selftest_llm_defaults(ctx)
    try:
        code = run_pipeline(ctx, [s for s, _n in STAGES])
    finally:
        ctx.store.close()
        srv.shutdown()
    out = os.path.join(ctx.run_dir, "out")

    def rd(name):
        p = os.path.join(out, name)
        return open(p, encoding="utf-8").read() if os.path.isfile(p) else ""

    np_ = os.path.join(out, "changed", "Src", "New.cpp")
    txt = read_bytes(np_).decode("cp949") if os.path.isfile(np_) else ""
    settings, report, manual = rd("project_settings.md"), rd("report.md"), rd("manual_review.md")
    check("새 규칙: auto 저장 클래스 제거, WINVER 를 Windows 7 값으로, round 매크로 가드",
          code in (EXIT_OK, EXIT_REVIEW) and "    int n = 0;" in txt and "auto int" not in txt
          and "#define WINVER 0x0601" in txt
          and "#if !defined(_MSC_VER) || _MSC_VER < 1800\r\n#define round(x) floor((x) + 0.5)\r\n#endif" in txt)
    check("설정 흡수: 키워드 매크로는 코드를 그대로 두고 설정 항목으로 냄",
          "#define for if (0) {} else for" in txt and "_ALLOW_KEYWORD_MACROS" in settings)
    check("공통 요청이 모든 수정 요청과 보고서에 들어감",
          srv.prompts and all("[공통 요청]" in p and "주석의 문구는 바꾸지 않는다" in p for p in srv.prompts)
          and "주석의 문구는 바꾸지 않는다" in report)
    check("sLLM 이 고치지 않은 지점은 수정됨으로 치지 않고 수동 검토로 보냄",
          "SetWindowLongPtr(h, GWLP_USERDATA, (LONG_PTR)p);" in txt and "gets(buf);" in txt
          and "R-T3-GETS-REMOVED" in manual and "R-T3-TIMESPEC" in manual and "이 지점의 수정이 없음" in manual)
    check("프로젝트 파일 점검: 경고를 오류로 처리, wchar_t, for 범위, MFC 멀티바이트 설정을 알림",
          all(k in settings for k in ("프로젝트 파일 점검", "/WX", "/Zc:wchar_t-", "/Zc:forScope-", "멀티바이트")))

    # --- 서버 점검: 토큰을 1.2배로 세고 300토큰을 덧붙이며 한도 6000 을 거는 모의 서버 ---
    srv = _selftest_mock_server(tok_scale=1.2, tok_extra=300, limit_total=6000)
    llm = json.loads(json.dumps(DEFAULT_SERVER["llm"]))
    llm.update(endpoint="http://127.0.0.1:%d/v1" % srv.server_address[1], max_total_tokens=6000, max_output_tokens=800,
               max_parallel=2)
    try:
        rows, tips, alive = run_llmcheck(llm)
    finally:
        srv.shutdown()
    verdict = {item: v for item, v, _t in rows}
    check("서버 점검(llmcheck): 토큰 수 반환, 한도 초과 거절, 출력 형식, 고정분을 확인함",
          alive and verdict.get("토큰 수 반환") == "정상" and verdict.get("한도 초과 거절") == "정상"
          and verdict.get("출력 형식") == "정상" and any("server_prompt_reserve_tokens 를 500" in t for t in tips))


def cmd_selftest(args):
    work = os.path.abspath(args.dir) if args.dir else tempfile.mkdtemp(prefix="vupdate_selftest_")
    pkg = os.path.join(work, "SAMPLE_PKG")
    shutil.rmtree(pkg, ignore_errors=True)
    table = _selftest_make_package(pkg)
    req = os.path.join(work, "request.json")
    write_text(req, json.dumps({"features": [{"id": "REQ-001", "type": "array_to_struct", "target": "g_data",
                                              "mapping": {"IDX_TEMP": "temp", "IDX_COUNT": "count"}}]}, ensure_ascii=False))
    srv = _selftest_mock_server()
    ns = _selftest_ns(work, pkg, "http://127.0.0.1:%d/v1" % srv.server_address[1], request=req, deprecated="fix")
    ctx = _make_ctx(ns)
    _selftest_llm_defaults(ctx)
    try:
        code = run_pipeline(ctx, [s for s, _n in STAGES])
    finally:
        ctx.store.close()
        srv.shutdown()
    checks = []

    def check(name, cond):
        checks.append((name, bool(cond)))

    out = os.path.join(ctx.run_dir, "out")
    mp = os.path.join(out, "changed", "Src", "Main.cpp")
    hp = os.path.join(out, "changed", "Inc", "Common.h")
    check("실행이 단계 실패 없이 끝남", code in (EXIT_OK, EXIT_REVIEW))
    check("변경 파일 Main.cpp 생성", os.path.isfile(mp))
    if os.path.isfile(mp):
        raw = read_bytes(mp)
        txt = raw.decode("cp949")
        check("CP949 로 다시 읽힘, 한글 주석 유지", "한글 주석" in txt)
        check("줄끝 CRLF 유지", "\n" not in txt.replace("\r\n", ""))
        check("strdup -> _strdup (코드만)", "char* p = _strdup(name);" in txt)
        check("주석과 문자열 안의 strdup 은 그대로", "// strdup( 는 주석" in txt and '"strdup( in string"' in txt)
        check('리터럴 뒤 매크로에 공백 삽입', '"%" FMT' in txt)
        check("snprintf 매크로를 구 컴파일러 전용으로 제한", "#if defined(_MSC_VER) && _MSC_VER < 1900\r\n#define snprintf _snprintf\r\n#endif" in txt)
        check("make_pair 명시 인자 제거", "std::make_pair(1, 2)" in txt)
        check("요청사항: 상수 인덱스를 필드로 치환", "g_data.temp = 1;" in txt and "g_data.count = g_data.temp + 2;" in txt)
        hdr_txt = read_bytes(hp).decode("utf-8", "replace") if os.path.isfile(hp) else ""
        check("배열 선언을 구조체 선언으로 바꾸고(정의는 헤더에) 변수 인덱스는 sLLM 이 고침",
              "((int*)&g_data)[i] = 0;" in txt and "G_DATA_T g_data;" in txt and "int g_data[10];" not in txt and "    int temp;" in hdr_txt
              and "    int reserved_9;" in hdr_txt and "extern G_DATA_T g_data;" in hdr_txt)
        check("큰 상수 배열이 바이트 단위로 동일", table.encode("ascii") in raw)
    check("sLLM 수정 반영(Common.h typedef 가드)", os.path.isfile(hp) and
          b"#if !defined(_MSC_VER) || _MSC_VER < 1600\ntypedef unsigned char uint8_t;\ntypedef unsigned short uint16_t;\n#endif" in read_bytes(hp))
    for name in ("report.md", "manifest.csv", "manual_review.md", "project_settings.md", "build_guide.md", "preflight.md"):
        check("산출물 %s" % name, os.path.isfile(os.path.join(out, name)))
    check("전체 patch 생성", os.path.isfile(os.path.join(out, "diff", "all.patch")))
    mr = open(os.path.join(out, "manual_review.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(out, "manual_review.md")) else ""
    check("수동 검토에 좁히기 변환 포함", "R-T3-NARROWING-CHAR" in mr)
    pf = open(os.path.join(out, "preflight.md"), encoding="utf-8").read() if os.path.isfile(os.path.join(out, "preflight.md")) else ""
    check("환경 점검에 외부 헤더 후보(ExtVendor.h) 표시", "ExtVendor.h" in pf)
    _selftest_chunk(work, check)
    _selftest_rules(work, pkg, check)
    _selftest_limit(work, check)
    _selftest_busy_trunc(work, check)
    _selftest_v040(work, check)
    _selftest_v050(work, check)
    _selftest_v090(work, check)
    print("")
    print("===== 자체 시험 결과 =====")
    for name, ok in checks:
        print("[%s] %s" % ("통과" if ok else "실패", name))
    n_fail = sum(1 for _n, ok in checks if not ok)
    print("합계: %d개 중 %d개 통과. 작업 폴더: %s" % (len(checks), len(checks) - n_fail, work))
    return EXIT_OK if n_fail == 0 else EXIT_FAIL


# ============================================================================
# [M13 사용 예]  옵션별 사용 예(vupdate examples)
# 목적: 옵션마다 실제로 쓰는 경우를 한 줄씩 보인다. 옵션끼리의 조합을 늘어놓지 않고, "기본 명령 + 그 옵션 하나"로 적는다.
#       문서(23_옵션별_사용예시.md)는 이 표로 만든다(vupdate examples --md). 표의 명령은 시험(tests/test_v092.py)이 모두 돌려 본다.
# 표기: {PKG} 같은 자리표시는 보여 줄 때 예시 경로로 바뀐다(EX_PATHS). 명령이 "vupdate" 로 시작하면 전체 명령이고,
#       아니면 기본 명령(EX_BASE) 뒤에 붙이는 부분이다.
# ============================================================================
EX_BASE = "vupdate run --package {PKG} --from-vs 2010 --to-vs 2022"
EX_PATHS = OrderedDict([("PKG", "D:\\src\\PKG_A"), ("OUT", "D:\\work\\runs"), ("ASKFILE", "D:\\work\\asks.txt"),
                        ("REQ", "D:\\work\\request.json"), ("SERVER", "D:\\work\\server.json"), ("RULES", "D:\\work\\rules.json"),
                        ("EXC", "D:\\work\\exceptions.json"), ("RUN", "D:\\work\\runs\\PKG_A\\20261126_093000")])
USAGE = [
    ("대상", [
        ("--package", "필수", "", "처리할 패키지 폴더. 원본은 읽기만 하고 결과는 실행 폴더의 out/ 에 쓴다"),
        ("--out", "결과를 둘 곳 지정", "--out {OUT}", "실행 폴더를 만들 위치. 주지 않으면 지금 폴더의 runs"),
        ("--only", "일부만 처리", "--only Src/Net/*", "패키지 기준 경로의 와일드카드. 범위 밖 파일은 탐지도 수정도 하지 않는다"),
        ("--only", "범위 여럿", "--only Src/Net/*,Src/Ui/*", "쉼표로 잇거나 옵션을 여러 번 준다"),
        ("--exclude", "일부를 뺌", "--exclude ThirdParty/*", "외부 라이브러리, 생성된 코드, HMI 스크립트 폴더 등을 뺄 때"),
        ("--ask-match", "2: 대소문자 무시", "--ask \"tc 처리를 고친다\" --ask-match 2", "요청문의 이름이 코드에 없을 때 대소문자만 다른 이름을 찾는다(tc -> TC). 1(기본)은 정확히 같은 이름만 찾는다"),
        ("--ask-match", "3: 낱말 단위", "--ask \"tc 처리를 고친다\" --ask-match 3", "2 에 더해 그 낱말이 든 모든 이름을 찾는다(tc -> szTc, m_nTc, MES_TC). 낱말 검색도 함수 이름에서 모든 이름으로 넓어진다"),
        ("--ask-match", "4: 글자 포함", "--ask \"lot 처리를 고친다\" --ask-match 4", "3 에 더해 그 글자가 들어 있는 모든 이름을 찾는다(3글자 이상). 가장 넓고 관계없는 이름이 많이 섞인다. out/ask_trace.md 에서 무엇이 잡혔는지 본다"),
        ("--backups", "백업도 처리", "--backups keep", "skip(기본): 백업으로 보이는 폴더와 파일(bak, backup, 백업, 복사본, old 폴더, _old·날짜를 붙인 사본 등)을 처리 대상에서 빼고 out/backup_excluded.md 에 목록을 낸다. keep: 빼지 않는다"),
        ("--backups", "일부 백업만 뺌", "--backups keep --exclude Backup/*", "자동 판정이 맞지 않을 때: 판정을 끄고 뺄 곳을 직접 적는다"),
    ]),
    ("환경값", [
        ("--from-vs, --to-vs", "필수", "", "2005, 2008, 2010, 2012, 2013, 2015, 2017, 2019, 2022 가운데 원본과 대상. 대상이 원본보다 뒤여야 한다"),
        ("--cpp-standard", "C++17 로", "--cpp-standard c++17", "c++14(기본), c++17, c++20, c++latest. 대상이 2015 이상일 때만 뜻이 있다"),
        ("--cpp-standard", "C++20 으로", "--cpp-standard c++20", "c++20 이상이면 준수 모드가 함께 켜진다"),
        ("--from-cpp-standard", "원본이 이미 C++17", "--cpp-standard c++20 --from-cpp-standard c++17", "원본에서 이미 겪은 언어 표준 규칙을 끈다"),
        ("--platform", "x64 로 전환", "--platform x64", "keep(기본), x86, x64. x64 면 64비트 규칙이 켜진다"),
        ("--platform", "x86 을 명시", "--platform x86", "프로젝트 설정 안내에 x86 을 적는다. 64비트 규칙은 켜지지 않는다"),
        ("--conformance", "준수 모드 켬", "--conformance on", "off(기본), on. on 이면 /permissive- 에서 걸리는 규칙이 켜진다"),
        ("--charset", "유니코드로 전환", "--charset unicode", "keep(기본), mbcs, unicode"),
        ("--charset", "MBCS 를 명시", "--charset mbcs", "프로젝트 설정 안내에 멀티바이트를 적는다"),
        ("--deprecated", "POSIX 이름을 코드에서 고침", "--deprecated fix", "suppress(기본): 설정으로 경고를 끈다. fix: strdup -> _strdup 처럼 이름을 고친다"),
        ("--from-os, --to-os", "OS 판 올림", "--from-os \"Windows 7\" --to-os \"Windows 11\"", "선택. sLLM 요청의 [환경]과 보고서에 들어가고, 낮은 WINVER 를 대상 OS 의 값으로 올린다"),
        ("--to-os", "대상 OS 만", "--to-os \"Windows Server 2022\"", "원본을 모르면 대상만 줘도 된다"),
        ("--from-db, --to-db", "DB 판 올림", "--from-db \"Oracle 11g\" --to-db \"Oracle 19c\"", "선택. sLLM 요청의 [환경]과 보고서에 들어간다"),
    ]),
    ("요청", [
        ("--ask", "요청 하나", "--ask \"WriteLog 호출에 줄 번호 인자를 추가한다\"", "형식 없이 글로 적는다. sLLM 이 의도별로 나누고 도구가 대상을 찾는다"),
        ("--ask", "한 글에 여러 일", "--ask \"g_data 배열을 구조체로 바꾸고, 주석의 문구는 바꾸지 않는다\"", "수정, 배열 → 구조체, 조건이 섞여 있어도 된다"),
        ("--ask", "찾기만", "--ask \"strtok 을 쓰는 곳을 찾아 목록으로 낸다\"", "고치지 않고 out/found_*.md 에 목록만 낸다"),
        ("--ask", "요청 둘(따로 분석)", "--ask \"WriteLog 호출에 줄 번호 인자를 추가한다\" --ask \"g_data 배열을 구조체로 바꾼다\"", "옵션을 여러 번 주면 각각 따로 분석한다"),
        ("--ask-file", "긴 요청문", "--ask-file {ASKFILE}", "파일 전체가 요청 하나다. # 으로 시작하는 줄은 뺀다"),
        ("--request", "요청 파일", "--request {REQ}", "배열 → 구조체의 필드 이름을 직접 정할 때 등. 형식은 config/requests/EXAMPLE.json"),
        ("--request", "전문 버퍼의 필드 접근", "--request {REQ}", "features 에 {\"type\": \"buffer_fields\"}. 버퍼의 위치 접근(숫자 인덱스, 포인터 위치, 커서 증가) 가운데 기존 구조체의 필드와 위치·길이가 같은 것을 필드 접근으로 바꾼다. 버퍼와 전문 길이는 그대로다. 규칙만 쓴다"),
        ("--request", "지역 병렬 배열의 묶음", "--request {REQ}", "features 에 {\"type\": \"record_group\"}. 한 함수에서 같은 레코드 번호로 함께 쓰는 지역 배열을 구조체의 배열 하나로 바꾼다. 규칙만 쓴다"),
        ("--ask", "전문 버퍼와 병렬 배열(이름 없이)", "--ask \"전문 버퍼의 위치 접근과 병렬 배열을 구조체로 개선한다\"", "배열 → 구조체 의도로 분석되면 구조 분석이 탐지한 전체를 대상으로 한다. 확실하게 하려면 요청 파일로 준다"),
    ]),
    ("환경 호환성 항목의 처리 깊이", [
        ("--compat-llm", "1 (기본)", "--compat-llm 1", "기계적 변경만 한다. 규칙의 수정과 설정 처리까지다. 규칙이 못 고치는 것은 수동 검토 목록에 올린다. sLLM 을 부르지 않는다"),
        ("--compat-llm", "2", "--compat-llm 2", "1 에 더해, 선언을 읽어 판정하는 기계적 변환까지 한다(지역 char 배열에 쓰는 strcpy, strcat, sprintf 를 보안 CRT 함수로). sLLM 을 부르지 않는다. 조건은 22_추가_0.9.3.md"),
        ("--compat-llm", "3", "--compat-llm 3", "2 에 더해, 기계적 변경 뒤에 남은 항목을 sLLM 의 판단에 맡긴다: 고치지 않으면 컴파일되지 않는 것(없어진 gets, x64 의 SetWindowLong 등)과 남은 사용 중단 경고 줄(보안 CRT, Winsock). 도구가 확인할 수 있는 꼴의 수정만 받는다. 29_추가_0.10.3.md"),
        ("--impact", "limit: 범위 안에서 닫음", "--compat-llm 3 --impact limit",
         "다른 곳이 쓰는 선언(함수 머리, 전역, 매크로, 구조체)을 바꾼 sLLM 수정은 받지 않고, 선언을 바꾸지 말라고 다시 묻는다. 결과가 고친 곳 안에서 닫힌다"),
        ("--impact", "propagate: 영향받는 곳까지", "--compat-llm 3 --impact propagate",
         "선언을 바꾼 수정의 영향받는 곳(호출, 다른 선언, 정의)을 sLLM 이 함께 고친다. --only 범위 밖도 영향받는 줄만 고친다. 하나라도 못 고치면 처음 수정까지 모두 되돌린다. 결과는 out/impact.md"),
        ("--post-check", "빌드할 수 없는 PC", "--no-compile --post-check true",
         "컴파일로 확인할 수 없는 파일의 수정 범위 모두를 sLLM 이 재검토한다. 걸린 sLLM 수정은 오류를 붙여 한 번 더 고치게 한다. 호출이 늘어난다"),
        ("--force-fix", "정의를 못 찾아도 다시 물음", "--compat-llm 3 --force-fix true",
         "모델이 요청한 정의를 찾지 못한 지점을 수동 검토로 두지 않고, 그 이름에 기대지 않는 수정만 하라고 다시 묻는다. 받은 수정은 보고서 7절에 '근거 없이 강제 수정'으로 따로 센다"),
        ("--compat-llm", "3 에서 보안 CRT 변환만 뺌", "--compat-llm 3 --disable-rule R-T2-CRT-SECURE-LOCAL", "sLLM 에는 보내되 2단계의 보안 CRT 변환은 하지 않는다"),
    ]),
    ("sLLM 서버", [
        ("--llm-endpoint", "주소를 명령줄로", "--llm-endpoint http://10.0.0.5:8000/v1", "주지 않으면 환경변수 VUPDATE_LLM_ENDPOINT, 그다음 서버 설정의 값"),
        ("--server-config", "서버 설정 파일", "--server-config {SERVER}", "주소, 토큰 한도, 허용 동시 수 등. 주지 않으면 config/server.json"),
        ("--max-parallel", "동시 요청 수", "--max-parallel 4", "1~8. 서버 설정의 허용 동시 수를 넘지 못한다"),
        ("--max-calls", "호출 수 상한", "--max-calls 200", "다 쓰면 남은 작업을 대기로 두고 종료 코드 4 로 끝난다"),
        ("--no-llm", "sLLM 없이", "--no-llm", "규칙 수정만 한다. sLLM 대상은 수동 검토로 간다(요청문도 분석하지 못한다)"),
    ]),
    ("규칙", [
        ("--rules", "추가 규칙 파일", "--rules {RULES}", "제품별 변경을 규칙으로 더할 때. 주지 않으면 config/rules.json 이 있을 때 그것"),
        ("--disable-rule", "규칙 하나 끔", "--disable-rule R-T2-WINVER-OLD", "규칙 ID 는 vupdate rules 로 본다"),
        ("--disable-rule", "여럿 끔", "--disable-rule R-T2-WINVER-OLD,R-T1-TR1-NAMESPACE", "쉼표로 잇거나 옵션을 여러 번 준다"),
        ("--exceptions", "예외 파일", "--exceptions {EXC}", "끌 규칙, 제외할 파일과 줄, 프로젝트 고유 매크로. 형식은 config/EXAMPLE_exceptions.json"),
    ]),
    ("실행 제어", [
        ("--dry-run", "탐지만", "--dry-run", "S0~S2 만 하고 보고서를 낸다. 무엇이 걸리는지 먼저 볼 때"),
        ("--retry", "실패만 다시", "vupdate run --retry {RUN}", "끝난 실행의 out/retry_list.md 에서 '- 다시: 예'로 고른 주제만 sLLM 에 다시 묻는다. "
         "코멘트를 적으면 물음에 붙는다. 결과는 새 실행 폴더(기준 폴더 이름_r1)에 나온다. 기준 폴더는 바꾸지 않는다"),
        ("--retry", "목록을 다른 곳에 두었을 때", "vupdate run --retry {RUN} --retry-list D:\\work\\retry_list.md", "고친 목록 파일을 직접 준다"),
        ("--retry", "예산을 다시 주고", "vupdate run --retry {RUN} --max-calls 200", "--max-calls 는 이번 재처리에서 새로 보낼 호출 수다"),
    ]),
    ("컴파일 검사", [
        ("--no-compile", "검사하지 않음", "--no-compile", "컴파일러가 있어도 파일 단위 컴파일 검사(L3)를 하지 않는다"),
        ("--compile-parallel", "동시 수", "--compile-parallel 4", "0 은 CPU 수에 맞춘다(기본)"),
        ("--vs-path", "Visual Studio 위치", "--vs-path \"C:\\Program Files\\Microsoft Visual Studio\\2022\\Professional\"", "자동 탐지가 틀릴 때. 환경변수 VUPDATE_VS_PATH 도 된다"),
        ("--sdk-path", "Windows SDK 위치", "--sdk-path \"C:\\Program Files (x86)\\Windows Kits\\10\"", "환경변수 VUPDATE_SDK_PATH 도 된다"),
    ]),
    ("그 밖의 명령", [
        ("rules", "이 환경값에서 켜지는 규칙", "vupdate rules --from-vs 2010 --to-vs 2022", "run 과 같은 환경값 옵션을 받는다"),
        ("rules", "단계에 따라 켜지는 규칙까지", "vupdate rules --from-vs 2010 --to-vs 2022 --compat-llm 2", "2 이상에서 켜지는 규칙(R-T2-CRT-SECURE-LOCAL)이 켜짐으로 나온다"),
        ("rules", "변경 항목과 처리 방식의 표", "vupdate rules --coverage", ""),
        ("rules", "규칙의 시험 예 실행", "vupdate rules --test", ""),
        ("preflight", "환경 점검만", "vupdate preflight --package {PKG}", "컴파일러, SDK, 인코딩, 서버 연결을 본다"),
        ("status", "진행 상태", "vupdate status --run {RUN}", ""),
        ("llmcheck", "서버 점검", "vupdate llmcheck --llm-endpoint http://10.0.0.5:8000/v1", "실제 서버가 이 도구가 기대하는 대로 답하는지 본다"),
        ("selftest", "설치 확인", "vupdate selftest", "샘플 패키지와 모의 sLLM 으로 전 단계를 돌린다"),
        ("examples", "이 목록", "vupdate examples", "--md 를 주면 마크다운으로 낸다"),
        ("--version", "판 확인", "vupdate --version", ""),
    ]),
    ("함께 쓰는 조합", [
        ("처음 돌릴 때", "탐지만 먼저", "--dry-run", "보고서로 규모를 본 뒤 옵션 없이 다시 돌린다"),
        ("요청문", "분석을 확인하고 수정", "--ask \"WriteLog 호출에 줄 번호 인자를 추가한다\"", "out/ask_trace.md 를 본다. 이름을 잘못 잡았으면 retry_list.md 의 F5 주제에 바꾼 요청문을 코멘트로 적어 --retry"),
        ("구조 분석", "탐지 결과를 먼저 봄", "--request {REQ} --dry-run", "탐지 결과를 먼저 본다. 구조 분석의 결과는 실행 뒤 out/struct_scan.md 에 버퍼별 문장 표와 병렬 배열 묶음으로 나온다"),
        ("호출을 나눠 보낼 때", "예산과 재처리", "--compat-llm 3 --max-calls 100", "종료 코드 4 면 retry_list.md 의 F1(보내지 못함)에 '예'를 적고 vupdate run --retry 실행폴더 --max-calls 100 을 되풀이한다"),
        ("x64 전환", "64비트 규칙과 sLLM", "--platform x64 --compat-llm 3", "SetWindowLong 계열은 3단계에서 sLLM 에 간다. 1, 2단계면 수동 검토 목록에 올린다"),
        ("컴파일러가 없는 PC", "정적 검사까지만", "--no-compile", "검증 수준이 L2 까지다"),
    ]),
]


def _ex_show(cmd):
    """자리표시를 예시 경로로 바꾼다."""
    for k, v in EX_PATHS.items():
        cmd = cmd.replace("{%s}" % k, v)
    return cmd


def _ex_full(cmd):
    """표의 명령을 전체 명령으로 만든다(자리표시는 그대로 둔다)."""
    return cmd if cmd.startswith("vupdate") else (EX_BASE + (" " + cmd if cmd else ""))


def usage_text(md=False):
    """옵션별 사용 예를 글로 만든다. md 면 마크다운 표."""
    L = []
    if md:
        L += ["아래 표의 \"기본\"은 이 명령이다.", "", "```", _ex_show(EX_BASE), "```", ""]
        for title, rows in USAGE:
            L += ["### %s" % title, "", "| 옵션 | 경우 | 명령 | 뜻 |", "|---|---|---|---|"]
            for opt, case, cmd, note in rows:
                shown = _ex_show(cmd) if cmd.startswith("vupdate") else ("기본" + (" " + _ex_show(cmd) if cmd else ""))
                L.append("| %s | %s | `%s` | %s |" % ("`%s`" % opt if (opt.startswith("-") or re.match(r"^[a-z]+$", opt)) else opt, case,
                                                    shown.replace("|", "\\|"), note.replace("|", "\\|")))
            L.append("")
        return "\n".join(L)
    L += ["[기본 명령]  아래에서 \"기본\"은 이 명령이다.", "  " + _ex_show(EX_BASE), ""]
    for title, rows in USAGE:
        L.append("[%s]" % title)
        for opt, case, cmd, note in rows:
            shown = _ex_show(cmd) if cmd.startswith("vupdate") else ("기본" + (" " + _ex_show(cmd) if cmd else ""))
            L.append("  %-20s %s" % (opt, case))
            L.append("      %s" % shown)
            if note:
                L.append("      : %s" % note)
        L.append("")
    return "\n".join(L)


def cmd_examples(args):
    print(usage_text(md=bool(getattr(args, "md", False))))
    return EXIT_OK


def build_parser():
    p = argparse.ArgumentParser(prog=APP, description="C++ 버전 업데이트 대응 자동화 %s" % VERSION)
    p.add_argument("--version", action="version", version="%s %s" % (APP, VERSION))
    p.add_argument("--console-encoding", help="콘솔 출력 인코딩(예: utf-8). 생략하면 시스템 기본값")
    p.add_argument("--verbose", action="store_true", help="콘솔에도 상세(DEBUG) 로그 출력")
    sub = p.add_subparsers(dest="cmd")

    r = sub.add_parser("run", help="패키지 하나를 처리한다", epilog="옵션별 사용 예는 'vupdate examples' 로 본다.")
    r.add_argument("--package", help="대상 패키지 폴더")
    r.add_argument("--from-vs", dest="from_vs", help="원본 VS 제품 연도(예: 2008)")
    r.add_argument("--to-vs", dest="to_vs", help="대상 VS 제품 연도(예: 2022)")
    r.add_argument("--cpp-standard", dest="cpp_standard", help="C++ 언어 표준(c++14, c++17, c++20). 기본 c++14")
    r.add_argument("--platform", help="대상 플랫폼(keep, x86, x64). 기본 keep. x64 면 64비트 규칙이 켜진다")
    r.add_argument("--conformance", help="준수 모드 /permissive- (off, on). 기본 off")
    r.add_argument("--charset", help="문자셋(keep, mbcs, unicode). 기본 keep")
    r.add_argument("--deprecated", help="사용 중단 경고 처리(suppress: 설정으로 끈다, fix: 코드를 고친다). 기본 suppress")
    r.add_argument("--from-os", dest="from_os", metavar="\"이름 판\"", help="원본 OS(선택). 예: \"Windows 7\"")
    r.add_argument("--to-os", dest="to_os", metavar="\"이름 판\"",
                   help="대상 OS(선택). 예: \"Windows 11\". 주면 sLLM 요청의 [환경]과 보고서에 들어가고, 낮은 WINVER 를 이 OS 의 값으로 올린다")
    r.add_argument("--from-db", dest="from_db", metavar="\"이름 판\"", help="원본 DB(선택). 예: \"Oracle 11g\"")
    r.add_argument("--to-db", dest="to_db", metavar="\"이름 판\"",
                   help="대상 DB(선택). 예: \"Oracle 19c\". 주면 sLLM 요청의 [환경]과 보고서에 들어간다. 규칙의 조건(when 의 db)으로도 쓸 수 있다")
    r.add_argument("--request", help="요청사항(파일 경로 또는 config/requests 안의 이름)")
    r.add_argument("--ask", action="append", metavar="\"요청문\"",
                   help="요청문. 정해진 형식 없이 하려는 일을 글로 적는다(예: \"WriteLog 호출에 줄 번호 인자를 추가하고 g_data 배열을 구조체로 바꾼다\"). "
                        "글을 그대로 sLLM 에 보내 의도별로 나누고, 그 결과로 코드에서 대상을 찾아 의도별로 수정 요청을 보낸다. "
                        "분석 결과는 out/ask_plan.json 에 남는다. 여러 번 줄 수 있다(각각 따로 분석한다)")
    r.add_argument("--ask-file", dest="ask_file", help="요청문 파일. 파일 전체를 요청 하나로 본다(# 으로 시작하는 줄은 뺀다)")
    r.add_argument("--from-cpp-standard", dest="from_cpp_standard",
                   help="원본 쪽 C++ 언어 표준(예: c++17). 주면 원본에서 이미 겪은 언어 표준 규칙을 끈다")
    r.add_argument("--exceptions", help="예외 파일(끌 규칙, 제외할 파일과 줄, 고유 매크로). 예: config/EXAMPLE_exceptions.json")
    r.add_argument("--disable-rule", dest="disable_rule", action="append", metavar="규칙ID",
                   help="이 규칙을 끈다. 여러 번 주거나 쉼표로 잇는다")
    r.add_argument("--only", action="append", metavar="패턴",
                   help="처리할 파일 범위. 패키지 기준 경로의 와일드카드. 여러 번 또는 쉼표로. 예: Src/Net/*")
    r.add_argument("--exclude", action="append", metavar="패턴", help="처리에서 뺄 파일 범위. 예: ThirdParty/*")
    r.add_argument("--ask-match", dest="ask_match", default=None, metavar="1|2|3|4",
                   help="요청문의 이름을 코드에서 찾는 범위. 1(기본): 정확히 같은 이름만. 2: 대소문자만 다른 이름까지(tc -> TC). "
                        "3: 그 낱말이 든 모든 이름까지(tc -> szTc, m_nTc, MES_TC. 낱말 검색도 함수 이름에서 모든 이름으로 넓어진다). "
                        "4: 그 글자가 들어 있는 모든 이름까지. 넓힐수록 관계없는 이름이 섞인다. 무엇이 잡혔는지 out/ask_trace.md 에서 본다")
    r.add_argument("--impact", dest="impact", choices=["report", "limit", "propagate"], default=None,
                   help="수정의 영향도. 수정 전후의 선언(함수 머리, 전역 변수, 매크로, 구조체)을 견주어 인터페이스 변경을 판정한다. "
                        "report(기본): 받고 out/impact.md 에 목록만 낸다. limit: 사이드이펙트(다른 곳이 쓰는 선언의 변경)를 만드는 sLLM 수정은 넣지 않는다. "
                        "선언을 바꾸지 않는 방법으로 다시 묻고, 안 되면 고치지 않고 수동 검토와 보고서에 남긴다. "
                        "propagate: 사이드이펙트가 난 곳(호출, 선언, 정의)까지 sLLM 이 함께 고친다. --only 범위 밖 파일도 영향받는 줄만 고친다. "
                        "하나라도 못 고치면 처음 수정까지 모두 되돌린다. "
                        "패키지 밖에서 쓰는 선언(dllexport, extern \"C\", .def), 같은 이름이 여러 곳인 것, 고칠 수 없는 파일은 전파하지 않고 막는다")
    r.add_argument("--post-check", dest="post_check", choices=["false", "true"], default=None,
                   help="수정 뒤 검사. 컴파일 검사를 할 수 없는 파일(컴파일러 없음, 원본이 헤더를 못 엶, 헤더 파일)의 수정 범위 모두를 sLLM 이 재검토한다. "
                        "false(기본): 하지 않는다. 컴파일할 수 있는 파일은 옵션과 관계없이 병합 결과를 미리 컴파일한다. "
                        "검사에서 걸린 sLLM 수정은 옵션과 관계없이 오류를 붙여 한 번 더 고치게 하고, 또 걸리면 빼고 수동 검토로 둔다")
    r.add_argument("--force-fix", dest="force_fix", choices=["false", "true"], default=None,
                   help="모델이 요청한 정의(NEED_CONTEXT)를 도구가 찾지 못했을 때. false(기본): 수동 검토로 둔다. "
                        "true: 정의가 없다고 알리고 그 이름의 타입·크기·필드에 기대지 않는 수정만 하라고 다시 묻는다. "
                        "그 이름에 sizeof·필드 접근·캐스팅을 새로 붙인 수정은 받지 않고, 받은 수정은 '근거 없이 강제 수정'으로 표시한다. "
                        "구조 분석과 보안 CRT 변환의 근거 검사는 바꾸지 않는다")
    r.add_argument("--backups", choices=["skip", "keep"], default=None,
                   help="백업으로 보이는 폴더와 파일(bak, backup, 백업, 복사본, old 폴더, _old·날짜를 붙인 사본 등)의 처리. "
                        "skip(기본): 처리 대상에서 빼고 out/backup_excluded.md 에 목록을 낸다. keep: 빼지 않는다")
    r.add_argument("--server-config", dest="server_config", help="서버 설정 파일. 기본 config/server.json")
    r.add_argument("--rules", help="추가 규칙 파일. 기본 config/rules.json")
    r.add_argument("--llm-endpoint", dest="llm_endpoint",
                   help="sLLM 주소. 없으면 환경변수 VUPDATE_LLM_ENDPOINT, 그다음 서버 설정의 값")
    r.add_argument("--max-parallel", dest="max_parallel", type=int,
                   help="sLLM 동시 요청 수. 서버 설정의 허용 동시 수(llm.max_parallel) 이하로만 적용된다")
    r.add_argument("--max-calls", dest="max_calls", type=int,
                   help="이번 실행에서 sLLM 에 보낼 호출 수의 상한. 다 쓰면 남은 작업을 대기로 두고 끝낸다(종료 코드 4). "
                        "남은 것은 out/retry_list.md 의 F1 로 오르고 --retry 로 보낸다")
    r.add_argument("--out", help="실행 폴더를 만들 위치. 기본 ./runs")
    r.add_argument("--dry-run", dest="dry_run", action="store_true", help="탐지까지만 수행(S0~S2)하고 보고")
    r.add_argument("--retry", help="(0.14.0) 끝난 실행 폴더. 그 실행의 out/retry_list.md 에서 '- 다시: 예'로 고른 실패 주제만 sLLM 에 다시 묻는다. "
                        "결과는 새 실행 폴더(기준 폴더 이름_r1, _r2 …)에 나온다. 패키지, 환경값, 요청, 옵션은 기준 실행의 값을 쓴다"
                        "(바꿀 수 있는 것: --max-calls, --max-parallel, --compile-parallel, --llm-endpoint. "
                        "--impact, --force-fix 는 다시 묻는 곳에만 쓴다(설정 때문에 막힌 F6 주제). "
                        "스냅샷은 원본 패키지에서 다시 만든다(원본이 바뀌었으면 재처리하지 않는다))")
    r.add_argument("--retry-list", dest="retry_list", help="고친 재처리 목록 파일. 기본은 --retry 폴더의 out/retry_list.md")
    r.add_argument("--no-compile", dest="no_compile", action="store_true", help="컴파일 검사를 하지 않음")
    r.add_argument("--no-llm", dest="no_llm", action="store_true",
                   help="sLLM 을 쓰지 않는다. 규칙 수정만 하고 sLLM 대상은 수동 검토로 보낸다(요청문도 분석하지 못한다)")
    r.add_argument("--compat-llm", dest="compat_llm", nargs="?", const="(값 없음)", default=None, metavar="1|2|3",
                   help="환경 호환성 항목의 처리 깊이. 위 단계는 아래 단계의 일을 모두 한다. 1(기본): 기계적 변경만 한다(규칙의 수정과 설정 처리). "
                        "규칙이 고치지 못한 것은 수동 검토 목록에 올린다. 2: 1 에 더해, 선언을 읽어 판정하는 기계적 변환까지 한다"
                        "(같은 함수의 char 지역 배열에 쓰는 strcpy, strcat, sprintf 를 보안 CRT 함수로. sLLM 을 쓰지 않는다). "
                        "3: 2 에 더해, 기계적 변경 뒤에 남은 항목을 sLLM 의 판단에 맡긴다(고치지 않으면 컴파일되지 않는 것: 없어진 gets, x64 의 SetWindowLong 등. "
                        "그리고 남은 사용 중단 경고 줄: 보안 CRT, Winsock). 3 은 호출이 늘 수 있으니 --max-calls 와 함께 쓴다")
    r.add_argument("--compile-parallel", dest="compile_parallel", type=int,
                   help="컴파일 검사 동시 수. 0 은 CPU 수에 맞춤(기본)")
    r.add_argument("--vs-path", dest="vs_path",
                   help="Visual Studio 설치 폴더 직접 지정(자동 탐지가 틀릴 때). 환경변수 VUPDATE_VS_PATH 도 된다")
    r.add_argument("--sdk-path", dest="sdk_path",
                   help="Windows SDK 폴더 직접 지정(예: ...\\Windows Kits\\10 또는 그 아래의 판 폴더). 환경변수 VUPDATE_SDK_PATH 도 된다")
    r.set_defaults(func=cmd_run)

    f = sub.add_parser("preflight", help="환경 점검만 수행한다(03_확인사항 자동화)")
    f.add_argument("--package", required=True, help="대상 패키지 폴더")
    f.add_argument("--out", help="실행 폴더를 만들 위치. 기본 ./runs")
    f.add_argument("--server-config", dest="server_config")
    f.add_argument("--vs-path", dest="vs_path", help="Visual Studio 설치 폴더 직접 지정(환경변수 VUPDATE_VS_PATH 도 된다)")
    f.add_argument("--sdk-path", dest="sdk_path", help="Windows SDK 폴더 직접 지정(환경변수 VUPDATE_SDK_PATH 도 된다)")
    f.set_defaults(func=cmd_preflight)

    s = sub.add_parser("status", help="실행 폴더의 진행 상태를 본다")
    s.add_argument("--run", required=True, help="실행 폴더")
    s.set_defaults(func=cmd_status)

    u = sub.add_parser("rules", help="규칙 목록을 본다")
    u.add_argument("--rules", help="추가 규칙 파일")
    u.add_argument("--from-vs", dest="from_vs", help="원본 VS 제품 연도")
    u.add_argument("--to-vs", dest="to_vs", help="대상 VS 제품 연도")
    u.add_argument("--cpp-standard", dest="cpp_standard")
    u.add_argument("--from-cpp-standard", dest="from_cpp_standard")
    u.add_argument("--platform")
    u.add_argument("--conformance")
    u.add_argument("--charset")
    u.add_argument("--deprecated")
    u.add_argument("--from-os", dest="from_os")
    u.add_argument("--to-os", dest="to_os")
    u.add_argument("--from-db", dest="from_db")
    u.add_argument("--to-db", dest="to_db")
    u.add_argument("--compat-llm", dest="compat_llm", metavar="1|2|3", help="환경 호환성 항목의 처리 깊이(run 과 같다). 2 이상이면 켜지는 규칙이 있다")
    u.add_argument("--coverage", action="store_true", help="알려진 변경 항목과 처리 방식의 표를 낸다")
    u.add_argument("--test", action="store_true", help="규칙에 붙은 시험 예(잡아야 하는 코드, 잡지 말아야 하는 코드)를 돌린다")
    u.set_defaults(func=cmd_rules)

    c = sub.add_parser("llmcheck", help="실제 sLLM 서버가 이 도구가 기대하는 대로 답하는지 점검한다")
    c.add_argument("--llm-endpoint", dest="llm_endpoint", help="sLLM 주소. 없으면 환경변수 VUPDATE_LLM_ENDPOINT, 서버 설정")
    c.add_argument("--server-config", dest="server_config")
    c.add_argument("--out", help="결과 폴더를 만들 위치. 기본 ./runs")
    c.add_argument("--skip-over-limit", dest="skip_over_limit", action="store_true",
                   help="한도를 일부러 넘기는 요청을 보내지 않는다")
    c.set_defaults(func=cmd_llmcheck)


    x = sub.add_parser("examples", help="옵션별 사용 예를 본다")
    x.add_argument("--md", action="store_true", help="마크다운 표로 낸다(문서 23 의 본문)")
    x.set_defaults(func=cmd_examples)

    t = sub.add_parser("selftest", help="설치 확인용 자체 시험(샘플 패키지 + 모의 sLLM)")
    t.add_argument("--dir", help="작업 폴더. 생략하면 임시 폴더")
    t.set_defaults(func=cmd_selftest)
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        try:
            if args.console_encoding:
                stream.reconfigure(encoding=args.console_encoding, errors="replace")
            else:
                stream.reconfigure(errors="replace")
        except Exception:
            pass
    _SINK.console_debug = bool(args.verbose)
    if not getattr(args, "func", None):
        parser.print_help()
        return EXIT_INPUT
    try:
        return args.func(args)
    except UserInputError as e:
        LOGA.error("입력 오류: %s" % e)
        return EXIT_INPUT
    except KeyboardInterrupt:
        LOGA.error("사용자가 중단했습니다")
        return EXIT_FAIL
    except Exception:
        LOGA.exception("예상하지 못한 오류")
        return EXIT_FAIL
    finally:
        _CASES.close()
        _SINK.close()


if __name__ == "__main__":
    sys.exit(main())
