-- Ghost Stage Shuffle for UE4SS 4.0.0. Loaded once per game process.
local function report(text) print("[GhostStageShuffle] " .. text .. "\n") end
if type(package) ~= "table" or type(package.loadlib) ~= "function" then
    report("Lua native modules unavailable")
    return
end
local source = debug and debug.getinfo and debug.getinfo(1,"S").source or ""
local parent = source:match("^@(.+)[/\\][^/\\]+$")
if not parent and package.searchpath then
    local path = package.searchpath("GhostStageShuffle",package.cpath)
    parent = path and path:match("^(.+)[/\\][^/\\]+$")
end
if not parent then report("Cannot locate the mod folder") return end
local start,why=package.loadlib(parent.."/GhostStageShuffle.dll","StartShuffle")
if not start then report("Module load failed: "..tostring(why)) return end
local ok,err=pcall(start)
if not ok then report("Module start failed: "..tostring(err)) return end
report("Startup finished. Check the latest JSONL in %LOCALAPPDATA%/GhostStageShuffle/Logs for ready or an error.")
