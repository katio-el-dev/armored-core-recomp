/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 armored-core-recomp contributors
 *
 * Widescreen aspect activation for the optional True Analogs / keyboard +
 * mouse profile of Armored Core (USA) SCUS-94182.
 *
 * The display aspect on PSX is mod-owned: the runtime clamps the configured
 * aspect to 4:3 unless a trusted plugin asks for a fixed one through
 * psx_mod_set_fixed_display_aspect() (see psxrecomp runtime/src/main.cpp,
 * "widescreen is mod-owned on PSX; clamping display aspect"). [video]
 * aspect_ratio in game.toml therefore stays "4:3" and this plugin is the
 * only thing that turns the window into 16:9.
 *
 * The plugin does not touch the guest: no RAM writes, no pad transform, no
 * vblank hook, no overlay handling. It only selects the host display aspect
 * and logs it.
 *
 * The aspect is read from PSX_WS_ASPECT ("W:H", default 4:3). An invalid
 * value degrades to 4:3 with a warning; it never aborts the boot. Set
 * PSX_WS_ASPECT=16:9 to opt into the experimental wide view.
 */

#include "mod_plugins.h"

#include <stdio.h>
#include <stdlib.h>

#define PSX_WS_DEFAULT_NUM 4u
#define PSX_WS_DEFAULT_DEN 3u
#define PSX_WS_PLUGIN_ID "local.widescreen.aspect"

/* Reads PSX_WS_ASPECT and requests the fixed display aspect. Never aborts:
 * a malformed value falls back to 16:9 and a rejected request only logs. */
static void widescreen_activate(void)
{
    const char *value = getenv("PSX_WS_ASPECT");
    unsigned int num = PSX_WS_DEFAULT_NUM;
    unsigned int den = PSX_WS_DEFAULT_DEN;

    if (value && *value) {
        unsigned int parsed_num = 0;
        unsigned int parsed_den = 0;
        if (sscanf(value, "%u:%u", &parsed_num, &parsed_den) == 2 &&
            parsed_num > 0u && parsed_den > 0u) {
            num = parsed_num;
            den = parsed_den;
        } else {
            fprintf(stderr,
                    "psxrecomp: widescreen: invalid PSX_WS_ASPECT '%s'\n",
                    value);
            fprintf(stderr,
                    "psxrecomp: widescreen: falling back to %u:%u\n",
                    num, den);
            num = PSX_WS_DEFAULT_NUM;
            den = PSX_WS_DEFAULT_DEN;
        }
    }

    if (!psx_mod_set_fixed_display_aspect(num, den)) {
        fprintf(stderr, "psxrecomp: widescreen: aspect %u:%u rejected\n",
                num, den);
        return;
    }

    fprintf(stdout, "psxrecomp: widescreen mod active (%u:%u)\n", num, den);
    fflush(stdout);
}

PSX_MOD_CONSTRUCTOR(register_widescreen)
{
    (void)psx_mod_register_activation_plugin(PSX_WS_PLUGIN_ID,
                                              widescreen_activate);
}
