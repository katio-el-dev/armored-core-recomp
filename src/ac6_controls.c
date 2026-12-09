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
 * Optional KBM extension: with PSX_KBM_DOUBLE_BOOST=1, the virtual L3 input
 * emits two Cross pulses (double boost); the KBM keybinds put Space on L3.
 *
 * The left/right sticks keep their True Analogs behavior. Physical L1/R1
 * strafe is suppressed in combat; the left stick handles strafe. The plugin
 * only transforms the pad frame; it does not write game RAM.
 */

#include "mod_plugins.h"

#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* PSX pad bits, active-low (0 = pressed). */
#define PAD_L3       0x0002u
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
/* Optional KBM double boost: L3 is a virtual macro input, enabled by the KBM
 * launcher through PSX_KBM_DOUBLE_BOOST. The AC6 profile leaves it unset.
 * The pulse is advanced once per guest VBlank so the game sees exact frames,
 * independent of host scheduling. */
static int s_db_enabled;
static int s_db_l3_prev;
static int s_db_request;
static int s_db_active;
static int s_db_frame;
static int s_db_cross;
static int s_db_press_frames = 2;
static int s_db_gap_frames = 2;
static int s_db_hold_frames = 6;

static int env_frames(const char *name, int fallback)
{
    const char *value = getenv(name);
    char *end = NULL;
    long parsed;

    if (!value || !*value) return fallback;
    parsed = strtol(value, &end, 10);
    if (end == value) return fallback;
    if (parsed < 1) parsed = 1;
    if (parsed > 30) parsed = 30;
    return (int)parsed;
}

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
    const int l3 = (frame->buttons & PAD_L3) == 0;
    const int l3_edge = l3 && !s_db_l3_prev;
    s_db_l3_prev = l3;

    if (!combat_active()) {  /* menu/demo: stock pad */
        s_db_request = 0;
        s_db_active = 0;
        s_db_cross = 0;
        return 0;
    }

    const int lt = trigger_level(frame, PSX_MOD_PAD_HOST_LT,
                                 frame->host_lt, PAD_L2);
    const int rt = trigger_level(frame, PSX_MOD_PAD_HOST_RT,
                                 frame->host_rt, PAD_R2);
    const int lt_down = held(lt, &s_lt_held);
    const int rt_down = held(rt, &s_rt_held);

    /* Double boost: a press of the virtual L3 input requests a macro that is
     * advanced once per guest VBlank (see ac6_vblank). The direct Cross bit
     * from the same key is suppressed; LShift/L2 can still override the
     * release phase below. Holding the key after the macro does not repeat
     * it; release and press again to fire a new double boost. */
    if (s_db_enabled) {
        if (l3_edge) s_db_request = 1;
        if (s_db_request || s_db_active || l3) {
            out->buttons |= PAD_CROSS | PAD_L3;
            if (s_db_active && s_db_cross) out->buttons &= ~PAD_CROSS;
        }
    }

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

static void ac6_vblank(void)
{
    if (!s_db_enabled) return;
    if (!combat_active()) {
        s_db_request = 0;
        s_db_active = 0;
        s_db_cross = 0;
        return;
    }
    if (s_db_request) {
        s_db_request = 0;
        s_db_active = 1;
        s_db_frame = 0;
        s_db_cross = 0;
    }
    if (!s_db_active) return;

    if (s_db_frame < s_db_press_frames) {
        s_db_cross = 1;
    } else if (s_db_frame < s_db_press_frames + s_db_gap_frames) {
        s_db_cross = 0;
    } else if (s_db_frame <
               s_db_press_frames + s_db_gap_frames + s_db_hold_frames) {
        s_db_cross = 1;
    } else {
        s_db_cross = 0;
        s_db_active = 0;
    }
    s_db_frame++;
}

static void ac6_activate(void)
{
    PSXModPadTransform transform;
    const char *db = getenv("PSX_KBM_DOUBLE_BOOST");

    s_db_enabled = db && *db && strcmp(db, "0") != 0;
    s_db_l3_prev = 0;
    s_db_request = 0;
    s_db_active = 0;
    s_db_frame = 0;
    s_db_cross = 0;
    s_db_press_frames = env_frames("PSX_KBM_DOUBLE_BOOST_PRESS_FRAMES", 2);
    s_db_gap_frames = env_frames("PSX_KBM_DOUBLE_BOOST_GAP_FRAMES", 2);
    s_db_hold_frames = env_frames("PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES", 6);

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
    if (s_db_enabled)
        fprintf(stdout,
                "psxrecomp: KBM double boost active "
                "(L3 -> Cross x2; press/gap/hold = %d/%d/%d frames)\n",
                s_db_press_frames, s_db_gap_frames, s_db_hold_frames);
    fflush(stdout);
}

PSX_MOD_CONSTRUCTOR(register_ac6_controls)
{
    (void)psx_mod_register_activation_plugin(
        "local.ac6-controls.pad", ac6_activate);
    (void)psx_mod_register_vblank_plugin(
        "local.ac6-controls.pad", ac6_vblank);
}
