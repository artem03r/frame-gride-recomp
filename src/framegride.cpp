// Frame Gride (Dreamcast, Japan - FromSoftware, T34201M V4.000):
// Final port registration: offline DreamPassport/G2 modem fail-out,
// Hor+ widescreen via _nj_screen_ (0x8C586290/94, njSetAspect 0x8C0EDCA4),
// Camera Zoom via _nj_screen_.dist (0x8C58625C, njSetScreen 0x8C0EDCBC),
// Twin-Stick + Mouse orbit via njSetCamera (0x8C0EA68C, g_cameras[0] = 0x8C223418),
// HUD widescreen anchoring, and EN/JP language/mod/texture-pack support.
// Verified addresses: docs/re-phase00.md, re-phase02-cam.md, re-phase02f-modem-cam.md,
// re-phase02k-camera-final.md.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>

#include "dream/render/input.h"
#include "dream/runtime/host_ext.h"
#include "dream/runtime/system.h"
#include "dreamcomp/hook.h"
#include "dreamcomp/port.h"
#include "dreamcomp/settings.h"

namespace {

// --- Verified _nj_screen_ globals (docs/re-phase02-cam.md) ---
constexpr std::uint32_t kNjScreenDistAddr = 0x8C58625Cu;  // +0x00 dist (larger = zoom in)
constexpr std::uint32_t kNjScreenCxAddr   = 0x8C586268u;  // +0x0C cx
constexpr std::uint32_t kNjScreenCyAddr   = 0x8C58626Cu;  // +0x10 cy
constexpr std::uint32_t kNjScreenAxAddr   = 0x8C586290u;  // +0x34 ax
constexpr std::uint32_t kNjScreenAyAddr   = 0x8C586294u;  // +0x38 ay

// --- Verified NJS_CAMERA g_cameras[2] & Arena callers (docs/re-phase02k-camera-final.md) ---
constexpr std::uint32_t kMainCamAddr       = 0x8C223418u;  // g_cameras[0] (1P full / 2P left)
constexpr std::uint32_t kCallerArenaInit   = 0x0C01E8DCu;  // verified live @ vb=32069 (was 0x0C01E998)
constexpr std::uint32_t kCallerArenaUpdate = 0x0C01EC98u;  // fn_0c01ea74
constexpr std::uint32_t kCallerArenaRender = 0x0C0500A2u;  // verified live @ vb=32068 (was 0x0C050168)
constexpr std::uint32_t kCallerArenaRender2 = 0x0C050168u; // fn_0c050120 backup
constexpr std::uint32_t kCallerViewport    = 0x0C017790u;  // fn_0c0176e8 (only when Arena active)

constexpr float kAspect4x3 = 4.0f / 3.0f;
constexpr float kMaxAspect = 32.0f / 9.0f;
constexpr float kTwoPi     = 6.28318530718f;
constexpr float kDegToRad  = 0.01745329252f;
constexpr float kMinCamDist = 6.0f;
constexpr float kFocusDist  = 28.0f;

struct PortState {
    bool cam_trace = false;
    bool modem_warned = false;
    bool twin_stick_camera = true;
    bool vertical_camera = false;
    bool invert_y = false;
    bool japanese = false;

    // Hor+ widescreen state
    float target_aspect = kAspect4x3;
    float ax_scale = 1.0f;
    bool widescreen_active = false;
    bool has_orig_aspect = false;
    float orig_ax = 1.0f;
    float orig_ay = 1.0f;

    // Camera zoom state (njCalcScreen: larger dist = zoomed IN, smaller dist = zoomed OUT)
    float dist_zoom_scale = 1.0f;
    bool has_orig_dist = false;
    float orig_dist = 0.0f;
    std::string last_zoom_str;

    // Twin-Stick + Mouse orbit state (unconditionally restored in on_port_vblank)
    float yaw_offset_rad = 0.0f;
    float pitch_offset_rad = 0.0f;
    float test_yaw_rad = 0.0f;
    float test_pitch_rad = 0.0f;
    std::uint32_t vblank_counter = 0u;
    std::uint32_t aim_consumed_vb = 0xFFFFFFFFu;
    std::uint32_t orbited_vb = 0xFFFFFFFFu;
    std::uint32_t arena_update_vb = 0xFFFFFFFFu;
    std::uint32_t active_ttl = 0u;
    std::uint32_t orbit_hits = 0u;
    std::uint32_t last_cam_pr = 0u;

    bool has_saved_cam = false;
    std::uint32_t saved_cam_ptr = 0u;
    float saved_pos[3] = {0.0f, 0.0f, 0.0f};
    float saved_vect[3] = {0.0f, 0.0f, 0.0f};
    std::int32_t saved_roll = 0;
    std::int32_t saved_ang = 0;
};

PortState g_state;

inline bool is_valid_ram_ptr(std::uint32_t addr) noexcept {
    const std::uint32_t lo = addr & 0x1FFFFFFFu;
    return lo >= 0x0C000000u && lo < 0x0D000000u;
}

float parse_dist_zoom(const std::string& val) {
    // Verified in njCalcScreen (0x8C0EDC20): screen = (world * dist * ax) / z + cx.
    if (val == "close") return 1.18f;
    if (val == "far")   return 0.84f;
    if (val == "wide")  return 0.72f;
    return 1.0f;
}

bool env_flag(const char* name) {
    const char* v = std::getenv(name);
    return v && v[0] != '\0' && v[0] != '0';
}

float env_float(const char* name, float fallback = 0.0f) {
    const char* v = std::getenv(name);
    if (!v || v[0] == '\0')
        return fallback;
    return std::strtof(v, nullptr);
}

void restore_saved_cam(dream::Memory& m) noexcept {
    if (!g_state.has_saved_cam)
        return;
    const std::uint32_t cam = g_state.saved_cam_ptr;
    if (is_valid_ram_ptr(cam)) {
        dreamcomp::write_f32(m, cam + 0x00u, g_state.saved_pos[0]);
        dreamcomp::write_f32(m, cam + 0x04u, g_state.saved_pos[1]);
        dreamcomp::write_f32(m, cam + 0x08u, g_state.saved_pos[2]);
        dreamcomp::write_f32(m, cam + 0x0Cu, g_state.saved_vect[0]);
        dreamcomp::write_f32(m, cam + 0x10u, g_state.saved_vect[1]);
        dreamcomp::write_f32(m, cam + 0x14u, g_state.saved_vect[2]);
        m.write32(cam + 0x18u, static_cast<std::uint32_t>(g_state.saved_roll));
        m.write32(cam + 0x1Cu, static_cast<std::uint32_t>(g_state.saved_ang));
    }
    g_state.has_saved_cam = false;
}

void consume_aim_for_tick(bool was_active) noexcept {
    if (g_state.aim_consumed_vb == g_state.vblank_counter)
        return;
    g_state.aim_consumed_vb = g_state.vblank_counter;
    auto& hc = dream::host::host_controls();
    if (!hc.consume_aim)
        return;
    const dream::host::AimInput aim = hc.consume_aim();
    if (!was_active)
        return;

    const float sens_norm =
        static_cast<float>(std::clamp(aim.mouse_sensitivity, 1, 100)) / 100.0f;
    float yaw_delta = 0.0f;
    float pitch_delta = 0.0f;

    if (aim.mouse_aim_active) {
        if (aim.mouse_dx != 0.0f)
            yaw_delta += aim.mouse_dx * (0.0012f + sens_norm * 0.0068f);
        if (aim.mouse_dy != 0.0f)
            pitch_delta += aim.mouse_dy * (0.0010f + sens_norm * 0.0055f);
    }
    if (aim.rstick_x != 0.0f) {
        const float rx = std::clamp(aim.rstick_x, -1.0f, 1.0f);
        yaw_delta += rx * (0.4f + 0.6f * std::fabs(rx)) * 0.055f;
    }
    if (aim.rstick_y != 0.0f) {
        const float ry = std::clamp(aim.rstick_y, -1.0f, 1.0f);
        pitch_delta += ry * (0.4f + 0.6f * std::fabs(ry)) * 0.045f;
    }

    if (yaw_delta != 0.0f) {
        g_state.yaw_offset_rad -= yaw_delta;
        while (g_state.yaw_offset_rad > kTwoPi * 0.5f)
            g_state.yaw_offset_rad -= kTwoPi;
        while (g_state.yaw_offset_rad < -kTwoPi * 0.5f)
            g_state.yaw_offset_rad += kTwoPi;
    }

    if (!g_state.vertical_camera && g_state.test_pitch_rad == 0.0f) {
        g_state.pitch_offset_rad = 0.0f;
    } else if (pitch_delta != 0.0f) {
        if (g_state.invert_y)
            pitch_delta = -pitch_delta;
        g_state.pitch_offset_rad = std::clamp(g_state.pitch_offset_rad + pitch_delta, -0.35f, 0.85f);
    }
}

void sync_settings(dreamcomp::Settings& settings) {
    g_state.twin_stick_camera = settings.get_bool("twin_stick_camera", true);
    g_state.vertical_camera   = settings.get_bool("vertical_camera", false);
    if (!g_state.vertical_camera && g_state.test_pitch_rad == 0.0f)
        g_state.pitch_offset_rad = 0.0f;
    g_state.invert_y          = settings.get_bool("invert_y", false);
    const std::string zoom    = settings.get("camera_zoom", "default");
    g_state.dist_zoom_scale   = parse_dist_zoom(zoom);
    g_state.last_zoom_str     = zoom;
    const std::string lang    = settings.get("language", "en");
    g_state.japanese          = (lang == "jp" || lang == "ja" || lang == "japanese");
}

void reassert_aspect(dream::Memory& m) {
    if (!g_state.has_orig_aspect) {
        const float cur_ax = dreamcomp::read_f32(m, kNjScreenAxAddr);
        const float cur_ay = dreamcomp::read_f32(m, kNjScreenAyAddr);
        if (std::isfinite(cur_ax) && cur_ax > 0.01f && std::isfinite(cur_ay) && cur_ay > 0.01f) {
            g_state.orig_ax = cur_ax;
            g_state.orig_ay = cur_ay;
            g_state.has_orig_aspect = true;
        } else {
            return;
        }
    }
    dreamcomp::write_f32(m, kNjScreenAxAddr, g_state.orig_ax * g_state.ax_scale);
    dreamcomp::write_f32(m, kNjScreenAyAddr, g_state.orig_ay);
}

void reassert_zoom(dream::Memory& m) {
    if (!g_state.has_orig_dist) {
        const float cur_d = dreamcomp::read_f32(m, kNjScreenDistAddr);
        if (std::isfinite(cur_d) && cur_d > 1.0f) {
            g_state.orig_dist = cur_d;
            g_state.has_orig_dist = true;
        } else {
            return;
        }
    }
    dreamcomp::write_f32(m, kNjScreenDistAddr, g_state.orig_dist * g_state.dist_zoom_scale);
}

void apply_widescreen(dream::System& sys, float aspect) {
    if (!std::isfinite(aspect) || aspect <= kAspect4x3 + 0.005f) {
        g_state.target_aspect = kAspect4x3;
        g_state.ax_scale = 1.0f;
        g_state.widescreen_active = false;
    } else {
        g_state.target_aspect = std::clamp(aspect, kAspect4x3, kMaxAspect);
        g_state.ax_scale = kAspect4x3 / g_state.target_aspect;
        g_state.widescreen_active = true;
    }
    reassert_aspect(sys.memory);
}

void on_port_start(dream::System& /*sys*/, dreamcomp::Settings& settings) {
    g_state = PortState{};
    g_state.cam_trace = env_flag("FG_CAM_TRACE");
    const float env_yaw = env_float("FG_ORBIT_YAW_DEG", env_float("FG_TEST_YAW_DEG", 0.0f));
    const float env_pitch = env_float("FG_ORBIT_PITCH_DEG", 0.0f);
    g_state.test_yaw_rad = env_yaw * kDegToRad;
    g_state.test_pitch_rad = std::clamp(env_pitch * kDegToRad, -0.35f, 0.85f);
    sync_settings(settings);
    if (g_state.cam_trace || env_yaw != 0.0f || env_pitch != 0.0f) {
        std::fprintf(stderr,
                     "[fg-trace] start lang=%s zoom=%s(%.2f) env_yaw=%.1f env_pitch=%.1f\n",
                     g_state.japanese ? "jp" : "en", g_state.last_zoom_str.c_str(),
                     g_state.dist_zoom_scale, env_yaw, env_pitch);
    }
}

void on_port_vblank(dream::System& sys, dreamcomp::Settings& settings) {
    ++g_state.vblank_counter;
    restore_saved_cam(sys.memory);
    sync_settings(settings);

    if (g_state.active_ttl > 0u) {
        --g_state.active_ttl;
        if (g_state.active_ttl == 0u) {
            g_state.yaw_offset_rad = 0.0f;
            g_state.pitch_offset_rad = 0.0f;
        }
    }
    if (g_state.has_orig_aspect)
        reassert_aspect(sys.memory);
    if (g_state.has_orig_dist)
        reassert_zoom(sys.memory);

    if (g_state.cam_trace && (g_state.vblank_counter % 120u) == 0u && g_state.orbit_hits > 0u) {
        std::fprintf(stderr,
                     "[fg-trace] vb=%u pr=0x%08X act=%u yaw=%.1f pitch=%.1f hits=%u ax=%.4f d=%.1f\n",
                     g_state.vblank_counter, g_state.last_cam_pr,
                     g_state.active_ttl > 0u ? 1u : 0u,
                     (g_state.yaw_offset_rad + g_state.test_yaw_rad) / kDegToRad,
                     (g_state.pitch_offset_rad + g_state.test_pitch_rad) / kDegToRad,
                     g_state.orbit_hits, g_state.ax_scale,
                     g_state.orig_dist * g_state.dist_zoom_scale);
    }
}

const dreamcomp::PortInfo kInfo = [] {
    dreamcomp::PortInfo p;
    p.id = "framegride";
    p.title = "Frame Gride";
    p.players = 2;
    p.show_mods = true;
    p.has_rumble = true;
    p.independent_aim = true;
    p.vertical_camera_option = true;
    p.camera_zoom = true;
    p.default_fps = "60";
    p.widescreen = &apply_widescreen;
    p.widescreen_anamorphic = true;
    p.max_aspect = kMaxAspect;
    p.hud.enabled = true;
    p.hud.min_shared = 2;
    p.hud.overlay_z = 1.0f;
    p.hud.full_width = 600.0f;
    p.hud.backdrop_cover = 0.6f;
    p.on_start = &on_port_start;
    p.on_vblank = &on_port_vblank;
    return p;
}();

dreamcomp::RegisterPort g_register_port(kInfo);

}  // namespace

// --- Offline DreamPassport / modem fail-out (never jump into sg_dpldr.bin or spin on G2 modem) ---
DC_HOOK_ENTRY(dp2_launch) {
    if (!g_state.modem_warned) {
        g_state.modem_warned = true;
        std::fprintf(stderr, "[framegride] Online/modem (DreamPassport) is disabled in this native port.\n");
    }
    c.r[0] = 0u;
    return true;
}

DC_HOOK_ENTRY(modem_init_wrap) {
    if (!g_state.modem_warned) {
        g_state.modem_warned = true;
        std::fprintf(stderr, "[framegride] G2 modem is disabled in this native port.\n");
    }
    c.r[0] = 0u;
    return true;
}

DC_HOOK_ENTRY(modem_hw_reset) {
    c.r[0] = 0u;
    return true;
}

DC_HOOK_ENTRY(modem_reg_rmw) {
    return true;
}

// --- syChain VSYNC callback pass-through ---
DC_HOOK_ENTRY(vsync_idle_cb) {
    return false;
}

// --- Hor+ widescreen: njSetAspect(fr4=ax, fr5=ay) @ 0x8C0EDCA4 ---
DC_HOOK_ENTRY(nj_set_aspect) {
    return false;
}

DC_HOOK_EXIT(nj_set_aspect) {
    const float raw_ax = dreamcomp::read_f32(m, kNjScreenAxAddr);
    const float raw_ay = dreamcomp::read_f32(m, kNjScreenAyAddr);
    if (std::isfinite(raw_ax) && raw_ax > 0.01f && std::isfinite(raw_ay) && raw_ay > 0.01f) {
        g_state.orig_ax = raw_ax;
        g_state.orig_ay = raw_ay;
        g_state.has_orig_aspect = true;
        dreamcomp::write_f32(m, kNjScreenAxAddr, raw_ax * g_state.ax_scale);
        if (g_state.cam_trace) {
            std::fprintf(stderr,
                         "[fg-trace] vb=%u njSetAspect orig=(%.4f,%.4f) scale=%.4f -> ax=%.4f\n",
                         g_state.vblank_counter, raw_ax, raw_ay, g_state.ax_scale,
                         raw_ax * g_state.ax_scale);
        }
    }
}

// --- Camera Zoom: njSetScreen(r4) @ 0x8C0EDCBC ---
DC_HOOK_ENTRY(nj_set_screen) {
    return false;
}

DC_HOOK_EXIT(nj_set_screen) {
    const float raw_d = dreamcomp::read_f32(m, kNjScreenDistAddr);
    if (std::isfinite(raw_d) && raw_d > 1.0f) {
        g_state.orig_dist = raw_d;
        g_state.has_orig_dist = true;
        dreamcomp::write_f32(m, kNjScreenDistAddr, raw_d * g_state.dist_zoom_scale);
        if (g_state.cam_trace) {
            std::fprintf(stderr,
                         "[fg-trace] vb=%u njSetScreen orig_dist=%.2f zoom=%.2f -> dist=%.2f "
                         "c=(%.1f,%.1f)\n",
                         g_state.vblank_counter, raw_d, g_state.dist_zoom_scale,
                         raw_d * g_state.dist_zoom_scale,
                         dreamcomp::read_f32(m, kNjScreenCxAddr),
                         dreamcomp::read_f32(m, kNjScreenCyAddr));
        }
    }
}

// --- Arena camera updater tag (0x8C01EA74) ---
DC_HOOK_ENTRY(cam_update) {
    if (g_state.cam_trace && g_state.arena_update_vb == 0xFFFFFFFFu) {
        std::fprintf(stderr, "[fg-trace] cam_update(0x8C01EA74) FIRST HIT vb=%u pr=0x%08X\n",
                     g_state.vblank_counter, c.pr);
    }
    g_state.arena_update_vb = g_state.vblank_counter;
    return false;
}

// --- Twin-Stick + Mouse orbit: njSetCamera(NJS_CAMERA*) @ 0x8C0EA68C (ENTRY ONLY) ---
// Keeps orbited NJS_CAMERA in 0x8C223418 through the entire render/cull pass.
// Unconditionally restored in on_port_vblank(). Never orbits 2P cam (0x8C223458),
// menus, corridor, hangar, or cutscenes.
DC_HOOK_ENTRY(nj_set_camera) {
    const std::uint32_t cam = c.r[4];
    const std::uint32_t pr = c.pr;
    const std::uint32_t cam_lo = cam & 0x1FFFFFFFu;
    const std::uint32_t pr_lo  = pr & 0x1FFFFFFFu;
    g_state.last_cam_pr = pr;

    if (g_state.cam_trace) {
        static std::uint32_t s_seen_cam_prs[16] = {};
        static std::uint32_t s_seen_n = 0;
        const std::uint32_t sig = (pr_lo & 0x00FFFFFFu) ^ (cam_lo << 1);
        bool seen = false;
        for (std::uint32_t i = 0; i < s_seen_n; ++i) {
            if (s_seen_cam_prs[i] == sig) { seen = true; break; }
        }
        if (!seen && s_seen_n < 16u) {
            s_seen_cam_prs[s_seen_n++] = sig;
            std::fprintf(stderr, "[fg-trace] njSetCamera vb=%u cam=0x%08X pr=0x%08X arena_vb=%u\n",
                         g_state.vblank_counter, cam, pr, g_state.arena_update_vb);
        }
    }

    if (cam_lo != (kMainCamAddr & 0x1FFFFFFFu))
        return false;

    // Guard secondary njSetCamera calls on the same vblank so we never double-rotate.
    if (g_state.orbited_vb == g_state.vblank_counter)
        return false;

    const bool arena_updated_recently =
        (g_state.arena_update_vb != 0xFFFFFFFFu) &&
        (g_state.vblank_counter - g_state.arena_update_vb <= 2u);
    const bool is_arena_caller =
        (pr_lo == kCallerArenaInit || pr_lo == kCallerArenaUpdate ||
         pr_lo == kCallerArenaRender || pr_lo == kCallerArenaRender2) ||
        (pr_lo == kCallerViewport && arena_updated_recently);

    if (!g_state.twin_stick_camera || !is_arena_caller)
        return false;

    if (g_state.has_saved_cam)
        restore_saved_cam(m);

    const bool was_active = (g_state.active_ttl > 0u);
    g_state.active_ttl = 4u;
    consume_aim_for_tick(was_active);

    const float yaw = g_state.yaw_offset_rad + g_state.test_yaw_rad;
    const float pitch = g_state.pitch_offset_rad + g_state.test_pitch_rad;
    if (std::fabs(yaw) <= 0.001f && std::fabs(pitch) <= 0.001f)
        return false;

    if (!is_valid_ram_ptr(cam))
        return false;

    const float px = dreamcomp::read_f32(m, cam + 0x00u);
    const float py = dreamcomp::read_f32(m, cam + 0x04u);
    const float pz = dreamcomp::read_f32(m, cam + 0x08u);
    const float vx = dreamcomp::read_f32(m, cam + 0x0Cu);
    const float vy = dreamcomp::read_f32(m, cam + 0x10u);
    const float vz = dreamcomp::read_f32(m, cam + 0x14u);
    const float vlen = std::sqrt(vx * vx + vy * vy + vz * vz);
    if (!std::isfinite(vlen) || vlen <= 1e-4f)
        return false;

    // Save stock NJS_CAMERA fields before applying orbit offset
    g_state.has_saved_cam = true;
    g_state.saved_cam_ptr = cam;
    g_state.saved_pos[0] = px;  g_state.saved_pos[1] = py;  g_state.saved_pos[2] = pz;
    g_state.saved_vect[0] = vx; g_state.saved_vect[1] = vy; g_state.saved_vect[2] = vz;
    g_state.saved_roll = static_cast<std::int32_t>(m.read32(cam + 0x18u));
    g_state.saved_ang  = static_cast<std::int32_t>(m.read32(cam + 0x1Cu));

    const float nx = vx / vlen;
    const float ny = vy / vlen;
    const float nz = vz / vlen;
    const float dist = std::max(kFocusDist, kMinCamDist);
    const float fx = px + nx * dist;
    const float fy = py + ny * dist;
    const float fz = pz + nz * dist;

    // Rotate view direction around world Y by yaw, then apply bounded pitch.
    const float cy = std::cos(yaw);
    const float sy = std::sin(yaw);
    const float rx = nx * cy + nz * sy;
    const float rz = -nx * sy + nz * cy;
    const float horiz = std::sqrt(rx * rx + rz * rz);
    const float base_pitch = std::atan2(ny, horiz);
    const float new_pitch = std::clamp(base_pitch + pitch, -1.25f, 1.25f);
    const float cp = std::cos(new_pitch);
    const float sp = std::sin(new_pitch);
    const float hscale = (horiz > 1e-4f) ? (cp / horiz) : 1.0f;

    const float ndx = rx * hscale;
    const float ndy = sp;
    const float ndz = rz * hscale;

    dreamcomp::write_f32(m, cam + 0x00u, fx - ndx * dist);
    dreamcomp::write_f32(m, cam + 0x04u, fy - ndy * dist);
    dreamcomp::write_f32(m, cam + 0x08u, fz - ndz * dist);
    dreamcomp::write_f32(m, cam + 0x0Cu, ndx * vlen);
    dreamcomp::write_f32(m, cam + 0x10u, ndy * vlen);
    dreamcomp::write_f32(m, cam + 0x14u, ndz * vlen);

    g_state.orbited_vb = g_state.vblank_counter;
    ++g_state.orbit_hits;
    return false;
}
