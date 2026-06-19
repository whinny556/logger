"""
Script Reconstructor v2 - by @skixzs
Compressed UI output using helper functions.
Usage: py reconstructor.py ui_snapshot.txt [logged.txt] [output.lua]
"""

import sys, re, os
from datetime import datetime
from collections import Counter, OrderedDict

HEADER = """--[[ DEOBFUSCATED BY @skixzs ]]--
-- join discord https://discord.gg/g8HCzxnh8
-- Script: {script_name}
-- Reconstructed: {date}
-- Original GUI: {gui_name}
"""

HELPERS = """
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local TweenService = game:GetService("TweenService")
local CoreGui = game:GetService("CoreGui")
local LocalPlayer = Players.LocalPlayer

local function New(cls, parent, props)
    local o = Instance.new(cls)
    for k, v in pairs(props or {}) do o[k] = v end
    if parent then o.Parent = parent end
    return o
end

local function Corner(p, r) New("UICorner", p, {CornerRadius = UDim.new(0, r or 8)}) end
local function Stroke(p, c, t, tr)
    New("UIStroke", p, {Color = c or Color3.fromRGB(56,48,96), Thickness = t or 1, Transparency = tr or 0})
end

local guiParent = CoreGui
pcall(function() guiParent = gethui() end)
"""

TOGGLE_SYSTEM = """
local toggles = {}
local connections = {}

local function findPillDot(frame)
    for _, child in ipairs(frame:GetChildren()) do
        if child:IsA("Frame") and child.Size == UDim2.new(0, 7, 0, 7) then return child end
    end
    return nil
end

local function findKnob(frame)
    for _, child in ipairs(frame:GetDescendants()) do
        if child.Name == "Knob" and child:IsA("Frame") then return child, child.Parent end
    end
    return nil, nil
end

local function animateToggle(switchFrame, enabled)
    if not switchFrame then return end
    local knob = switchFrame:FindFirstChild("Knob")
    if not knob then return end
    local info = TweenInfo.new(0.2, Enum.EasingStyle.Quad)
    if enabled then
        TweenService:Create(knob, info, {Position = UDim2.new(1, -knob.Size.X.Offset - 2, knob.Position.Y.Scale, knob.Position.Y.Offset), BackgroundColor3 = Color3.fromRGB(100, 200, 255)}):Play()
        TweenService:Create(switchFrame, info, {BackgroundColor3 = Color3.fromRGB(50, 130, 230)}):Play()
    else
        TweenService:Create(knob, info, {Position = UDim2.new(0, 2, knob.Position.Y.Scale, knob.Position.Y.Offset), BackgroundColor3 = Color3.fromRGB(220, 220, 220)}):Play()
        TweenService:Create(switchFrame, info, {BackgroundColor3 = Color3.fromRGB(60, 60, 80)}):Play()
    end
end

local function animatePill(pillFrame, dot, enabled)
    if not pillFrame then return end
    local info = TweenInfo.new(0.15, Enum.EasingStyle.Quad)
    if enabled then
        if dot then TweenService:Create(dot, info, {BackgroundColor3 = Color3.fromRGB(74, 222, 128)}):Play() end
        TweenService:Create(pillFrame, info, {BackgroundTransparency = 0}):Play()
    else
        if dot then TweenService:Create(dot, info, {BackgroundColor3 = Color3.fromRGB(80, 60, 120)}):Play() end
        TweenService:Create(pillFrame, info, {BackgroundTransparency = 0.08}):Play()
    end
end

local function setupToggle(rowFrame, featureName, callback)
    if not rowFrame then return end
    local knob, switchFrame = findKnob(rowFrame)
    local dot = findPillDot(rowFrame)
    local isPill = dot ~= nil and knob == nil
    local btn
    for _, child in ipairs(rowFrame:GetChildren()) do
        if child:IsA("TextButton") then btn = child break end
    end
    if not btn then
        local switch = rowFrame:FindFirstChild("Switch")
        if switch then for _, child in ipairs(switch:GetChildren()) do
            if child:IsA("TextButton") then btn = child break end
        end end
    end
    local function doToggle()
        toggles[featureName] = not toggles[featureName]
        if isPill then animatePill(rowFrame, dot, toggles[featureName])
        else animateToggle(switchFrame, toggles[featureName]) end
        if callback then callback(toggles[featureName]) end
    end
    if btn then btn.MouseButton1Click:Connect(doToggle) end
    local label = rowFrame:FindFirstChild("Label")
    if label and label:IsA("TextButton") then label.MouseButton1Click:Connect(doToggle) end
end
"""

DRAGGING = """
local function makeDraggable(frame, handle)
    handle = handle or frame
    local dragging, dragStart, startPos
    handle.InputBegan:Connect(function(input)
        if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then
            dragging = true; dragStart = input.Position; startPos = frame.Position
        end
    end)
    handle.InputEnded:Connect(function(input)
        if input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch then dragging = false end
    end)
    UserInputService.InputChanged:Connect(function(input)
        if dragging and (input.UserInputType == Enum.UserInputType.MouseMovement or input.UserInputType == Enum.UserInputType.Touch) then
            local delta = input.Position - dragStart
            frame.Position = UDim2.new(startPos.X.Scale, startPos.X.Offset + delta.X, startPos.Y.Scale, startPos.Y.Offset + delta.Y)
        end
    end)
end
"""

FOOTER = """
UserInputService.InputBegan:Connect(function(input, processed)
    if processed then return end
    if input.KeyCode == Enum.KeyCode.RightShift then
        for _, g in ipairs(guis) do pcall(function() if g:IsA("ScreenGui") then g.Enabled = not g.Enabled end end) end
    end
end)

print("[Deobfuscated by @skixzs] Script loaded - RightShift to toggle")
"""

# ---- DEFAULTS TO SKIP ----
DEFAULTS = {
    'AnchorPoint': ['Vector2.new(0, 0)', '0, 0'],
    'ClipsDescendants': ['false'],
    'BorderSizePixel': ['0', '1'],
    'BackgroundTransparency': ['0'],
    'TextScaled': ['false'],
    'TextWrapped': ['false'],
    'RichText': ['false'],
    'Active': ['false'],
    'Visible': ['true'],
    'TextYAlignment': ['Enum.TextYAlignment.Center'],
}

# ---- UI PARSER ----

def parse_instances(filepath):
    """Parse ui_snapshot.txt into structured instance data."""
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        lines = f.readlines()

    instances = OrderedDict()
    gui_name = "Unknown"

    for line in lines:
        line = line.rstrip('\n')
        if line.startswith('local v = {}'):
            continue

        # Instance creation
        m = re.match(r"v\[(\d+)\] = Instance\.new\('(\w+)'\)", line)
        if m:
            idx, cls = int(m.group(1)), m.group(2)
            instances[idx] = {'class': cls, 'props': OrderedDict(), 'parent_idx': None}
            continue

        # Property assignment
        m = re.match(r'v\[(\d+)\]\.(\w+) = (.+)', line)
        if m:
            idx, prop, val = int(m.group(1)), m.group(2), m.group(3).strip()
            if idx not in instances:
                continue
            if prop == 'Parent':
                pm = re.match(r'v\[(\d+)\]', val)
                if pm:
                    instances[idx]['parent_idx'] = int(pm.group(1))
            else:
                instances[idx]['props'][prop] = val
            continue

    # Get GUI name
    if 1 in instances and 'Name' in instances[1]['props']:
        gui_name = instances[1]['props']['Name'].strip('"')

    return instances, gui_name

def fix_type(prop, val):
    """Fix known type issues in property values."""
    if prop == 'AnchorPoint':
        m = re.match(r'^([0-9.]+),\s*([0-9.]+)$', val)
        if m: return f'Vector2.new({m.group(1)}, {m.group(2)})'
    if prop == 'CornerRadius':
        m = re.match(r'^([0-9.]+),\s*([0-9.-]+)$', val)
        if m: return f'UDim.new({m.group(1)}, {m.group(2)})'
    for pad in ['PaddingTop', 'PaddingBottom', 'PaddingLeft', 'PaddingRight', 'Padding']:
        if prop == pad:
            m = re.match(r'^([0-9.]+),\s*([0-9.-]+)$', val)
            if m: return f'UDim.new({m.group(1)}, {m.group(2)})'
    return val

def is_default(prop, val):
    """Check if a property value is its default."""
    if prop in DEFAULTS:
        return val in DEFAULTS[prop]
    return False

def format_color(val):
    """Convert Color3.new(float,float,float) to Color3.fromRGB(r,g,b)."""
    m = re.match(r'Color3\.new\(([0-9.e+-]+),\s*([0-9.e+-]+),\s*([0-9.e+-]+)\)', val)
    if m:
        r = min(255, max(0, round(float(m.group(1)) * 255)))
        g = min(255, max(0, round(float(m.group(2)) * 255)))
        b = min(255, max(0, round(float(m.group(3)) * 255)))
        return f'Color3.fromRGB({r},{g},{b})'
    return val

def format_val(prop, val):
    """Clean up a property value for output."""
    val = fix_type(prop, val)
    if 'Color3' in val:
        val = format_color(val)
    # Round long floats
    val = re.sub(r'(\d+\.\d{4})\d+', r'\1', val)
    return val

# ---- COMPRESSED OUTPUT ----

def generate_compressed_ui(instances):
    """Generate compressed Lua using New() helper."""
    lines = []
    var_map = {}

    # Step 1: Figure out which instances are referenced as parents
    referenced = set()
    for idx, inst in instances.items():
        p = inst['parent_idx']
        if p is not None:
            referenced.add(p)

    # Step 2: Collect named instances (always get variables)
    named_idxs = set()
    for idx, inst in instances.items():
        name = inst['props'].get('Name', '').strip('"')
        if name:
            named_idxs.add(idx)

    # Step 3: Determine which instances need variables
    needs_var = set()
    for idx in instances:
        if idx in referenced or idx in named_idxs:
            needs_var.add(idx)

    lines.append("local guis = {}")
    lines.append("")

    for idx, inst in instances.items():
        cls = inst['class']
        parent_idx = inst['parent_idx']
        props = inst['props']
        name = props.get('Name', '').strip('"')

        # Skip decorator types (handled by _add_decorators)
        if cls in ('UICorner', 'UIStroke', 'UIPadding'):
            continue

        # Parent reference
        parent_ref = "nil"
        if parent_idx is not None and parent_idx in var_map:
            parent_ref = var_map[parent_idx]
        elif parent_idx is not None:
            parent_ref = f"v{parent_idx}"

        # Variable name
        if name and re.match(r'^[A-Za-z_]\w*$', name) and name not in var_map.values():
            var_name = name
        else:
            var_name = f"v{idx}"
        if idx in needs_var:
            var_map[idx] = var_name

        # Build props, skip defaults and boring values
        prop_pairs = []
        for p, v in props.items():
            v = format_val(p, v)
            if is_default(p, v): continue
            if p == 'ZIndex' and v in ('1', '0'): continue
            if p == 'LayoutOrder' and v == '0': continue
            prop_pairs.append((p, v))

        # Format prop string
        prop_str = ', '.join(f'{p}={v}' for p, v in prop_pairs)

        if cls == 'ScreenGui':
            lines.append(f'local {var_name} = New("{cls}", guiParent, {{{prop_str}}})')
            lines.append(f'table.insert(guis, {var_name})')
            _add_decorators(lines, idx, instances, var_name)
            lines.append("")
        elif idx in needs_var:
            # Needs a variable (referenced by children or named)
            if len(prop_str) < 100:
                lines.append(f'local {var_name} = New("{cls}", {parent_ref}, {{{prop_str}}})')
            else:
                lines.append(f'local {var_name} = New("{cls}", {parent_ref}, {{{prop_str}}})')
            _add_decorators(lines, idx, instances, var_name)
        else:
            # Anonymous — no variable needed
            lines.append(f'New("{cls}", {parent_ref}, {{{prop_str}}})')

    return '\n'.join(lines), var_map, {}

def _add_decorators(lines, parent_idx, instances, parent_var):
    """Add Corner/Stroke/Padding calls for children of parent_idx."""
    for cidx, cinst in instances.items():
        if cinst['parent_idx'] != parent_idx:
            continue
        cls = cinst['class']
        props = cinst['props']
        if cls == 'UICorner':
            r = props.get('CornerRadius', 'UDim.new(0, 8)')
            m = re.search(r'(\d+)\s*\)$', r)
            radius = m.group(1) if m else '8'
            lines.append(f'Corner({parent_var}, {radius})')
        elif cls == 'UIStroke':
            color = format_color(props.get('Color', 'Color3.fromRGB(56,48,96)'))
            thick = props.get('Thickness', '1')
            transp = props.get('Transparency', '0')
            mode = props.get('ApplyStrokeMode', '')
            if mode and 'Border' in mode:
                lines.append(f'Stroke({parent_var}, {color}, {thick}, {transp})')
            else:
                lines.append(f'Stroke({parent_var}, {color}, {thick}, {transp})')
        elif cls == 'UIPadding':
            parts = []
            for pad in ['PaddingTop', 'PaddingBottom', 'PaddingLeft', 'PaddingRight']:
                v = props.get(pad)
                if v:
                    m = re.search(r'(\d+)\s*\)$', v)
                    parts.append(m.group(1) if m else '0')
                else:
                    parts.append('0')
            lines.append(f'New("UIPadding", {parent_var}, {{PaddingTop=UDim.new(0,{parts[0]}), PaddingBottom=UDim.new(0,{parts[1]}), PaddingLeft=UDim.new(0,{parts[2]}), PaddingRight=UDim.new(0,{parts[3]})}})')

# ---- FEATURE DETECTION ----

def camel_to_snake(name):
    """Convert CamelCase to snake_case for pattern matching."""
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()

def detect_features(instances):
    """Detect toggle features from instance names."""
    features = {}
    for idx, inst in instances.items():
        name = inst['props'].get('Name', '').strip('"')
        # Pill_ pattern
        m = re.match(r'Pill_(.+)', name)
        if m and m.group(1) != '__MENU__':
            features[m.group(1)] = idx
            continue
        # Row_ pattern
        m = re.match(r'Row_(.+)', name)
        if m:
            features[m.group(1)] = idx
            continue

    # Knob pattern fallback
    if not features:
        parent_map = {idx: inst['parent_idx'] for idx, inst in instances.items()}
        class_map = {idx: inst['class'] for idx, inst in instances.items()}
        text_map = {}
        for idx, inst in instances.items():
            t = inst['props'].get('Text', '').strip('"')
            if t: text_map[idx] = t

        toggle_rows = set()
        for idx, inst in instances.items():
            if inst['props'].get('Name', '').strip('"') == 'Knob':
                switch = parent_map.get(idx)
                if switch:
                    row = parent_map.get(switch)
                    if row: toggle_rows.add(row)

        for row_idx in sorted(toggle_rows):
            for idx, parent in parent_map.items():
                if parent == row_idx and class_map.get(idx) == 'TextLabel':
                    text = text_map.get(idx, '')
                    if text and len(text) > 2 and text != '\u25bc':
                        clean = re.sub(r'[^\w\s]', '', text).strip().replace(' ', '_')
                        if clean and clean not in features:
                            features[clean] = row_idx
                            break

    return features

def detect_tabs(instances):
    """Detect tab buttons and content frames."""
    tab_btns, tab_contents = {}, {}
    parent_map = {idx: inst['parent_idx'] for idx, inst in instances.items()}
    class_map = {idx: inst['class'] for idx, inst in instances.items()}
    text_map = {}
    for idx, inst in instances.items():
        t = inst['props'].get('Text', '').strip('"')
        if t: text_map[idx] = t
        name = inst['props'].get('Name', '').strip('"')
        m = re.match(r'Tab_(\w+)', name)
        if m:
            if inst['class'] == 'TextButton': tab_btns[m.group(1)] = idx
            elif inst['class'] == 'Frame': tab_contents[m.group(1)] = idx

    if tab_btns and tab_contents:
        return tab_btns, tab_contents

    # Sidebar detection
    candidates = []
    for idx, text in text_map.items():
        if 1 < len(text) < 15 and text not in ('X', '\u25bc', ''):
            parent = parent_map.get(idx)
            if parent and class_map.get(parent) == 'TextButton':
                gp = parent_map.get(parent)
                if gp and class_map.get(gp) == 'ScrollingFrame':
                    candidates.append((parent, text, gp))
    if candidates:
        sf_counts = Counter(c[2] for c in candidates)
        sidebar_sf = sf_counts.most_common(1)[0][0]
        sidebar_tabs = [(c[0], c[1]) for c in candidates if c[2] == sidebar_sf]
        if len(sidebar_tabs) >= 3:
            visible_map = {}
            for idx, inst in instances.items():
                if inst['props'].get('Visible', 'true').strip() == 'false':
                    visible_map[idx] = False
            content_sfs = sorted(
                [idx for idx, inst in instances.items()
                 if inst['class'] == 'ScrollingFrame' and idx != sidebar_sf],
                key=lambda x: x)
            for i, (btn_idx, text) in enumerate(sidebar_tabs):
                tab_btns[text] = btn_idx
                if i < len(content_sfs): tab_contents[text] = content_sfs[i]

    return tab_btns, tab_contents

def detect_main_header(instances):
    """Find main frame and header for dragging."""
    main_frame, header_frame = None, None
    for idx, inst in instances.items():
        name = inst['props'].get('Name', '').strip('"')
        if name in ('MainFrame', 'MainBase', 'Main') and main_frame is None:
            main_frame = idx
        if name in ('Header', 'TopBar') and header_frame is None:
            header_frame = idx
    return main_frame, header_frame

# ---- FEATURE IMPLEMENTATIONS ----

IMPL = {
    'player_esp': """    if on then
        connections.{n} = task.spawn(function()
            while toggles.{n} do
                for _, p in ipairs(Players:GetPlayers()) do pcall(function()
                    if p ~= LocalPlayer and p.Character and p.Character:FindFirstChild("Head") then
                        local h = p.Character.Head
                        if not h:FindFirstChild("_E") then
                            local bb = Instance.new("BillboardGui") bb.Name = "_E" bb.Size = UDim2.new(0,100,0,30) bb.StudsOffset = Vector3.new(0,3,0) bb.AlwaysOnTop = true bb.Parent = h
                            local t = Instance.new("TextLabel") t.Size = UDim2.new(1,0,1,0) t.BackgroundTransparency = 1 t.TextColor3 = Color3.fromRGB(140,82,255) t.TextStrokeTransparency = 0 t.Font = Enum.Font.GothamBold t.TextSize = 14 t.Parent = bb
                        end
                        local hrp = LocalPlayer.Character and LocalPlayer.Character:FindFirstChild("HumanoidRootPart")
                        h:FindFirstChild("_E"):FindFirstChildWhichIsA("TextLabel").Text = p.Name.." ["..(hrp and math.floor((hrp.Position - h.Position).Magnitude) or 0).."]"
                    end
                end) end
                task.wait(0.5)
            end
            for _, p in ipairs(Players:GetPlayers()) do pcall(function() local e = p.Character and p.Character:FindFirstChild("Head") and p.Character.Head:FindFirstChild("_E") if e then e:Destroy() end end) end
        end)
    end
""",
    'infinite_jump': """    if on then
        connections.{n} = UserInputService.JumpRequest:Connect(function()
            if toggles.{n} then pcall(function() LocalPlayer.Character:FindFirstChildWhichIsA("Humanoid"):ChangeState(Enum.HumanoidStateType.Jumping) end) end
        end)
    else if connections.{n} then connections.{n}:Disconnect() end end
""",
    'anti_ragdoll': """    if on then
        connections.{n} = RunService.Heartbeat:Connect(function()
            pcall(function() local h = LocalPlayer.Character and LocalPlayer.Character:FindFirstChildWhichIsA("Humanoid") if h then h:SetStateEnabled(Enum.HumanoidStateType.Ragdoll, false) h:SetStateEnabled(Enum.HumanoidStateType.FallingDown, false) end end)
        end)
    else if connections.{n} then connections.{n}:Disconnect() end end
""",
    'fps_boost': """    if on then
        pcall(function() for _, o in ipairs(workspace:GetDescendants()) do if o:IsA("ParticleEmitter") or o:IsA("Trail") or o:IsA("Smoke") or o:IsA("Fire") then o.Enabled = false end if o:IsA("BasePart") then o.Material = Enum.Material.SmoothPlastic end end
            game:GetService("Lighting").GlobalShadows = false settings().Rendering.QualityLevel = Enum.QualityLevel.Level01 end)
    end
""",
    'spin_bot': """    if on then
        local hrp = LocalPlayer.Character and LocalPlayer.Character:FindFirstChild("HumanoidRootPart")
        if hrp then
            local bav = Instance.new("BodyAngularVelocity") bav.Name = "_spin" bav.MaxTorque = Vector3.new(0, math.huge, 0) bav.AngularVelocity = Vector3.new(0, 19, 0) bav.Parent = hrp
            connections.{n} = bav
        end
    else
        pcall(function() local hrp = LocalPlayer.Character and LocalPlayer.Character:FindFirstChild("HumanoidRootPart") if hrp then for _, v in ipairs(hrp:GetChildren()) do if v.Name == "_spin" then v:Destroy() end end end end)
    end
""",
    'float': """    if on then
        local hrp = LocalPlayer.Character and LocalPlayer.Character:FindFirstChild("HumanoidRootPart")
        if hrp then hrp.CFrame = CFrame.new(hrp.Position.X, hrp.Position.Y + 8, hrp.Position.Z) end
        connections.{n} = RunService.Heartbeat:Connect(function()
            if not toggles.{n} then return end
            local h = LocalPlayer.Character and LocalPlayer.Character:FindFirstChild("HumanoidRootPart") if not h then return end
            h.AssemblyLinearVelocity = Vector3.new(h.AssemblyLinearVelocity.X, 0, h.AssemblyLinearVelocity.Z)
        end)
    else if connections.{n} then connections.{n}:Disconnect() end end
""",
    'dodge': """    if on then
        local hrp = LocalPlayer.Character and LocalPlayer.Character:FindFirstChild("HumanoidRootPart")
        if hrp then hrp.CFrame = CFrame.new(hrp.Position.X, hrp.Position.Y + 7, hrp.Position.Z) end
        connections.{n} = RunService.Heartbeat:Connect(function()
            if not toggles.{n} then return end
            local h = LocalPlayer.Character and LocalPlayer.Character:FindFirstChild("HumanoidRootPart") if not h then return end
            h.AssemblyLinearVelocity = Vector3.new(h.AssemblyLinearVelocity.X, 0, h.AssemblyLinearVelocity.Z)
        end)
    else if connections.{n} then connections.{n}:Disconnect() end end
""",
    'hard_hit': """    -- hard hit radius ring
    if on then print("[Toggle] Hard Hit ON") else print("[Toggle] Hard Hit OFF") end
""",
    'unwalk': """    if on then
        connections.{n} = RunService.Heartbeat:Connect(function()
            pcall(function() local h = LocalPlayer.Character and LocalPlayer.Character:FindFirstChildWhichIsA("Humanoid") if h then local a = h:FindFirstChildOfClass("Animator") if a then for _, t in ipairs(a:GetPlayingAnimationTracks()) do t:Stop(0) end end end end)
        end)
    else if connections.{n} then connections.{n}:Disconnect() end end
""",
    'auto_steal': """    if on then print("[Toggle] Auto Steal ON") else print("[Toggle] Auto Steal OFF") end
""",
    'auto_bat': """    if on then
        connections.{n} = RunService.Heartbeat:Connect(function()
            if not toggles.{n} then return end
            pcall(function()
                local hrp = LocalPlayer.Character and LocalPlayer.Character:FindFirstChild("HumanoidRootPart") if not hrp then return end
                local closest, dist = nil, math.huge
                for _, p in ipairs(Players:GetPlayers()) do if p ~= LocalPlayer and p.Character and p.Character:FindFirstChild("HumanoidRootPart") then local d = (hrp.Position - p.Character.HumanoidRootPart.Position).Magnitude if d < dist then closest = p.Character.HumanoidRootPart dist = d end end end
                if closest then
                    local front = closest.Position + closest.CFrame.LookVector * 1.5
                    local dir = Vector3.new(front.X - hrp.Position.X, 0, front.Z - hrp.Position.Z)
                    if dir.Magnitude > 0.1 then hrp.AssemblyLinearVelocity = Vector3.new(dir.Unit.X*56.5, hrp.AssemblyLinearVelocity.Y, dir.Unit.Z*56.5) end
                    if dist <= 5 then local char = LocalPlayer.Character for _, t in ipairs(char:GetChildren()) do if t:IsA("Tool") and t.Name:lower():find("bat") then pcall(function() t:Activate() end) break end end end
                end
            end)
        end)
    else if connections.{n} then connections.{n}:Disconnect() end end
""",
}

PATTERNS = [
    (r'player.?esp', 'player_esp'),
    (r'infinite.?jump', 'infinite_jump'),
    (r'anti.?ragdoll', 'anti_ragdoll'),
    (r'fps.?boost|optimizer', 'fps_boost'),
    (r'spin.?bot', 'spin_bot'),
    (r'float$', 'float'),
    (r'^dodge$', 'dodge'),
    (r'hard.?hit', 'hard_hit'),
    (r'unwalk', 'unwalk'),
    (r'auto.?steal', 'auto_steal'),
    (r'auto.?bat', 'auto_bat'),
    (r'x.?ray', 'fps_boost'),
    (r'remove.*anim', 'unwalk'),
]

def get_impl(name):
    """Get implementation for a feature name."""
    snake = camel_to_snake(name)
    # Direct match
    if snake in IMPL:
        return IMPL[snake].replace('{n}', name)
    # Pattern match
    for pat, key in PATTERNS:
        if re.search(pat, snake, re.IGNORECASE) or re.search(pat, name, re.IGNORECASE):
            if key in IMPL:
                return IMPL[key].replace('{n}', name)
    return f'    -- TODO: implement {name}\n'

# ---- LOGGED PARSER ----

def parse_logged(filepath):
    if not filepath or not os.path.exists(filepath): return {}
    remotes, current = {}, None
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.strip()
            if line.startswith('-- clicking: '): current = line.replace('-- clicking: ', '')
            elif ':FireServer(' in line or ':InvokeServer(' in line:
                if current:
                    remotes.setdefault(current, [])
                    if line not in remotes[current]: remotes[current].append(line)
    return remotes

# ---- MAIN ----

def reconstruct(ui_path, logged_path=None, output_path=None):
    print(f"[*] Parsing: {ui_path}")
    instances, gui_name = parse_instances(ui_path)
    print(f"    {len(instances)} instances | GUI: {gui_name}")

    features = detect_features(instances)
    tab_btns, tab_contents = detect_tabs(instances)
    main_frame, header_frame = detect_main_header(instances)
    print(f"    Features: {len(features)} | Tabs: {list(tab_btns.keys())}")

    script_name = gui_name
    for idx, inst in instances.items():
        t = inst['props'].get('Text', '').strip('"')
        if t and re.search(r'Hub|v\d', t, re.IGNORECASE) and len(t) < 40:
            script_name = t
            break

    # Generate compressed UI
    print("[*] Compressing UI...")
    ui_code, var_map, named = generate_compressed_ui(instances)
    ui_lines = ui_code.count('\n')
    print(f"    Compressed to {ui_lines} lines (from {len(instances)*8}+ raw lines)")

    # Build output
    out = []
    out.append(HEADER.format(script_name=script_name, date=datetime.now().strftime("%Y-%m-%d"), gui_name=gui_name))
    out.append(HELPERS)
    out.append(ui_code)
    out.append("")
    out.append(TOGGLE_SYSTEM)
    out.append(DRAGGING)

    # Dragging
    if main_frame and header_frame:
        mvar = var_map.get(main_frame, f'v{main_frame}')
        hvar = var_map.get(header_frame, f'v{header_frame}')
        out.append(f"makeDraggable({mvar}, {hvar})")

    # Tabs
    if tab_btns and tab_contents:
        out.append("\nlocal activeColor = Color3.fromRGB(50, 130, 230)")
        out.append("local inactiveColor = Color3.fromRGB(20, 20, 28)")
        out.append("local tabList = {")
        for name in tab_btns:
            if name in tab_contents:
                bvar = var_map.get(tab_btns[name], f'v{tab_btns[name]}')
                cvar = var_map.get(tab_contents[name], f'v{tab_contents[name]}')
                out.append(f'    {{btn={bvar}, content={cvar}, name="{name}"}},')
        out.append("}")
        out.append("local function switchTab(t) for _, tab in ipairs(tabList) do local on = tab.name == t; tab.content.Visible = on; pcall(function() tab.btn.BackgroundColor3 = on and activeColor or inactiveColor end) end end")
        out.append("for _, tab in ipairs(tabList) do tab.btn.MouseButton1Click:Connect(function() switchTab(tab.name) end) end")
        first = list(tab_btns.keys())[0]
        out.append(f'switchTab("{first}")')

    # Features
    out.append("")
    for name, idx in sorted(features.items(), key=lambda x: x[1]):
        var = var_map.get(idx, f'v{idx}')
        impl = get_impl(name)
        out.append(f'setupToggle({var}, "{name}", function(on)')
        out.append(impl + 'end)')
        out.append("")

    out.append(FOOTER)

    if not output_path:
        output_path = os.path.splitext(ui_path)[0] + '_reconstructed.lua'
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out))

    total = sum(1 for line in '\n'.join(out).split('\n') if line.strip())
    print(f"\n[+] Output: {output_path}")
    print(f"    {total} lines | {len(features)} toggles")
    print(f"    @skixzs | discord.gg/g8HCzxnh8")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("py reconstructor.py ui_snapshot.txt [logged.txt] [output.lua]")
        sys.exit(1)
    ui = sys.argv[1]
    log = sys.argv[2] if len(sys.argv) > 2 else None
    out = sys.argv[3] if len(sys.argv) > 3 else None
    if log and not os.path.exists(log): log = None
    reconstruct(ui, log, out)
