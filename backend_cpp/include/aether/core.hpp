#pragma once

#include <array>
#include <cstdint>
#include <optional>
#include <string>
#include <vector>

namespace aether {

struct Vec3 {
    double x{0.0};
    double y{0.0};
    double z{0.0};
};

struct BallState {
    Vec3 position;
    Vec3 velocity;
    Vec3 acceleration;
    double radius_m{0.036};
    double spin_rpm{0.0};
    double confidence{0.0};
};

struct VisionDetection {
    std::uint64_t frame_index{0};
    double timestamp_s{0.0};
    double image_x{0.0};
    double image_y{0.0};
    double radius_px{0.0};
    double confidence{0.0};
};

struct RadarSample {
    double timestamp_s{0.0};
    double radial_velocity_mps{0.0};
    double confidence{0.0};
};

struct EngineConfig {
    double fps{60.0};
    double process_noise{0.02};
    double measurement_noise{0.08};
    bool radar_enabled{true};
};

class CoreEngine {
public:
    explicit CoreEngine(EngineConfig config = {});

    void reset();
    void predict(double dt_s);
    BallState updateVision(const VisionDetection& detection, const Vec3& world_position);
    BallState fuseRadar(const RadarSample& radar);
    BallState state() const;
    std::vector<Vec3> predictTrajectory(double horizon_s, double dt_s) const;

private:
    EngineConfig config_;
    BallState state_;
    bool initialized_{false};

    std::array<double, 9> x_{};
    std::array<double, 9> p_{};
};

double speedMps(const Vec3& velocity);
double speedKmh(const Vec3& velocity);
Vec3 accelerationWithDragMagnus(const Vec3& velocity, const Vec3& spin_rad_s);

} // namespace aether

