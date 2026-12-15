hl.config({
    general = {
        gaps_in  = 5,
        gaps_out = 8,
        border_size = 2,
        col = {
            active_border   = { colors = {"rgba(4fb3daff)", "rgba(98d5eeff)"}, angle = 45 }, -- Celeste brillante completo
            inactive_border = "rgba(04202e99)",
        },
        layout = "dwindle",
    },
    decoration = {
        rounding = 10,
        active_opacity   = 0.94,
        inactive_opacity = 0.85,
        shadow = {
            enabled      = true,
            range        = 22,    -- Radio amplio para que la sombra se disipe con elegancia
            render_power = 4,    -- Caída suave hacia los bordes
            color        = 0x444fb3da, -- Alpha sutil con el tono celeste del rayo
        },
        blur = {
            enabled   = true,
            size      = 8,
            passes    = 3,
            vibrancy  = 0.35,
        },
    },
    animations = {
        enabled = true,
    },
})
