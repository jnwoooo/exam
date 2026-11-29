#!/bin/bash
H=$(cd $(dirname $0) && pwd)
# 사용: beh.sh <꼬리표 또는 orig>  (먼저 python mkpkg.py pkg, python study.py <vupdate 폴더> out <꼬리표> [propagate])
# 원본 또는 그 판의 결과를 driver.cpp 와 함께 g++ 로 빌드해 실행 출력을 out.txt 에 남긴다(시험 전용, Linux)
t=$1; d=/tmp/beh08_$t; rm -rf $d; mkdir -p $d
src=$H/pkg
cp -r $src/* $d/
if [ "$t" != orig ]; then ch=$(ls -d $H/out/$t/runs/pkg/*/out/changed); cp -r $ch/* $d/; fi
for f in $(find $d -name "*.cpp" -o -name "*.h"); do sed -i 's/\r$//' $f; done
ok=1
g++ -w -DMES -include $H/shim.h -I$d/MesApp/Inc -o $d/t_mes $H/driver.cpp $d/MesApp/Src/*.cpp 2>$d/err_mes.txt || { echo "[$t] MES 컴파일 실패"; head -5 $d/err_mes.txt; ok=0; }
g++ -w -DPLC -include $H/shim.h -I$d/PlcApp/Inc -I$d/Common -o $d/t_plc $H/driver.cpp $d/PlcApp/Src/*.cpp 2>$d/err_plc.txt || { echo "[$t] PLC 컴파일 실패"; head -5 $d/err_plc.txt; ok=0; }
[ $ok = 1 ] || exit 0
{ $d/t_mes; $d/t_plc; } > $d/out.txt; echo "[$t]"; cat $d/out.txt
