-- Strategy Circle (game-PC side). Read-only: reads state of every car and POSTs it to the strategist PC.
-- Install: assettocorsa/apps/lua/StrategyCircle/  (folder name must match this file name)

local SERVER_URL = 'http://192.168.50.2:8765/ingest' -- strategist PC on the direct ethernet link
local SEND_HZ = 10

local sinceSend, busyFor = 0, 0
local busy = false
local sent, failed, lastError = 0, 0, ''

local function esc(s)
  return (tostring(s):gsub('[%c"\\]', function(ch)
    if ch == '"' then return '\\"' elseif ch == '\\' then return '\\\\' else return ' ' end
  end))
end

local function snapshot()
  local sim = ac.getSim()
  local parts = {}
  for i = 0, sim.carsCount - 1 do
    local c = ac.getCar(i)
    if c and c.isConnected ~= false then
      local name = c:driverName()
      if name and name ~= '' then
        parts[#parts + 1] = string.format(
          '{"i":%d,"n":"%s","s":%.5f,"l":%d,"pit":%d,"b":%d,"v":%.1f}',
          i, esc(name), c.splinePosition, c.lapCount,
          c.isInPitlane and 1 or 0, c.bestLapTimeMs or 0, c.speedKmh)
      end
    end
  end
  return string.format('{"trackLen":%.1f,"me":0,"cars":[%s]}', sim.trackLengthM, table.concat(parts, ','))
end

local function send()
  busy, busyFor = true, 0
  local ok, err = pcall(function()
    web.post(SERVER_URL, { ['Content-Type'] = 'application/json' }, snapshot(), function(e)
      busy = false
      if e then failed = failed + 1; lastError = tostring(e) else sent = sent + 1; lastError = '' end
    end)
  end)
  if not ok then busy = false; failed = failed + 1; lastError = tostring(err) end
end

function script.update(dt)
  sinceSend = sinceSend + dt
  if busy then
    busyFor = busyFor + dt
    if busyFor > 2 then busy = false end -- watchdog: callback never came back
  elseif sinceSend >= 1 / SEND_HZ then
    sinceSend = 0
    send()
  end
end

function script.windowMain(dt)
  ui.text('Streaming to ' .. SERVER_URL)
  ui.text(string.format('Sent: %d   Failed: %d', sent, failed))
  if lastError ~= '' then ui.textColored(lastError, rgbm(1, 0.4, 0.3, 1)) end
end
