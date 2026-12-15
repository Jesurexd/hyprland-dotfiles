hl.config({
    general = {
        gaps_in  = 4,
        gaps_out = 6,
        border_size = 2,
        col = {
            active_border   = { colors = {"rgba(2e9e7eee)", "rgba(b7e7ceee)"}, angle = 45 },
            inactive_border = "rgba(0b2a24aa)",
        },
        layout = "dwindle",
    },
    decoration = {
        rounding = 8,
        active_opacity   = 0.95,
        inactive_opacity = 0.85,
        shadow = {
            enabled      = true,
            range        = 12,
            render_power = 3,
            color        = 0x882e9e7e, -- Glow esmeralda tenue
        },
        blur = {
            enabled   = true,
            size      = 6,
            passes    = 3,
            vibrancy  = 0.4,
        },
    },
    animations = {
        enabled = true,
    },
})
