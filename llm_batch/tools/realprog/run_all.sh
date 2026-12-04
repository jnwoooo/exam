#!/bin/bash
# (0.16.20) 일반 프로그램(실제 공개 코드) 시험. 문서 91. 사용: run_all.sh <vupdate.py 폴더> <작업 폴더>
# 받는 코드: microsoft/VCSamples(VC2008Samples), zeux/pugixml v0.9, jbeder/yaml-cpp release-0.2.5, lua/lua v5.1.1 (GitHub)
# 필요: git, python3, g++, gcc. 변환 전후를 g++ 로 빌드해 실행 출력을 견준다(MSVC 전용 이름은 msvc_shim.h 로 흉내)
set -e
V=$(cd "$1" && pwd); W=$2; H=$(cd "$(dirname "$0")" && pwd); mkdir -p $W; cd $W
[ -d vcs ] || { git clone -q --depth 1 --filter=blob:none --sparse https://github.com/microsoft/VCSamples.git vcs; (cd vcs && git sparse-checkout set VC2008Samples/MFC VC2008Samples/crt VC2008Samples/OS VC2008Samples/Language VC2008Samples/International); }
[ -d pugixml ] || git clone -q --depth 1 --branch v0.9 https://github.com/zeux/pugixml.git pugixml
[ -d yaml-cpp ] || git clone -q --depth 1 --branch release-0.2.5 https://github.com/jbeder/yaml-cpp.git yaml-cpp
[ -d lua ] || git clone -q --depth 1 --branch v5.1.1 https://github.com/lua/lua.git lua
python3 $H/realrun.py $V vcs/VC2008Samples rr_vcs to_cpp=c++17 cl=1 | tail -1
python3 $H/realrun.py $V vcs/VC2008Samples rr_vcs26 to_vs=2026 to_cpp=c++20 platform=x64 "to_os=Windows 10" cl=1 | tail -1
for n in pugixml yaml-cpp lua; do python3 $H/realrun.py $V $n rr_$n to_cpp=c++17 cl=1 | tail -1; rm -rf oa_$n; cp -r $n oa_$n; cp -r rr_$n/runs/*/*/out/changed/. oa_$n/ 2>/dev/null || true; done
P="-w -O1 -fcheck-new -D_GLIBCXX_USE_CXX11_ABI=0 -Isrc"
(cd pugixml && g++ -std=c++98 $P -include unistd.h src/*.cpp tests/*.cpp -o ../pugi_b && ../pugi_b > ../pugi_b.txt)
for s in c++17 c++20; do (cd oa_pugixml && g++ -std=$s $P -include $H/msvc_shim.h src/*.cpp tests/*.cpp -o ../pugi_a && ../pugi_a > ../pugi_a_$s.txt); cmp pugi_b.txt pugi_a_$s.txt && echo "pugixml $s: $(tail -1 pugi_a_$s.txt) 출력 같음"; done
(cd yaml-cpp && g++ -std=c++98 -w -O1 -Iinclude src/*.cpp test/*.cpp -o ../yaml_b && ../yaml_b > ../yaml_b.txt || true)
(cd oa_yaml-cpp && g++ -std=c++17 -w -O1 -Iinclude src/*.cpp test/*.cpp -o ../yaml_a && ../yaml_a > ../yaml_a.txt || true); cmp yaml_b.txt yaml_a.txt && echo "yaml-cpp: 출력 같음"
L=$(cd lua && ls *.c | grep -v -E '^(luac|ltests|print)\.c$' | tr '\n' ' ')
(cd lua && gcc -std=gnu99 -O1 -w -DLUA_USE_POSIX -o ../lua_b $L -lm); (cd oa_lua && gcc -std=gnu99 -O1 -w -DLUA_USE_POSIX -include $H/msvc_shim.h -o ../lua_a $L -lm)
./lua_b $H/prog.lua > lua_b.txt; ./lua_a $H/prog.lua > lua_a.txt; cmp lua_b.txt lua_a.txt && echo "lua: 출력 같음"
