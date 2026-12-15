hl.config({
    general = {
        gaps_in  = 3,
        gaps_out = 6,
        border_size = 2,
        col = {
            active_border   = { colors = {"rgba(9370dbff)", "rgba(ff79c6ff)"}, angle = 45 },
            inactive_border = "rgba(18122488)",
        },
        layout = "dwindle",
    },
    decoration = {
        rounding = 10,
        active_opacity   = 0.94,
        inactive_opacity = 0.84,
        shadow = {
            enabled      = true,
            range        = 8,
            render_power = 2,
            color        = 0x559370db, -- Glow morado neón sutil y envolvente
        },
        blur = {
            enabled   = true,
            size      = 8,
            passes    = 3,
            vibrancy  = 0.3,
        },
    },
    animations = {
        enabled = true,
    },
})
