-- 일반 Lua 프로그램: 문자열 서식, 표, 정렬, 파일 입출력, os, 수학, 오류 처리를 고루 쓴다
local t = {}
for i = 1, 200 do t[i] = (i * 7919) % 1000 + i / 8 end
table.sort(t)
print(string.format("%d %.3f %g %s %5.2f %x %o %e", #t, t[1], t[#t], tostring(t[100]), 3.14159, 255, 8, 12345.678))
print(string.format("%-10s|%10s|%q", "left", "right", "a\"b\n"))
local words = {}
for w in string.gmatch("the quick brown fox jumps over the lazy dog the end", "%a+") do words[w] = (words[w] or 0) + 1 end
local keys = {} for k in pairs(words) do keys[#keys + 1] = k end table.sort(keys)
for _, k in ipairs(keys) do io.write(k, "=", words[k], " ") end print()
print(string.rep("ab", 5, ""), string.upper("MiXeD"), string.lower("MiXeD"), ("hello"):sub(2, 4), ("x"):byte(), string.char(72, 105))
print(string.gsub("hello world", "o", "0"), string.find("hello world", "wor"), string.match("key=value", "(%w+)=(%w+)"))
local name = os.tmpname()
local f = assert(io.open(name, "w")) for i = 1, 50 do f:write(i, "\t", i * i, "\n") end f:close()
local sum = 0 for line in io.lines(name) do local a, b = line:match("(%d+)\t(%d+)") sum = sum + a + b end
print("file sum", sum) os.remove(name)
print(math.floor(-3.5), math.ceil(-3.5), math.max(3, 9, 1), math.fmod(7, 3), math.sqrt(144), math.huge > 1e308, tostring(1/0))
print(pcall(function() error("boom") end))
print(select("#", 1, 2, 3), unpack({ 4, 5, 6 }))
local co = coroutine.create(function(a) local b = coroutine.yield(a + 1) return b * 2 end)
print(coroutine.resume(co, 1)) print(coroutine.resume(co, 10))
print(tonumber("0x1F"), tonumber("  42  "), tonumber("1e3"), tostring(nil), type(print))
print(os.date("!%Y-%m-%d", 0), os.time({ year = 2000, month = 1, day = 1, hour = 12 }) ~= nil, os.getenv("HOME") ~= nil)
local big = {} for i = 1, 10000 do big[#big + 1] = tostring(i) end print(#table.concat(big, ","))
print(string.format("%5.1f%%", 99.5), string.format("%c%c", 79, 75), string.format("%10.4s|", "abcdefgh"))
