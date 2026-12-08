/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 armored-core-recomp contributors
 *
 * AC6-inspired trigger controls for the optional True Analogs profile of
 * Armored Core (USA) SCUS-94182.
 *
 * Only acts during player combat, detected by the combat poll signature at
 * 0x80079524 plus the gameplay timer at 0x801A5DC4. Menus and the attract
 * demo keep the stock pad untouched.
 *
 * True Analogs build only: the presented pad must stay DualShock (0x73).
 * The game's patched parser rejects digital packets.
 *
 * Mapping:
 *   RT / R2 -> FIRE WEAPON   (guest Square)
 *   LT / L2 -> BOOST         (guest Cross)
 *   R1      -> ACTION/SWORD  (guest Circle)
 *   L1      -> CHANGE WEAPON (guest Triangle)
 *
 * The left/right sticks keep their True Analogs behavior. Physical L1/R1
 * strafe is suppressed in combat; the left stick handles strafe. The plugin
 * only transforms the pad frame; it does not write game RAM.
 */

#include "mod_plugins.h"

#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* PSX pad bits, active-low (0 = pressed). */
#define PAD_L2       0x0100u
#define PAD_R2       0x0200u
#define PAD_L1       0x0400u
#define PAD_R1       0x0800u
#define PAD_TRIANGLE 0x1000u
#define PAD_CIRCLE   0x2000u
#define PAD_CROSS    0x4000u
#define PAD_SQUARE   0x8000u

/* Combat verdict: prologue of the player poll plus a non-zero mission timer.
 * The demo and menus do not satisfy this. */
#define POLL_ADDR      0x80079524u
#define POLL_W0        0x27BDFFE8u  /* addiu sp,sp,-0x18 */
#define POLL_W1        0xAFB00010u  /* sw s0,0x10(sp) */
#define POLL_W2        0x3C108004u  /* lui s0,0x8004 */
#define TIMER_ADDR     0x801A5DC4u

static int s_lt_held;
static int s_rt_held;

static int combat_active(void)
{
    if (psx_mod_read_word(POLL_ADDR + 0u) != POLL_W0) return 0;
    if (psx_mod_read_word(POLL_ADDR + 4u) != POLL_W1) return 0;
    if (psx_mod_read_word(POLL_ADDR + 8u) != POLL_W2) return 0;
    if (psx_mod_read_word(TIMER_ADDR) == 0u) return 0;
    return 1;
}

/* 0..255 trigger level, from the host trigger axes when present, otherwise
 * from the active-low L2/R2 button bits. */
static int trigger_level(const PSXModPadFrame *frame, uint32_t flag,
                         uint32_t value, uint32_t pad_bit)
{
    if (frame->host_flags & flag) return (int)value;
    return (frame->buttons & pad_bit) ? 0 : 255;
}

/* Hysteresis: press above 96, release below 64. */
static int held(int level, int *state)
{
    if (level > 96) *state = 1;
    else if (level < 64) *state = 0;
    return *state;
}

static int ac6_transform(const PSXModPadFrame *frame, PSXModPadOutput *out)
{
    if (!combat_active()) return 0;  /* menu/demo: stock pad */

    const int lt = trigger_level(frame, PSX_MOD_PAD_HOST_LT,
                                 frame->host_lt, PAD_L2);
    const int rt = trigger_level(frame, PSX_MOD_PAD_HOST_RT,
                                 frame->host_rt, PAD_R2);
    const int lt_down = held(lt, &s_lt_held);
    const int rt_down = held(rt, &s_rt_held);

    /* The right stick drives look through the True Analogs patch; the
     * physical triggers must not also press LOOK UP/DOWN. */
    out->buttons |= PAD_L2 | PAD_R2;

    if (rt_down) out->buttons &= ~PAD_SQUARE;   /* fire */
    if (lt_down) out->buttons &= ~PAD_CROSS;    /* boost */

    if ((frame->buttons & PAD_R1) == 0) {       /* physical R1 */
        out->buttons |= PAD_R1;                 /* suppress strafe */
        out->buttons &= ~PAD_CIRCLE;            /* blade */
    }
    if ((frame->buttons & PAD_L1) == 0) {       /* physical L1 */
        out->buttons |= PAD_L1;                 /* suppress strafe */
        out->buttons &= ~PAD_TRIANGLE;          /* change weapon */
    }

    return 1;
}

static void ac6_activate(void)
{
    PSXModPadTransform transform;
    memset(&transform, 0, sizeof transform);
    transform.struct_size = sizeof transform;
    transform.allowed_types =
        PSX_MOD_PAD_TYPE_BIT(PSX_MOD_PAD_DUALSHOCK);
    transform.initial_type = PSX_MOD_PAD_DUALSHOCK;
    transform.transform = ac6_transform;

    if (!psx_mod_set_pad_transform(0, &transform)) {
        fprintf(stderr, "psxrecomp: AC6 controls: pad transform rejected\n");
        return;
    }
    fprintf(stdout, "psxrecomp: AC6 controls active (P1, True Analogs)\n");
    fflush(stdout);
}

PSX_MOD_CONSTRUCTOR(register_ac6_controls)
{
    (void)psx_mod_register_activation_plugin(
        "local.ac6-controls.pad", ac6_activate);
}
