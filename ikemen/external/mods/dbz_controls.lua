-- DualSense on macOS, IKEMEN GO 0.99 (GLFW). Keep the user's saved stick map.
-- GLFW appends the four hat bits after the 15 buttons. getJoystickKey reports
-- the highest pressed button. Switch the entire direction bank together so
-- the engine still sees diagonals, facing changes and simultaneous attacks.
local hat = false
local function route()
    local pad = config.JoystickConfig[1]
    local j = pad.Joystick
    local key = -1
    if j >= 0 and getJoystickPresent(j) and getJoystickName(j):find('DualSense', 1, true) then
        -- IKEMEN returns (button, device). Passing both to tonumber treats
        -- device 1 as a numeric base and silently loses the D-pad.
        local button = getJoystickKey(j)
        key = tonumber(button) or -1
    end
    local down = key >= 15 and key <= 18
    if down ~= hat then
        hat = down
        local b = pad.Buttons
        if hat then
            b = {'15','17','18','16'}
            for i = 5, #pad.Buttons do b[i] = pad.Buttons[i] end
        end
        setKeyConfig(1, j, b)
    end
    return key
end
local input = main.f_cmdInput
function main.f_cmdInput()
    route()
    input()
end

-- One-controller Free Battle. Preserve the arcade ladder and full team menus.
local function versusCPU()
    local select = main.t_itemname.freebattle()
    for side = 1, 2 do
        for k in pairs(main.teamMenu[side]) do main.teamMenu[side][k] = k == 'single' end
    end
    main.txt_mainSelect:update({text = 'PICK YOUR FIGHTER'})
    return select
end
if main.t_itemname then
    main.t_itemname.dbzcpu = versusCPU
    hook.add('start.f_selectScreen', 'pain.select', function()
        if gamemode('freebattle') and not main.teamMenu[1].tag then
            local title = not start.p[1].selEnd and 'PICK YOUR FIGHTER'
                or not start.p[2].selEnd and 'PICK CPU FIGHTER' or 'CHOOSE STAGE'
            if main.txt_mainSelect.text ~= title then main.txt_mainSelect:update({text = title}) end
        end
    end)
    hook.add('main.menu.loop', 'pain.cpu', function()
        local items = main.menu.items
        if items[1] and items[1].itemname ~= 'dbzcpu' then
            table.insert(items, 1, {data = text:create({window = items[1].data.window}),
                itemname = 'dbzcpu', displayname = 'VS CPU'})
        end
        if main.flags['-dbzselect'] then
            main.flags['-dbzselect'] = nil
            main.f_default()
            versusCPU()()
            main.f_default()
        end
    end)
end

-- Draw directly in the 1280x720 screenpack. Quick matches skip motif loading,
-- so use the actual bitmap font instead of a motif font number.
local font, label
local function line(s, y, scale, r, g, b)
    if not font then
        font = fontNew('font/f-6x9.def', -1)
        label = textImgNew()
        textImgSetFont(label, font)
        textImgSetBank(label, 0)
        textImgSetAlign(label, 0)
        textImgSetWindow(label, 0, 0, 1280, 720)
    end
    textImgSetText(label, s)
    textImgSetScale(label, scale, scale)
    textImgSetPos(label, 640, y)
    textImgSetColor(label, r,g,b)
    textImgDraw(label)
end
local rows = {'RESUME', 'RESTART ROUND', 'QUIT MATCH'}
local index, age = 1, 0
local settings, inSettings
local function panel()
    fillRect(0,0,1280,720, 1,6,18, 153,102)
    fillRect(362,167,572,402, 0,0,0, 190,65)
    fillRect(354,155,572,402, 49,229,185, 255,0)
    fillRect(358,159,564,394, 9,15,31, 255,0)
    fillRect(358,159,564,72, 17,43,58, 255,0)
    line('PAUSED',211,4, 97,255,211)
    for i, s in ipairs(rows) do
        local y = (#rows==4 and 285 or 296) + (i-1)*(#rows==4 and 57 or 68)
        if index == i then
            fillRect(380,y-40,520,56, 255,199,54, 255,0)
            line('>  '..s..'  <',y,3, 11,16,31)
        else
            line(s,y,3, 221,231,242)
        end
    end
    fillRect(380,482,520,2, 53,92,102, 255,0)
    line('CROSS / Z   SELECT      OPTIONS / ESC   RESUME',523,2, 145,222,211)
end
local function open()
    rows[4] = gamemode('training') and 'TRAINING SETTINGS' or nil
    inSettings = false
    index, age = 1, 0
    esc(false)
    main.pauseMenu = true
    togglePause(true)
    panel()
end
local function close(choice)
    if choice==4 then inSettings=true; settings(); return end
    main.pauseMenu = false
    togglePause(false)
    main.f_cmdBufReset()
    playerBufReset()
    if choice == 2 then roundReset()
    elseif choice == 3 then endMatch() end
end
local function run()
    main.f_cmdInput()
    age = age + 1
    if age > 2 then
        if esc() or main.f_input(main.t_players, {'m','b'}) then return close(1) end
        if main.f_input(main.t_players, {'a','x'}) then return close(index) end
        local old = index
        if main.f_input(main.t_players, {'$U'}) then index = (index+#rows-2)%#rows+1
        elseif main.f_input(main.t_players, {'$D'}) then index = index%#rows+1 end
        if old ~= index and player(1) then charSndPlay(1,9520,43,68) end
    end
    panel()
end
if menu then
    local init, stock = menu.f_init, menu.f_run
    settings = init
    menu.f_init = open
    function menu.f_run()
        if inSettings then return stock() end
        run()
    end
end
hook.add('loop', 'pain.controls', function()
    route()
    if start == nil and not network() then
        if main.pauseMenu then
            playerBufReset()
            run()
        else
            main.f_cmdInput()
            if esc() or main.f_input(main.t_players, {'m'}) then open() end
        end
    end
end)

if start then
    local selectScreen, cursor = start.f_selectScreen, start.f_drawCursor
    local selecting = false
    local cpuLabel
    function start.f_drawCursor(pn,x,y,param)
        if pn~=2 or not gamemode('freebattle') or main.t_pIn[2]~=1 then
            return cursor(pn,x,y,param)
        end
        local s=motif.select_info
        local w,h=s.cell_size[1],s.cell_size[2]
        local l=s.pos[1]+x*(w+s.cell_spacing[1])+start.f_faceOffset(x+1,y+1,1)
        local top=s.pos[2]+y*(h+s.cell_spacing[2])+start.f_faceOffset(x+1,y+1,2)
        local function bar(a,b,c,d) fillRect(a,b,c,d,255,165,54,255,0) end
        bar(l,top,w,5); bar(l,top+h-5,w,5); bar(l,top,5,h); bar(l+w-5,top,5,h)
        bar(l,top-24,60,26)
        cpuLabel=cpuLabel or text:create({font='font/f-6x9.def',scaleX=2,scaleY=2,r=10,g=15,b=30,text='CPU'})
        cpuLabel:update({x=l+30,y=top-4})
        cpuLabel:draw()
    end
    -- Read Circle as cancel at the same point the engine samples Options.
    -- A synthetic esc pulse sent after the screen draw is lost at refresh.
    local inputState = main.f_input
    function main.f_input(players,buttons)
        if #buttons==1 and buttons[1]=='m' then
            local undo = selecting and gamemode('freebattle') and not main.teamMenu[1].tag and start.p[1].selEnd
            if not undo and (selecting or gamemode('')) and not main.pauseMenu
                and inputState(players,{'b'}) then return true end
        end
        return inputState(players,buttons)
    end
    local pal=main.f_btnPalNo
    function main.f_btnPalNo(p)
        if selecting or gamemode('') then return commandGetState(main.t_cmd[p],'a') and 1 or 0 end
        return pal(p)
    end
    function start.f_selectScreen(...)
        selecting=true
        local ok=selectScreen(...)
        selecting=false
        return ok
    end
    hook.add('start.f_selectScreen','pain.back',function()
        route()
        if main.f_input(main.t_players,{'b'}) then
            if gamemode('freebattle') and not main.teamMenu[1].tag and start.p[1].selEnd then
                -- Step back only one choice. Resetting the native reserved
                -- character table also supports TeamDuplicates disabled.
                local rival = start.p[2]
                if rival.selEnd then
                    local first = main.f_tableCopy(start.p[1])
                    start.f_selectReset(false)
                    start.p[1] = first
                    start.p[2].teamEnd = false
                else
                    start.f_selectReset(true)
                end
                main.f_cmdBufReset()
            end
        end
    end)
end
