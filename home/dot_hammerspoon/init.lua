-- Lets the `hs` CLI talk to Hammerspoon (reload, debugging).
require("hs.ipc")

-- Start at login, so the hotkeys survive a restart.
hs.autoLaunch(true)

-- Hyper+M or Cmd+middle-click: jump the cursor to the centre of the next
-- display and focus its frontmost window. Warping avoids crossing the top edge
-- of a full-screen display, which reveals the menu bar and leaves it stuck there.
local function jumpToNextScreen()
  local screen = hs.mouse.getCurrentScreen():next()
  hs.mouse.absolutePosition(hs.geometry.rectMidPoint(screen:fullFrame()))
  for _, win in ipairs(hs.window.orderedWindows()) do
    if win:screen() == screen then
      win:focus()
      return
    end
  end
end

hs.hotkey.bind({ "ctrl", "alt", "shift", "cmd" }, "m", jumpToNextScreen)

-- Global so the tap isn't garbage-collected.
middleClickTap = hs.eventtap.new({ hs.eventtap.event.types.otherMouseDown }, function(event)
  local button = event:getProperty(hs.eventtap.event.properties.mouseEventButtonNumber)
  if button == 2 and event:getFlags():containExactly({ "cmd" }) then
    jumpToNextScreen()
    return true
  end
  return false
end)
middleClickTap:start()

-- Built-in keyboard off while the Dygma Sonsei is connected by Bluetooth.
-- MacBooks only: kanata owns the built-in keyboard there and has an "off" layer
-- that blocks every key. Kanata listens on 127.0.0.1:5829 (set in the chezmoi
-- kanata setup script). blueutil is polled because Hammerspoon has no
-- Bluetooth watcher. Disconnecting the Sonsei (other channel, battery, range)
-- turns the built-in keyboard back on.
if hs.fs.attributes("/usr/local/bin/kanata") then
  local BLUEUTIL = "/opt/homebrew/bin/blueutil"
  local sonseiConnected = nil -- unknown until the first check

  local function setKanataLayer(layer)
    -- Global so the socket isn't garbage-collected before the write finishes.
    kanataSocket = hs.socket.new()
    kanataSocket:connect("127.0.0.1", 5829, function()
      kanataSocket:write(hs.json.encode({ ChangeLayer = { new = layer } }) .. "\n", function()
        kanataSocket:disconnect()
      end)
    end)
  end

  local function checkSonsei()
    hs.task.new(BLUEUTIL, function(code, out)
      if code ~= 0 then return end
      local ok, devices = pcall(hs.json.decode, out)
      if not ok or type(devices) ~= "table" then return end
      local connected = false
      for _, d in ipairs(devices) do
        if type(d.name) == "string" and d.name:match("^Sonsei") then connected = true end
      end
      if connected == sonseiConnected then return end
      local first = sonseiConnected == nil
      sonseiConnected = connected
      setKanataLayer(connected and "off" or "base")
      if connected then
        hs.alert.show("Sonsei connected: built-in keyboard off")
      elseif not first then
        hs.alert.show("Sonsei disconnected: built-in keyboard on")
      end
    end, { "--connected", "--format", "json" }):start()
  end

  -- Globals so the timer and watcher aren't garbage-collected.
  sonseiTimer = hs.timer.doEvery(5, checkSonsei)
  sonseiWake = hs.caffeinate.watcher.new(function(event)
    if event == hs.caffeinate.watcher.systemDidWake then
      sonseiConnected = nil -- resend the layer after sleep
      checkSonsei()
    end
  end)
  sonseiWake:start()
  checkSonsei()
end
