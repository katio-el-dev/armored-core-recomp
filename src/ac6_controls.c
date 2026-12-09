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
 * taps Cross, releases, then presses and holds while L3 is down (double boost
 * + hold); the KBM keybinds put Space on L3.
 *
 * The left/right sticks keep their True Analogs behavior. Physical L1/R1
 * strafe is suppressed in combat; the left stick handles strafe. The plugin
 * only transforms the pad frame; it does not write game RAM.
 */

#include "mod_plugins.h"
#include "psx_sdl.h"
#include "host_osd.h"

#include <math.h>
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
static int s_db_l3_down;
static int s_db_request;
static int s_db_active;
static int s_db_frame;
static int s_db_cross;
static int s_db_press_frames = 2;
static int s_db_gap_frames = 2;
static int s_db_hold_frames = 4;

/* KBM mouse look integrated into the pad transform. This bypasses the
 * framework's local mouse policy, whose strict event-timestamp handling was
 * resetting capture during fast motion. PSX_KBM_MOUSE enables it (KBM run
 * script); the AC6 profile leaves it unset. */
static int s_mouse_enabled;
static int s_mouse_captured;
static int s_mouse_left_prev;
static int s_mouse_capture_click;
static uint64_t s_mouse_capture_click_ns;
static int s_mouse_have_time;
static int s_mouse_invert_y;
static double s_mouse_mx, s_mouse_my;
static double s_mouse_sens = 0.01;
static double s_mouse_tau_ns = 120.0e6;
static uint64_t s_mouse_last_ns;
static uint8_t s_mouse_rx = 128, s_mouse_ry = 128;
static SDL_Window *s_mouse_win;

static uint64_t mouse_now_ns(void)
{
#if defined(PSX_SDL3)
    return SDL_GetTicksNS();
#else
    return (uint64_t)SDL_GetTicks() * 1000000ull;
#endif
}

static double mouse_env_double(const char *name, double fallback)
{
    const char *value = getenv(name);
    char *end = NULL;
    double parsed;

    if (!value || !*value) return fallback;
    parsed = strtod(value, &end);
    if (end == value || !isfinite(parsed)) return fallback;
    return parsed;
}

static int mouse_clamp_u8(int value)
{
    if (value < 0) return 0;
    if (value > 255) return 255;
    return value;
}

static void mouse_clear_state(void)
{
    s_mouse_mx = 0.0;
    s_mouse_my = 0.0;
    s_mouse_have_time = 0;
    s_mouse_rx = 128;
    s_mouse_ry = 128;
}

static void mouse_release_capture(void)
{
    if (s_mouse_captured && s_mouse_win) {
#if defined(PSX_SDL3)
        SDL_SetWindowRelativeMouseMode(s_mouse_win, false);
#else
        SDL_SetRelativeMouseMode(SDL_FALSE);
#endif
        host_osd_push("Mouse liberado", 1200);
        fprintf(stdout, "psxrecomp: KBM mouse: capture released\n");
        fflush(stdout);
    }
    s_mouse_captured = 0;
    s_mouse_capture_click = 0;
    s_mouse_capture_click_ns = 0;
    mouse_clear_state();
}

static void kbm_mouse_update(int combat)
{
    SDL_Window *win;
    Uint32 buttons;
    int left;

    if (!s_mouse_enabled) return;

    win = SDL_GetKeyboardFocus();
    if (!win) {
        if (s_mouse_captured) {
            fprintf(stdout, "psxrecomp: KBM mouse: capture released (focus lost)\n");
            fflush(stdout);
            mouse_release_capture();
        }
        s_mouse_win = NULL;
        s_mouse_left_prev = 0;
        mouse_clear_state();
        return;
    }
    if (s_mouse_win && win != s_mouse_win && s_mouse_captured)
        mouse_release_capture();
    s_mouse_win = win;

    buttons = SDL_GetMouseState(NULL, NULL);
    left = (buttons & SDL_BUTTON_LMASK) != 0;

    if (left && !s_mouse_left_prev && !s_mouse_captured) {
#if defined(PSX_SDL3)
        if (SDL_SetWindowRelativeMouseMode(win, true)) {
#else
        if (SDL_SetRelativeMouseMode(SDL_TRUE) == 0) {
#endif
            s_mouse_captured = 1;
            s_mouse_capture_click = combat ? 1 : 0;
            s_mouse_capture_click_ns = mouse_now_ns();
            s_mouse_have_time = 0;
            host_osd_push("Mouse capturado", 1200);
            fprintf(stdout, "psxrecomp: KBM mouse: capture acquired\n");
            fflush(stdout);
        } else {
            fprintf(stderr, "psxrecomp: KBM mouse: relative mode failed: %s\n",
                    SDL_GetError());
        }
    }
    s_mouse_left_prev = left;
    if (!left) s_mouse_capture_click = 0;
    if (s_mouse_capture_click && left &&
        mouse_now_ns() - s_mouse_capture_click_ns > 100ull * 1000000ull)
        s_mouse_capture_click = 0;

    if (s_mouse_captured) {
        const Uint8 *keys = SDL_GetKeyboardState(NULL);
        if (keys[SDL_SCANCODE_ESCAPE]) {
            mouse_release_capture();
            return;
        }
        if (!combat) {
            mouse_clear_state();
            return;
        }

        {
#if defined(PSX_SDL3)
            float fx = 0.0f, fy = 0.0f;
            SDL_GetRelativeMouseState(&fx, &fy);
#else
            int ix = 0, iy = 0;
            float fx, fy;
            SDL_GetRelativeMouseState(&ix, &iy);
            fx = (float)ix;
            fy = (float)iy;
#endif
            const uint64_t now = mouse_now_ns();
            if (s_mouse_have_time && now > s_mouse_last_ns) {
                const double decay =
                    exp(-(double)(now - s_mouse_last_ns) / s_mouse_tau_ns);
                s_mouse_mx *= decay;
                s_mouse_my *= decay;
            }
            s_mouse_last_ns = now;
            s_mouse_have_time = 1;

            s_mouse_mx += (double)fx * s_mouse_sens;
            s_mouse_my += (double)fy * s_mouse_sens;
            if (s_mouse_mx > 8.0) s_mouse_mx = 8.0;
            if (s_mouse_mx < -8.0) s_mouse_mx = -8.0;
            if (s_mouse_my > 8.0) s_mouse_my = 8.0;
            if (s_mouse_my < -8.0) s_mouse_my = -8.0;
        }

        if (fabs(s_mouse_mx) < 0.01) s_mouse_mx = 0.0;
        if (fabs(s_mouse_my) < 0.01) s_mouse_my = 0.0;
        s_mouse_rx = (uint8_t)mouse_clamp_u8(
            128 + (int)lround(s_mouse_mx * 127.0));
        s_mouse_ry = (uint8_t)mouse_clamp_u8(
            128 + (int)lround((s_mouse_invert_y ? -s_mouse_my : s_mouse_my) *
                              127.0));
    } else {
        mouse_clear_state();
    }
}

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
    const int combat = combat_active();
    s_db_l3_prev = l3;
    s_db_l3_down = l3;

    kbm_mouse_update(combat);

    if (!combat) {  /* menu/demo: stock pad */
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
     * advanced once per guest VBlank (see ac6_vblank). The macro taps Cross,
     * releases, then presses and HOLDS while L3 (Space) stays down, matching
     * the game's "boost twice and keep the second press" flight input. The
     * direct Cross bit from the same key is suppressed; LShift/L2 can still
     * override the release phase below. */
    if (s_db_enabled) {
        if (l3_edge) {
            s_db_request = 1;
            host_osd_push("Doble boost + hold", 900);
        }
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

    if (s_mouse_enabled) {
        out->rx = s_mouse_rx;
        out->ry = s_mouse_ry;
        if (s_mouse_capture_click) {
            /* The click that acquired relative capture must not fire; keep it
             * suppressed for every resample until the button is released. */
            out->buttons |= PAD_R2 | PAD_SQUARE;
        }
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
    } else {
        const int hold_end =
            s_db_press_frames + s_db_gap_frames + s_db_hold_frames;
        if (s_db_frame < hold_end) {
            s_db_cross = 1;           /* minimum second press */
        } else if (s_db_l3_down) {
            s_db_cross = 1;           /* keep holding while Space is down */
        } else {
            s_db_cross = 0;
            s_db_active = 0;
        }
    }
    s_db_frame++;
}

static void ac6_activate(void)
{
    PSXModPadTransform transform;
    const char *db = getenv("PSX_KBM_DOUBLE_BOOST");

    s_db_enabled = db && *db && strcmp(db, "0") != 0;
    s_db_l3_prev = 0;
    s_db_l3_down = 0;
    s_db_request = 0;
    s_db_active = 0;
    s_db_frame = 0;
    s_db_cross = 0;
    s_db_press_frames = env_frames("PSX_KBM_DOUBLE_BOOST_PRESS_FRAMES", 2);
    s_db_gap_frames = env_frames("PSX_KBM_DOUBLE_BOOST_GAP_FRAMES", 2);
    s_db_hold_frames = env_frames("PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES", 4);

    {
        const char *mouse = getenv("PSX_KBM_MOUSE");
        double tau_ms;
        s_mouse_enabled = mouse && *mouse && strcmp(mouse, "0") != 0;
        s_mouse_sens = mouse_env_double("PSX_KBM_MOUSE_SENS", 0.01);
        if (s_mouse_sens <= 0.0) s_mouse_sens = 0.01;
        tau_ms = mouse_env_double("PSX_KBM_MOUSE_TAU_MS", 120.0);
        if (tau_ms < 10.0) tau_ms = 10.0;
        s_mouse_tau_ns = tau_ms * 1.0e6;
        s_mouse_invert_y =
            mouse_env_double("PSX_KBM_MOUSE_INVERT_Y", 0.0) != 0.0;
        s_mouse_captured = 0;
        s_mouse_capture_click = 0;
        s_mouse_left_prev = 0;
        s_mouse_win = NULL;
        mouse_clear_state();
    }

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
                "(L3 -> Cross tap + hold; press/gap/min-hold = %d/%d/%d frames)\n",
                s_db_press_frames, s_db_gap_frames, s_db_hold_frames);
    if (s_mouse_enabled)
        fprintf(stdout,
                "psxrecomp: KBM mouse look active "
                "(integrated; sens=%.3f tau=%.0fms%s)\n",
                s_mouse_sens, s_mouse_tau_ns / 1.0e6,
                s_mouse_invert_y ? ", invert Y" : "");
    fflush(stdout);
}

PSX_MOD_CONSTRUCTOR(register_ac6_controls)
{
    (void)psx_mod_register_activation_plugin(
        "local.ac6-controls.pad", ac6_activate);
    (void)psx_mod_register_vblank_plugin(
        "local.ac6-controls.pad", ac6_vblank);
}
