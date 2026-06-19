--[[
    LURAPH UNIVERSAL CAPTURE - by @skixzs
    discord.gg/g8HCzxnh8
    
    Works on ANY Luraph-protected script.
    Searches: CoreGui, PlayerGui, gethui()
    
    1. Execute THIS script first
    2. Execute the Luraph-protected script
    3. Wait for auto-kick or check files manually
]]

print("[discord.gg/g8HCzxnh8] @skixzs")
print("[Phase 0] Hooking loadstring + HttpGet...")

writefile('logged.txt', '-- LURAPH CAPTURE LOG\n')
writefile('ui_snapshot.txt', '')

local CONFIG = {
    WAIT_TIME = 45,
    MIN_DESCENDANTS = 20,
    CLICK_DELAY = 0.2,
    LOAD_WAIT = 3,
    AUTO_KICK = true,
}

-- loadstring + HttpGet hooks (safe - these are function hooks, not metamethods)
local lsCount = 0
local httpCount = 0

pcall(function()
    local oldLS = clonefunction(loadstring)
    hookfunction(loadstring, newcclosure(function(src, ...)
        if type(src) == "string" and #src > 50 then
            lsCount = lsCount + 1
            local fname = "loadstring_" .. lsCount .. ".lua"
            pcall(function() writefile(fname, src) end)
            
            local preview = src:sub(1, 80):gsub("\n", " ")
            local key = src:match('script_key%s*=%s*"([^"]+)"') or ""
            
            appendfile('logged.txt', '[LOADSTRING] #' .. lsCount .. ' | ' .. #src .. ' chars | ' .. fname .. '\n')
            if key ~= "" then
                appendfile('logged.txt', '[SCRIPT_KEY] ' .. key .. '\n')
            end
            appendfile('logged.txt', '[PREVIEW] ' .. preview .. '\n')
            
            print("[Capture] loadstring #" .. lsCount .. " -> " .. fname .. " (" .. #src .. " chars)")
        end
        return oldLS(src, ...)
    end))
    print("[+] loadstring hooked")
end)

pcall(function()
    local oldHttp = clonefunction(game.HttpGet)
    hookfunction(game.HttpGet, newcclosure(function(self, url, ...)
        if type(url) == "string" then
            httpCount = httpCount + 1
            appendfile('logged.txt', '[HTTPGET] #' .. httpCount .. ' | ' .. url .. '\n')
            print("[Capture] HttpGet #" .. httpCount .. " -> " .. url)
            
            local result = oldHttp(self, url, ...)
            if type(result) == "string" and #result > 50 then
                local fname = "httpget_" .. httpCount .. ".lua"
                pcall(function() writefile(fname, result) end)
                appendfile('logged.txt', '[HTTPGET_SAVED] ' .. fname .. ' | ' .. #result .. ' chars\n')
                print("[Capture] Saved response -> " .. fname .. " (" .. #result .. " chars)")
            end
            return result
        end
        return oldHttp(self, url, ...)
    end))
    print("[+] HttpGet hooked")
end)

pcall(function()
    local oldHttpS = clonefunction(game.HttpGetAsync)
    hookfunction(game.HttpGetAsync, newcclosure(function(self, url, ...)
        if type(url) == "string" then
            httpCount = httpCount + 1
            appendfile('logged.txt', '[HTTPGET_ASYNC] #' .. httpCount .. ' | ' .. url .. '\n')
            local result = oldHttpS(self, url, ...)
            if type(result) == "string" and #result > 50 then
                pcall(function() writefile("httpget_" .. httpCount .. ".lua", result) end)
            end
            return result
        end
        return oldHttpS(self, url, ...)
    end))
    print("[+] HttpGetAsync hooked")
end)

print("[Phase 0] Hooks ready - these are safe, won't trigger Luraph anti-tamper")
print("[Phase 1] Execute your Luraph script now!")

local function fv(v)
    local t = typeof(v)
    if t == "Instance" then local ok,r = pcall(function() return v:GetFullName() end) return ok and r or tostring(v)
    elseif t == "string" then return '"'..v..'"'
    elseif t == "UDim2" then return "UDim2.new("..tostring(v):gsub('[{}]','')..")"
    elseif t == "Vector3" then return "Vector3.new("..v.X..", "..v.Y..", "..v.Z..")"
    elseif t == "Vector2" then return "Vector2.new("..v.X..", "..v.Y..")"
    elseif t == "Color3" then return "Color3.new("..v.R..", "..v.G..", "..v.B..")"
    elseif t == "CFrame" then return "CFrame.new("..tostring(v)..")"
    elseif t == "UDim" then return "UDim.new("..v.Scale..", "..v.Offset..")"
    elseif t == "EnumItem" then return tostring(v)
    elseif type(v) == "boolean" or type(v) == "number" then return tostring(v)
    elseif type(v) == "table" then
        local parts = {}
        for k, val in pairs(v) do
            if #parts > 8 then break end
            table.insert(parts, tostring(k).."="..tostring(val))
        end
        return "{"..table.concat(parts, ", ").."}"
    else return tostring(v) end
end

task.spawn(function()
    local cg = game:GetService("CoreGui")
    local pg = game:GetService("Players").LocalPlayer:WaitForChild("PlayerGui")
    local hui = nil
    pcall(function() hui = gethui() end)

    -- Snapshot existing GUIs
    local existing = {}
    for _, c in ipairs(cg:GetChildren()) do existing[c] = true end
    for _, c in ipairs(pg:GetChildren()) do existing[c] = true end
    if hui then for _, c in ipairs(hui:GetChildren()) do existing[c] = true end end

    -- Wait for new GUIs
    local hub = nil
    local hubLoc = ""
    for i = 1, CONFIG.WAIT_TIME do
        task.wait(1)
        if i % 5 == 0 then print("[Phase 1] Waiting... ("..i.."s)") end

        local locations = {{cg, "CoreGui"}, {pg, "PlayerGui"}}
        if hui then table.insert(locations, {hui, "HiddenUI"}) end

        for _, loc in ipairs(locations) do
            for _, child in ipairs(loc[1]:GetChildren()) do
                if not existing[child] and child:IsA("ScreenGui") then
                    if #child:GetDescendants() >= CONFIG.MIN_DESCENDANTS then
                        if not hub or #child:GetDescendants() > #hub:GetDescendants() then
                            hub = child
                            hubLoc = loc[2]
                        end
                    end
                end
            end
        end
        if hub then break end
    end

    if not hub then
        print("[!] No new GUI found after "..CONFIG.WAIT_TIME.."s")
        return
    end

    print("[Phase 1] Found: "..hub.Name.." in "..hubLoc.." ("..#hub:GetDescendants().." desc)")
    print("[Phase 1] Waiting "..CONFIG.LOAD_WAIT.."s for full load...")
    task.wait(CONFIG.LOAD_WAIT)

    -- Collect ALL new GUIs
    local allGuis = {}
    local locations = {{cg, "CoreGui"}, {pg, "PlayerGui"}}
    if hui then table.insert(locations, {hui, "HiddenUI"}) end

    for _, loc in ipairs(locations) do
        for _, child in ipairs(loc[1]:GetChildren()) do
            if not existing[child] and child:IsA("ScreenGui") and #child:GetDescendants() >= 1 then
                table.insert(allGuis, child)
                print("[Phase 1] + "..child.Name.." ("..loc[2]..", "..#child:GetDescendants().." desc)")
            end
        end
    end
    print("[Phase 1] Total: "..#allGuis.." new GUIs")

    -- PHASE 2: Snapshot UI
    print("[Phase 2] Snapshotting UI...")
    local uiLines = {"local v = {}"}
    local varNum = 0
    local instMap = {}

    local baseProps = {"Name","Visible","ZIndex","LayoutOrder","Size","Position","AnchorPoint",
        "BackgroundColor3","BackgroundTransparency","BorderSizePixel","ClipsDescendants","Active","Rotation"}
    local textProps = {"Text","TextColor3","TextSize","Font","TextScaled","TextWrapped","RichText",
        "TextXAlignment","TextYAlignment","PlaceholderText","ClearTextOnFocus"}
    local imageProps = {"Image","ImageColor3","ImageTransparency","ScaleType"}
    local scrollProps = {"ScrollBarThickness","CanvasSize","ScrollingDirection"}
    local cornerProps = {"CornerRadius"}
    local strokeProps = {"Color","Thickness","Transparency","ApplyStrokeMode"}
    local layoutProps = {"FillDirection","HorizontalAlignment","VerticalAlignment","Padding","SortOrder"}
    local paddingProps = {"PaddingTop","PaddingBottom","PaddingLeft","PaddingRight"}
    local scaleProps = {"Scale"}

    local function getProps(inst)
        local cls = inst.ClassName
        local p = {}
        for _, x in ipairs(baseProps) do table.insert(p, x) end
        if cls:find("Text") then for _, x in ipairs(textProps) do table.insert(p, x) end end
        if cls:find("Image") then for _, x in ipairs(imageProps) do table.insert(p, x) end end
        if cls == "ScrollingFrame" then for _, x in ipairs(scrollProps) do table.insert(p, x) end end
        if cls == "UICorner" then return cornerProps end
        if cls == "UIStroke" then return strokeProps end
        if cls:find("Layout") then return layoutProps end
        if cls == "UIPadding" then return paddingProps end
        if cls == "UIScale" then return scaleProps end
        return p
    end

    for _, gui in ipairs(allGuis) do
        local allDesc = {gui}
        for _, d in ipairs(gui:GetDescendants()) do table.insert(allDesc, d) end

        for _, inst in ipairs(allDesc) do
            varNum = varNum + 1
            local vn = "v["..varNum.."]"
            instMap[inst] = vn
            table.insert(uiLines, vn.." = Instance.new('"..inst.ClassName.."')")
            if inst.Parent and instMap[inst.Parent] then
                table.insert(uiLines, vn..".Parent = "..instMap[inst.Parent])
            end
            for _, prop in ipairs(getProps(inst)) do
                pcall(function()
                    local val = inst[prop]
                    if val ~= nil then
                        local skip = false
                        if prop == "Name" and val == inst.ClassName then skip = true end
                        if prop == "Visible" and val == true then skip = true end
                        if prop == "BackgroundTransparency" and val == 0 then skip = true end
                        if prop == "ZIndex" and val == 1 then skip = true end
                        if prop == "BorderSizePixel" and val == 0 then skip = true end
                        if prop == "LayoutOrder" and val == 0 then skip = true end
                        if prop == "Rotation" and val == 0 then skip = true end
                        if prop == "Active" and val == false then skip = true end
                        if prop == "Scale" and val == 1 then skip = true end
                        if not skip then table.insert(uiLines, vn.."."..prop.." = "..fv(val)) end
                    end
                end)
            end
        end
    end

    writefile('ui_snapshot.txt', table.concat(uiLines, '\n'))
    print("[Phase 2] Done! "..varNum.." instances, "..#uiLines.." lines")

    -- PHASE 3: Hook remotes
    print("[Phase 3] Setting up remote hooks...")
    pcall(function()
        local oldFire = clonefunction(Instance.new("RemoteEvent").FireServer)
        hookfunction(Instance.new("RemoteEvent").FireServer, newcclosure(function(self, ...)
            if checkcaller() then
                local args = {...}
                local parts = {}
                for i, val in ipairs(args) do parts[i] = fv(val) end
                appendfile('logged.txt', self:GetFullName()..":FireServer("..table.concat(parts, ", ")..")\n")
            end
            return oldFire(self, ...)
        end))
        print("[✓] FireServer")
    end)
    pcall(function()
        local oldInvoke = clonefunction(Instance.new("RemoteFunction").InvokeServer)
        hookfunction(Instance.new("RemoteFunction").InvokeServer, newcclosure(function(self, ...)
            if checkcaller() then
                local args = {...}
                local parts = {}
                for i, val in ipairs(args) do parts[i] = fv(val) end
                appendfile('logged.txt', self:GetFullName()..":InvokeServer("..table.concat(parts, ", ")..")\n")
            end
            return oldInvoke(self, ...)
        end))
        print("[✓] InvokeServer")
    end)
    print("[Phase 3] Hooks active!")
    task.wait(1)

    -- PHASE 4: Auto-click
    local clicked = 0
    appendfile('logged.txt', '\n-- ═══ TOGGLE ON ═══\n')
    for _, gui in ipairs(allGuis) do
        appendfile('logged.txt', '-- GUI: '..gui.Name..'\n')
        for _, d in ipairs(gui:GetDescendants()) do
            if d:IsA("TextButton") or d:IsA("ImageButton") then
                local label = ""
                pcall(function() label = d.Text end)
                if label == "" then pcall(function() label = d.Name end) end
                appendfile('logged.txt', '-- clicking: '..label..'\n')

                local fired = false
                pcall(function()
                    local conns = getconnections(d.MouseButton1Click)
                    for _, conn in ipairs(conns) do conn:Fire() end
                    fired = true
                end)
                if not fired then pcall(function() fireclick(d) fired = true end) end
                if not fired then pcall(function() firesignal(d, "MouseButton1Click") end) end

                if fired then clicked = clicked + 1 end
                task.wait(CONFIG.CLICK_DELAY)
            end
        end
    end
    print("[Phase 4] Clicked "..clicked.." buttons ON")

    task.wait(2)

    appendfile('logged.txt', '\n-- ═══ TOGGLE OFF ═══\n')
    for _, gui in ipairs(allGuis) do
        for _, d in ipairs(gui:GetDescendants()) do
            if d:IsA("TextButton") or d:IsA("ImageButton") then
                pcall(function()
                    local conns = getconnections(d.MouseButton1Click)
                    for _, conn in ipairs(conns) do conn:Fire() end
                end)
                task.wait(CONFIG.CLICK_DELAY)
            end
        end
    end
    print("[Phase 4] Clicked everything OFF")

    print("========================================")
    print("  CAPTURE COMPLETE! @skixzs")
    print("  UI: ui_snapshot.txt ("..varNum.." instances)")
    print("  Functions: logged.txt")
    print("  Loadstrings: "..lsCount.." captured")
    print("  HttpGets: "..httpCount.." captured")
    print("========================================")

    if CONFIG.AUTO_KICK then
        task.wait(2)
        game:GetService("Players").LocalPlayer:Kick("[Done] Check Workspace - @skixzs")
    end
end)
