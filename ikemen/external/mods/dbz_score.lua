-- DBZ Pain, IKEMEN GO 0.99. One native BGM stream for both players.
local canyon = {'canyon', 'iron'}
local prince = {'abyss', 'iron'}
local stages = {['Rocky Wasteland'] = canyon, ['Sunset Overpass'] = prince}

local function playlist()
    local list = stages[stagevar('info.name')]
    if not list then return nil end
    -- Choose the stage playlist at round entry. Cues below can interrupt it.
    for side = 1, 2 do
        if player(side) and (name() == 'Vegeta' or name() == 'SSJ Vegeta') then
            if side == 1 or var(40) == 5 then list = prince end
        end
    end
    player(1)
    return list
end
-- Logical var(40) transitions. Vegeta's first two gold forms share an art bank.
-- Offsets from the first frozen frame of state 3500, in simulation ticks.
local gohan = {[1] = {[2] = {tick = 116, track = 'fracture'}}}
local vegeta = {
    [0] = {[1] = {tick = 60, track = 'pride'}},
}
for from = 0,4 do
    vegeta[from] = vegeta[from] or {}
    vegeta[from][5] = {tick = 456, track = 'ultra-ego'}
end
local cues = {
    ['Teen Gohan'] = gohan, ['SSJ Teen Gohan'] = gohan,
    ['Vegeta'] = vegeta, ['SSJ Vegeta'] = vegeta,
}
-- The Ultra Ego theme is optional. A missing cue leaves the decoder untouched.
local function play(track)
    local file = 'data/dbzpain/music/' .. track .. '.mp3'
    if not main.f_fileExists(file) then return nil end
    main.f_playBGM(true, file, 0, 50)
    return file
end

local function advance(m)
    local tracks = m.tracks
    for _ = 1, #tracks do
        local index = m.next
        m.next = index % #tracks + 1
        local file = play(tracks[index])
        if file then return file end
    end
end

local function reveal(p, now)
    local form = var(40)
    if stateno() ~= 3500 then
        p.cue = nil
    elseif form ~= p.form then
        local fighter = cues[name()]
        local from = fighter and fighter[p.form]
        p.cue = from and from[form]
        p.start = now
    end
    p.form = form
    if p.cue and now - p.start >= p.cue.tick then
        local track = p.cue.track
        p.cue = nil
        return track
    end
end

local match
hook.add('loop', 'dbz.score', function()
    if main.flags['-nomusic'] or main.flags['-nosound'] or gamemode('demo') then return end
    if roundstate() ~= 2 then
        match = nil
        return
    end
    if paused() then return end
    local now = gametime()
    if not match or match.round ~= roundno() or now < match.time then
        match = {round = roundno(), time = now, tracks = playlist(), next = 1, {}, {}}
        if match.tracks then match.file = advance(match) end
    end
    if not match.tracks then return end
    match.time = now
    local wanted
    for side = 1, 2 do
        if player(side) then
            local cue = reveal(match[side], now)
            -- Consume both events on a tie. Player one wins the exact same tick.
            wanted = wanted or cue
        end
    end
    player(1)
    if wanted then
        local file = play(wanted)
        if file then match.file = file; return end
    end
    -- Use the decoder's position, never a countdown left by a replaced cue.
    if match.file and main.lastBgm == match.file and bgmlength() > 0 and bgmposition() >= bgmlength() then
        match.file = advance(match)
    end
end)
