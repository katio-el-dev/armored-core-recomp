/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 armored-core-recomp contributors
 *
 * Widescreen aspect selector for the experimental widescreen profile.
 * PSX widescreen is mod-owned: game.toml [video] aspect_ratio alone is
 * clamped to 4:3, so an activation plugin must select the fixed aspect.
 *
 * PSX_WS_ASPECT=W:H selects the aspect; default 16:9. 21:9 is accepted, but
 * the framework documents background-coverage limits beyond 16:9.
 */

#include "mod_plugins.h"

#include <stdio.h>
#include <stdlib.h>

static void widescreen_activate(void)
{
    unsigned num = 16, den = 9;
    const char* spec = getenv("PSX_WS_ASPECT");
    if (spec && *spec) {
        if (sscanf(spec, "%u:%u", &num, &den) != 2) {
            fprintf(stderr, "psxrecomp: widescreen: invalid PSX_WS_ASPECT '%s'\n", spec);
            num = 16;
            den = 9;
        }
    }
    if (!psx_mod_set_fixed_display_aspect(num, den)) {
        fprintf(stderr, "psxrecomp: widescreen: aspect %u:%u rejected\n", num, den);
        return;
    }
    fprintf(stdout, "psxrecomp: widescreen mod active (%u:%u)\n", num, den);
    fflush(stdout);
}

PSX_MOD_CONSTRUCTOR(register_widescreen)
{
    (void)psx_mod_register_activation_plugin(
        "local.widescreen.aspect", widescreen_activate);
}
