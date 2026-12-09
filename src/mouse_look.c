/* SPDX-License-Identifier: MIT
 * Copyright (c) 2026 armored-core-recomp contributors
 *
 * Relative mouse aiming for the optional keyboard + mouse profile of
 * Armored Core (USA) SCUS-94182 on the True Analogs build.
 *
 * The True Analogs patch maps the right analog stick to camera turn/pitch.
 * This plugin registers the framework's local P1 mouse policy and turns mouse
 * motion into a decaying right-stick deflection. It never writes game RAM.
 *
 * Capture: the first LMB press in the game window captures the pointer; Escape
 * releases it. Capture persists across menus/cutscenes while output is
 * suspended, so re-entering combat does not require another click. The pointer
 * stays inside a windowed/borderless session once captured; mouse look only
 * moves the right stick in combat. Menus and the attract demo keep the stock
 * pad.
 *
 * Environment:
 *   PSX_KBM_MOUSE_SENS      stick units per mouse count (default 0.01)
 *   PSX_KBM_MOUSE_TAU_MS    decay time constant in ms (default 120)
 *   PSX_KBM_MOUSE_INVERT_Y  1 to invert vertical look (default 0)
 */

#include "mod_plugins.h"
#include "psx_sdl.h"

#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Combat verdict: prologue of the player poll plus a non-zero mission timer.
 * The demo and menus do not satisfy this. Same addresses as the AC6 plugin. */
#define POLL_ADDR   0x80079524u
#define POLL_W0     0x27BDFFE8u  /* addiu sp,sp,-0x18 */
#define POLL_W1     0xAFB00010u  /* sw s0,0x10(sp) */
#define POLL_W2     0x3C108004u  /* lui s0,0x8004 */
#define TIMER_ADDR  0x801A5DC4u

static double   s_mx;                 /* virtual right-stick deflection */
static double   s_my;
static double   s_sens = 0.01;        /* stick units per mouse count */
static double   s_tau_ns = 120.0e6;   /* decay time constant */
static int      s_invert_y;
static int      s_have_sample;
static uint64_t s_last_sample_ns;

/* Window confinement: keep the pointer inside the game window while it has
 * focus, even before LMB captures it for relative look. This is what stops a
 * windowed/borderless session from leaking the cursor to the desktop. */
static int         s_confine_enabled = 1;
static int         s_confine_active;
static int         s_confine_notice;
static SDL_Window *s_confine_win;
static int         s_confine_w, s_confine_h;

static void confine_clear(void)
{
#if defined(PSX_SDL3)
    if (s_confine_win && s_confine_active &&
        SDL_GetKeyboardFocus() == s_confine_win) {
        SDL_SetWindowMouseRect(s_confine_win, NULL);
        SDL_SetWindowMouseGrab(s_confine_win, false);
    }
#endif
    s_confine_win = NULL;
    s_confine_w = 0;
    s_confine_h = 0;
    s_confine_active = 0;
}

static void confine_window(int force)
{
#if defined(PSX_SDL3)
    SDL_Window *win;
    SDL_Rect rect;
    int w = 0, h = 0;
    int changed;

    if (!s_confine_enabled) return;

    win = SDL_GetKeyboardFocus();
    if (!win) {
        confine_clear();
        return;
    }
    SDL_GetWindowSize(win, &w, &h);
    if (w <= 0 || h <= 0) {
        confine_clear();
        return;
    }
    changed = win != s_confine_win || w != s_confine_w || h != s_confine_h ||
              !s_confine_active;
    if (!force && !changed) return;

    rect.x = 0;
    rect.y = 0;
    rect.w = w;
    rect.h = h;
    if (!SDL_SetWindowMouseRect(win, &rect)) {
        if (!SDL_SetWindowMouseGrab(win, true)) {
            if (!s_confine_notice) {
                fprintf(stderr,
                        "psxrecomp: KBM mouse: window confinement unavailable (%s)\n",
                        SDL_GetError());
                s_confine_notice = 1;
            }
            return;
        }
    }
    s_confine_win = win;
    s_confine_w = w;
    s_confine_h = h;
    s_confine_active = 1;
    if (changed) {
        fprintf(stdout,
                "psxrecomp: KBM mouse: window confinement active (%dx%d)\n",
                w, h);
        fflush(stdout);
    }
#endif
}

static int combat_active(void)
{
    if (psx_mod_read_word(POLL_ADDR + 0u) != POLL_W0) return 0;
    if (psx_mod_read_word(POLL_ADDR + 4u) != POLL_W1) return 0;
    if (psx_mod_read_word(POLL_ADDR + 8u) != POLL_W2) return 0;
    if (psx_mod_read_word(TIMER_ADDR) == 0u) return 0;
    return 1;
}

static int mouse_eligible(uint32_t native_buttons)
{
    (void)native_buttons;
    /* Called every frame on the SDL owner thread. Confine the pointer while
     * the game window has focus; allow capture anywhere so a click can start
     * relative look. Look output is gated separately by combat_active() in the
     * event/sample callbacks; menus stay neutral. */
    confine_window(1);
    return 1;
}

static void mouse_reset(void)
{
    s_mx = 0.0;
    s_my = 0.0;
    s_have_sample = 0;
}

static void mouse_event(const PSXModMouseEvent *event)
{
    if (!event) return;

    switch (event->type) {
    case PSX_MOD_MOUSE_RESET:
    case PSX_MOD_MOUSE_ACQUIRED:
        mouse_reset();
        confine_window(1);
        break;
    case PSX_MOD_MOUSE_MOTION:
        if (!combat_active()) {
            mouse_reset();
            break;
        }
        if (!isfinite(event->dx) || !isfinite(event->dy)) break;
        s_mx += event->dx * s_sens;
        s_my += event->dy * s_sens;
        /* Bound the accumulator so a huge relative jump cannot linger. */
        if (s_mx > 8.0) s_mx = 8.0;
        if (s_mx < -8.0) s_mx = -8.0;
        if (s_my > 8.0) s_my = 8.0;
        if (s_my < -8.0) s_my = -8.0;
        if (!s_have_sample) {
            s_last_sample_ns = event->time_ns;
            s_have_sample = 1;
        }
        break;
    default:
        break;
    }
}

static void mouse_sample(uint64_t now_ns, PSXModMouseOutput *output)
{
    double dt_ns = 0.0;
    double x, y;
    int rx, ry;

    if (!output) return;

    confine_window(1);

    if (!combat_active()) {
        mouse_reset();
        output->struct_size = sizeof(*output);
        output->override_right = 1;
        output->rx = 128;
        output->ry = 128;
        return;
    }

    if (s_have_sample && now_ns > s_last_sample_ns)
        dt_ns = (double)(now_ns - s_last_sample_ns);
    s_last_sample_ns = now_ns;
    s_have_sample = 1;

    if (dt_ns > 0.0) {
        const double decay = exp(-dt_ns / s_tau_ns);
        s_mx *= decay;
        s_my *= decay;
    }

    if (fabs(s_mx) < 0.01) s_mx = 0.0;
    if (fabs(s_my) < 0.01) s_my = 0.0;

    x = s_mx;
    y = s_invert_y ? -s_my : s_my;
    rx = 128 + (int)lround(x * 127.0);
    ry = 128 + (int)lround(y * 127.0);
    if (rx < 0) rx = 0;
    if (rx > 255) rx = 255;
    if (ry < 0) ry = 0;
    if (ry > 255) ry = 255;

    output->struct_size = sizeof(*output);
    output->override_right = 1;
    output->rx = (uint32_t)rx;
    output->ry = (uint32_t)ry;
}

static double env_double(const char *name, double fallback)
{
    const char *value = getenv(name);
    char *end = NULL;
    double parsed;

    if (!value || !*value) return fallback;
    parsed = strtod(value, &end);
    if (end == value || !isfinite(parsed)) return fallback;
    return parsed;
}

static void mouse_activate(void)
{
    PSXModMousePolicy policy;
    double tau_ms;
    const char *confine = getenv("PSX_KBM_CONFINE_WINDOW");

    s_confine_enabled = !confine || strcmp(confine, "0") != 0;

    s_sens = env_double("PSX_KBM_MOUSE_SENS", 0.01);
    if (s_sens <= 0.0) s_sens = 0.01;

    tau_ms = env_double("PSX_KBM_MOUSE_TAU_MS", 120.0);
    if (tau_ms < 10.0) tau_ms = 10.0;
    s_tau_ns = tau_ms * 1.0e6;

    s_invert_y = env_double("PSX_KBM_MOUSE_INVERT_Y", 0.0) != 0.0;
    mouse_reset();

    policy.struct_size = sizeof(policy);
    policy.hold_control = PSX_MOD_MOUSE_HOLD_NONE;
    policy.eligible = mouse_eligible;
    policy.event = mouse_event;
    policy.sample = mouse_sample;

    if (!psx_mod_set_local_mouse_policy(&policy)) {
        fprintf(stderr, "psxrecomp: KBM mouse look: policy rejected\n");
        return;
    }
    if (!psx_mod_set_local_mouse_persistent_capture(1))
        fprintf(stderr, "psxrecomp: KBM mouse look: persistent capture rejected\n");
    if (!psx_mod_set_local_mouse_capture_across_transitions(1))
        fprintf(stderr, "psxrecomp: KBM mouse look: transition capture rejected\n");

    fprintf(stdout,
            "psxrecomp: KBM mouse look active (P1, True Analogs; "
            "sens=%.3f tau=%.0fms%s%s)\n",
            s_sens, tau_ms, s_invert_y ? ", invert Y" : "",
            s_confine_enabled ? ", window confinement" : "");
    fflush(stdout);
}

static void mouse_session_reset(void)
{
    confine_clear();
}

PSX_MOD_CONSTRUCTOR(register_kbm_mouse)
{
    (void)psx_mod_register_activation_plugin("local.kbm-controls.mouse",
                                             mouse_activate);
    (void)psx_mod_register_session_reset_plugin("local.kbm-controls.mouse",
                                                mouse_session_reset);
}
