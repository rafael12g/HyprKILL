-- HyprKILL geometry and independent power policy. Personal overrides load later.
local data = os.getenv("XDG_DATA_HOME") or os.getenv("HOME") .. "/.local/share"
local cache = os.getenv("XDG_CACHE_HOME") or os.getenv("HOME") .. "/.cache"
local state = os.getenv("XDG_STATE_HOME") or os.getenv("HOME") .. "/.local/state"
dofile(data .. "/hyprkill/design/fallback.lua")
local theme = io.open(cache .. "/hyprkill/theme/current/hyprland.lua", "r")
if theme then
    theme:close()
    dofile(cache .. "/hyprkill/theme/current/hyprland.lua")
end
local settings = { profile = "balanced" }
local preferences = io.open(state .. "/hyprkill/desktop.lua", "r")
if preferences then
    preferences:close()
    settings = dofile(state .. "/hyprkill/desktop.lua")
end
local eco = settings.profile == "eco" or settings.profile == "ultralight"
local effects = settings.effects or (settings.profile == "performance" and "cinematic" or "precise")
local animated = not eco and effects ~= "off" and settings.animations ~= false
local cinematic = animated and effects == "cinematic"
local expensive = cinematic and settings.profile == "performance"
local opacity = eco and 1 or (settings.opacity or 1)
hl.config({
    general = { border_size = settings.border or @border_width@, gaps_in = settings.inner or @inner@,
                gaps_out = settings.outer or @outer@ },
    ["render.direct_scanout"] = eco and 1 or 0,
    misc = { background_color = "rgb(@background_hex@)" },
    decoration = { rounding = @corner@, active_opacity = opacity, inactive_opacity = opacity,
        fullscreen_opacity = 1.0, blur = { enabled = expensive and opacity < 1, passes = 1,
        size = 3, special = false, popups = false }, shadow = { enabled = expensive, range = 6 } },
    animations = { enabled = animated },
})
hl.window_rule({ name = "hyprkill-quick", match = { class = "^org[.]hyprkill[.]Quick$" },
    float = true, center = true })
hl.curve("hyprkill", { type = "bezier", points = @curve@ })
for _, spec in ipairs({
    {"windows", "popin 96%"}, {"windowsIn", "popin 96%"}, {"windowsOut", "popin 96%"},
    {"windowsMove"}, {"workspaces", "slide"}, {"workspacesIn", "slide"},
    {"workspacesOut", "slide"}, {"fade"}, {"border"}, {"borderangle"},
}) do
    hl.animation({ leaf = spec[1], enabled = animated and spec[1] ~= "borderangle",
        speed = cinematic and @performance@ or @balanced@, bezier = "hyprkill", style = spec[2] })
end
-- An exact advertised laptop mode, inherited over Hyprixe's monitor baseline.
HYPRKILL_APPLY_PANEL_MODE = function()
    if not settings.mode then return end
    local output = hl.get_monitor(settings.mode.output)
    if output and not output.is_mirror then
        local res = settings.mode.mode:match("^([0-9]+x[0-9]+)@")
        if output.width and output.height and res ~= ("%dx%d"):format(output.width, output.height) then return end
        hyprixe_display_apply({{
            output = settings.mode.output, description = output.description or "",
            mode = settings.mode.mode,
        }})
    end
end
hl.on("monitor.added", HYPRKILL_APPLY_PANEL_MODE)
HYPRKILL_APPLY_PANEL_MODE()

-- Reassert ECO constraints after personal appearance overrides.
HYPRKILL_ENFORCE_ECO = function()
    if not eco then return end
    hl.config({
        animations = { enabled = false },
        decoration = { active_opacity = 1.0, inactive_opacity = 1.0,
            fullscreen_opacity = 1.0, blur = { enabled = false }, shadow = { enabled = false } },
    })
end
