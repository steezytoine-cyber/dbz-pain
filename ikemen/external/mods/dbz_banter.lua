-- The two names in each profile are the roster keys used by rivals.py.
-- Group 9522 is dialogue. Group 9521 remains reserved for combat calls.
local gohan = {
    rival = 'vegeta', id = 'gohan', duration = 82,
    taunt = {[0]={0,1,12}, {3,8,14}, {6,7,13}},
    reply = {[0]=1, 9, 6}, idle = {[0]=10, 10, 6},
    comeback = {[0]=11, 5, 12}, punish = {[0]=4, 7, 13},
}
local vegeta = {
    rival = 'gohan', id = 'vegeta', duration = 158,
    taunt = {[0]={0,1,8}, {3,9,14}, {4,7,13}, {6,4,1}, {6,7,13}, {8,12,0}},
    reply = {[0]=9, 3, 8, 4, 6, 12}, idle = {[0]=10, 9, 7, 10, 7, 8},
    comeback = {[0]=5, 11, 5, 11, 11, 12}, punish = {[0]=0, 4, 13, 6, 4, 8},
}
local roster = {['Teen Gohan']=gohan, ['SSJ Teen Gohan']=gohan,
                Vegeta=vegeta, ['SSJ Vegeta']=vegeta}
-- No changes to the engine RNG or CPU decisions.
local seed = os.time() % 2147483647
local function roll(n)
    seed = seed * 16807 % 2147483647
    return seed % n + 1
end
local function read(side)
    if not player(side) then return end
    local leader = teamleader()
    if leader > 0 and leader ~= side then player(leader) end
    local p = roster[name()]
    if not p or not p.taunt[var(40)] or standby() then return end
    local s = stateno()
    return {pn=playerno(), profile=p, form=var(40), state=s, cpu=ailevel()>0,
        ready=ctrl() and movetype()=='I' and var(19)==0 and var(32)==0,
        busy=s==3500 or (s>=3050 and s<=3110) or s==730 or s==731,
        hit=movetype()=='H', low=life()*3 < lifemax(), won=movehit()>0,
        fall=statetype()=='L', slip=s==740 or s==768}
end
local function pick(a,b,prev)
    local pool = {}
    for _, line in ipairs(a.profile.taunt[a.form]) do
        if prev ~= line then table.insert(pool,line) end
    end
    if a.profile.rival == b.profile.id and prev ~= 2 then table.insert(pool,2) end
    return pool[roll(#pool)]
end
local current, held
local last = {}
local function say(m,i,line,reply)
    local a,b = m[i],m[3-i]
    charSndPlay(a.pn,9522,line,102,false,13)
    last[a.pn] = line
    m.untilTick = m.tick + (line==13 and 62 or line==14 and a.profile==vegeta and 201 or a.profile.duration)
    m.next = m.untilTick + 285 + roll(260)
    m.reply = nil
    if reply and a.profile.rival == b.profile.id then
        m.reply = {i=3-i, at=m.untilTick+16, source=a.pn, target=b.pn}
    end
end
local function direct(m,pressed)
    local a,b = m[1],m[2]
    local t = m.tick
    if a.busy or b.busy or a.hit or b.hit then m.reply = nil end
    m.idle = (a.state==0 and b.state==0) and m.idle+1 or 0
    for i=1,2 do
        local p = m[i]
        local old = m.previous[i]
        if old and old.pn == p.pn then
            if p.low and not old.low then m.event = {i=i,kind='comeback',expires=t+180}
            elseif p.slip or (p.won and not old.won) then
                m.event = {i=i,kind='punish',expires=t+95}
            end
        end
        m.previous[i] = p
    end
    if a.busy or b.busy then m.event = nil; return end
    if t < m.untilTick then return end
    if pressed and not a.cpu and a.ready and a.state == 0 then
        charMapSet(a.pn,'pain_taunt',1)
        say(m,1,pick(a,b,last[a.pn]),true)
        return
    end
    local q = m.reply
    if q and t >= q.at then
        m.reply = nil
        local p = m[q.i]
        if p.pn==q.target and m[3-q.i].pn==q.source and p.ready then
            say(m,q.i,p.profile.reply[p.form],false)
        end
        return
    end
    if t < m.next or a.hit or b.hit then return end
    local e = m.event
    if e and t <= e.expires and m[e.i].ready then
        m.event = nil
        local p = m[e.i]
        if e.kind=='comeback' or roll(100) <= (p.profile==vegeta and 61 or p.form==2 and 20 or 38) then
            local line = p.profile[e.kind][p.form]
            if line == last[p.pn] then line = pick(p,m[3-e.i],line) end
            say(m,e.i,line,false)
            return
        end
    end
    if not a.ready or not b.ready then return end
    local opening = m.opening and t < 170
    if opening or m.idle >= m.wait then
        local i = roll(3)==1 and 1 or 2
        if a.profile==vegeta then i=3-i end
        local p,r = m[i],m[3-i]
        local line = p.profile.idle[p.form]
        if opening or line==last[p.pn] or roll(3)==1 then line = pick(p,r,last[p.pn]) end
        say(m,i,line,true)
        m.opening = false
        m.wait = 210+roll(135)
    end
end
hook.add('loop','pain.banter',function()
    if network() or gamemode('demo') or paused() then return end
    local j = config.JoystickConfig[1].Joystick
    local key = getKey()
    local down = key=='t' or key=='T' or (j>=0 and getJoystickPresent(j)
        and getJoystickName(j):find('DualSense',1,true) and getJoystickKey(j)=='13')
    local pressed = down and not held
    held = down
    if current and current[1] then charMapSet(current[1].pn,'pain_taunt',0) end
    if roundstate()~=2 then current=nil; return end
    local now = gametime()
    if not current or current.round~=roundno() or current.time>now then
        current = {tick=0, time=now-1, round=roundno(), previous={}, idle=0, wait=215+roll(94),
                   next=55+roll(38), untilTick=0, opening=roundno()>1 and roll(3)~=1}
    end
    if current.time==now then return end
    current.time, current.tick = now, current.tick+1
    current[1],current[2] = read(1),read(2)
    player(1)
    if current[1] and current[2] then direct(current,pressed) end
end)
