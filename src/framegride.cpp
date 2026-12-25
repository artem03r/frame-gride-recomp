// Frame Gride (Dreamcast, Japan - FromSoftware, T34201M V4.000):
// Final port registration: offline DreamPassport/G2 modem fail-out,
// Hor+ widescreen via _nj_screen_ (0x8C586290/94, njSetAspect 0x8C0EDCA4),
// Camera Zoom via _nj_screen_.dist (0x8C58625C, njSetScreen 0x8C0EDCBC),
// Twin-Stick + Mouse orbit via njSetCamera (0x8C0EA68C, g_cameras[0] = 0x8C223418),
// HUD widescreen anchoring, and EN/JP language/mod/texture-pack support.
// Verified addresses: docs/re-phase00.md, re-phase02-cam.md, re-phase02f-modem-cam.md,
// re-phase02k-camera-final.md.
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <string>
#include <unordered_map>
#include <vector>

#include "dream/render/input.h"
#include "dream/runtime/gdrom/disc.h"
#include "dream/runtime/host_ext.h"
#include "dream/runtime/system.h"
#include "dreamcomp/hook.h"
#include "dreamcomp/port.h"
#include "dreamcomp/settings.h"
#include "en_talk_table.h"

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
    bool pad_trace = false;
    bool cam_is_arena = false;
    float test_rstick_x = 0.0f;
    std::uint32_t pad_hits = 0u;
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
    std::uint32_t last_ne_vb = 0xFFFFFFFFu;
    std::uint32_t last_net_ne_vb = 0xFFFFFFFFu;
    std::uint32_t last_arena_vb = 0xFFFFFFFFu;
    std::uint32_t pad_parse_target = 0u;
    std::uint32_t cached_aim_vb = 0xFFFFFFFFu;
    std::int16_t cached_look_x = 0;
    std::int16_t cached_look_y = 0;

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
    // Verified in njCalcScreen (0x8C0EDC20): larger dist = zoomed in, smaller = zoomed out.
    // Scaled inside DC_HOOK_EXIT(nj_set_camera) so njSetCamera cannot clobber it.
    if (val == "close") return 1.25f;
    if (val == "far")   return 0.80f;
    if (val == "wide")  return 0.67f;
    return 1.00f;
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

void patch_cstr(dream::Memory& m, std::uint32_t addr, std::size_t slot_len, const char* text) {
    if (!text || slot_len == 0)
        return;
    const std::size_t len = std::min(std::strlen(text), slot_len - 1u);
    for (std::size_t i = 0; i < len; ++i)
        m.write8(addr + static_cast<std::uint32_t>(i), static_cast<std::uint8_t>(text[i]));
    for (std::size_t i = len; i < slot_len; ++i)
        m.write8(addr + static_cast<std::uint32_t>(i), 0u);
}

// Patch verified hardcoded Shift-JIS UI string slots in guest RAM with 1-byte ASCII
// (draw_sjis_string @ 0x8C0957B0 natively renders ASCII 0x20..0x7E at half-width advance).
// Strictly gated on !g_state.japanese so language=jp remains 100% original.
void apply_en_ram_strings(dream::Memory& m) {
    if (g_state.japanese)
        return;
    struct Patch { std::uint32_t addr; std::size_t slot; const char* text; };
    static constexpr Patch kPatches[] = {
        // Hangar Name Entry bottom prompts (0x8C0CE484..0x8C0CE4D3)
        {0x8C0CE484u,  8u, "Select"},
        {0x8C0CE48Cu,  8u, "Delete"},
        {0x8C0CE494u, 12u, "ABC / Sym"},
        {0x8C0CE4A0u,  8u, "Confirm"},
        {0x8C0CE4A8u,  8u, "Back"},
        {0x8C0CE4B0u, 12u, "Next Page"},
        {0x8C0CE4BCu, 12u, "Prev Page"},
        {0x8C0CE4C8u, 12u, "Kana/Kanji"},
        // Net Game Name Entry bottom prompts (0x8C0C1660..0x8C0C1FA6)
        {0x8C0C1660u,  8u, "Cancel"},
        {0x8C0C1668u, 12u, "ABC / Sym"},
        {0x8C0C1674u,  8u, "Confirm"},
        {0x8C0C167Cu, 12u, "Next Page"},
        {0x8C0C1688u, 12u, "Prev Page"},
        {0x8C0C1694u,  8u, "Back"},
        {0x8C0C169Cu, 16u, "Kana/Kanji"},
        {0x8C0C1F90u, 12u, "Add Char"},
        {0x8C0C1F9Cu, 11u, "Del Char"},
        // 15 Arena / Stage names (0x8C0C4AAC..0x8C0C4B97)
        {0x8C0C4AACu, 16u, "Summit Ruins"},
        {0x8C0C4ABCu, 20u, "Forgotten Temple"},
        {0x8C0C4AD0u, 16u, "Deep Cavern"},
        {0x8C0C4AE0u, 16u, "Knight Arena"},
        {0x8C0C4AF0u, 16u, "Fallen Bridge"},
        {0x8C0C4B00u, 16u, "Silent Forest"},
        {0x8C0C4B10u, 16u, "Hidden Ravine"},
        {0x8C0C4B20u, 16u, "Sunken Castle"},
        {0x8C0C4B30u, 16u, "Desert of Death"},
        {0x8C0C4B40u, 16u, "Lost Tower"},
        {0x8C0C4B50u, 12u, "Big Hollow"},
        {0x8C0C4B5Cu, 16u, "Sky Temple"},
        {0x8C0C4B6Cu, 16u, "Forsaken Town"},
        {0x8C0C4B7Cu, 16u, "Malice Shrine"},
        {0x8C0C4B8Cu, 12u, "Beacon Twr"},
        // Garage / Parts / Stats (0x8C0C7144..0x8C0C7367)
        {0x8C0C7144u,  8u, "LF Cost"},
        {0x8C0C7154u, 16u, "Low LF"},
        {0x8C0C7270u, 12u, "Main Frame"},
        {0x8C0C727Cu, 12u, "Light Frm"},
        {0x8C0C7288u, 12u, "Heavy Frm"},
        {0x8C0C7294u,  8u, "Head"},
        {0x8C0C729Cu,  8u, "Core"},
        {0x8C0C72A4u,  8u, "Arms"},
        {0x8C0C72ACu,  8u, "Legs"},
        {0x8C0C72B4u,  4u, "Gun"},
        {0x8C0C72B8u,  4u, "Swd"},
        {0x8C0C72BCu,  4u, "Can"},
        {0x8C0C72C0u,  4u, "Shd"},
        {0x8C0C72C4u,  8u, "Knight"},
        {0x8C0C72CCu,  8u, "Frame"},
        {0x8C0C72D4u,  8u, "1P"},
        {0x8C0C72DCu,  8u, "VS"},
        {0x8C0C72E4u,  8u, "NET"},
        {0x8C0C72ECu,  8u, "Total"},
        {0x8C0C72F4u,  8u, "Equip"},
        {0x8C0C72FCu, 12u, "Squire"},
        {0x8C0C7308u, 16u, "Command Pts"},
        {0x8C0C7318u, 12u, "Total Rank"},
        {0x8C0C7324u,  4u, "S"},
        {0x8C0C7328u,  4u, "A"},
        {0x8C0C732Cu,  4u, "B"},
        {0x8C0C7330u,  4u, "C"},
        {0x8C0C7334u,  4u, "D"},
        {0x8C0C7338u,  4u, "E"},
        {0x8C0C733Cu,  4u, "F"},
        {0x8C0C7340u,  4u, "Fir"},
        {0x8C0C7344u,  4u, "Wtr"},
        {0x8C0C7348u,  4u, "Ert"},
        {0x8C0C734Cu,  4u, "Wnd"},
        {0x8C0C7350u,  8u, "Hover"},
        {0x8C0C7358u,  8u, "Glide"},
        {0x8C0C7360u,  8u, "Walk"},
        // Squire No.
        {0x8C0CE410u, 16u, "Squire No."},
        // VMU Save / Load prompts & status (0x8C0CC120..0x8C0CDF47)
        {0x8C0CC104u, 16u, "Memory Card"},
        {0x8C0CC120u, 44u, "Overwrite this save file?"},
        {0x8C0CC14Cu, 32u, "Create a new save file?"},
        {0x8C0CC16Cu, 25u, "File saved."},
        {0x8C0CC18Cu, 32u, "Use this save file?"},
        {0x8C0CC1ACu, 28u, "File loaded."},
        {0x8C0CC1C8u,  8u, "A-1"},
        {0x8C0CC1D0u,  8u, "A-2"},
        {0x8C0CC1D8u,  8u, "B-1"},
        {0x8C0CC1E0u,  8u, "B-2"},
        {0x8C0CC1E8u,  8u, "C-1"},
        {0x8C0CC1F0u,  8u, "C-2"},
        {0x8C0CC1F8u,  8u, "D-1"},
        {0x8C0CC200u,  7u, "D-2"},
        {0x8C0CC210u, 33u, "Select a memory card."},
        {0x8C0CC268u, 21u, "Save file corrupted."},
        {0x8C0CC2ACu, 28u, "Select a save file."},
        {0x8C0CC2C8u, 12u, "WIN:"},
        {0x8C0CDE24u, 24u, "FRAME GRIDE"},
        {0x8C0CDE68u, 28u, "Searching for files..."},
        {0x8C0CDE84u, 32u, "Do not remove the memory card"},
        {0x8C0CDEA4u, 32u, "or turn off the power."},
        {0x8C0CDEC4u, 28u, "Loading file..."},
        {0x8C0CDEE0u, 27u, "Saving file..."},
        {0x8C0CDF00u, 12u, "Knight:"},
        {0x8C0CDF0Cu, 12u, "Frame:"},
        {0x8C0CDF18u, 24u, "Record: 1P      /"},
        {0x8C0CDF30u, 24u, "        VS      /"},
        // Dynamic date/unit symbols (docs/re-playtest-fixes.md #2): "12月25日" -> "12 / 25"
        {0x8C0C7520u,  4u, "/"},
        {0x8C0C7524u,  4u, ""},
        {0x8C0C37F8u,  4u, "%"},
        {0x8C0CE404u, 12u, "Part No."},
        // Remaining Net Play / Dial-Up / Lobby / Quick-Chat / VMU strings (docs/re-final-polish.md #5)
        {0x8C0C1658u,  8u, "OK"},
        {0x8C0C1D04u,  5u, "Move"},
        {0x8C0C1610u, 12u, "Server"},
        {0x8C0C161Cu, 12u, "Notice"},
        {0x8C0C1638u,  8u, "New"},
        {0x8C0C1C60u, 41u, "Connect to the online battle server."},
        {0x8C0C1C89u, 41u, "Change your online battle name."},
        {0x8C0C1CB2u, 41u, "Change the target server."},
        {0x8C0C1CDBu, 41u, "Change modem settings."},
        {0x8C0C1EBCu, 20u, "Tokyo Server"},
        {0x8C0C21A8u, 13u, "Edit Phone"},
        {0x8C0C21F0u, 13u, "Cancel Dial"},
        {0x8C0C2204u, 24u, "s until redial."},
        {0x8C0C221Cu, 16u, "Start Dial"},
        {0x8C0C225Cu, 12u, "Disconnect"},
        {0x8C0C11ECu, 20u, " is dialing..."},
        {0x8C0C1200u, 16u, " connecting..."},
        {0x8C0C1210u, 16u, " connected."},
        {0x8C0C1220u, 52u, "Line busy. The server may be full."},
        {0x8C0C1254u, 40u, "Check that the phone line is plugged in"},
        {0x8C0C127Cu, 40u, "and modem settings are correct."},
        {0x8C0C12A4u, 32u, "No dial tone detected."},
        {0x8C0C12C4u, 24u, "Check the phone line"},
        {0x8C0C12DCu, 20u, "connection."},
        {0x8C0C12F0u, 28u, "No response from server."},
        {0x8C0C130Cu, 24u, "Check server settings."},
        {0x8C0C1324u, 24u, "Line disconnected."},
        {0x8C0C133Cu, 24u, " could not connect."},
        {0x8C0C1354u, 24u, "Modem not found."},
        {0x8C0C136Cu, 40u, "Check modem connection."},
        {0x8C0C1394u, 24u, "No carrier signal."},
        {0x8C0C13ACu, 32u, "Check modem settings"},
        {0x8C0C13CCu, 20u, "and try again."},
        {0x8C0C13E0u, 40u, "Could not connect to Arena server."},
        {0x8C0C1408u, 28u, "Communication error."},
        {0x8C0C1424u, 32u, "Please dial again."},
        {0x8C0C1444u, 36u, "Disconnected due to inactivity."},
        {0x8C0C1468u, 24u, "Dial canceled."},
        {0x8C0C1480u, 20u, "Disconnected."},
        {0x8C0C1494u, 32u, "Could not select game."},
        {0x8C0C14B4u, 32u, "Could not select Arena."},
        {0x8C0C14D4u, 32u, "Connecting to Arena server..."},
        {0x8C0C14F4u, 24u, "Joining Arena..."},
        {0x8C0C150Cu, 28u, "Selecting Frame Gride..."},
        {0x8C0C1528u, 24u, "Reconnect failed."},
        {0x8C0C1540u, 48u, "Cannot dial 3+ times within 3 minutes."},
        {0x8C0C1570u, 40u, "Wait 3 minutes and dial again."},
        {0x8C0C1598u, 24u, "Arena is full."},
        {0x8C0C15B0u, 32u, "Please pick another Arena."},
        {0x8C0C1744u, 24u, "Frame setup complete."},
        {0x8C0C175Cu, 28u, "Map select complete."},
        {0x8C0C1D20u, 61u, "Connect via NTT phone line."},
        {0x8C0C1E2Cu, 61u, "Select a server."},
        {0x8C0C1E69u, 61u, "Register a new server phone number."},
        {0x8C0C1F52u, 62u, "Enter the new server phone number."},
        {0x8C0C1FFDu, 61u, "Select Tone if you use push-button."},
        {0x8C0C203Au, 61u, "For rotary/pulse lines,"},
        {0x8C0C2077u, 61u, "select Pulse."},
        {0x8C0C20B4u, 61u, "ON automatically redials when the line is busy."},
        {0x8C0C20F1u, 61u, "Most home lines do not need an outside prefix."},
        {0x8C0C212Eu, 61u, "If you need an outside dial prefix,"},
        {0x8C0C216Bu, 61u, "select ON and enter it."},
        {0x8C0C2240u, 28u, "Select a server."},
        {0x8C0C2280u, 28u, "Select an Arena."},
        {0x8C0C2C74u, 12u, "Setting up"},
        {0x8C0C2C80u, 12u, "Low Equip"},
        {0x8C0C2C8Cu, 12u, "In Battle"},
        {0x8C0C2EE0u, 23u, "Select a match."},
        {0x8C0C2F18u, 12u, "User"},
        {0x8C0C2F24u, 28u, " was not found."},
        {0x8C0C2F40u,  8u, " is"},
        {0x8C0C2F48u, 12u, " in "},
        {0x8C0C2F70u, 16u, "Frame setup..."},
        {0x8C0C2F80u, 20u, "Selecting map..."},
        {0x8C0C2FD4u, 23u, "Sync lost."},
        {0x8C0C3064u, 12u, "Ready!"},
        {0x8C0C3070u, 20u, "I am back."},
        {0x8C0C3084u, 16u, "Stepping out."},
        {0x8C0C3094u, 20u, "Good game!"},
        {0x8C0C30A8u, 24u, "Nice to meet you."},
        {0x8C0C30C0u,  5u, "Go!"},
        {0x8C0C2CACu, 17u, "Summit Ruins"},
        {0x8C0C2CBDu, 17u, "Forgotten Temple"},
        {0x8C0C2CCEu, 17u, "Deep Cavern"},
        {0x8C0C2CDFu, 17u, "Knight Arena"},
        {0x8C0C2CF0u, 17u, "Fallen Bridge"},
        {0x8C0C2D01u, 17u, "Silent Forest"},
        {0x8C0C2D12u, 17u, "Hidden Ravine"},
        {0x8C0C2D23u, 17u, "Sunken Castle"},
        {0x8C0C2D34u, 17u, "Desert of Death"},
        {0x8C0C2D45u, 17u, "Lost Tower"},
        {0x8C0C2D56u, 17u, "Big Hollow"},
        {0x8C0C2D67u, 17u, "Sky Temple"},
        {0x8C0C2D78u, 17u, "Forsaken Town"},
        {0x8C0C2D89u, 17u, "Malice Shrine"},
        {0x8C0C2D9Au, 34u, "Beacon Tower"},
        {0x8C0CC2E0u, 20u, "NEW FILE"},
        {0x8C0CDF48u, 24u, "        NET     /"},
        // Default Net server / arena names (0x8C0D2B44..0x8C0D33EC)
        {0x8C0D2B44u, 20u, "Tokyo Server"},
        {0x8C0D2F64u, 20u, "KDD Tokyo Server"},
        {0x8C0D3380u, 29u, "Main Arena 1"},
        {0x8C0D33A4u, 29u, "Main Arena 2"},
        {0x8C0D33C8u, 29u, "Main Arena 3"},
        {0x8C0D33ECu, 20u, "Main Arena 4"},
    };
    for (const auto& p : kPatches)
        patch_cstr(m, p.addr, p.slot, p.text);
}

// Lift Net Name Entry (A)/(B)/(Y)/[START] button icon Z literals from -20..-90 (1/w 0.01..0.05)
// to -1.20f (1/w = 0.8333, strictly behind -1.10f text and >= 0.79f HUD threshold) so hud.cpp
// squeezes icons identically to text at 16:9/21:9 with zero 3D leak and zero 4:3 change.
void fix_net_icon_z(dream::Memory& m) {
    static constexpr std::uint32_t kIconZSlots[] = {
        0x8C07A6DCu,  // -20.0f
        0x8C07A7C8u,  // -50.0f
        0x8C07A7D0u,  // -40.0f
        0x8C07A7D4u,  // -90.0f
        0x8C07A91Cu,  // -50.0f
        0x8C07A920u,  // -40.0f
        0x8C07AA80u,  // -50.0f
        0x8C07AA88u,  // -40.0f
        0x8C07AA8Cu,  // -90.0f
    };
    for (std::uint32_t addr : kIconZSlots) {
        const float cur = dreamcomp::read_f32(m, addr);
        if (std::isfinite(cur) && cur <= -10.0f && cur >= -100.0f)
            dreamcomp::write_f32(m, addr, -1.20f);
    }
}

void on_port_start(dream::System& sys, dreamcomp::Settings& settings) {
    g_state = PortState{};
    g_state.cam_trace = env_flag("FG_CAM_TRACE");
    g_state.pad_trace = env_flag("FG_PAD_TRACE");
    g_state.test_rstick_x = std::clamp(env_float("FG_TEST_RSTICK_X", 0.0f), -1.0f, 1.0f);
    const float env_yaw = env_float("FG_ORBIT_YAW_DEG", env_float("FG_TEST_YAW_DEG", 0.0f));
    const float env_pitch = env_float("FG_ORBIT_PITCH_DEG", 0.0f);
    g_state.test_yaw_rad = env_yaw * kDegToRad;
    g_state.test_pitch_rad = std::clamp(env_pitch * kDegToRad, -0.35f, 0.85f);
    sync_settings(settings);
    fix_net_icon_z(sys.memory);
    apply_en_ram_strings(sys.memory);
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
    const bool in_arena = (g_state.last_arena_vb != 0xFFFFFFFFu) &&
                          (g_state.vblank_counter - g_state.last_arena_vb <= 4u);
    if (g_state.has_orig_dist && in_arena)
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

// --- Built-in clean-room English / Japanese (Original) auto-switcher ---
inline std::uint32_t read_le32(const std::uint8_t* p) noexcept {
    return static_cast<std::uint32_t>(p[0]) | (static_cast<std::uint32_t>(p[1]) << 8) |
           (static_cast<std::uint32_t>(p[2]) << 16) | (static_cast<std::uint32_t>(p[3]) << 24);
}

inline void write_le32(std::uint8_t* p, std::uint32_t v) noexcept {
    p[0] = static_cast<std::uint8_t>(v & 0xFFu);
    p[1] = static_cast<std::uint8_t>((v >> 8) & 0xFFu);
    p[2] = static_cast<std::uint8_t>((v >> 16) & 0xFFu);
    p[3] = static_cast<std::uint8_t>((v >> 24) & 0xFFu);
}

bool read_iso_file(dream::gdrom::Disc& disc, const std::string& target_upper,
                   std::vector<std::uint8_t>& out) {
    const dream::gdrom::Track* hd = disc.hd_track();
    if (!hd)
        return false;
    const std::int64_t base_lba = static_cast<std::int64_t>(hd->lba);
    std::uint8_t pvd[2048]{};
    bool have_pvd = false;
    for (std::int64_t cand : {base_lba + 16, std::int64_t{45016}, std::int64_t{45166}, std::int64_t{16}}) {
        if (cand >= 0 && disc.read_user(static_cast<std::uint32_t>(cand), pvd) &&
            pvd[0] == 1 && std::memcmp(pvd + 1, "CD001", 5) == 0) {
            have_pvd = true;
            break;
        }
    }
    if (!have_pvd)
        return false;

    const std::uint32_t root_lba = read_le32(pvd + 156 + 2);
    const std::uint32_t root_size = read_le32(pvd + 156 + 10);
    const std::int64_t lba_offset =
        (root_lba >= 45150u) ? -150 : ((root_lba >= 45000u) ? 0 : base_lba);

    auto read_span = [&](std::uint32_t lba, std::uint32_t size, std::vector<std::uint8_t>& dst) -> bool {
        const std::uint32_t secs = (size + 2047u) / 2048u;
        dst.resize(static_cast<std::size_t>(secs) * 2048u);
        for (std::uint32_t i = 0; i < secs; ++i) {
            const std::int64_t phys = static_cast<std::int64_t>(lba) + lba_offset + static_cast<std::int64_t>(i);
            if (phys < 0 || !disc.read_user(static_cast<std::uint32_t>(phys), dst.data() + i * 2048u))
                return false;
        }
        dst.resize(size);
        return true;
    };

    auto walk = [&](auto&& self, std::uint32_t dir_lba, std::uint32_t dir_size,
                    const std::string& prefix, int depth) -> bool {
        if (depth > 4)
            return false;
        std::vector<std::uint8_t> raw;
        if (!read_span(dir_lba, dir_size, raw))
            return false;
        std::size_t pos = 0;
        while (pos < raw.size()) {
            const std::uint8_t rl = raw[pos];
            if (rl == 0) {
                pos = ((pos / 2048u) + 1u) * 2048u;
                continue;
            }
            if (pos + rl > raw.size() || rl < 34)
                break;
            const std::uint32_t ext = read_le32(raw.data() + pos + 2);
            const std::uint32_t sz = read_le32(raw.data() + pos + 10);
            const std::uint8_t fl = raw[pos + 25];
            const std::uint8_t nl = raw[pos + 32];
            const std::uint8_t* nb = raw.data() + pos + 33;
            pos += rl;
            if (nl == 1 && (nb[0] == 0x00 || nb[0] == 0x01))
                continue;
            std::string name(reinterpret_cast<const char*>(nb), nl);
            const auto semi = name.find(';');
            if (semi != std::string::npos)
                name.resize(semi);
            for (char& ch : name)
                ch = static_cast<char>(std::toupper(static_cast<unsigned char>(ch)));
            const std::string rel = prefix.empty() ? name : (prefix + "/" + name);
            if (fl & 0x02u) {
                if (target_upper.rfind(rel + "/", 0) == 0 && self(self, ext, sz, rel, depth + 1))
                    return true;
            } else if (rel == target_upper) {
                return read_span(ext, sz, out);
            }
        }
        return false;
    };

    return walk(walk, root_lba, root_size, "", 0);
}

std::string wrap_en_text(const std::string& text, std::size_t max_chars) {
    std::string out;
    std::size_t line_start = 0;
    while (line_start <= text.size()) {
        std::size_t nl = text.find('\n', line_start);
        const std::string raw = (nl == std::string::npos)
                                    ? text.substr(line_start)
                                    : text.substr(line_start, nl - line_start);
        if (raw.size() <= max_chars) {
            out += raw;
        } else {
            std::string cur;
            std::size_t pos = 0;
            while (pos < raw.size()) {
                while (pos < raw.size() && raw[pos] == ' ')
                    ++pos;
                if (pos >= raw.size())
                    break;
                std::size_t end = raw.find(' ', pos);
                if (end == std::string::npos)
                    end = raw.size();
                const std::string word = raw.substr(pos, end - pos);
                pos = end;
                if (cur.empty()) {
                    cur = word;
                } else if (cur.size() + 1 + word.size() <= max_chars) {
                    cur.push_back(' ');
                    cur += word;
                } else {
                    out += cur;
                    out.push_back('\n');
                    cur = word;
                }
            }
            out += cur;
        }
        if (nl == std::string::npos)
            break;
        out.push_back('\n');
        line_start = nl + 1;
    }
    return out;
}

bool encode_en_char(char ch, std::uint8_t& pg, std::uint8_t& col, std::uint8_t& row) noexcept {
    static constexpr const char kFont12[] =
        "0123456789ABCDEF"
        "GHIJKLMNOPQRSTUV"
        "WXYZabcdefghijkl"
        "mnopqrstuvwxyz";
    const char* hit = std::strchr(kFont12, ch);
    if (hit && ch != '\0') {
        const std::size_t idx = static_cast<std::size_t>(hit - kFont12);
        pg = 0x0Cu;
        col = static_cast<std::uint8_t>((idx % 16u) << 4);
        row = static_cast<std::uint8_t>((idx / 16u) << 4);
        return true;
    }
    switch (ch) {
    case ',': pg = 0x0Du; col = 0x30u; row = 0x40u; return true;
    case '.': pg = 0x0Du; col = 0x40u; row = 0x40u; return true;
    case ':': pg = 0x0Du; col = 0x60u; row = 0x40u; return true;
    case '?': pg = 0x0Du; col = 0x80u; row = 0x40u; return true;
    case '-': pg = 0x0Du; col = 0xD0u; row = 0x50u; return true;
    default:  return false;
    }
}

// Measured inked (x0, w) in 32x32 cell from M_FONT_B_12.PVR (page 0x0C) & M_FONT_B_13.PVR (0x0D).
// Used with 0xF0 0xF9 <pullback_px> for proportional left-bearing + advance kerning.
void latin_metrics(char ch, int& x0, int& w) noexcept {
    switch (ch) {
        case '0': x0=7;  w=18; return;  case '1': x0=8;  w=14; return;
        case '2': x0=7;  w=18; return;  case '3': x0=7;  w=17; return;
        case '4': x0=6;  w=19; return;  case '5': x0=7;  w=17; return;
        case '6': x0=7;  w=17; return;  case '7': x0=8;  w=17; return;
        case '8': x0=7;  w=17; return;  case '9': x0=7;  w=17; return;
        case 'A': x0=3;  w=26; return;  case 'B': x0=5;  w=21; return;
        case 'C': x0=5;  w=22; return;  case 'D': x0=3;  w=25; return;
        case 'E': x0=4;  w=22; return;  case 'F': x0=5;  w=21; return;
        case 'G': x0=3;  w=25; return;  case 'H': x0=3;  w=26; return;
        case 'I': x0=10; w=11; return;  case 'J': x0=8;  w=15; return;
        case 'K': x0=3;  w=26; return;  case 'L': x0=6;  w=20; return;
        case 'M': x0=0;  w=31; return;  case 'N': x0=3;  w=26; return;
        case 'O': x0=3;  w=25; return;  case 'P': x0=6;  w=20; return;
        case 'Q': x0=3;  w=25; return;  case 'R': x0=4;  w=24; return;
        case 'S': x0=6;  w=20; return;  case 'T': x0=4;  w=23; return;
        case 'U': x0=2;  w=26; return;  case 'V': x0=3;  w=26; return;
        case 'W': x0=0;  w=32; return;  case 'X': x0=3;  w=25; return;
        case 'Y': x0=3;  w=25; return;  case 'Z': x0=6;  w=20; return;
        case 'a': x0=7;  w=16; return;  case 'b': x0=6;  w=18; return;
        case 'c': x0=8;  w=15; return;  case 'd': x0=7;  w=18; return;
        case 'e': x0=7;  w=16; return;  case 'f': x0=10; w=12; return;
        case 'g': x0=7;  w=18; return;  case 'h': x0=6;  w=19; return;
        case 'i': x0=11; w=10; return;  case 'j': x0=9;  w=10; return;
        case 'k': x0=6;  w=19; return;  case 'l': x0=11; w=10; return;
        case 'm': x0=2;  w=27; return;  case 'n': x0=6;  w=19; return;
        case 'o': x0=7;  w=17; return;  case 'p': x0=6;  w=18; return;
        case 'q': x0=7;  w=18; return;  case 'r': x0=9;  w=14; return;
        case 's': x0=9;  w=14; return;  case 't': x0=9;  w=14; return;
        case 'u': x0=6;  w=19; return;  case 'v': x0=6;  w=19; return;
        case 'w': x0=3;  w=26; return;  case 'x': x0=6;  w=19; return;
        case 'y': x0=6;  w=19; return;  case 'z': x0=8;  w=15; return;
        case ',': x0=2;  w=7;  return;  case '.': x0=2;  w=7;  return;
        case ':': x0=12; w=7;  return;  case '?': x0=7;  w=18; return;
        case '!': x0=12; w=7;  return;  case '-': x0=10; w=11; return;
        default:  x0=4;  w=24; return;
    }
}

void proportional_kerns(char ch, int font_px, int track_px, int& pre, int& post) noexcept {
    int x0 = 4, w = 24;
    latin_metrics(ch, x0, w);
    pre = static_cast<int>(std::lround(static_cast<float>(x0) * static_cast<float>(font_px) / 32.0f));
    const int ink = std::max(2, static_cast<int>(std::lround(static_cast<float>(w) * static_cast<float>(font_px) / 32.0f)));
    const int desired_adv = ink + track_px;
    post = font_px - pre - desired_adv;
    if (post < 0) {
        pre = std::max(0, pre + post);
        post = 0;
    }
}

std::vector<std::uint8_t> encode_en_body(const std::string& text,
                                         const std::uint8_t* /*prefix*/, std::size_t /*prefix_len*/,
                                         std::size_t max_chars, std::uint8_t font_px,
                                         std::uint8_t space_px) {
    // Always emit our own 0xF0 0xFC <font_px> + proportional 0xF0 0xF9 kerning!
    // (Original KNIGHT_CARD_* entries carried 0xF0 0xFC 22/20, and situmon* carried
    //  alternating 0xF0 0xF8 0/12 indent prefixes that staggered choices.)
    std::vector<std::uint8_t> out;
    out.push_back(0xF0u);
    out.push_back(0xFCu);
    out.push_back(font_px);
    const std::string wrapped = wrap_en_text(text, max_chars);
    for (char ch : wrapped) {
        if (ch == '\n') {
            out.push_back(0xF0u);
            out.push_back(0xFEu);
        } else if (ch == ' ') {
            out.push_back(0xF0u);
            out.push_back(0xF8u);
            out.push_back(space_px);
        } else {
            std::uint8_t pg = 0, col = 0, row = 0;
            if (encode_en_char(ch, pg, col, row)) {
                int pre = 0, post = 0;
                proportional_kerns(ch, static_cast<int>(font_px), 1, pre, post);
                if (pre > 0) {
                    out.push_back(0xF0u);
                    out.push_back(0xF9u);
                    out.push_back(static_cast<std::uint8_t>(pre));
                }
                out.push_back(pg);
                out.push_back(col);
                out.push_back(row);
                if (post > 0) {
                    out.push_back(0xF0u);
                    out.push_back(0xF9u);
                    out.push_back(static_cast<std::uint8_t>(post));
                }
            } else {
                out.push_back(0xF0u);
                out.push_back(0xF8u);
                out.push_back(space_px);
            }
        }
    }
    out.push_back(0xFFu);
    return out;
}

bool build_en_talk_tdt(const std::vector<std::uint8_t>& orig, std::vector<std::uint8_t>& out,
                       std::size_t& replaced_count) {
    if (orig.size() < 16 || std::memcmp(orig.data(), "TXTCONV ", 8) != 0)
        return false;
    const std::uint32_t first_off = read_le32(orig.data() + 12);
    if (first_off < 8 || ((first_off - 8u) % 8u) != 0 || first_off > orig.size())
        return false;
    const std::size_t count = (first_off - 8u) / 8u;

    std::unordered_map<std::string, const char*> dict;
    dict.reserve(fg_loc::kEnTalkTableCount);
    for (std::size_t i = 0; i < fg_loc::kEnTalkTableCount; ++i)
        dict.emplace(fg_loc::kEnTalkTable[i].key, fg_loc::kEnTalkTable[i].text);

    std::vector<std::uint32_t> ids(count);
    std::vector<std::string> keys(count);
    std::vector<std::vector<std::uint8_t>> bodies(count);
    replaced_count = 0;

    for (std::size_t i = 0; i < count; ++i) {
        const std::uint32_t eid = read_le32(orig.data() + 8 + i * 8);
        const std::uint32_t off = read_le32(orig.data() + 12 + i * 8);
        if (off >= orig.size())
            return false;
        std::size_t key_end = off;
        while (key_end < orig.size() && orig[key_end] != 0)
            ++key_end;
        if (key_end >= orig.size())
            return false;
        std::string key(reinterpret_cast<const char*>(orig.data() + off), key_end - off);
        const std::size_t body_start = key_end + 1;
        std::size_t p = body_start;
        while (p < orig.size()) {
            const std::uint8_t b0 = orig[p];
            if (b0 == 0xFFu) {
                ++p;
                break;
            }
            if (b0 == 0xF0u && p + 1 < orig.size()) {
                const std::uint8_t op = orig[p + 1];
                p += (op == 0xFEu) ? 2u : 3u;
            } else {
                p += 3u;
            }
        }
        if (p > orig.size())
            p = orig.size();
        const std::size_t body_len = p - body_start;
        std::size_t prefix_len = 0;
        if (body_len >= 3 && orig[body_start] == 0xF0u &&
            (orig[body_start + 1] == 0xFAu || orig[body_start + 1] == 0xFCu ||
             orig[body_start + 1] == 0xF8u)) {
            prefix_len = 3;
        }
        ids[i] = eid;
        keys[i] = key;
        auto it = dict.find(key);
        if (it != dict.end()) {
            const bool is_card = (key.rfind("KNIGHT_CARD_", 0) == 0);
            bodies[i] = encode_en_body(it->second, orig.data() + body_start, prefix_len,
                                       is_card ? 28u : 38u, is_card ? 15u : 20u,
                                       is_card ? 5u : 6u);
            ++replaced_count;
        } else {
            bodies[i].assign(orig.data() + body_start, orig.data() + p);
        }
    }

    out.assign(8 + count * 8, 0);
    std::memcpy(out.data(), "TXTCONV ", 8);
    for (std::size_t i = 0; i < count; ++i) {
        const std::uint32_t off = static_cast<std::uint32_t>(out.size());
        write_le32(out.data() + 8 + i * 8, ids[i]);
        write_le32(out.data() + 12 + i * 8, off);
        out.insert(out.end(), keys[i].begin(), keys[i].end());
        out.push_back(0x00u);
        out.insert(out.end(), bodies[i].begin(), bodies[i].end());
    }
    return true;
}

bool has_cli_flag(const std::vector<std::string>& args, const char* flag) {
    return std::find(args.begin(), args.end(), flag) != args.end();
}

std::string cli_flag_value(const std::vector<std::string>& args, const char* flag) {
    for (std::size_t i = 1; i + 1 < args.size(); ++i)
        if (args[i] == flag)
            return args[i + 1];
    return {};
}

void on_port_adjust_args(std::vector<std::string>& args, dreamcomp::Settings& settings,
                         const std::filesystem::path& config_dir,
                         const std::filesystem::path& exe_dir) {
    const std::string lang = settings.get("language", "en");
    if (lang == "jp" || lang == "ja" || lang == "japanese")
        return;

    // 1. Auto-attach clean-room English UI texture replacements (user --texture-pack always wins).
    if (!has_cli_flag(args, "--texture-pack")) {
        const std::string user_pack = settings.get("texture_pack");
        const bool disabled = (user_pack == "off" || user_pack == "none" || user_pack == "false");
        if (!disabled) {
            std::error_code ec;
            for (const auto& cand : {exe_dir / "translations" / "en_ui",
                                     exe_dir.parent_path() / "translations" / "en_ui"}) {
                if (std::filesystem::is_directory(cand, ec)) {
                    args.push_back("--texture-pack");
                    args.push_back(cand.string());
                    break;
                }
            }
        }
    }

    // 2. Auto-synthesize English MENU/TALK.TDT from the owner's own --disc into <config_dir>/_en_cache.
    //    Appended AFTER any user --mod flags so custom mods in {data}/mods/ always take priority.
    const std::string disc_path = cli_flag_value(args, "--disc");
    if (disc_path.empty())
        return;
    std::error_code ec;
    if (!std::filesystem::exists(disc_path, ec))
        return;

    const auto cache_root = config_dir / "_en_cache";
    const auto out_tdt = cache_root / "MENU" / "TALK.TDT";
    const auto stamp_path = cache_root / "stamp.txt";
    const std::string want_stamp = std::string(fg_loc::kEnTalkStamp) + "|" + disc_path;

    if (std::filesystem::is_regular_file(out_tdt, ec) &&
        std::filesystem::is_regular_file(stamp_path, ec)) {
        std::ifstream sf(stamp_path, std::ios::binary);
        std::string have_stamp;
        std::getline(sf, have_stamp);
        if (have_stamp == want_stamp) {
            args.push_back("--mod");
            args.push_back(cache_root.string());
            return;
        }
    }

    std::string err;
    auto disc = dream::gdrom::open_disc(disc_path, err);
    if (!disc) {
        std::fprintf(stderr, "[framegride] en-loc: could not open disc (%s)\n", err.c_str());
        return;
    }
    std::vector<std::uint8_t> raw_tdt;
    if (!read_iso_file(*disc, "MENU/TALK.TDT", raw_tdt)) {
        std::fprintf(stderr, "[framegride] en-loc: MENU/TALK.TDT not found on disc\n");
        return;
    }
    std::vector<std::uint8_t> en_tdt;
    std::size_t replaced = 0;
    if (!build_en_talk_tdt(raw_tdt, en_tdt, replaced)) {
        std::fprintf(stderr, "[framegride] en-loc: failed to rebuild MENU/TALK.TDT\n");
        return;
    }
    std::filesystem::create_directories(out_tdt.parent_path(), ec);
    {
        std::ofstream of(out_tdt, std::ios::binary | std::ios::trunc);
        if (!of.write(reinterpret_cast<const char*>(en_tdt.data()),
                      static_cast<std::streamsize>(en_tdt.size()))) {
            std::fprintf(stderr, "[framegride] en-loc: failed to write %s\n", out_tdt.string().c_str());
            return;
        }
    }
    {
        std::ofstream sf(stamp_path, std::ios::binary | std::ios::trunc);
        sf << want_stamp << '\n';
    }
    std::fprintf(stderr, "[framegride] en-loc: built English MENU/TALK.TDT (%zu/%zu entries, %zu B)\n",
                 replaced, fg_loc::kEnTalkTableCount, en_tdt.size());
    args.push_back("--mod");
    args.push_back(cache_root.string());
}

dream::render::DeviceBindings fg_wasd_mouse_preset() {
    using dream::render::BindSource;
    using dream::render::Binding;
    using dream::render::PadControl;

    dream::render::DeviceBindings d;
    auto key = [](const char* name) { return Binding{BindSource::Key, name, 1}; };
    auto mouse = [](const char* name) { return Binding{BindSource::MouseButton, name, 1}; };

    // WASD (and Arrows on slot 1) drive guest D-Pad (Move & menus).
    // Mouse drives native look via pd_unpack when twin_stick_camera = true.
    d[PadControl::Up] = key("W");
    d.slot(PadControl::Up, 1) = key("Up");
    d[PadControl::Down] = key("S");
    d.slot(PadControl::Down, 1) = key("Down");
    d[PadControl::Left] = key("A");
    d.slot(PadControl::Left, 1) = key("Left");
    d[PadControl::Right] = key("D");
    d.slot(PadControl::Right, 1) = key("Right");

    d[PadControl::A] = key("Space");
    d[PadControl::B] = key("Left Shift");
    d[PadControl::X] = mouse("left");
    d[PadControl::Y] = mouse("right");
    d[PadControl::LeftTrigger] = key("Q");
    d[PadControl::RightTrigger] = key("E");
    d[PadControl::Start] = key("Return");
    return d;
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
    p.language_option = true;
    p.default_fps = "60";
    p.wasd_mouse_preset = &fg_wasd_mouse_preset;
    p.widescreen = &apply_widescreen;
    p.widescreen_anamorphic = true;
    p.max_aspect = kMaxAspect;
    p.hud.enabled = true;
    p.hud.min_shared = 2;
    p.hud.overlay_z = 0.79f;
    p.hud.polygons = true;
    p.hud.polygon_min_z = 0.75f;
    p.hud.full_width = 600.0f;
    p.hud.backdrop_cover = 0.6f;
    p.hud.allow_edges = false;
    p.on_start = &on_port_start;
    p.on_vblank = &on_port_vblank;
    p.on_adjust_args = &on_port_adjust_args;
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
        const bool in_arena = (g_state.last_arena_vb != 0xFFFFFFFFu) &&
                              (g_state.vblank_counter - g_state.last_arena_vb <= 4u);
        if (in_arena)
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

// --- njSetCamera(NJS_CAMERA*) @ 0x8C0EA68C (entry + exit) ---
// Entry tags active Arena vblanks. Exit scales _nj_screen_.dist (0x8C58625C) because
// njSetCamera overwrites dist every call at 0x8C0EA8AE..0x8C0EA8B6.
DC_HOOK_ENTRY(nj_set_camera) {
    const std::uint32_t cam = c.r[4];
    const std::uint32_t pr = c.pr;
    const std::uint32_t cam_lo = cam & 0x1FFFFFFFu;
    const std::uint32_t pr_lo  = pr & 0x1FFFFFFFu;
    g_state.last_cam_pr = pr;

    const bool arena_updated_recently =
        (g_state.arena_update_vb != 0xFFFFFFFFu) &&
        (g_state.vblank_counter - g_state.arena_update_vb <= 4u);
    g_state.cam_is_arena =
        (cam_lo == (kMainCamAddr & 0x1FFFFFFFu)) &&
        ((pr_lo == kCallerArenaInit || pr_lo == kCallerArenaUpdate ||
          pr_lo == kCallerArenaRender || pr_lo == kCallerArenaRender2) ||
         arena_updated_recently);
    if (g_state.cam_is_arena)
        g_state.last_arena_vb = g_state.vblank_counter;
    return false;
}

DC_HOOK_EXIT(nj_set_camera) {
    if (!g_state.cam_is_arena)
        return;
    const float raw_d = dreamcomp::read_f32(m, kNjScreenDistAddr);
    if (std::isfinite(raw_d) && raw_d > 1.0f) {
        g_state.orig_dist = raw_d;
        g_state.has_orig_dist = true;
        const float zoomed = raw_d * g_state.dist_zoom_scale;
        dreamcomp::write_f32(m, kNjScreenDistAddr, zoomed);
        if (g_state.cam_trace && (g_state.vblank_counter % 120u) == 0u) {
            std::fprintf(stderr,
                         "[fg-trace] vb=%u njSetCamera zoom=%s(%.2f) dist %.2f -> %.2f\n",
                         g_state.vblank_counter, g_state.last_zoom_str.c_str(),
                         g_state.dist_zoom_scale, raw_d, zoomed);
        }
    }
}

// --- Modern Twin-Stick controller swap on pd_parse_pad (0x8C0DB9B4, leaf fn) ---
// Called per-frame by fn_0c0dbbee for each connected Maple pad.
// Mutates P1 (0x0C5853F0u) ONLY:
//   Left Stick + D-Pad -> guest D-Pad (+0x08 on; fn_0c0dbbee computes off/press/release natively).
//   Right Stick + Mouse -> guest native x1/y1 (+0x1C/+0x1E, +/-127, respecting invert_y).
// Classic mode (twin_stick_camera = false) leaves input completely untouched.
DC_HOOK_ENTRY(pd_parse_pad) {
    g_state.pad_parse_target = c.r[4];
    return false;
}

DC_HOOK_EXIT(pd_parse_pad) {
    if (!g_state.twin_stick_camera)
        return;
    if ((g_state.pad_parse_target & 0x1FFFFFFFu) != 0x0C5853F0u)
        return;

    constexpr std::uint32_t kP1PadAddr = 0x8C5853F0u;
    constexpr std::uint32_t kBitUp     = 0x00000010u;
    constexpr std::uint32_t kBitDown   = 0x00000020u;
    constexpr std::uint32_t kBitLeft   = 0x00000040u;
    constexpr std::uint32_t kBitRight  = 0x00000080u;

    // Check dynamic polarity (0x8C585930 == 0 => active-high: 1 = pressed)
    const bool active_high = (m.read32(0x8C585930u) == 0u);
    const std::uint32_t orig_on = m.read32(kP1PadAddr + 0x08u);
    const std::int16_t lx = static_cast<std::int16_t>(m.read16(kP1PadAddr + 0x1Cu));
    const std::int16_t ly = static_cast<std::int16_t>(m.read16(kP1PadAddr + 0x1Eu));

    std::uint32_t dpad_bits = 0u;
    constexpr std::int16_t kDz = 48;
    if (ly <= -kDz) dpad_bits |= kBitUp;
    if (ly >=  kDz) dpad_bits |= kBitDown;
    if (lx <= -kDz) dpad_bits |= kBitLeft;
    if (lx >=  kDz) dpad_bits |= kBitRight;

    const std::uint32_t new_on = active_high ? (orig_on | dpad_bits) : (orig_on & ~dpad_bits);

    // Cache consume_aim() once per vblank so multiple reads stay consistent.
    if (g_state.cached_aim_vb != g_state.vblank_counter) {
        g_state.cached_aim_vb = g_state.vblank_counter;
        std::int16_t look_x = 0;
        std::int16_t look_y = 0;
        auto& hc = dream::host::host_controls();
        if (hc.consume_aim) {
            const dream::host::AimInput aim = hc.consume_aim();
            const float sens_norm =
                static_cast<float>(std::clamp(aim.mouse_sensitivity, 1, 100)) / 100.0f;
            float ax = std::clamp(aim.rstick_x + g_state.test_rstick_x, -1.0f, 1.0f);
            float ay = std::clamp(aim.rstick_y, -1.0f, 1.0f);
            if (aim.mouse_aim_active) {
                const float mscale = 0.04f + sens_norm * 0.14f;
                ax = std::clamp(ax + aim.mouse_dx * mscale, -1.0f, 1.0f);
                ay = std::clamp(ay + aim.mouse_dy * mscale, -1.0f, 1.0f);
            }
            ax = -ax;  // Frame Gride native x1 look-around is inverted relative to modern right-stick X
            if (g_state.invert_y)
                ay = -ay;
            look_x = static_cast<std::int16_t>(std::lround(ax * 127.0f));
            look_y = static_cast<std::int16_t>(std::lround(ay * 127.0f));
        } else if (g_state.test_rstick_x != 0.0f) {
            look_x = static_cast<std::int16_t>(std::lround(-g_state.test_rstick_x * 127.0f));
        }
        g_state.cached_look_x = look_x;
        g_state.cached_look_y = look_y;
    }

    m.write32(kP1PadAddr + 0x08u, new_on);
    m.write16(kP1PadAddr + 0x1Cu, static_cast<std::uint16_t>(g_state.cached_look_x));
    m.write16(kP1PadAddr + 0x1Eu, static_cast<std::uint16_t>(g_state.cached_look_y));

    ++g_state.pad_hits;
    if (g_state.pad_trace && (g_state.pad_hits == 1u || (g_state.pad_hits % 120u) == 0u)) {
        std::fprintf(stderr,
                     "[fg-pad] hits=%u vb=%u lx=%d ly=%d orig_on=0x%08X new_on=0x%08X look=(%d,%d)\n",
                     g_state.pad_hits, g_state.vblank_counter,
                     static_cast<int>(lx), static_cast<int>(ly),
                     orig_on, new_on,
                     static_cast<int>(g_state.cached_look_x),
                     static_cast<int>(g_state.cached_look_y));
    }
}

// --- Hangar Name Entry (0x8C0A4DC6): default keyboard to English A-Z (+0x28 = 2) when EN ---
DC_HOOK_ENTRY(name_entry_draw) {
    const std::uint32_t st = c.r[4];
    const bool fresh_open = (g_state.last_ne_vb == 0xFFFFFFFFu) ||
                            (g_state.vblank_counter - g_state.last_ne_vb > 10u);
    g_state.last_ne_vb = g_state.vblank_counter;
    if (fresh_open && !g_state.japanese && is_valid_ram_ptr(st) && m.read32(st + 0x28u) == 0u) {
        m.write32(st + 0x28u, 2u);
    }
    return false;
}

// --- Net Game Name Entry (0x8C07A5FC): default keyboard to English A-Z (+0x6C = 2) when EN ---
DC_HOOK_ENTRY(net_name_entry_draw) {
    const std::uint32_t st = c.r[4];
    const bool fresh_open = (g_state.last_net_ne_vb == 0xFFFFFFFFu) ||
                            (g_state.vblank_counter - g_state.last_net_ne_vb > 10u);
    g_state.last_net_ne_vb = g_state.vblank_counter;
    if (fresh_open && !g_state.japanese && is_valid_ram_ptr(st) && m.read32(st + 0x6Cu) == 0u) {
        m.write32(st + 0x6Cu, 2u);
    }
    return false;
}

// --- Tarot Knight Card stale-VRAM backdrop skip (docs/re-playtest-fixes.md #2, 0 FPS cost) ---
// Both hooks have only 2 callers each (level/opponent select -> Tarot Card transition).
// Skipping them avoids sampling uninitialized guest VRAM without --framebuffer-writeback.
DC_HOOK_ENTRY(tarot_fb_backdrop) {
    // fn_0c0a5d96 returns r0 = 1 when the ripple transition finishes (0 while animating).
    // Return 1 so Map Select -> Arena never softlocks, with 0 FPS cost and zero stale VRAM.
    c.r[0] = 1u;
    return true;
}

DC_HOOK_ENTRY(nj_grab_screen) {
    c.r[0] = 0u;
    return true;
}
