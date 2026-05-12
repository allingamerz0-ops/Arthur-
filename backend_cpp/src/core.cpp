#include "aether/core.hpp"

#include <algorithm>
#include <cmath>

namespace aether {
namespace {

constexpr double kGravity = 9.81;
constexpr double kAirDensity = 1.225;
constexpr double kRadius = 0.036;
constexpr double kMass = 0.156;
constexpr double kArea = 3.14159265358979323846 * kRadius * kRadius;
constexpr double kDragCoefficient = 0.47;
constexpr double kMagnusScale = 0.00018;

Vec3 add(Vec3 a, Vec3 b) {
    return {a.x + b.x, a.y + b.y, a.z + b.z};
}

Vec3 scale(Vec3 a, double s) {
    return {a.x * s, a.y * s, a.z * s};
}

Vec3 cross(Vec3 a, Vec3 b) {
    return {
        a.y * b.z - a.z * b.y,
        a.z * b.x - a.x * b.z,
        a.x * b.y - a.y * b.x,
    };
}

} // namespace

CoreEngine::CoreEngine(EngineConfig config) : config_(config) {
    reset();
}

void CoreEngine::reset() {
    state_ = {};
    state_.position = {0.0, 0.0, 2.05};
    state_.velocity = {0.0, 38.0, -4.2};
    state_.acceleration = {0.0, 0.0, -kGravity};
    state_.confidence = 0.0;
    initialized_ = false;
    x_.fill(0.0);
    p_.fill(8.0);
}

void CoreEngine::predict(double dt_s) {
    state_.acceleration = accelerationWithDragMagnus(state_.velocity, {0.0, 32.0, 5.0});
    state_.velocity = add(state_.velocity, scale(state_.acceleration, dt_s));
    state_.position = add(state_.position, scale(state_.velocity, dt_s));

    if (state_.position.z <= kRadius && state_.velocity.z < 0.0) {
        state_.position.z = kRadius;
        state_.velocity.z = std::abs(state_.velocity.z) * 0.56;
        state_.velocity.x *= 0.93;
        state_.velocity.y *= 0.93;
    }
    state_.confidence = std::max(0.05, state_.confidence * 0.96);
}

BallState CoreEngine::updateVision(const VisionDetection& detection, const Vec3& world_position) {
    const double alpha = initialized_ ? std::clamp(detection.confidence, 0.15, 0.85) : 1.0;
    if (!initialized_) {
        state_.position = world_position;
        initialized_ = true;
    } else {
        state_.position.x = state_.position.x * (1.0 - alpha) + world_position.x * alpha;
        state_.position.y = state_.position.y * (1.0 - alpha) + world_position.y * alpha;
        state_.position.z = state_.position.z * (1.0 - alpha) + world_position.z * alpha;
    }
    state_.radius_m = kRadius;
    state_.confidence = detection.confidence;
    return state_;
}

BallState CoreEngine::fuseRadar(const RadarSample& radar) {
    if (!config_.radar_enabled || radar.confidence <= 0.0) {
        return state_;
    }
    const double w = std::clamp(radar.confidence, 0.0, 0.92);
    const double sign = state_.velocity.y >= 0.0 ? 1.0 : -1.0;
    state_.velocity.y = state_.velocity.y * (1.0 - w) + sign * std::abs(radar.radial_velocity_mps) * w;
    state_.confidence = std::max(state_.confidence, radar.confidence);
    return state_;
}

BallState CoreEngine::state() const {
    return state_;
}

std::vector<Vec3> CoreEngine::predictTrajectory(double horizon_s, double dt_s) const {
    std::vector<Vec3> points;
    BallState tmp = state_;
    const int steps = std::max(1, static_cast<int>(horizon_s / dt_s));
    points.reserve(static_cast<std::size_t>(steps));
    for (int i = 0; i < steps; ++i) {
        tmp.acceleration = accelerationWithDragMagnus(tmp.velocity, {0.0, 32.0, 5.0});
        tmp.velocity = add(tmp.velocity, scale(tmp.acceleration, dt_s));
        tmp.position = add(tmp.position, scale(tmp.velocity, dt_s));
        if (tmp.position.z <= kRadius && tmp.velocity.z < 0.0) {
            tmp.position.z = kRadius;
            tmp.velocity.z = std::abs(tmp.velocity.z) * 0.56;
            tmp.velocity.x *= 0.93;
            tmp.velocity.y *= 0.93;
        }
        points.push_back(tmp.position);
    }
    return points;
}

double speedMps(const Vec3& velocity) {
    return std::sqrt(velocity.x * velocity.x + velocity.y * velocity.y + velocity.z * velocity.z);
}

double speedKmh(const Vec3& velocity) {
    return speedMps(velocity) * 3.6;
}

Vec3 accelerationWithDragMagnus(const Vec3& velocity, const Vec3& spin_rad_s) {
    const double v = speedMps(velocity);
    Vec3 gravity{0.0, 0.0, -kGravity};
    if (v < 1e-9) {
        return gravity;
    }

    const double drag_force = 0.5 * kAirDensity * kDragCoefficient * kArea * v * v;
    const double drag_scale = -(drag_force / kMass) / v;
    const Vec3 drag = scale(velocity, drag_scale);
    const Vec3 magnus = scale(cross(spin_rad_s, velocity), kMagnusScale);
    return add(add(gravity, drag), magnus);
}

} // namespace aether

