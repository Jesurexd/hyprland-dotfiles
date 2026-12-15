hl.config({
    general = {
        gaps_in  = 5,
        gaps_out = 8,
        border_size = 2,
        col = {
            active_border   = { colors = {"rgba(4a4a5aee)", "rgba(9a9aabee)"}, angle = 45 },
            inactive_border = "rgba(d0d0daaa)",
        },
        layout = "dwindle",
    },
    decoration = {
        rounding = 10,
        active_opacity   = 0.94,
        inactive_opacity = 0.88,
        shadow = {
            enabled      = true,
            range        = 14,
            render_power = 3,
            color        = 0x33000000, -- Sombras suaves y elegantes
        },
        blur = {
            enabled   = true,
            size      = 8,
            passes    = 3,
            vibrancy  = 0.2,
        },
    },
    animations = {
        enabled = true,
    },
})
