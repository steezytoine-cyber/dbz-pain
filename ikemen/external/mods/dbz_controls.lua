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
        key = tonumber(getJoystickKey(j)) or -1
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
                or not start.p[2].selEnd and 'PICK YOUR RIVAL' or 'CHOOSE STAGE'
            if main.txt_mainSelect.text ~= title then main.txt_mainSelect:update({text = title}) end
        end
    end)
    hook.add('main.menu.loop', 'pain.cpu', function()
        local items = main.menu.items
        if items[1] and items[1].itemname ~= 'dbzcpu' then
            table.insert(items, 1, {data = text:create({window = items[1].data.window}),
                itemname = 'dbzcpu', displayname = 'VS CPU', paramname = 'menu_itemname_dbzcpu'})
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
