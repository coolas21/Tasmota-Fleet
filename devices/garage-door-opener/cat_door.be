# Cat Door: open the door ~6-8 in and stop it.
# All timing on one Berry clock so other rules (e.g. the "Opening" event
# when the door leaves the closed sensor) can't cut the pause short.
#   0 ms    open pulse on      230 ms  open pulse off
#   1450 ms stop pulse on      (PulseTime1 ends it after 0.4 s)
tasmota.add_cmd('CatDoor', def (cmd, idx, payload)
  var stop_ms = int(payload)
  if stop_ms == nil || stop_ms <= 0 stop_ms = 1450 end
  tasmota.cmd('Power1 1')
  tasmota.set_timer(230, def () tasmota.cmd('Power1 0') end)
  tasmota.set_timer(stop_ms, def () tasmota.cmd('Power1 1') end)
  tasmota.resp_cmnd_done()
end)
